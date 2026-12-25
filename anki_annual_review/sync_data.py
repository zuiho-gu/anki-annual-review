"""AnkiWeb 同步数据 → 精简统计数据包 → 移动端独立网页。

数据链路（全只读，不模拟 AnkiWeb 私有同步协议、不接触账号密码）：
    AnkiWeb 云端
      → Anki 桌面端「同步」后，本地 collection.anki2 即云端完整镜像（含手机端复习记录）
      → 本模块只读扫描本地 SQLite，产出预聚合统计包（JSON / gzip）
      → 导出文件或上传到用户自己的云存储
      → Android / iOS 浏览器打开 sync_viewer.html?data=<URL> 或导入本地包
      → 独立查看年度 / 每日 / 每月总结并生成分享图（无需 PC 在线）

数据包不含笔记正文、卡片字段、图片等隐私内容，仅含聚合统计。
"""

from __future__ import annotations

import gzip
import hashlib
import json
import sqlite3
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, Tuple

from . import report, sql_stats, stats

SCHEMA_VERSION = 1


def build_package(
    db_path: str,
    year: int,
    *,
    rollover_hour: int = 4,
    tz_offset: Optional[int] = None,
    deck_names: Optional[Dict[int, str]] = None,
    card_stats: Optional[Dict[str, int]] = None,
    share_config: Optional[Dict[str, object]] = None,
    conn: Optional[sqlite3.Connection] = None,
) -> Dict[str, object]:
    """从只读 collection 构建与前端完全同构的统计数据包。"""
    owns_conn = conn is None
    if conn is None:
        uri = Path(db_path).resolve().as_uri() + "?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=15.0)
    try:
        m = sql_stats.analyze_from_db(
            db_path, year, rollover_hour=rollover_hour, tz_offset=tz_offset,
            deck_names=deck_names or {}, card_stats=card_stats or {}, conn=conn,
        )
        prev = sql_stats.yearly_totals_from_db(
            db_path, year - 1, rollover_hour=rollover_hour, tz_offset=tz_offset, conn=conn
        )
    finally:
        if owns_conn:
            conn.close()

    yoy = stats.compare_years(m, prev)
    pkg = report.build_payload(m, yoy, share_config)
    pkg.update({
        "schema_version": SCHEMA_VERSION,
        "source": "AnkiWeb-synced local collection (read-only aggregation)",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "collection_id": hashlib.sha256(str(Path(db_path).resolve()).encode("utf-8")).hexdigest()[:12],
    })
    return pkg


def serialize_package(pkg: Dict[str, object], compress: bool = True) -> bytes:
    raw = json.dumps(pkg, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c").encode("utf-8")
    return gzip.compress(raw, compresslevel=9, mtime=0) if compress else raw


def export_package(
    db_path: str,
    year: int,
    dest_path: str,
    *,
    compress: bool = True,
    rollover_hour: int = 4,
    deck_names: Optional[Dict[int, str]] = None,
    card_stats: Optional[Dict[str, int]] = None,
    share_config: Optional[Dict[str, object]] = None,
    conn: Optional[sqlite3.Connection] = None,
) -> Tuple[str, int]:
    """导出统计数据包到指定路径，返回 (实际路径, 字节数)。"""
    pkg = build_package(
        db_path, year, rollover_hour=rollover_hour, deck_names=deck_names,
        card_stats=card_stats, share_config=share_config, conn=conn,
    )
    data = serialize_package(pkg, compress=compress)
    path = Path(dest_path)
    if compress and path.suffix.lower() != ".gz":
        path = path.with_name(path.name + ".gz")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return str(path), len(data)


def upload_package(
    url: str,
    data: bytes,
    filename: str,
    *,
    method: str = "PUT",
    headers: Optional[Dict[str, str]] = None,
    timeout: int = 30,
) -> Tuple[int, str]:
    """上传数据包到用户自备的云存储（WebDAV / 预签名 URL / 自建 API）。

    返回的响应文本可能包含访问 URL；敏感凭据应放在 headers 中，由用户自己在配置中提供。
    """
    req_headers = {"Content-Type": "application/gzip", "X-Filename": filename}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method.upper())
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return int(resp.status), resp.read().decode("utf-8", errors="replace")[:500]


def viewer_url(viewer_base: str, data_url: str) -> str:
    """生成可直接发到手机的同步数据网页链接。"""
    sep = "&" if "?" in viewer_base else "?"
    return f"{viewer_base}{sep}data={urllib.parse.quote(data_url, safe='')}"
