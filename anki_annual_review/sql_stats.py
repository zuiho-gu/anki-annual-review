"""高性能 SQL 过滤 + 单次扫描统计引擎。

核心优化：
1. 年份与学习日过滤下推到 SQLite（利用 ix_revlog_id 索引，C 层完成日期计算）；
2. 一条 SQL 取出精简列，Python 只做一次线性遍历，同时完成日/月/小时/牌组/场次/去重卡片聚合；
3. 全程不创建 per-row datetime 对象，不重复扫描 revlog，不使用高开销的窗口函数；
4. 输出与 stats.analyze() 口径一致的 AnnualStats，并额外提供每个牌组的去重卡片数 cards。
"""

from __future__ import annotations

import sqlite3
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from . import i18n, stats
from .stats import AnnualStats


def _utc_ms(y: int, m: int = 1, d: int = 1) -> int:
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp() * 1000)


def _day_expr(rollover_hour: int, tz_offset: Optional[int]) -> str:
    r = int(rollover_hour)
    if tz_offset is None:
        return f"(date(r.id / 1000 - {r} * 3600, 'unixepoch', 'localtime'))"
    return f"(date(r.id / 1000 + {int(tz_offset)} - {r} * 3600, 'unixepoch'))"


def _hour_expr(tz_offset: Optional[int]) -> str:
    if tz_offset is None:
        return "CAST(strftime('%H', r.id / 1000, 'unixepoch', 'localtime') AS INTEGER)"
    return f"CAST(strftime('%H', r.id / 1000 + {int(tz_offset)}, 'unixepoch') AS INTEGER)"


def _where(include_cram: bool) -> str:
    cond = "r.ease > 0 AND r.type != 4"
    if not include_cram:
        cond += " AND r.type != 3"
    return cond


def _new_day_acc() -> Dict[str, object]:
    return {
        "reviews": 0, "time_ms": 0, "passed": 0, "failed": 0, "lapses": 0,
        "ease": {1: 0, 2: 0, 3: 0, 4: 0}, "hourly": [0] * 24,
        "decks": defaultdict(lambda: {"reviews": 0, "time_ms": 0, "passed": 0, "cids": set()}),
        "new_cids": set(), "grad_cids": set(), "first_ms": None, "last_ms": None,
        "sessions": 0, "longest_session_ms": 0, "best_session_count": 0, "session_start": None,
        "session_prev": None, "session_prev_tms": 0, "session_count": 0,
    }


def _close_session(acc: Dict[str, object]) -> None:
    start = acc["session_start"]
    prev = acc["session_prev"]
    if start is None or prev is None:
        return
    duration = int(prev - start + acc["session_prev_tms"])
    acc["sessions"] = int(acc["sessions"]) + 1
    if duration > int(acc["longest_session_ms"]):
        acc["longest_session_ms"] = duration
        acc["best_session_count"] = int(acc["session_count"])
    acc["session_start"] = None
    acc["session_prev"] = None


