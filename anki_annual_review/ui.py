"""Anki 插件界面层：只读采集复习日志，生成并展示年度总结报告。"""

from __future__ import annotations

import base64
import json
import os
import sqlite3
import tempfile
import webbrowser
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from aqt import mw
from aqt.qt import (
    QAction,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from aqt.utils import showInfo, showWarning

from . import i18n, report, sql_stats, stats, sync_data
from .stats import AnnualStats, RevlogRow

try:
    from aqt.qt import QWebEngineView
except ImportError:  # 极少数精简版 Anki 未带 QtWebEngine
    QWebEngineView = None


REVLOG_SQL = """
SELECT r.id, r.cid, r.ease, r.ivl, r.lastIvl, r.factor, r.time, r.type, c.did
FROM revlog r
LEFT JOIN cards c ON c.id = r.cid
WHERE r.id >= ? AND r.id < ?
ORDER BY r.id
"""


def _plugin_config() -> Dict[str, object]:
    try:
        return mw.addonManager.getConfig(__package__) or {}
    except Exception:
        return {}


def _rollover_hour() -> int:
    cfg = _plugin_config()
    if isinstance(cfg.get("rollover_hour"), int):
        return int(cfg["rollover_hour"])
    try:
        conf = mw.col.conf
        if isinstance(conf, str):
            conf = json.loads(conf)
        value = conf.get("rollover", 4)
        return int(value)
    except Exception:
        return 4


def _readonly_connection() -> sqlite3.Connection:
    """以只读 URI 打开当前 collection，不干扰 Anki 自身的数据库连接。"""
    path = Path(mw.col.path)
    uri = path.resolve().as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=15.0)
    conn.row_factory = None
    return conn


def _run_query(sql: str, params: Tuple[object, ...]) -> List[tuple]:
    try:
        conn = _readonly_connection()
        try:
            return conn.execute(sql, params).fetchall()
        finally:
            conn.close()
    except Exception:
        # 兼容部分平台/版本的锁定行为：退回到 Anki 自带的只读查询接口
        return list(mw.col.db.all(sql, *params))


def _year_bounds(years: List[int], rollover_hour: int) -> Tuple[int, int]:
    """给查询留出时区与 rollover 的边界余量，精确过滤交给 stats 层。"""
    pad = timedelta(days=2, hours=abs(rollover_hour) + 2)
    start = datetime(min(years), 1, 1) - pad
    end = datetime(max(years) + 1, 1, 1) + pad
    return int(start.timestamp() * 1000), int(end.timestamp() * 1000)


def _deck_names(dids: set) -> Dict[int, str]:
    names: Dict[int, str] = {}
    for did in dids:
        try:
            names[did] = mw.col.decks.name(did)
        except Exception:
            names[did] = i18n.t("fallback.deck", did=did)
    return names


def _card_stats(year: int) -> Dict[str, int]:
    start_ms, end_ms = _year_bounds([year], 0)
    sql = """
    SELECT
      (SELECT count(*) FROM cards),
      (SELECT count(*) FROM cards WHERE ivl >= 21 AND queue = 2),
      (SELECT count(*) FROM cards WHERE id >= ? AND id < ?)
    """
    try:
        row = _run_query(sql, (start_ms, end_ms))[0]
        return {
            "total_cards": int(row[0] or 0),
            "mature_cards": int(row[1] or 0),
            "created_this_year": int(row[2] or 0),
        }
    except Exception:
        return {}


# 按 (collection 路径, mtime, size, 年份, rollover) 缓存生成的 HTML，
# 同一 collection 未发生变化时二次打开几乎零耗时。
_HTML_CACHE: Dict[Tuple[str, int, int, int, int], Tuple[str, AnnualStats]] = {}
_CACHE_LIMIT = 4


