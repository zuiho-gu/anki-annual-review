# Changelog / 更新日志

## 1.2.0

- **Bilingual UI (中文 / English)**: auto-detects Anki's interface language, manual override in add-on config, and instant switching in the report dialog.
- **AnkiWeb-synced data viewer**: export compact aggregated packages (JSON / gzip) or upload to user-owned cloud storage; `sync_viewer.html` works standalone in Android / iOS browsers.
- **SQL aggregation engine**: single-pass SQLite-backed statistics with HTML cache and dialog reuse; ~2.2–2.8x faster, consistent results with the original engine.
- **Deck ranking in share posters**: TOP 5 decks with cards learned, review count and rank; configurable aliases and deck whitelist.
- **Share image**: Canvas PNG poster for Annual / Monthly / Daily views, with adaptive height and two-line wrapping for long deck names.

## 1.1.0

- Modern dark annual-review UI with Annual / Daily / Monthly views and clickable heatmap / monthly bars.
- Canvas share image generation and Anki dialog PNG export.

## 1.0.0

- Initial release: read-only `revlog` analysis, annual dashboard, achievements and HTML export.
