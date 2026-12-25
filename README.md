# Anki Annual Review / Anki 年度学习总结

[中文](#中文) | [English](#english)

A bilingual (中文 / English) Anki desktop add-on that turns your review history into a modern annual, daily and monthly report — with one-click shareable PNG posters and an offline mobile viewer fed by AnkiWeb-synced data.

一款支持中英双语的 Anki 桌面插件：把复习日志变成现代风格的年度 / 每日 / 每月总结，一键生成可分享的 PNG 海报，并支持通过 AnkiWeb 同步数据包在手机上独立查看。

---

## 中文

### 功能

- **三种统计维度**：年度总览、每日详情、每月详情；点击热力图格子或月度柱子可直接跳转对应日报 / 月报。
- **辞书 / 牌组排行**：展示每本辞书背了多少张卡、复习多少次、排第几；分享图中同样包含 TOP 5 排行。可在配置中用 `share_deck_aliases` / `share_deck_only` 指定辞书显示名与范围。
- **一键分享图**：纯 Canvas 绘制 750×1640 竖版 PNG 海报（年度 / 每月 / 每日各一套），含核心指标、图表、辞书排行、成就与水印，离线可用、无外部依赖。
- **中英双语**：自动跟随 Anki 界面语言，也可在插件配置中固定 `language` 为 `zh` / `en`，或在报告窗口点「中 / EN」即时切换。
- **AnkiWeb 同步数据版本**：桌面端同步后导出精简统计包（JSON / gzip，约 30–50 KB，不含卡片正文），手机浏览器打开 `sync_viewer.html?data=<URL>` 或导入文件即可独立查看与生成分享图，无需 PC 在线、无需手机端插件。
- **高性能**：年份与学习日过滤下推 SQLite，单次扫描聚合，配合结果缓存与 WebEngine 弹窗复用；13.5 万行 revlog 首次生成约 0.4s，缓存命中 < 0.001s。

### 安装

1. 下载 [Release](../../releases) 中的 `anki_annual_review.ankiaddon`。
2. Anki 桌面版：**工具 → 插件 → 从文件安装…**，选择该文件，然后重启 Anki。
   - 也可把 `anki_annual_review/` 目录复制到 Anki 数据目录的 `addons21/` 下。
3. 要求 Anki 2.1.50+（Windows / macOS / Linux，PyQt5 / PyQt6 均兼容）。

### 使用

- **工具 → 年度学习总结…**：选择年份，切换年度 / 每日 / 每月视图，点击「✦ 生成分享图」预览并下载 PNG。
- **工具 → 导出云端数据包（供手机查看）…**：导出 `.json.gz`（或 `.json`）统计包；把它与 `sync_viewer.html` 放到任意静态托管 / 云盘，手机打开 `sync_viewer.html?data=<数据包URL>` 即可。
- **工具 → 上传数据包到云端…**：在插件配置中填写 `upload_url`（WebDAV / 预签名 URL / 自建 API）、`upload_method`、`upload_headers`、`public_data_url`、`viewer_base`，即可一键上传并得到手机访问链接。
- **工具 → 语言 / Language…**：选择跟随 Anki 语言、简体中文或 English（菜单文案重启 Anki 后生效，报告窗口可即时切换）。

### 配置示例（`config.json` / 插件配置）

```json
{
  "language": "auto",
  "rollover_hour": null,
  "share_deck_aliases": {"英语词汇::牛津高阶": "牛津高阶英汉双解"},
  "share_deck_only": [],
  "upload_url": "",
  "upload_method": "PUT",
  "upload_headers": {},
  "viewer_base": "",
  "public_data_url": ""
}
```

`language`：`auto`（默认，跟随 Anki）、`zh`、`en`。`rollover_hour`：留空使用 Anki 的凌晨日界线（默认 4 点），可填 0–23 覆盖。

### 数据与隐私

- 全程**只读**访问本地 `collection.anki2`，不修改卡片、牌组或复习记录。
- **不模拟 AnkiWeb 私有同步协议**，不收集 AnkiWeb 账号密码。AnkiWeb 没有公开 API，模拟双向同步客户端存在账号风险与 Full Sync 覆盖云端数据的危险；本插件使用官方支持的「AnkiWeb 同步 → 本地只读 collection」链路。
- 导出的统计包仅含聚合数据（次数、时长、评分、牌组名、徽章），不含笔记正文或媒体文件。

### 开发与测试

```bash
python _test_addon.py   # Python 统计/双语/打包全链路测试
node _test_js.js        # 中英 PC 报告与移动端网页 JS 与分享图测试
python _bench.py        # 性能与口径一致性基准
```

---

## English

### Features

- **Three views**: Annual overview, Daily detail, Monthly detail. Click any heatmap square or monthly bar to jump straight into that day's or month's report.
- **Deck ranking**: See how many cards you learned from each book/deck, how many reviews, and its rank — including a TOP 5 block in the share poster. Customize names/filter via `share_deck_aliases` / `share_deck_only`.
- **One-click share image**: Pure Canvas 750×1640 vertical PNG poster (annual / monthly / daily variants) with KPIs, charts, deck ranking, achievements and watermark. Fully offline, zero external dependencies.
- **Bilingual UI**: Follows Anki's interface language automatically; override with `language: "zh" | "en"` in add-on config, or switch instantly from the report dialog.
- **AnkiWeb-synced data viewer**: After syncing on desktop, export a compact aggregated package (JSON / gzip, ~30–50 KB, no card content) and open `sync_viewer.html?data=<URL>` on Android / iOS — no add-on or PC connection required on the phone.
- **Fast**: Year/study-day filtering pushed into SQLite, single-pass aggregation, HTML cache and WebEngine dialog reuse. ~0.4s first render on 135k revlog rows; < 0.001s on cache hit.

### Installation

1. Download `anki_annual_review.ankiaddon` from [Releases](../../releases).
2. In desktop Anki: **Tools → Add-ons → Install from File…**, pick the file and restart Anki.
   - Or copy `anki_annual_review/` into your Anki profile's `addons21/` folder.
3. Requires Anki 2.1.50+ (Windows / macOS / Linux; PyQt5 & PyQt6).

### Usage

- **Tools → Annual Review...**: pick a year, switch between Annual / Daily / Monthly, and click **✦ Share Image** to preview and download the PNG.
- **Tools → Export Cloud Data Package (for Mobile)...**: export `.json.gz` (or `.json`), host it alongside `sync_viewer.html`, and open `sync_viewer.html?data=<URL>` on your phone.
- **Tools → Upload Data Package to Cloud...**: configure `upload_url` (WebDAV / presigned URL / custom API), `upload_method`, `upload_headers`, `public_data_url`, `viewer_base` to upload with one click and get a mobile link.
- **Tools → Language / 语言…**: choose Auto (follow Anki), 简体中文 or English.

### Data & Privacy

- Strictly **read-only** on local `collection.anki2`; never modifies cards, decks or review logs.
- **Does not impersonate AnkiWeb's private sync protocol** and never asks for your AnkiWeb credentials. AnkiWeb has no public API; mimicking its bidirectional sync client risks account issues and Full Sync data loss. This add-on uses the official, safe path: AnkiWeb sync → read-only local collection.
- Exported packages contain aggregated statistics only, never note text or media.

### License

MIT — see [LICENSE](LICENSE).