def _deck_names_from_conn(conn: sqlite3.Connection) -> Dict[int, str]:
    """直接从只读连接的 col.decks JSON 解析牌组名，避免依赖主线程对象。"""
    try:
        raw = conn.execute("SELECT decks FROM col LIMIT 1").fetchone()[0]
        data = json.loads(raw) if isinstance(raw, str) else (raw or {})
        return {int(k): v.get("name", i18n.t("fallback.deck", did=k)) for k, v in data.items()}
    except Exception:
        return {}


def _card_stats_conn(conn: sqlite3.Connection, year: int) -> Dict[str, int]:
    start_ms, end_ms = _year_bounds([year], 0)
    sql = """
    SELECT
      (SELECT count(*) FROM cards),
      (SELECT count(*) FROM cards WHERE ivl >= 21 AND queue = 2),
      (SELECT count(*) FROM cards WHERE id >= ? AND id < ?)
    """
    try:
        row = conn.execute(sql, (start_ms, end_ms)).fetchone()
        return {
            "total_cards": int(row[0] or 0),
            "mature_cards": int(row[1] or 0),
            "created_this_year": int(row[2] or 0),
        }
    except Exception:
        return {}


def _collect_report_fast(year: int, rollover: int) -> Tuple[int, str, AnnualStats]:
    """主路径：单只读连接 + SQL 聚合，Python 不逐条遍历 revlog。"""
    path = mw.col.path
    try:
        st = os.stat(path)
        cfg = _plugin_config()
        share_key = json.dumps(
            {k: cfg.get(k) for k in ("share_deck_aliases", "share_deck_only", "language")},
            sort_keys=True, ensure_ascii=False,
        )
        key = (path, st.st_mtime_ns, st.st_size, year, rollover, share_key, i18n.current_lang())
        cached = _HTML_CACHE.get(key)
        if cached is not None:
            return year, cached[0], cached[1]
    except OSError:
        pass

    conn = _readonly_connection()
    try:
        names = _deck_names_from_conn(conn)
        if not names:
            names = _deck_names({1})
        card_stats = _card_stats_conn(conn, year)
        current = sql_stats.analyze_from_db(
            path, year, rollover_hour=rollover, deck_names=names,
            card_stats=card_stats, conn=conn,
        )
        previous = sql_stats.yearly_totals_from_db(
            path, year - 1, rollover_hour=rollover, conn=conn
        )
    finally:
        conn.close()
    yoy = stats.compare_years(current, previous)
    html_text = report.render_html(current, yoy, _plugin_config())
    try:
        if len(_HTML_CACHE) >= _CACHE_LIMIT:
            _HTML_CACHE.pop(next(iter(_HTML_CACHE)))
        _HTML_CACHE[key] = (html_text, current)
    except (OSError, NameError, UnboundLocalError):
        pass
    return year, html_text, current


def _collect_report_legacy(year: int, rollover: int) -> Tuple[int, str, AnnualStats]:
    """降级路径：仅当只读 SQLite 连接不可用时逐条读取。"""
    start_ms, end_ms = _year_bounds([year - 1, year], rollover)
    rows: List[RevlogRow] = _run_query(REVLOG_SQL, (start_ms, end_ms))
    dids = {int(r[8]) for r in rows if r[8] is not None}
    names = _deck_names(dids)
    card_stats = _card_stats(year)
    current = stats.analyze(year, rows, rollover_hour=rollover, deck_names=names, card_stats=card_stats)
    previous = stats.yearly_totals(year - 1, rows, rollover_hour=rollover)
    yoy = stats.compare_years(current, previous)
    return year, report.render_html(current, yoy, _plugin_config()), current


def collect_report(year: int) -> Tuple[int, str, AnnualStats]:
    """在后台线程中调用：只读采集数据并生成完整 HTML。"""
    rollover = _rollover_hour()
    try:
        return _collect_report_fast(year, rollover)
    except Exception:
        return _collect_report_legacy(year, rollover)


