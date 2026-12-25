"""基准测试：对比优化前后年度总结各阶段耗时与数据一致性。"""

from __future__ import annotations

import json
import random
import sqlite3
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TZ = timezone(timedelta(hours=8))
sys.path.insert(0, str(ROOT))


def build_large_collection(db_path: Path, rows_per_year: int = 45000, years=(2024, 2025, 2026)) -> None:
    """生成大数据量模拟 collection（默认 13.5 万条 revlog）。"""
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE col (id integer primary key, conf text, crt integer, mod integer, ver integer, decks text);
            CREATE TABLE cards (id integer primary key, nid integer, did integer, ivl integer,
                                lastIvl integer, factor integer, queue integer, type integer, due integer);
            CREATE TABLE revlog (id integer primary key, cid integer, usn integer, ease integer,
                                 ivl integer, lastIvl integer, factor integer, time integer, type integer);
            CREATE INDEX ix_revlog_id ON revlog(id);
            CREATE INDEX ix_revlog_cid ON revlog(cid);
            INSERT INTO col VALUES (1, '{"rollover": 4}', 1700000000, 1760000000, 18,
                '{"1":{"name":"英语核心"},"2":{"name":"考研阅读"},"3":{"name":"日语N2"},"4":{"name":"专业课"},"5":{"name":"其他"}}');
            """
        )
        rng = random.Random(20261225)
        cards, revlogs = [], []
        used_ms: set = set()
        cid = 1700000000000
        for year in years:
            start = datetime(year, 1, 1, tzinfo=TZ)
            for i in range(rows_per_year):
                day = start + timedelta(days=rng.randrange(0, 365), hours=rng.choice([7, 8, 12, 13, 20, 21, 22]),
                                        minutes=rng.randrange(0, 60), seconds=rng.randrange(0, 60))
                ms = int(day.timestamp() * 1000) + rng.randrange(0, 1000)
                while ms in used_ms:
                    ms += 1
                used_ms.add(ms)
                did = rng.choices([1, 2, 3, 4, 5], weights=[5, 3, 2, 1, 1])[0]
                ease = rng.choices([1, 2, 3, 4], weights=[1, 2, 5, 2])[0]
                ivl = rng.randint(1, 180) if ease > 1 else 1
                last_ivl = rng.randint(0, 120)
                rtype = rng.choices([0, 1, 2, 3], weights=[1, 7, 1, 1])[0]
                time_ms = rng.randint(1200, 20000)
                cards.append((cid, cid, did, ivl, last_ivl, 2500, 2 if ivl >= 21 else 0, 2, 0))
                revlogs.append((ms, cid, -1, ease, ivl, last_ivl, 2500, time_ms, rtype))
                cid += 1
        conn.executemany("INSERT INTO cards VALUES (?,?,?,?,?,?,?,?,?)", cards)
        conn.executemany("INSERT INTO revlog VALUES (?,?,?,?,?,?,?,?,?)", revlogs)
        conn.commit()
    finally:
        conn.close()


def install_fake_aqt(db_path: Path) -> None:
    import types
    aqt = types.ModuleType("aqt")
    qt = types.ModuleType("aqt.qt")
    utils = types.ModuleType("aqt.utils")
    for name in ("QAction", "QDialog", "QFileDialog", "QHBoxLayout", "QInputDialog",
                 "QLabel", "QPushButton", "QVBoxLayout", "QWidget", "QWebEngineView"):
        setattr(qt, name, type(name, (), {"__init__": lambda self, *a, **k: None}))
    utils.showInfo = lambda *a, **k: None
    utils.showWarning = lambda *a, **k: None

    class Col:
        path = str(db_path)
        conf = {"rollover": 4}
        class decks:
            @staticmethod
            def name(did): return {1: "英语核心", 2: "考研阅读", 3: "日语N2", 4: "专业课", 5: "其他"}.get(did, f"牌组 {did}")
    class AM:
        @staticmethod
        def getConfig(name): return {"rollover_hour": None}
    aqt.mw = types.SimpleNamespace(col=Col(), addonManager=AM())
    aqt.qt = qt
    aqt.utils = utils
    aqt.gui_hooks = types.SimpleNamespace(main_window_did_init=[])
    sys.modules["aqt"] = aqt
    sys.modules["aqt.qt"] = qt
    sys.modules["aqt.utils"] = utils


def bench() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "collection.anki2"
        install_fake_aqt(db)
        from anki_annual_review import ui, stats, report
        build_large_collection(db)
        conn = sqlite3.connect(db)
        total = conn.execute("SELECT count(*) FROM revlog").fetchone()[0]
        conn.close()
        print(f"数据集：revlog 共 {total:,} 行，目标年份 2026")

        # 旧版路径
        t0 = time.perf_counter()
        start_ms, end_ms = ui._year_bounds([2025, 2026], 4)
        rows = ui._run_query(ui.REVLOG_SQL, (start_ms, end_ms))
        t1 = time.perf_counter()
        names = ui._deck_names({int(r[8]) for r in rows if r[8] is not None})
        cs = ui._card_stats(2026)
        old_m = stats.analyze(2026, rows, rollover_hour=4, deck_names=names, card_stats=cs)
        t2 = time.perf_counter()
        prev = stats.yearly_totals(2025, rows, rollover_hour=4)
        yoy = stats.compare_years(old_m, prev)
        old_html = report.render_html(old_m, yoy)
        t3 = time.perf_counter()
        print(f"[旧版] SQL 采集 {t1-t0:.3f}s | 统计+明细 {t2-t1:.3f}s | 渲染 {t3-t2:.3f}s | 总计 {t3-t0:.3f}s | HTML {len(old_html)/1024:.1f} KB")
        print(f"       结果：{old_m.total_reviews} 次, {old_m.days_studied} 天, {old_m.total_time_ms/3600000:.1f}h, 保持率 {old_m.retention:.4f}, 最长连续 {old_m.longest_streak} 天")

        # 新版路径（若已实现）
        try:
            from anki_annual_review import sql_stats
            t4 = time.perf_counter()
            new_year, new_html, new_m = ui.collect_report(2026)
            t5 = time.perf_counter()
            print(f"[新版] 总计 {t5-t4:.3f}s | HTML {len(new_html)/1024:.1f} KB")
            print(f"       结果：{new_m.total_reviews} 次, {new_m.days_studied} 天, {new_m.total_time_ms/3600000:.1f}h, 保持率 {new_m.retention:.4f}, 最长连续 {new_m.longest_streak} 天")
            checks = {
                "total_reviews": old_m.total_reviews == new_m.total_reviews,
                "total_time_ms": old_m.total_time_ms == new_m.total_time_ms,
                "days_studied": old_m.days_studied == new_m.days_studied,
                "passed": old_m.passed == new_m.passed,
                "retention": abs(old_m.retention - new_m.retention) < 1e-9,
                "lapses": old_m.lapses == new_m.lapses,
                "ease_counts": old_m.ease_counts == new_m.ease_counts,
                "hourly": old_m.hourly == new_m.hourly,
                "weekday": old_m.weekday == new_m.weekday,
                "longest_streak": old_m.longest_streak == new_m.longest_streak,
                "current_streak": old_m.current_streak == new_m.current_streak,
                "sessions": old_m.sessions == new_m.sessions,
                "longest_session": (old_m.longest_session or {}).get("duration_ms") == (new_m.longest_session or {}).get("duration_ms"),
                "badges": old_m.badges == new_m.badges,
                "daily_detail": len(old_m.daily_detail) == len(new_m.daily_detail) and
                                all(old_m.daily_detail[d]["reviews"] == new_m.daily_detail[d]["reviews"]
                                    and old_m.daily_detail[d]["time_ms"] == new_m.daily_detail[d]["time_ms"]
                                    for d in old_m.daily_detail),
                "monthly_detail": sum(x["reviews"] for x in old_m.monthly_detail.values()) == sum(x["reviews"] for x in new_m.monthly_detail.values()),
            }
            print("[一致性]", json.dumps(checks, ensure_ascii=False))
            assert all(checks.values()), "新旧统计口径存在差异！"
            print("[OK] 新旧实现结果完全一致")
        except ImportError:
            print("[提示] sql_stats 尚未实现，跳过新版对比")


if __name__ == "__main__":
    bench()