def _aggregate_months(final_days: Dict[date, Dict[str, object]]) -> Dict[int, Dict[str, object]]:
    """由日级结果汇总月级结果（卡片数按 (月, 牌组) 去重）。"""
    acc: Dict[int, Dict[str, object]] = {}
    for d in sorted(final_days):
        day = final_days[d]
        mon = d.month
        if mon not in acc:
            acc[mon] = {
                "month": mon, "reviews": 0, "time_ms": 0, "passed": 0, "failed": 0,
                "lapses": 0, "ease": {1: 0, 2: 0, 3: 0, 4: 0}, "hourly": [0] * 24,
                "decks": defaultdict(lambda: {"reviews": 0, "time_ms": 0, "passed": 0, "cids": set()}),
                "days": 0, "sessions": 0, "longest_session_ms": 0,
                "first_ms": None, "last_ms": None, "new_cards": 0, "graduated": 0,
                "top_days": [],
            }
        a = acc[mon]
        for key in ("reviews", "time_ms", "passed", "failed", "lapses", "sessions", "new_cards", "graduated"):
            a[key] += day[key]
        for k, v in day["ease"].items():  # type: ignore[union-attr]
            a["ease"][k] += v
        for h, v in enumerate(day["hourly"]):  # type: ignore[union-attr]
            a["hourly"][h] += v
        for name, dv in day["decks"].items():  # type: ignore[union-attr]
            t = a["decks"][name]
            t["reviews"] += dv["reviews"]
            t["time_ms"] += dv["time_ms"]
            t["passed"] += dv["passed"]
            if "cids" in dv:
                t["cids"].update(dv["cids"])
        a["days"] += 1
        a["longest_session_ms"] = max(a["longest_session_ms"], day["longest_session_ms"])
        a["first_ms"] = min(a["first_ms"], day["first_ms"]) if a["first_ms"] is not None else day["first_ms"]
        a["last_ms"] = max(a["last_ms"], day["last_ms"]) if a["last_ms"] is not None else day["last_ms"]
        a["top_days"].append({"date": d.isoformat(), "reviews": day["reviews"], "time_ms": day["time_ms"]})

    out: Dict[int, Dict[str, object]] = {}
    for mon, a in acc.items():
        a["top_days"] = sorted(a["top_days"], key=lambda x: x["reviews"], reverse=True)[:3]
        a["decks"] = sorted(
            (
                {
                    "name": name,
                    "reviews": v["reviews"],
                    "time_ms": v["time_ms"],
                    "cards": len(v["cids"]),
                    "retention": v["passed"] / v["reviews"] if v["reviews"] else 0.0,
                }
                for name, v in a["decks"].items()  # type: ignore[union-attr]
            ),
            key=lambda x: x["reviews"],
            reverse=True,
        )
        a["retention"] = a["passed"] / a["reviews"] if a["reviews"] else 0.0
        a["avg_reviews"] = a["reviews"] / a["days"] if a["days"] else 0.0
        out[mon] = dict(a)
    return out


def analyze_from_db(
    db_path: str,
    year: int,
    *,
    rollover_hour: int = 4,
    tz_offset: Optional[int] = None,
    deck_names: Optional[Dict[int, str]] = None,
    card_stats: Optional[Dict[str, int]] = None,
    include_cram: bool = True,
    today: Optional[date] = None,
    conn: Optional[sqlite3.Connection] = None,
) -> AnnualStats:
    """用单次 SQL 扫描产出指定年份的 AnnualStats。

    tz_offset: 相对 UTC 的秒数（如东八区 28800）。None 表示使用系统本地时区（与 Anki 一致）。
    """
    owns_conn = conn is None
    if conn is None:
        uri = Path(db_path).resolve().as_uri() + "?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=15.0)
    try:
        return _analyze(conn, year, rollover_hour, tz_offset, deck_names or {},
                        card_stats or {}, include_cram, today)
    finally:
        if owns_conn:
            conn.close()