def available_years() -> List[int]:
    try:
        row = _run_query("SELECT min(id), max(id) FROM revlog", ())[0]
        if not row or not row[0]:
            return [date.today().year]
        first = datetime.fromtimestamp(row[0] / 1000.0).year
        last = datetime.fromtimestamp(row[1] / 1000.0).year
        now = date.today().year
        upper = max(now, last)
        return list(range(upper, max(first, upper - 30) - 1, -1))
    except Exception:
        return [date.today().year]


def choose_year() -> Optional[int]:
    years = available_years()
    now = date.today().year
    default = now if now in years else years[0]
    items = [f"{y} 年" + i18n.t("dialog.this_year") if i18n.current_lang() == "zh"
             else f"{y}" + i18n.t("dialog.this_year") for y in years]
    text, ok = QInputDialog.getItem(
        mw, i18n.t("dialog.year_title"), i18n.t("dialog.year_prompt"), items, years.index(default), False
    )
    if not ok:
        return None
    try:
        return int(text.split(" ")[0])
    except (ValueError, IndexError):
        return None


def _choose_language() -> Optional[str]:
    codes = ["auto", "zh", "en"]
    labels = [i18n.t("lang.auto"), i18n.t("lang.zh"), i18n.t("lang.en")]
    cur = str(_plugin_config().get("language") or "auto").lower()
    idx = codes.index(cur) if cur in codes else 0
    text, ok = QInputDialog.getItem(
        mw, i18n.t("lang.title"), i18n.t("lang.prompt"), labels, idx, False
    )
    if not ok:
        return None
    return codes[labels.index(text)] if text in labels else None


def _exec_dialog(dialog: QDialog) -> None:
    fn = getattr(dialog, "exec", None) or getattr(dialog, "exec_")
    fn()


