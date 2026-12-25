"""Anki 年度复习数据统计引擎（纯标准库，不依赖 aqt / anki）。

输入为 revlog 行元组，顺序为：
    (id, cid, ease, ivl, lastIvl, factor, time, type, did)

对应 collection.anki2 的 revlog 表加上 cards.did：
    id     复习发生的毫秒时间戳
    cid    卡片 ID
    ease   按下的问题按钮 1=重来 2=困难 3=良好 4=简单（0=手动重排）
    ivl    复习后的新间隔（正为天，负为秒）
    lastIvl 复习前的间隔
    factor 新简易度系数（千分比）
    time   答题耗时（毫秒，Anki 上限 60000）
    type   0=初学 1=复习 2=重学 3=筛选/提前学习 4=手动重排
    did    卡片当前所属牌组 ID
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from . import i18n

RevlogRow = Tuple[int, int, int, int, int, int, int, int, int]


def _deck_fallback(did: object) -> str:
    return i18n.t("fallback.deck", did=did)

WEEKDAY_NAMES = ("周一", "周二", "周三", "周四", "周五", "周六", "周日")
EASE_NAMES = {1: "重来", 2: "困难", 3: "良好", 4: "简单"}
TYPE_LEARN, TYPE_REVIEW, TYPE_RELEARN, TYPE_CRAM, TYPE_MANUAL = 0, 1, 2, 3, 4

# 相邻两条复习间隔不超过该秒数，视为同一次连续学习
SESSION_GAP_SECONDS = 10 * 60


@dataclass
class AnnualStats:
    """一年的复习统计结果。"""

    year: int
    rollover_hour: int
    total_reviews: int = 0
    total_time_ms: int = 0
    passed: int = 0
    failed: int = 0
    lapses: int = 0
    retention: float = 0.0
    ease_counts: Dict[int, int] = field(default_factory=lambda: {1: 0, 2: 0, 3: 0, 4: 0})
    type_counts: Dict[int, int] = field(default_factory=lambda: {0: 0, 1: 0, 2: 0, 3: 0})
    days_studied: int = 0
    daily: Dict[date, Dict[str, int]] = field(default_factory=dict)
    monthly: List[Dict[str, int]] = field(default_factory=list)
    daily_detail: Dict[date, Dict[str, object]] = field(default_factory=dict)
    monthly_detail: Dict[int, Dict[str, object]] = field(default_factory=dict)
    weekday: List[int] = field(default_factory=lambda: [0] * 7)
    hourly: List[int] = field(default_factory=lambda: [0] * 24)
    deck_stats: List[Dict[str, object]] = field(default_factory=list)
    active_decks: int = 0
    longest_streak: int = 0
    current_streak: int = 0
    first_day: Optional[date] = None
    last_day: Optional[date] = None
    busiest_day: Optional[Tuple[date, int, int]] = None
    busiest_month: int = 0
    busiest_month_reviews: int = 0
    best_hour: int = 0
    longest_session: Optional[Dict[str, object]] = None
    sessions: int = 0
    new_learned_cards: int = 0
    graduated_cards: int = 0
    card_stats: Dict[str, int] = field(default_factory=dict)
    badges: List[Dict[str, object]] = field(default_factory=list)

    @property
    def total_hours(self) -> float:
        return self.total_time_ms / 3_600_000.0

    @property
    def avg_reviews_per_day(self) -> float:
        return self.total_reviews / self.days_studied if self.days_studied else 0.0

    @property
    def avg_minutes_per_day(self) -> float:
        return self.total_time_ms / 60_000.0 / self.days_studied if self.days_studied else 0.0

    @property
    def avg_seconds_per_review(self) -> float:
        return self.total_time_ms / 1000.0 / self.total_reviews if self.total_reviews else 0.0

    @property
    def coverage(self) -> float:
        year_days = 366 if (self.year % 4 == 0 and (self.year % 100 != 0 or self.year % 400 == 0)) else 365
        return self.days_studied / year_days


def study_date_of(ms: int, rollover_hour: int = 4, tz: Optional[timezone] = None) -> date:
    """把复习时间戳换算为 Anki 的“学习日”。

    Anki 默认以当地凌晨 4 点作为一天的分界线（col.conf['rollover']），
    凌晨 0:00~3:59 的复习归属于前一天，和 Anki 自带统计保持一致。
    """
    local = datetime.fromtimestamp(ms / 1000.0, tz=tz)
    return (local - timedelta(hours=rollover_hour)).date()


def _calc_streaks(study_days: Iterable[date], today: date) -> Tuple[int, int]:
    """返回 (最长连续天数, 当前连续天数)。"""
    days = sorted(set(study_days))
    if not days:
        return 0, 0

    longest = run = 1
    for prev, cur in zip(days, days[1:]):
        run = run + 1 if (cur - prev).days == 1 else 1
        longest = max(longest, run)

    # 今天还没复习时，允许从昨天起算，避免清晨误清零
    anchor = today if today in set(days) else today - timedelta(days=1)
    current = 0
    cursor = anchor
    day_set = set(days)
    while cursor in day_set:
        current += 1
        cursor -= timedelta(days=1)
    return longest, current


def _calc_sessions(rows: Sequence[RevlogRow], rollover_hour: int, tz: Optional[timezone]) -> Tuple[int, Optional[Dict[str, object]]]:
    """按同一学习日 + 10 分钟空闲阈值切分学习场次。"""
    by_day: Dict[date, List[RevlogRow]] = defaultdict(list)
    for row in rows:
        by_day[study_date_of(row[0], rollover_hour, tz)].append(row)

    total_sessions = 0
    best: Optional[Dict[str, object]] = None
    gap_ms = SESSION_GAP_SECONDS * 1000

    for day in sorted(by_day):
        day_rows = sorted(by_day[day], key=lambda r: r[0])
        start = prev = day_rows[0][0]
        count = 1
        for i in range(1, len(day_rows)):
            row = day_rows[i]
            if row[0] - prev > gap_ms:
                total_sessions += 1
                duration_ms = (prev - start) + max(0, day_rows[i - 1][6])
                if best is None or duration_ms > int(best["duration_ms"]):
                    best = {
                        "date": day,
                        "start_ms": start,
                        "duration_ms": duration_ms,
                        "reviews": count,
                    }
                start = row[0]
                count = 1
            else:
                count += 1
            prev = row[0]
        total_sessions += 1
        duration_ms = (prev - start) + max(0, day_rows[-1][6])
        if best is None or duration_ms > int(best["duration_ms"]):
            best = {
                "date": day,
                "start_ms": start,
                "duration_ms": duration_ms,
                "reviews": count,
            }
    return total_sessions, best


def _compute_badges(m: AnnualStats) -> List[Dict[str, object]]:
    """生成语言无关的徽章（code + params），文案由 i18n 层按语言渲染。"""
    badges: List[Dict[str, object]] = []

    def add(icon: str, code: str, **params: object) -> None:
        badges.append({"icon": icon, "code": code, "params": params})

    if m.total_reviews >= 10000:
        add("🏆", "badge.master")
    elif m.total_reviews >= 1000:
        add("💪", "badge.thousand")

    if m.days_studied >= 300:
        add("🔥", "badge.allyear")
    elif m.days_studied >= 100:
        add("📅", "badge.hundreddays")

    if m.longest_streak >= 100:
        add("⚡", "badge.streak100", n=m.longest_streak)
    elif m.longest_streak >= 30:
        add("🎯", "badge.streak30", n=m.longest_streak)

    if m.graduated_cards >= 500:
        add("🎓", "badge.memory500", n=m.graduated_cards)
    elif m.graduated_cards >= 100:
        add("🌱", "badge.memory100", n=m.graduated_cards)

    if m.total_reviews >= 300 and m.retention >= 0.90:
        add("🧠", "badge.perfect", pct=f"{m.retention:.1%}")
    elif m.total_reviews >= 300 and m.retention >= 0.85:
        add("✨", "badge.steady", pct=f"{m.retention:.1%}")

    if m.total_hours >= 100:
        add("⏳", "badge.time100", n=f"{m.total_hours:.0f}")
    elif m.total_hours >= 30:
        add("🕰️", "badge.time30", n=f"{m.total_hours:.1f}")

    if m.longest_session and int(m.longest_session["duration_ms"]) >= 3_600_000:
        add("🔍", "badge.focus")

    if m.best_hour <= 8:
        add("🌅", "badge.early", hour=m.best_hour)
    elif m.best_hour >= 22 or m.best_hour <= 1:
        add("🌙", "badge.night", hour=m.best_hour)

    if m.active_decks >= 5:
        add("🗂️", "badge.multi", n=m.active_decks)

    if not badges and m.total_reviews > 0:
        add("🌱", "badge.start")
    return badges


def _new_day_detail() -> Dict[str, object]:
    """日级明细累加器（构建完成后会移除内部临时字段）。"""
    return {
        "reviews": 0,
        "time_ms": 0,
        "passed": 0,
        "failed": 0,
        "lapses": 0,
        "ease": {1: 0, 2: 0, 3: 0, 4: 0},
        "hourly": [0] * 24,
        "decks": defaultdict(lambda: {"reviews": 0, "time_ms": 0, "passed": 0}),
        "first_ms": None,
        "last_ms": None,
        "new_cids": set(),
        "grad_cids": set(),
        "rows": [],
    }


def _finalize_details(
    day_details: Dict[date, Dict[str, object]],
    rollover_hour: int,
    tz: Optional[timezone],
) -> Tuple[Dict[date, Dict[str, object]], Dict[int, Dict[str, object]]]:
    """把日级累加器整理成可序列化的日/月明细。"""
    final_days: Dict[date, Dict[str, object]] = {}
    month_acc: Dict[int, Dict[str, object]] = {}

    for d in sorted(day_details):
        raw = day_details[d]
        rows: List[RevlogRow] = raw["rows"]  # type: ignore[assignment]
        sessions, longest = _calc_sessions(rows, rollover_hour, tz)
        reviews = int(raw["reviews"])
        passed = int(raw["passed"])
        decks = {
            name: {
                "reviews": int(v["reviews"]),
                "time_ms": int(v["time_ms"]),
                "passed": int(v["passed"]),
                "retention": int(v["passed"]) / int(v["reviews"]) if int(v["reviews"]) else 0.0,
            }
            for name, v in raw["decks"].items()  # type: ignore[union-attr]
        }
        day = {
            "date": d.isoformat(),
            "reviews": reviews,
            "time_ms": int(raw["time_ms"]),
            "passed": passed,
            "failed": int(raw["failed"]),
            "lapses": int(raw["lapses"]),
            "retention": passed / reviews if reviews else 0.0,
            "ease": dict(raw["ease"]),  # type: ignore[arg-type]
            "hourly": list(raw["hourly"]),  # type: ignore[arg-type]
            "decks": decks,
            "sessions": sessions,
            "longest_session_ms": int(longest["duration_ms"]) if longest else 0,
            "first_ms": raw["first_ms"],
            "last_ms": raw["last_ms"],
            "new_cards": len(raw["new_cids"]),  # type: ignore[arg-type]
            "graduated": len(raw["grad_cids"]),  # type: ignore[arg-type]
        }
        final_days[d] = day

        mon = d.month
        if mon not in month_acc:
            month_acc[mon] = {
                "month": mon,
                "reviews": 0,
                "time_ms": 0,
                "passed": 0,
                "failed": 0,
                "lapses": 0,
                "ease": {1: 0, 2: 0, 3: 0, 4: 0},
                "hourly": [0] * 24,
                "decks": defaultdict(lambda: {"reviews": 0, "time_ms": 0, "passed": 0}),
                "days": 0,
                "sessions": 0,
                "longest_session_ms": 0,
                "first_ms": None,
                "last_ms": None,
                "new_cards": 0,
                "graduated": 0,
                "top_days": [],
            }
        acc = month_acc[mon]
        for key in ("reviews", "time_ms", "passed", "failed", "lapses", "sessions", "new_cards", "graduated"):
            acc[key] += day[key]
        for ease_key, value in day["ease"].items():  # type: ignore[union-attr]
            acc["ease"][ease_key] += value
        for h, value in enumerate(day["hourly"]):  # type: ignore[union-attr]
            acc["hourly"][h] += value
        for name, dv in day["decks"].items():  # type: ignore[union-attr]
            target = acc["decks"][name]
            target["reviews"] += dv["reviews"]
            target["time_ms"] += dv["time_ms"]
            target["passed"] += dv["passed"]
        acc["days"] += 1
        acc["longest_session_ms"] = max(acc["longest_session_ms"], day["longest_session_ms"])
        acc["first_ms"] = min(acc["first_ms"], day["first_ms"]) if acc["first_ms"] is not None else day["first_ms"]
        acc["last_ms"] = max(acc["last_ms"], day["last_ms"]) if acc["last_ms"] is not None else day["last_ms"]
        acc["top_days"].append({"date": d.isoformat(), "reviews": reviews, "time_ms": day["time_ms"]})

    final_months: Dict[int, Dict[str, object]] = {}
    for mon, acc in month_acc.items():
        acc["top_days"] = sorted(acc["top_days"], key=lambda x: x["reviews"], reverse=True)[:3]
        acc["decks"] = sorted(
            (
                {
                    "name": name,
                    "reviews": v["reviews"],
                    "time_ms": v["time_ms"],
                    "retention": v["passed"] / v["reviews"] if v["reviews"] else 0.0,
                }
                for name, v in acc["decks"].items()  # type: ignore[union-attr]
            ),
            key=lambda x: x["reviews"],
            reverse=True,
        )
        acc["retention"] = acc["passed"] / acc["reviews"] if acc["reviews"] else 0.0
        acc["avg_reviews"] = acc["reviews"] / acc["days"] if acc["days"] else 0.0
        final_months[mon] = dict(acc)
    return final_days, final_months


def analyze(
    year: int,
    rows: Iterable[RevlogRow],
    *,
    rollover_hour: int = 4,
    tz: Optional[timezone] = None,
    deck_names: Optional[Dict[int, str]] = None,
    card_stats: Optional[Dict[str, int]] = None,
    include_cram: bool = True,
    today: Optional[date] = None,
) -> AnnualStats:
    """汇总指定年份的复习日志。

    rows 可以包含全年之外的数据，函数会按学习日精确过滤到 year。
    """
    if today is None:
        now_local = datetime.now(tz=tz)
        today = (now_local - timedelta(hours=rollover_hour)).date()

    deck_names = deck_names or {}
    m = AnnualStats(year=year, rollover_hour=rollover_hour)
    valid_rows: List[RevlogRow] = []
    daily: Dict[date, Dict[str, int]] = defaultdict(lambda: {"reviews": 0, "time_ms": 0, "passed": 0})
    day_details: Dict[date, Dict[str, object]] = defaultdict(_new_day_detail)
    deck_agg: Dict[int, Dict[str, object]] = defaultdict(
        lambda: {"reviews": 0, "time_ms": 0, "passed": 0, "failed": 0}
    )
    learn_cids: set = set()
    graduate_cids: set = set()

    for row in rows:
        if len(row) < 9:
            continue
        id_ms, cid, ease, ivl, last_ivl, _factor, time_ms, rtype, did = row[:9]
        d = study_date_of(id_ms, rollover_hour, tz)
        if d.year != year:
            continue
        # 手动重排与撤销产生的 0 分记录不计入复习量
        if ease <= 0 or rtype == TYPE_MANUAL:
            continue
        if not include_cram and rtype == TYPE_CRAM:
            continue

        valid_rows.append(row)
        passed = ease >= 2
        m.total_reviews += 1
        m.total_time_ms += max(0, int(time_ms))
        if passed:
            m.passed += 1
        else:
            m.failed += 1
        if ease == 1 and rtype == TYPE_REVIEW:
            m.lapses += 1
        if ease in m.ease_counts:
            m.ease_counts[ease] += 1
        if rtype in m.type_counts:
            m.type_counts[rtype] += 1

        bucket = daily[d]
        bucket["reviews"] += 1
        bucket["time_ms"] += max(0, int(time_ms))
        bucket["passed"] += 1 if passed else 0

        m.weekday[d.weekday()] += 1
        local_hour = datetime.fromtimestamp(id_ms / 1000.0, tz=tz).hour
        m.hourly[local_hour] += 1

        d_bucket = deck_agg[did]
        d_bucket["reviews"] = int(d_bucket["reviews"]) + 1
        d_bucket["time_ms"] = int(d_bucket["time_ms"]) + max(0, int(time_ms))
        d_bucket["passed"] = int(d_bucket["passed"]) + (1 if passed else 0)
        d_bucket["failed"] = int(d_bucket["failed"]) + (0 if passed else 1)

        # 日级明细（供每日 / 每月视图与分享图使用）
        detail = day_details[d]
        detail["reviews"] = int(detail["reviews"]) + 1
        detail["time_ms"] = int(detail["time_ms"]) + max(0, int(time_ms))
        detail["passed"] = int(detail["passed"]) + (1 if passed else 0)
        detail["failed"] = int(detail["failed"]) + (0 if passed else 1)
        detail["lapses"] = int(detail["lapses"]) + (1 if ease == 1 and rtype == TYPE_REVIEW else 0)
        if ease in detail["ease"]:  # type: ignore[operator]
            detail["ease"][ease] += 1  # type: ignore[index]
        detail["hourly"][local_hour] += 1  # type: ignore[index]
        deck_name = deck_names.get(did, _deck_fallback(did))
        dd_bucket = detail["decks"][deck_name]  # type: ignore[index]
        dd_bucket["reviews"] += 1
        dd_bucket["time_ms"] += max(0, int(time_ms))
        dd_bucket["passed"] += 1 if passed else 0
        first_ms = detail["first_ms"]
        if first_ms is None or id_ms < first_ms:
            detail["first_ms"] = id_ms
        last_ms = detail["last_ms"]
        if last_ms is None or id_ms > last_ms:
            detail["last_ms"] = id_ms
        detail["rows"].append(row)  # type: ignore[union-attr]

        if rtype == TYPE_LEARN or (last_ivl < 0 and ivl >= 0):
            learn_cids.add(cid)
            detail["new_cids"].add(cid)  # type: ignore[union-attr]
        # 从短间隔跨过 21 天门槛，视为“进入长期记忆”
        if ivl >= 21 and last_ivl < 21:
            graduate_cids.add(cid)
            detail["grad_cids"].add(cid)  # type: ignore[union-attr]

    m.daily_detail, m.monthly_detail = _finalize_details(day_details, rollover_hour, tz)
    m.daily = dict(daily)
    m.days_studied = len(daily)
    m.retention = m.passed / m.total_reviews if m.total_reviews else 0.0
    m.graduated_cards = len(graduate_cids)
    m.new_learned_cards = len(learn_cids)
    m.card_stats = dict(card_stats or {})

    # 月度汇总
    m.monthly = [{"month": i, "reviews": 0, "time_ms": 0, "days": 0} for i in range(1, 13)]
    for d, bucket in daily.items():
        row = m.monthly[d.month - 1]
        row["reviews"] += bucket["reviews"]
        row["time_ms"] += bucket["time_ms"]
        row["days"] += 1

    if daily:
        m.first_day = min(daily)
        m.last_day = max(daily)
        m.busiest_day = max(
            ((d, b["reviews"], b["time_ms"]) for d, b in daily.items()),
            key=lambda x: x[1],
        )
        m.longest_streak, m.current_streak = _calc_streaks(daily.keys(), today)
        m.busiest_month = max(m.monthly, key=lambda x: x["reviews"])["month"]
        m.busiest_month_reviews = max(m.monthly, key=lambda x: x["reviews"])["reviews"]
        m.best_hour = max(range(24), key=lambda h: m.hourly[h])

    m.sessions, m.longest_session = _calc_sessions(valid_rows, rollover_hour, tz)

    m.deck_stats = []
    for did, agg in deck_agg.items():
        count = int(agg["reviews"])
        m.deck_stats.append(
            {
                "did": did,
                "name": deck_names.get(did, _deck_fallback(did)),
                "reviews": count,
                "time_ms": int(agg["time_ms"]),
                "retention": int(agg["passed"]) / count if count else 0.0,
            }
        )
    m.deck_stats.sort(key=lambda x: x["reviews"], reverse=True)
    m.active_decks = len(m.deck_stats)

    m.badges = _compute_badges(m)
    return m


def yearly_totals(year: int, rows: Iterable[RevlogRow], *, rollover_hour: int = 4, tz: Optional[timezone] = None) -> Dict[str, float]:
    """只计算总复习次数 / 学习天数 / 总时长，用于同比。"""
    days: set = set()
    reviews = 0
    time_ms = 0
    for row in rows:
        if len(row) < 9:
            continue
        id_ms, _cid, ease, _ivl, _last_ivl, _factor, t, rtype, _did = row[:9]
        if ease <= 0 or rtype == TYPE_MANUAL:
            continue
        d = study_date_of(id_ms, rollover_hour, tz)
        if d.year != year:
            continue
        reviews += 1
        time_ms += max(0, int(t))
        days.add(d)
    return {"reviews": reviews, "days": len(days), "time_ms": time_ms}


def compare_years(current: AnnualStats, prev: Dict[str, float]) -> Dict[str, Optional[float]]:
    """计算相对上一年的增长率（比例，如 0.25 表示 +25%）。"""
    def delta(now: float, before: float) -> Optional[float]:
        return (now - before) / before if before > 0 else None

    return {
        "reviews": delta(current.total_reviews, prev.get("reviews", 0)),
        "days": delta(current.days_studied, prev.get("days", 0)),
        "time_ms": delta(current.total_time_ms, prev.get("time_ms", 0)),
    }
