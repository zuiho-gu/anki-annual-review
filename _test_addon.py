"""本地验证脚本：用模拟 collection.anki2 跑通 Anki 年度总结插件的完整链路。"""

from __future__ import annotations

import gzip
import json
import os
import py_compile
import random
import sqlite3
import sys
import tempfile
import types
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PKG = ROOT / "anki_annual_review"
TZ = timezone(timedelta(hours=8))


def build_fake_collection(db_path: Path) -> None:
    """构造一个符合 Anki 表结构的模拟 collection，含 2025 / 2026 两年数据。"""
    conn = sqlite3.connect(db_path)
    try:
        _fill_fake_collection(conn)
    finally:
        conn.close()


def _fill_fake_collection(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE col (id integer primary key, conf text, crt integer, mod integer, ver integer, decks text);
        CREATE TABLE cards (id integer primary key, nid integer, did integer, ivl integer,
                            lastIvl integer, factor integer, queue integer, type integer, due integer);
        CREATE TABLE revlog (id integer primary key, cid integer, usn integer, ease integer,
                             ivl integer, lastIvl integer, factor integer, time integer, type integer);
        CREATE INDEX ix_revlog_id ON revlog(id);
        INSERT INTO col VALUES (1, '{"rollover": 4}', 1700000000, 1760000000, 18,
            '{"1":{"name":"英语词汇 · 核心"},"2":{"name":"eggrolls-JLPT10k-v3.5::5-N1::核心词汇与惯用表达精解"},"3":{"name":"eggrolls-JLPT10k-v3.5::4-N2::阅读理解"},"4":{"name":"<script>alert(''x'')</script>"}}');
        """
    )
    rng = random.Random(20261225)
    decks = {1: "英语词汇 · 核心", 2: "英语词汇 · 考研阅读", 3: "日语 N2", 4: "<script>alert('x')</script>"}
    rows = []
    cid = 1700000000000

    for year in (2025, 2026):
        start = datetime(year, 1, 1, tzinfo=TZ)
        end = datetime(year, 12, 31, 23, 59, tzinfo=TZ)
        day = start
        while day <= end:
            # 模拟：一部分日子不学习（休假），某些时段连续打卡
            if rng.random() < (0.18 if year == 2025 else 0.14):
                day += timedelta(days=1)
                continue
            reviews_today = rng.randint(8, 65) if year == 2026 else rng.randint(5, 40)
            for _ in range(reviews_today):
                # 复习集中在早上 / 中午 / 晚上
                hour = rng.choice([7, 8, 12, 13, 20, 21, 22, 23])
                minute = rng.randint(0, 59)
                second = rng.randint(0, 59)
                ts = day.replace(hour=hour, minute=minute, second=second)
                ms = int(ts.timestamp() * 1000) + rng.randint(0, 999)
                did = rng.choices(list(decks), weights=[5, 3, 2, 1])[0]
                rtype = rng.choices([0, 1, 2, 3], weights=[1, 7, 1, 1])[0]
                ease = rng.choices([1, 2, 3, 4], weights=[1, 2, 5, 2])[0]
                ivl = rng.randint(1, 120) if ease > 1 else 1
                last_ivl = rng.randint(0, 90)
                time_ms = rng.randint(1500, 18000)
                rows.append((ms, cid, ease, ivl, last_ivl, 2500, time_ms, rtype, did))
                conn.execute(
                    "INSERT INTO cards VALUES (?,?,?,?,?,?,?,?,?)",
                    (cid, cid, did, ivl, last_ivl, 2500, 2 if ivl >= 21 else 0, 2, 0),
                )
                cid += 1
            day += timedelta(days=1)

    # 边界测试：2026-01-01 02:30 属于 2025-12-31 学习日（rollover=4）
    boundary_ms = int(datetime(2026, 1, 1, 2, 30, tzinfo=TZ).timestamp() * 1000)
    rows.append((boundary_ms, cid, 3, 10, 5, 2500, 4000, 1, 1))
    # 手动重排记录（ease=0, type=4）：必须被排除
    rows.append((boundary_ms + 1000, cid, 0, 30, 10, 2500, 0, 4, 1))
    # 乱序插入以验证 ORDER BY
    rng.shuffle(rows)
    for row in rows:
        conn.execute("INSERT INTO revlog VALUES (?,?,?,?,?,?,?,?,?)", (row[0], row[1], -1, *row[2:8]))
    conn.commit()


def install_fake_aqt(db_path: Path, deck_names: dict, language: str = "zh") -> None:
    """注入最小 aqt 模拟，测试 ui.collect_report 的 SQL 与统计链路。"""
    config = {"rollover_hour": None, "language": language, "share_deck_aliases": {}, "share_deck_only": []}
    aqt = types.ModuleType("aqt")
    qt = types.ModuleType("aqt.qt")
    utils = types.ModuleType("aqt.utils")

    for name in (
        "QAction", "QDialog", "QFileDialog", "QHBoxLayout", "QInputDialog",
        "QLabel", "QPushButton", "QVBoxLayout", "QWidget", "QWebEngineView",
    ):
        setattr(qt, name, type(name, (), {"__init__": lambda self, *a, **k: None}))
    utils.showInfo = lambda *a, **k: None
    utils.showWarning = lambda *a, **k: None

    class Col:
        path = str(db_path)
        conf = {"rollover": 4}

        class decks:
            @staticmethod
            def name(did):
                return deck_names.get(did, f"牌组 {did}")

    class AddonManager:
        _config = config

        @staticmethod
        def getConfig(name):
            return AddonManager._config

        @staticmethod
        def writeConfig(name, cfg):
            AddonManager._config.clear()
            AddonManager._config.update(cfg)

    mw = types.SimpleNamespace(col=Col(), addonManager=AddonManager())
    aqt.mw = mw
    aqt.qt = qt
    aqt.utils = utils
    aqt.gui_hooks = types.SimpleNamespace(main_window_did_init=[])
    sys.modules["aqt"] = aqt
    sys.modules["aqt.qt"] = qt
    sys.modules["aqt.utils"] = utils


def set_fake_language(lang: str) -> None:
    import aqt
    aqt.mw.addonManager.getConfig(None)["language"] = lang


def main() -> None:
    for name in ("__init__.py", "i18n.py", "stats.py", "frontend.py", "report.py",
                 "sql_stats.py", "sync_data.py", "ui.py"):
        py_compile.compile(str(PKG / name), doraise=True)
    print("[OK] 所有 Python 文件语法检查通过")

    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "collection.anki2"
        deck_names = {1: "英语词汇 · 核心", 2: "eggrolls-JLPT10k-v3.5::5-N1::核心词汇与惯用表达精解",
                      3: "eggrolls-JLPT10k-v3.5::4-N2::阅读理解", 4: "<script>alert('x')</script>"}
        build_fake_collection(db_path)
        install_fake_aqt(db_path, deck_names)

        from anki_annual_review import report, stats, ui

        # 直接单元测试 stats（含 rollover 边界、streak、session、转义）
        tz = TZ
        rows = [
            (int(datetime(2026, 3, 1, 10, 0, tzinfo=tz).timestamp() * 1000), 1, 3, 5, 1, 2500, 3000, 1, 1),
            (int(datetime(2026, 3, 1, 10, 1, tzinfo=tz).timestamp() * 1000), 2, 1, 1, 5, 2400, 4000, 1, 1),
            (int(datetime(2026, 3, 2, 10, 0, tzinfo=tz).timestamp() * 1000), 3, 4, 20, 5, 2500, 5000, 0, 2),
            (int(datetime(2026, 3, 3, 2, 0, tzinfo=tz).timestamp() * 1000), 4, 3, 10, 2, 2500, 2000, 2, 2),
            (int(datetime(2026, 3, 3, 10, 0, tzinfo=tz).timestamp() * 1000), 4, 0, 30, 10, 2500, 0, 4, 2),
            (int(datetime(2026, 1, 1, 2, 0, tzinfo=tz).timestamp() * 1000), 5, 3, 3, 1, 2500, 1000, 1, 1),
        ]
        m = stats.analyze(2026, rows, rollover_hour=4, tz=tz, deck_names={1: "A", 2: "B"}, today=date(2026, 3, 5))
        assert m.total_reviews == 4, m.total_reviews  # 手动重排与 2025 学习日均排除
        assert m.days_studied == 2, m.days_studied  # 1/1 02:00 归入 2025-12-31；3/3 02:00 归入 3/2
        assert m.passed == 3 and m.failed == 1
        assert abs(m.retention - 0.75) < 1e-9
        assert sum(m.weekday) == 4 and sum(m.hourly) == 4
        assert sum(x["reviews"] for x in m.monthly) == 4
        assert m.longest_streak == 2 and m.current_streak == 0
        assert m.sessions == 3
        assert len(m.daily_detail) == 2 and len(m.monthly_detail) == 1
        assert m.monthly_detail[3]["reviews"] == 4 and m.monthly_detail[3]["days"] == 2
        print("[OK] 统计引擎边界用例通过（rollover 日界线、手动重排、连续天数、场次、日/月明细）")

        from anki_annual_review import i18n, sync_data
        assert set(i18n.STRINGS["zh"]) == set(i18n.STRINGS["en"])
        assert i18n.STRINGS["zh"]["poster.rank"] == "辞书排行 · TOP 5"
        assert "同步数据包" in i18n.STRINGS["zh"]["viewer.loader.title"]
        assert i18n.STRINGS["en"]["poster.rank"] == "Deck Ranking · TOP 5"

        cases = [
            ("zh", "示例_Anki_2026年度学习总结.html", "示例_同步数据版_手机查看.html",
             "示例_Anki_2026同步数据包.json.gz",
             ("全年打卡热力图", "月度复习节奏", "评分按钮分布", "辞书 / 牌组排行", "年度之最", "年度成就",
              "年度总览", "每日", "每月", "生成分享图"),
             "年度学习总结"),
            ("en", "示例_Anki_2026_Annual_Review_EN.html", "示例_同步数据版_EN.html",
             "示例_Anki_2026_sync_package_EN.json.gz",
             ("Yearly Check-in Heatmap", "Monthly Momentum", "Rating Distribution", "Deck Ranking",
              "Year Highlights", "Achievements", "Annual", "Daily", "Monthly", "Share Image"),
             "Annual Review"),
        ]
        for lang, report_name, viewer_name, pkg_name, tokens, title_token in cases:
            set_fake_language(lang)
            ui._HTML_CACHE.clear()
            assert i18n.current_lang() == lang
            year, html_text, m = ui.collect_report(2026)
            assert year == 2026
            assert m.total_reviews > 1000
            assert "<script>alert('x')</script>" not in html_text
            assert "&lt;script&gt;alert(&#x27;x&#x27;)&lt;/script&gt;" in html_text
            assert title_token in html_text
            for token in tokens + ("<svg", "report-data", "i18n-data", "annualSharePNG",
                                   "annualShareFilename", "data-goto-day", "data-goto-month",
                                   "share_config", "DECK RANKING"):
                assert token in html_text, (lang, token)
            assert len(m.daily_detail) == m.days_studied
            assert sum(d["reviews"] for d in m.daily_detail.values()) == m.total_reviews
            assert sum(d["reviews"] for d in m.monthly_detail.values()) == m.total_reviews
            assert sum(d["time_ms"] for d in m.daily_detail.values()) == m.total_time_ms
            first_day_detail = next(iter(m.daily_detail.values()))
            assert sum(first_day_detail["ease"].values()) == first_day_detail["reviews"]
            assert sum(first_day_detail["hourly"]) == first_day_detail["reviews"]
            assert sum(x["reviews"] for x in first_day_detail["decks"].values()) == first_day_detail["reviews"]
            (ROOT / report_name).write_text(html_text, encoding="utf-8")

            conn = sqlite3.connect(db_path)
            try:
                pkg = sync_data.build_package(
                    str(db_path), 2026, rollover_hour=4, deck_names=deck_names,
                    card_stats=ui._card_stats_conn(conn, 2026), conn=conn,
                )
            finally:
                conn.close()
            assert pkg["year_summary"]["reviews"] == m.total_reviews
            assert pkg["schema_version"] == 1 and pkg["lang"] == lang
            gz = sync_data.serialize_package(pkg, compress=True)
            assert json.loads(gzip.decompress(gz).decode("utf-8"))["year_summary"]["reviews"] == m.total_reviews
            (ROOT / pkg_name).write_bytes(gz)

            viewer = report.render_viewer_html(lang)
            if lang == "zh":
                (PKG / "sync_viewer.html").write_text(viewer, encoding="utf-8")
            filled = viewer.replace('<script id="report-data" type="application/json">{}</script>',
                                    '<script id="report-data" type="application/json">'
                                    + json.dumps(pkg, ensure_ascii=False).replace("<", "\\u003c") + '</script>')
            filled = filled.replace(
                'var autoUrl = params.get("data");\n  if (autoUrl) {\n    document.getElementById("data-url").value = autoUrl;\n    loadDataUrl(autoUrl);\n  }',
                'applyData(document.getElementById("report-data").textContent);',
            )
            (ROOT / viewer_name).write_text(filled, encoding="utf-8")
            print(f"[OK] {lang} 双语链路通过：{m.total_reviews} 次复习 / {m.days_studied} 天 / "
                  f"gzip {len(gz)/1024:.1f} KB / 日报 {len(m.daily_detail)} 天")

    # 打包 .ankiaddon（zip 根目录平铺插件文件）
    out = ROOT / "anki_annual_review.ankiaddon"
    files = ["__init__.py", "i18n.py", "stats.py", "frontend.py", "report.py", "sql_stats.py",
             "sync_data.py", "ui.py", "manifest.json", "config.json", "sync_viewer.html"]
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in files:
            zf.write(PKG / name, arcname=name)
    with zipfile.ZipFile(out) as zf:
        assert sorted(zf.namelist()) == sorted(files)
    print(f"[OK] 已打包插件：{out}（{out.stat().st_size / 1024:.1f} KB）")


if __name__ == "__main__":
    main()