class AnnualReportDialog(QDialog):
    """内嵌 WebEngineView 展示报告，并提供导出与浏览器打开。"""

    def __init__(self, year: int, html_text: str, parent: Optional[QWidget] = None):
        super().__init__(parent or mw)
        self.year = year
        self.html_text = html_text
        self.setWindowTitle(i18n.t("dialog.window_title", year=year))
        self.resize(1060, 820)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        bar = QHBoxLayout()
        title = QLabel(f"<b>{i18n.t('dialog.window_title', year=year)}</b>")
        bar.addWidget(title)
        bar.addStretch(1)

        self.btn_share = QPushButton(i18n.t("dialog.share"))
        self.btn_share.clicked.connect(self._save_share_image)
        bar.addWidget(self.btn_share)

        self.btn_lang = QPushButton(i18n.t("dialog.switch_lang"))
        self.btn_lang.clicked.connect(self._switch_lang)
        bar.addWidget(self.btn_lang)

        self.btn_year = QPushButton(i18n.t("dialog.switch_year"))
        self.btn_year.clicked.connect(self._switch_year)
        bar.addWidget(self.btn_year)

        self.btn_export = QPushButton(i18n.t("dialog.export_html"))
        self.btn_export.clicked.connect(self._export_html)
        bar.addWidget(self.btn_export)

        self.btn_browser = QPushButton(i18n.t("dialog.open_browser"))
        self.btn_browser.clicked.connect(self._open_in_browser)
        bar.addWidget(self.btn_browser)

        self.btn_close = QPushButton(i18n.t("dialog.close"))
        self.btn_close.clicked.connect(self.close)
        bar.addWidget(self.btn_close)
        layout.addLayout(bar)

        self.view = None
        if QWebEngineView is not None:
            try:
                self.view = QWebEngineView(self)
                self.view.setHtml(html_text)
                layout.addWidget(self.view)
            except Exception:
                self.view = None

        if self.view is None:
            tip = QLabel(i18n.t("dialog.noweb_tip"))
            layout.addWidget(tip)

    def _save_share_image(self) -> None:
        """按当前视图（年度 / 每日 / 每月）生成并保存 PNG 分享图。"""
        if self.view is None:
            self._open_in_browser()
            showInfo(i18n.t("dialog.noweb"), parent=self)
            return
        page = self.view.page()
        page.runJavaScript("window.annualShareFilename()", self._ask_share_path)

    def _ask_share_path(self, filename: object) -> None:
        default = str(filename) if filename else f"Anki_{self.year}_share.png"
        path, _ = QFileDialog.getSaveFileName(
            self, i18n.t("dialog.save_png_title"), default, "PNG (*.png)"
        )
        if not path:
            return
        self.view.page().runJavaScript(
            "window.annualSharePNG()", lambda data_url: self._write_share_png(path, data_url)
        )

    def _write_share_png(self, path: str, data_url: object) -> None:
        prefix = "data:image/png;base64,"
        try:
            text = str(data_url or "")
            if not text.startswith(prefix):
                raise ValueError(i18n.t("dialog.share_no_data"))
            with open(path, "wb") as f:
                f.write(base64.b64decode(text[len(prefix):]))
            showInfo(i18n.t("dialog.share_ok", path=path), parent=self)
        except Exception as exc:
            showWarning(i18n.t("dialog.share_fail", err=exc), parent=self)

    def _export_html(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, i18n.t("dialog.export_html_title"),
            f"Anki_{self.year}_" + ("年度总结" if i18n.current_lang() == "zh" else "AnnualReview") + ".html",
            "HTML (*.html)",
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.html_text)
            showInfo(i18n.t("dialog.export_ok", path=path), parent=self)
        except OSError as exc:
            showWarning(i18n.t("dialog.export_fail", err=exc), parent=self)

    def _open_in_browser(self) -> None:
        fd, path = tempfile.mkstemp(prefix=f"anki_{self.year}_", suffix=".html")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(self.html_text)
            webbrowser.open(Path(path).as_uri())
        except OSError as exc:
            showWarning(f"{i18n.t('dialog.export_fail', err=exc)}", parent=self)

    def update_report(self, year: int, html_text: str) -> None:
        """复用已有 WebEngineView，免去重复初始化 Chromium 渲染进程。"""
        self.year = year
        self.html_text = html_text
        self.setWindowTitle(i18n.t("dialog.window_title", year=year))
        self.btn_share.setText(i18n.t("dialog.share"))
        self.btn_year.setText(i18n.t("dialog.switch_year"))
        self.btn_export.setText(i18n.t("dialog.export_html"))
        self.btn_browser.setText(i18n.t("dialog.open_browser"))
        self.btn_close.setText(i18n.t("dialog.close"))
        if self.view is not None:
            self.view.setHtml(html_text)

    def _switch_year(self) -> None:
        open_report()

    def _switch_lang(self) -> None:
        choice = _choose_language()
        if choice is None:
            return
        lang = i18n.set_language(choice)
        showInfo(
            i18n.t("lang.changed", lang=i18n.language_choice_label(choice)),
            parent=self,
        )
        open_report(self.year)


def _show_result(future) -> None:
    try:
        year, html_text, _m = future.result()
    except Exception as exc:
        showWarning(i18n.t("dialog.report_fail", err=exc))
        return
    dialog = getattr(mw, "annual_report_dialog", None)
    if dialog is not None and getattr(dialog, "view", None) is not None:
        dialog.update_report(year, html_text)
    else:
        dialog = AnnualReportDialog(year, html_text)
        mw.annual_report_dialog = dialog
    dialog.show()
    dialog.raise_()
    if dialog.view is None:
        dialog._open_in_browser()


def open_report(year: Optional[int] = None) -> None:
    """菜单入口：选年份 → 后台计算 → 展示报告。"""
    if not mw.col:
        showInfo(i18n.t("dialog.no_collection"))
        return
    chosen = year if year is not None else choose_year()
    if chosen is None:
        return
    mw.taskman.run_in_background(lambda: collect_report(chosen), _show_result)