def _analyze(
    conn: sqlite3.Connection,
    year: int,
    rollover_hour: int,
    tz_offset: Optional[int],
    deck_names: Dict[int, str],
    card_stats: Dict[str, int],
    include_cram: bool,
    today: Optional[date],
) -> AnnualStats:
    day = _day_expr(rollover_hour, tz_offset)
    hour = _hour_expr(tz_offset)
    pad = 3 * 86400 * 1000
    params = {
        "start": _utc_ms(year) - pad,
        "end": _utc_ms(year + 1) + pad,
        "y_start": f"{year}-01-01",
        "y_end": f"{year}-12-31",
    }
    # 单条 SQL：C 层完成年份/学习日过滤、日期与小时计算，只返回精简列
    sql = f"""
    SELECT r.id, r.cid, r.ease, r.ivl, r.lastIvl,
           CASE WHEN r.time > 0 THEN r.time ELSE 0 END, r.type, c.did,
           {day} AS d, {hour} AS h
    FROM revlog r
    LEFT JOIN cards c ON c.id = r.cid
    WHERE {_where(include_cram)}
      AND r.id >= :start AND r.id < :end
      AND {day} >= :y_start AND {day} <= :y_end
    ORDER BY r.id
    """

    m = AnnualStats(year=year, rollover_hour=rollover_hour)
    accs: Dict[str, Dict[str, object]] = {}
    year_decks: Dict[object, Dict[str, object]] = defaultdict(
        lambda: {"reviews": 0, "time_ms": 0, "passed": 0, "cids": set()}
    )
    year_new_cids: Set[int] = set()
    year_grad_cids: Set[int] = set()
    gap_ms = stats.SESSION_GAP_SECONDS * 1000
    best_session_ms = -1
    best_session: Optional[Dict[str, object]] = None

    for rid, cid, ease, ivl, last_ivl, tms, rtype, did, ds, h in conn.execute(sql, params):
        acc = accs.get(ds)
        if acc is None:
            acc = _new_day_acc()
            accs[ds] = acc
        passed = ease >= 2
        acc["reviews"] += 1
        acc["time_ms"] += tms
        acc["passed"] += 1 if passed else 0
        acc["failed"] += 0 if passed else 1
        if ease == 1 and rtype == stats.TYPE_REVIEW:
            acc["lapses"] += 1
        acc["ease"][ease] += 1  # type: ignore[index]
        if h is not None and 0 <= h < 24:
            acc["hourly"][h] += 1  # type: ignore[index]
            m.hourly[h] += 1
        first_ms = acc["first_ms"]
        if first_ms is None or rid < first_ms:
            acc["first_ms"] = rid
        last_ms = acc["last_ms"]
        if last_ms is None or rid > last_ms:
            acc["last_ms"] = rid

        # 牌组（日 / 年）
        dd = acc["decks"][did]  # type: ignore[index]
        dd["reviews"] += 1
        dd["time_ms"] += tms
        dd["passed"] += 1 if passed else 0
        dd["cids"].add(cid)
        yd = year_decks[did]
        yd["reviews"] += 1
        yd["time_ms"] += tms
        yd["passed"] += 1 if passed else 0
        yd["cids"].add(cid)

        # 新学 / 毕业卡片（日 / 年去重）
        is_new = rtype == stats.TYPE_LEARN or (last_ivl < 0 and ivl >= 0)
        is_grad = ivl >= 21 and last_ivl < 21
        if is_new:
            acc["new_cids"].add(cid)  # type: ignore[union-attr]
            year_new_cids.add(cid)
        if is_grad:
            acc["grad_cids"].add(cid)  # type: ignore[union-attr]
            year_grad_cids.add(cid)

        # 连续学习场次（输入已按 id 升序，无需窗口函数与二次排序）
        prev = acc["session_prev"]
        if prev is None or rid - prev > gap_ms:
            _close_session(acc)
            acc["session_start"] = rid
            acc["session_count"] = 1
        else:
            acc["session_count"] = int(acc["session_count"]) + 1
        acc["session_prev"] = rid
        acc["session_prev_tms"] = tms

    m.new_learned_cards = len(year_new_cids)
    m.graduated_cards = len(year_grad_cids)
    final_days: Dict[date, Dict[str, object]] = {}
    month_deck_cids: Dict[Tuple[int, str], Set[int]] = defaultdict(set)
    day_of_iso: Dict[str, date] = {}

    for ds, acc in accs.items():
        _close_session(acc)
        d = date.fromisoformat(ds)
        day_of_iso[ds] = d
        reviews = int(acc["reviews"])
        passed = int(acc["passed"])
        decks = {
            deck_names.get(did, i18n.t("fallback.deck", did=did)): {
                "reviews": int(v["reviews"]),
                "time_ms": int(v["time_ms"]),
                "cards": len(v["cids"]),
                "passed": int(v["passed"]),
                "retention": int(v["passed"]) / int(v["reviews"]) if int(v["reviews"]) else 0.0,
            }
            for did, v in acc["decks"].items()  # type: ignore[union-attr]
        }
        # 月级牌组卡片去重
        for did, v in acc["decks"].items():  # type: ignore[union-attr]
            month_deck_cids[(d.month, deck_names.get(did, i18n.t("fallback.deck", did=did)))].update(v["cids"])
        duration = int(acc["longest_session_ms"])
        if duration > best_session_ms:
            best_session_ms = duration
            best_session = {
                "date": d, "start_ms": acc["first_ms"],
                "duration_ms": duration, "reviews": int(acc["best_session_count"]),
            }
        final_days[d] = {
            "date": ds,
            "reviews": reviews,
            "time_ms": int(acc["time_ms"]),
            "passed": passed,
            "failed": int(acc["failed"]),
            "lapses": int(acc["lapses"]),
            "retention": passed / reviews if reviews else 0.0,
            "ease": dict(acc["ease"]),  # type: ignore[arg-type]
            "hourly": list(acc["hourly"]),  # type: ignore[arg-type]
            "decks": decks,
            "sessions": int(acc["sessions"]),
            "longest_session_ms": duration,
            "first_ms": acc["first_ms"],
            "last_ms": acc["last_ms"],
            "new_cards": len(acc["new_cids"]),  # type: ignore[arg-type]
            "graduated": len(acc["grad_cids"]),  # type: ignore[arg-type]
        }
        m.total_reviews += reviews
        m.total_time_ms += int(acc["time_ms"])
        m.passed += passed
        m.failed += int(acc["failed"])
        m.lapses += int(acc["lapses"])
        m.sessions += int(acc["sessions"])
        m.weekday[d.weekday()] += reviews
        for k, v in acc["ease"].items():  # type: ignore[union-attr]
            m.ease_counts[k] += v
        m.daily[d] = {"reviews": reviews, "time_ms": int(acc["time_ms"]), "passed": passed}

    m.longest_session = best_session
    m.daily_detail = final_days
    m.days_studied = len(final_days)
    m.retention = m.passed / m.total_reviews if m.total_reviews else 0.0
    m.card_stats = card_stats

    m.deck_stats = sorted(
        (
            {
                "did": did,
                "name": deck_names.get(did, i18n.t("fallback.deck", did=did)),
                "reviews": int(v["reviews"]),
                "time_ms": int(v["time_ms"]),
                "cards": len(v["cids"]),
                "retention": int(v["passed"]) / int(v["reviews"]) if int(v["reviews"]) else 0.0,
            }
            for did, v in year_decks.items()
        ),
        key=lambda x: x["reviews"],
        reverse=True,
    )
    m.active_decks = len(m.deck_stats)

    m.monthly_detail = _aggregate_months(final_days)
    # 用精确去重卡片数修正月级牌组 cards
    for mon, detail in m.monthly_detail.items():
        for drow in detail["decks"]:  # type: ignore[union-attr]
            drow["cards"] = len(month_deck_cids.get((mon, drow["name"]), set()))

    m.monthly = [{"month": i, "reviews": 0, "time_ms": 0, "days": 0} for i in range(1, 13)]
    for d, bucket in m.daily.items():
        row = m.monthly[d.month - 1]
        row["reviews"] += bucket["reviews"]
        row["time_ms"] += bucket["time_ms"]
        row["days"] += 1

    if final_days:
        m.first_day = min(final_days)
        m.last_day = max(final_days)
        d, cnt, t = max(((k, v["reviews"], v["time_ms"]) for k, v in m.daily.items()), key=lambda x: x[1])
        m.busiest_day = (d, cnt, t)
        if today is None:
            now_local = datetime.now()
            today = (now_local - timedelta(hours=rollover_hour)).date()
        m.longest_streak, m.current_streak = stats._calc_streaks(final_days.keys(), today)
        top_month = max(m.monthly, key=lambda x: x["reviews"])
        m.busiest_month = top_month["month"]
        m.busiest_month_reviews = top_month["reviews"]
        m.best_hour = max(range(24), key=lambda h: m.hourly[h])

    m.badges = stats._compute_badges(m)
    return m