def export_sync_package() -> None:
    """导出 AnkiWeb 同步数据的精简统计包，供手机端独立网页读取。"""
    if not mw.col:
        showInfo(i18n.t("dialog.no_collection"))
        return
    year = choose_year()
    if year is None:
        return
    path, _ = QFileDialog.getSaveFileName(
        mw, i18n.t("dialog.export_pkg_title"),
        f"Anki_{year}_" + ("同步数据包" if i18n.current_lang() == "zh" else "sync_package") + ".json.gz",
        "gzip (*.json.gz);;JSON (*.json)",
    )
    if not path:
        return
    cfg = _plugin_config()
    rollover = _rollover_hour()
    compress = not path.lower().endswith(".json")

    def work():
        conn = _readonly_connection()
        try:
            names = _deck_names_from_conn(conn)
            card_stats = _card_stats_conn(conn, year)
            return sync_data.export_package(
                mw.col.path, year, path, compress=compress, rollover_hour=rollover,
                deck_names=names, card_stats=card_stats, share_config=cfg, conn=conn,
            )
        finally:
            conn.close()

    def done(future):
        try:
            actual, size = future.result()
        except Exception as exc:
            showWarning(i18n.t("dialog.pkg_fail", err=exc))
            return
        showInfo(i18n.t("dialog.pkg_ok", path=actual, size=f"{size / 1024:.1f}"))

    mw.taskman.run_in_background(work, done)


def upload_sync_package() -> None:
    """打包并上传到用户在配置中指定的云存储，生成手机可访问链接。"""
    if not mw.col:
        showInfo(i18n.t("dialog.no_collection"))
        return
    cfg = _plugin_config()
    upload_url = str(cfg.get("upload_url") or "")
    if not upload_url:
        showInfo(i18n.t("dialog.upload_no_url"))
        return
    year = choose_year()
    if year is None:
        return
    rollover = _rollover_hour()
    filename = str(cfg.get("upload_filename") or "anki_{year}_sync.json.gz").replace("{year}", str(year))

    def work():
        conn = _readonly_connection()
        try:
            names = _deck_names_from_conn(conn)
            card_stats = _card_stats_conn(conn, year)
            pkg = sync_data.build_package(
                mw.col.path, year, rollover_hour=rollover,
                deck_names=names, card_stats=card_stats, share_config=cfg, conn=conn,
            )
            data = sync_data.serialize_package(pkg, compress=True)
            target = upload_url.replace("{filename}", filename)
            headers = cfg.get("upload_headers") or {}
            return sync_data.upload_package(
                target, data, filename,
                method=str(cfg.get("upload_method") or "PUT"),
                headers=headers if isinstance(headers, dict) else None,
            )
        finally:
            conn.close()

    def done(future):
        try:
            status, resp = future.result()
        except Exception as exc:
            showWarning(i18n.t("dialog.upload_fail", err=exc))
            return
        viewer_base = str(cfg.get("viewer_base") or "")
        data_url = str(cfg.get("public_data_url") or "").replace("{filename}", filename)
        hint = ""
        if viewer_base and data_url:
            hint = i18n.t("dialog.upload_link", url=sync_data.viewer_url(viewer_base, data_url))
        showInfo(i18n.t("dialog.upload_ok", status=status, filename=filename, hint=hint, resp=resp[:200]))

    mw.taskman.run_in_background(work, done)


def make_menu_action() -> QAction:
    action = QAction(i18n.t("menu.report"), mw)
    action.triggered.connect(lambda: open_report())
    return action


def make_sync_actions() -> Tuple[QAction, QAction]:
    export_action = QAction(i18n.t("menu.export"), mw)
    export_action.triggered.connect(lambda: export_sync_package())
    upload_action = QAction(i18n.t("menu.upload"), mw)
    upload_action.triggered.connect(lambda: upload_sync_package())
    return export_action, upload_action


def make_language_action() -> QAction:
    def _on_click() -> None:
        choice = _choose_language()
        if choice is None:
            return
        i18n.set_language(choice)
        showInfo(i18n.t("lang.changed", lang=i18n.language_choice_label(choice)))

    action = QAction(i18n.t("menu.language"), mw)
    action.triggered.connect(_on_click)
    return action