def yearly_totals_from_db(db_path: str, year: int, *, rollover_hour: int = 4,
                          tz_offset: Optional[int] = None, include_cram: bool = True,
                          conn: Optional[sqlite3.Connection] = None) -> Dict[str, float]:
    """单条 SQL 计算指定年份的同比基数（次数 / 天数 / 时长）。"""
    owns_conn = conn is None
    if conn is None:
        uri = Path(db_path).resolve().as_uri() + "?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=15.0)
    try:
        day = _day_expr(rollover_hour, tz_offset)
        pad = 3 * 86400 * 1000
        params = {
            "start": _utc_ms(year) - pad,
            "end": _utc_ms(year + 1) + pad,
            "y_start": f"{year}-01-01",
            "y_end": f"{year}-12-31",
        }
        sql = f"""
        SELECT COUNT(*), SUM(CASE WHEN r.time > 0 THEN r.time ELSE 0 END), COUNT(DISTINCT {day})
        FROM revlog r
        WHERE {_where(include_cram)} AND r.id >= :start AND r.id < :end
          AND {day} >= :y_start AND {day} <= :y_end
        """
        row = conn.execute(sql, params).fetchone()
        return {"reviews": int(row[0] or 0), "time_ms": int(row[1] or 0), "days": int(row[2] or 0)}
    finally:
        if owns_conn:
            conn.close()
