"""年度总结报告的现代前端主题（内联 CSS + 原生 JS，无外部依赖）。

以字符串常量形式提供，供 report.py 拼装成单个自包含 HTML 文件：
既能在 Anki 的 QWebEngineView 中运行，也能直接用浏览器打开。
"""

PAGE_CSS = r"""
:root {
  color-scheme: dark;
  --bg: #080b18;
  --surface: rgba(255, 255, 255, .05);
  --surface-strong: rgba(255, 255, 255, .085);
  --line: rgba(255, 255, 255, .10);
  --text: #f6f7ff;
  --muted: #98a1c7;
  --faint: #6d769f;
  --violet: #8b5cf6;
  --pink: #ec4899;
  --cyan: #22d3ee;
  --amber: #fbbf24;
  --green: #34d399;
  --red: #fb7185;
  --grad: linear-gradient(135deg, #a78bfa 0%, #e879f9 55%, #fb7185 100%);
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0; min-height: 100vh; background: var(--bg); color: var(--text);
  font-family: "PingFang SC", "Microsoft YaHei", "Segoe UI", system-ui, -apple-system, sans-serif;
  -webkit-font-smoothing: antialiased; overflow-x: hidden;
}
body::before {
  content: ""; position: fixed; inset: 0; pointer-events: none; z-index: 0;
  background:
    radial-gradient(720px 460px at 12% -8%, rgba(139, 92, 246, .28), transparent 65%),
    radial-gradient(620px 420px at 92% 4%, rgba(236, 72, 153, .20), transparent 62%),
    radial-gradient(700px 500px at 50% 105%, rgba(34, 211, 238, .10), transparent 65%);
}
.wrap { position: relative; z-index: 1; max-width: 1020px; margin: 0 auto; padding: 0 22px 64px; }

/* 顶栏 */
.topbar {
  position: sticky; top: 0; z-index: 20; display: flex; align-items: center; gap: 16px;
  padding: 14px 0; margin-bottom: 20px;
  background: rgba(8, 11, 24, .78); backdrop-filter: blur(18px);
  border-bottom: 1px solid rgba(255, 255, 255, .07);
}
.brand { font-size: 12px; font-weight: 800; letter-spacing: .18em; color: #c4b5fd; white-space: nowrap; }
.brand span { color: var(--muted); font-weight: 600; }
.segmented {
  display: inline-flex; gap: 4px; padding: 4px; border-radius: 999px;
  background: var(--surface); border: 1px solid var(--line); margin: 0 auto;
}
.segmented button {
  appearance: none; border: 0; cursor: pointer; color: var(--muted);
  background: transparent; padding: 8px 20px; border-radius: 999px;
  font-size: 13px; font-weight: 650; font-family: inherit; transition: all .22s ease;
}
.segmented button:hover { color: var(--text); }
.segmented button.active {
  color: #fff; background: linear-gradient(135deg, #7c3aed, #c026d3);
  box-shadow: 0 4px 18px rgba(139, 92, 246, .42);
}
.btn {
  appearance: none; cursor: pointer; font-family: inherit; font-size: 13px; font-weight: 700;
  border-radius: 12px; padding: 10px 16px; border: 1px solid var(--line);
  background: var(--surface-strong); color: var(--text); transition: all .2s ease; white-space: nowrap;
}
.btn:hover { background: rgba(255, 255, 255, .14); transform: translateY(-1px); }
.btn-primary {
  border: 0; color: #fff; background: var(--grad);
  box-shadow: 0 6px 22px rgba(168, 85, 247, .35);
}
.btn-primary:hover { box-shadow: 0 9px 28px rgba(168, 85, 247, .5); }
.btn-sm { padding: 6px 12px; font-size: 12px; border-radius: 10px; }

/* 视图切换 */
.view { display: none; animation: rise .35s ease both; }
.view.active { display: block; }
@keyframes rise { from { opacity: 0; transform: translateY(12px); } to { opacity: 1; transform: none; } }

/* Hero */
.hero {
  position: relative; overflow: hidden; border-radius: 26px; padding: 38px 40px 34px;
  background: linear-gradient(125deg, rgba(76, 29, 149, .72) 0%, rgba(124, 58, 237, .48) 48%, rgba(219, 39, 119, .38) 100%);
  border: 1px solid rgba(255, 255, 255, .14);
  box-shadow: 0 20px 50px rgba(76, 29, 149, .28);
}
.hero::after {
  content: ""; position: absolute; width: 360px; height: 360px; right: -90px; top: -150px;
  border-radius: 50%; background: radial-gradient(circle, rgba(255, 255, 255, .22), transparent 68%);
}
.hero-mark {
  position: absolute; right: 26px; bottom: -46px; font-size: 190px; font-weight: 900;
  letter-spacing: -.06em; line-height: 1; color: rgba(255, 255, 255, .07); pointer-events: none;
}
.eyebrow { font-size: 11px; letter-spacing: .22em; font-weight: 800; color: #e9d5ff; opacity: .9; }
.hero h1 { position: relative; margin: 12px 0 10px; font-size: clamp(30px, 5vw, 46px); font-weight: 850; letter-spacing: -.02em; }
.hero h1 em { font-style: normal; background: var(--grad); -webkit-background-clip: text; background-clip: text; color: transparent; }
.hero p { position: relative; margin: 0; max-width: 700px; font-size: 14px; line-height: 1.8; color: rgba(255, 255, 255, .85); }
.pills { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 20px; }
.pill {
  display: inline-flex; align-items: center; gap: 6px; padding: 6px 12px; border-radius: 999px;
  background: rgba(255, 255, 255, .13); border: 1px solid rgba(255, 255, 255, .16);
  font-size: 12px; font-weight: 600; color: #fff;
}

/* KPI */
.kpi-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin: 18px 0; }
.kpi {
  position: relative; overflow: hidden; border-radius: 20px; padding: 20px 20px 18px;
  background: var(--surface); border: 1px solid var(--line); backdrop-filter: blur(10px);
}
.kpi::before {
  content: ""; position: absolute; left: 0; top: 0; width: 100%; height: 2px;
  background: var(--accent, var(--grad)); opacity: .85;
}
.kpi-label { font-size: 12px; color: var(--muted); font-weight: 650; display: flex; align-items: center; gap: 7px; flex-wrap: wrap; }
.kpi-value { font-size: clamp(26px, 3.4vw, 36px); font-weight: 850; margin: 10px 0 6px; letter-spacing: -.03em; font-variant-numeric: tabular-nums; }
.kpi-unit { font-size: 13px; font-weight: 600; color: var(--faint); margin-left: 4px; }
.kpi-sub { font-size: 11px; color: var(--faint); line-height: 1.5; }
.delta { font-size: 10px; padding: 2px 7px; border-radius: 99px; font-weight: 750; }
.delta.up { background: rgba(52, 211, 153, .16); color: #6ee7b7; }
.delta.down { background: rgba(251, 113, 133, .16); color: #fda4af; }
.delta.new { background: rgba(139, 92, 246, .2); color: #c4b5fd; }

/* 卡片 */
.card {
  border-radius: 22px; padding: 24px 26px; margin-bottom: 16px;
  background: var(--surface); border: 1px solid var(--line); backdrop-filter: blur(10px);
}
.card-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 14px; margin-bottom: 16px; flex-wrap: wrap; }
.card-eyebrow { font-size: 10px; letter-spacing: .18em; font-weight: 800; color: #a78bfa; margin-bottom: 5px; }
.card h2 { margin: 0 0 4px; font-size: 17px; font-weight: 780; letter-spacing: -.01em; }
.card p { margin: 0; font-size: 12px; color: var(--muted); line-height: 1.6; }
.card-grid { display: grid; grid-template-columns: 1.2fr 1fr; gap: 16px; }
.card-grid .card { margin-bottom: 0; }
.axis { fill: var(--faint); }
.value { fill: #e9d5ff; font-weight: 750; }
.donut-num { fill: #fff; font-weight: 850; }
.legend { display: flex; align-items: center; gap: 4px; font-size: 11px; color: var(--faint); white-space: nowrap; }
.legend i { display: inline-block; width: 11px; height: 11px; border-radius: 3px; }
.clickable rect { cursor: pointer; transition: stroke .15s ease; }
.clickable rect:hover { stroke: #fff; stroke-width: 1.5; }

/* 条形与排行 */
.donut-wrap { display: flex; align-items: center; gap: 18px; flex-wrap: wrap; }
.ease-bars { flex: 1; min-width: 190px; }
.bar-row { display: flex; align-items: center; gap: 8px; margin: 9px 0; font-size: 11px; }
.dot { width: 8px; height: 8px; border-radius: 50%; flex: none; }
.bar-name { width: 74px; color: var(--muted); flex: none; }
.bar-track { flex: 1; height: 7px; background: rgba(255, 255, 255, .09); border-radius: 99px; overflow: hidden; }
.bar-fill { height: 100%; border-radius: 99px; }
.bar-val { width: 96px; text-align: right; color: var(--muted); flex: none; font-variant-numeric: tabular-nums; }
.deck-list { display: flex; flex-direction: column; gap: 12px; }
.deck-row { display: flex; align-items: center; gap: 11px; }
.rank {
  width: 24px; height: 24px; border-radius: 8px; background: rgba(139, 92, 246, .2);
  color: #c4b5fd; font-size: 12px; font-weight: 800; display: grid; place-items: center; flex: none;
}
.deck-main { flex: 1; min-width: 0; }
.deck-top { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; font-size: 12px; margin-bottom: 6px; flex-wrap: wrap; }
.deck-name { flex: 1 1 50%; min-width: 0; font-weight: 650; color: #e6e8ff; line-height: 1.45; white-space: normal; overflow-wrap: anywhere; word-break: break-word; }
.deck-meta { flex: 0 0 auto; color: var(--faint); white-space: nowrap; font-variant-numeric: tabular-nums; }
.deck-track { height: 7px; background: rgba(255, 255, 255, .09); border-radius: 99px; overflow: hidden; }
.deck-fill { height: 100%; border-radius: 99px; background: linear-gradient(90deg, #7c3aed, #ec4899); }

/* 年度之最 / 徽章 */
.hi-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
.hi { background: rgba(255, 255, 255, .04); border: 1px solid rgba(255, 255, 255, .08); border-radius: 15px; padding: 14px 16px; }
.hi-icon { font-size: 18px; }
.hi-label { font-size: 11px; color: var(--faint); margin: 6px 0 2px; }
.hi-val { font-size: 20px; font-weight: 800; color: #fff; }
.hi-sub { font-size: 11px; color: var(--faint); margin-top: 3px; }
.badge-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
.badge {
  display: flex; align-items: center; gap: 11px; padding: 13px 14px; border-radius: 15px;
  background: linear-gradient(135deg, rgba(139, 92, 246, .14), rgba(236, 72, 153, .09));
  border: 1px solid rgba(192, 132, 252, .25);
}
.badge-icon { font-size: 23px; }
.badge-title { font-size: 13px; font-weight: 780; color: #e9d5ff; }
.badge-desc { font-size: 11px; color: var(--muted); margin-top: 2px; }

/* 每日 / 每月工具栏 */
.toolbar {
  display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  border-radius: 18px; padding: 14px 18px; margin-bottom: 16px;
  background: var(--surface); border: 1px solid var(--line);
}
.date-nav { display: flex; align-items: center; gap: 10px; }
.date-nav strong { font-size: 18px; font-weight: 800; min-width: 170px; text-align: center; font-variant-numeric: tabular-nums; }
.icon-btn {
  width: 34px; height: 34px; border-radius: 10px; border: 1px solid var(--line);
  background: var(--surface-strong); color: var(--text); font-size: 16px; cursor: pointer;
}
.icon-btn:hover { background: rgba(255, 255, 255, .16); }
input[type="date"] {
  background: var(--surface-strong); color: var(--text); border: 1px solid var(--line);
  border-radius: 10px; padding: 7px 10px; font-family: inherit; font-size: 13px; color-scheme: dark;
}
.month-tabs { display: flex; gap: 6px; flex-wrap: wrap; }
.month-chip {
  appearance: none; cursor: pointer; border: 1px solid var(--line); background: var(--surface);
  color: var(--muted); border-radius: 12px; padding: 7px 11px; font-family: inherit;
  font-size: 12px; font-weight: 700; transition: all .18s ease;
}
.month-chip:hover { color: var(--text); background: var(--surface-strong); }
.month-chip.active { color: #fff; border-color: transparent; background: linear-gradient(135deg, #7c3aed, #c026d3); box-shadow: 0 4px 14px rgba(139, 92, 246, .38); }
.month-chip small { display: block; font-size: 9px; font-weight: 600; opacity: .75; margin-top: 2px; }
.quick-actions { display: flex; gap: 8px; flex-wrap: wrap; }

/* 日历格（每日/每月） */
.cal-grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 6px; }
.cal-cell {
  aspect-ratio: 1; border-radius: 10px; border: 1px solid rgba(255, 255, 255, .07);
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  cursor: pointer; font-size: 12px; font-weight: 650; color: var(--muted);
  background: rgba(255, 255, 255, .03); transition: transform .15s ease, border-color .15s ease;
}
.cal-cell:hover { transform: translateY(-2px); border-color: rgba(255, 255, 255, .3); }
.cal-cell.active { border-color: #e879f9; box-shadow: 0 0 0 1px #e879f9 inset; color: #fff; }
.cal-cell.empty { background: transparent; border-color: transparent; cursor: default; }
.cal-cell small { font-size: 9px; opacity: .7; margin-top: 1px; }
.cal-weekday { display: grid; grid-template-columns: repeat(7, 1fr); gap: 6px; margin-bottom: 6px; }
.cal-weekday span { text-align: center; font-size: 10px; color: var(--faint); }

/* 分享图弹窗 */
.modal-mask {
  position: fixed; inset: 0; z-index: 100; display: none; align-items: center; justify-content: center;
  padding: 20px; background: rgba(4, 6, 16, .82); backdrop-filter: blur(10px);
}
.modal-mask.show { display: flex; }
.modal {
  width: min(460px, 100%); max-height: 92vh; overflow: auto; border-radius: 24px;
  background: #12162b; border: 1px solid rgba(255, 255, 255, .14);
  box-shadow: 0 30px 80px rgba(0, 0, 0, .6); padding: 20px;
}
.modal-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 14px; }
.modal-head strong { font-size: 16px; }
.modal p { font-size: 12px; color: var(--muted); margin: 10px 0 0; line-height: 1.6; }
.poster-img { display: block; width: 100%; max-height: 62vh; object-fit: contain; border-radius: 16px; box-shadow: 0 12px 32px rgba(0, 0, 0, .45); }
.modal-actions { display: flex; gap: 10px; margin-top: 16px; }
.modal-actions .btn { flex: 1; text-align: center; text-decoration: none; display: inline-block; }

.foot { text-align: center; font-size: 11px; color: var(--faint); margin-top: 26px; line-height: 1.9; }
@media (max-width: 820px) {
  .kpi-grid { grid-template-columns: repeat(2, 1fr); }
  .card-grid, .hi-grid, .badge-grid { grid-template-columns: 1fr; }
  .hero { padding: 28px 24px; }
  .topbar { flex-wrap: wrap; }
  .brand { width: 100%; }
  .segmented { margin: 0; }
}
@media (max-width: 560px) {
  .topbar { gap: 10px; padding: 12px 0; }
  .segmented { width: 100%; }
  .segmented button { flex: 1; padding: 10px 6px; }
  #btn-share { width: 100%; }
  .hero { padding: 26px 20px; }
  .hero-mark { font-size: 120px; right: 10px; }
  .kpi { padding: 16px; }
  .card { padding: 18px 16px; }
  .toolbar { padding: 12px; }
  .date-nav strong { min-width: 132px; font-size: 15px; }
  .icon-btn { width: 40px; height: 40px; }
  .btn-sm { padding: 9px 12px; }
}
@media print {
  body::before { display: none; }
  .topbar, .toolbar, .modal-mask, .quick-actions { display: none !important; }
  .view { display: block !important; }
  .card, .kpi { break-inside: avoid; box-shadow: none; }
}
"""

PAGE_JS = r"""
var I18N = (function () {
  var el = document.getElementById("i18n-data");
  if (!el || !el.textContent || !el.textContent.trim()) return {};
  try { return JSON.parse(el.textContent); } catch (e) { return {}; }
})();
function tr(key, args) {
  var text = I18N[key] || key;
  if (args) {
    return text.replace(/\{(\w+)\}/g, function (m, k) {
      return args[k] !== undefined && args[k] !== null ? String(args[k]) : m;
    });
  }
  return text;
}
window.tr = tr;
var ANNUAL_DATA = (function () {
  var el = document.getElementById("report-data");
  if (!el || !el.textContent || !el.textContent.trim()) return {};
  try { return JSON.parse(el.textContent); } catch (e) { return {}; }
})();

window.annualBoot = function (bootData) {
  "use strict";
  if (bootData && bootData.year) ANNUAL_DATA = bootData;
  var DATA = ANNUAL_DATA;
  var YEAR = DATA.year;
  var Y = DATA.year_summary;
  var DAYS = DATA.daily || {};
  var MONTHS = DATA.monthly || {};
  var LANG = DATA.lang || "zh";
  var WEEKDAY = [0, 1, 2, 3, 4, 5, 6].map(function (i) { return tr("weekday." + i); });
  var EASE_COLORS = { 1: "#fb7185", 2: "#fbbf24", 3: "#60a5fa", 4: "#34d399" };
  var EASE_LABELS = { 1: tr("ease.1"), 2: tr("ease.2"), 3: tr("ease.3"), 4: tr("ease.4") };
  var HEAT = ["#1b2038", "#3b226e", "#6d28d9", "#a855f7", "#e879f9"];
  var FONT = LANG === "zh" ? '"Microsoft YaHei", "PingFang SC", sans-serif' : '"Segoe UI", "Helvetica Neue", Arial, sans-serif';

  var dayKeys = Object.keys(DAYS).sort();
  var activeMonths = Object.keys(MONTHS).map(Number).sort(function (a, b) { return a - b; });
  var state = {
    view: "year",
    day: DATA.default_day || dayKeys[dayKeys.length - 1] || (YEAR + "-01-01"),
    month: DATA.default_month || activeMonths[activeMonths.length - 1] || 1,
    poster: null
  };

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function num(n) { return Math.round(Number(n) || 0).toLocaleString("en-US"); }
  function dur(ms) {
    var m = (Number(ms) || 0) / 60000, h = Math.floor(m / 60), r = Math.round(m - h * 60);
    if (LANG !== "zh") {
      if (m < 1) return Math.max(0, Math.round((Number(ms) || 0) / 1000)) + "s";
      return (h && r) ? h + "h " + r + "m" : (h ? h + "h" : r + "m");
    }
    if (m < 1) return Math.max(0, Math.round((Number(ms) || 0) / 1000)) + " 秒";
    if (h && r) return h + " 小时 " + r + " 分";
    return h ? h + " 小时" : r + " 分钟";
  }
  function durShort(ms) {
    var m = (Number(ms) || 0) / 60000;
    if (LANG !== "zh") return m < 60 ? Math.round(m) + "m" : (m / 60).toFixed(1) + "h";
    return m < 60 ? Math.round(m) + " 分钟" : (m / 60).toFixed(1) + " 小时";
  }
  function pct(v) { return ((Number(v) || 0) * 100).toFixed(1) + "%"; }
  function weekdayOf(iso) {
    var d = new Date(iso + "T12:00:00");
    return WEEKDAY[(d.getDay() + 6) % 7];
  }
  function level(count, peak) {
    if (!count || !peak) return 0;
    var r = count / peak;
    return r >= .75 ? 4 : r >= .45 ? 3 : r >= .2 ? 2 : 1;
  }
  function hmColor(count, peak) { return HEAT[level(count, peak)]; }

  function easeBarsHTML(ease, total) {
    var out = "";
    [4, 3, 2, 1].forEach(function (k) {
      var c = (ease && ease[k]) || 0, p = total ? c / total : 0;
      out += '<div class="bar-row"><span class="dot" style="background:' + EASE_COLORS[k] + '"></span>' +
        '<span class="bar-name">' + EASE_LABELS[k] + '</span>' +
        '<div class="bar-track"><div class="bar-fill" style="width:' + (p * 100).toFixed(1) + '%;background:' + EASE_COLORS[k] + '"></div></div>' +
        '<span class="bar-val">' + num(c) + ' · ' + (p * 100).toFixed(1) + '%</span></div>';
    });
    return out;
  }
  function donutHTML(ease, total, centerLabel) {
    var r = 64, cx = 90, cy = 90, C = 2 * Math.PI * r, off = 0, parts = [];
    parts.push('<svg viewBox="0 0 180 180" width="180" height="180"><circle cx="90" cy="90" r="64" fill="none" stroke="rgba(255,255,255,.09)" stroke-width="20"/>');
    [4, 3, 2, 1].forEach(function (k) {
      var c = (ease && ease[k]) || 0;
      if (!total || !c) return;
      var len = C * c / total;
      parts.push('<circle cx="90" cy="90" r="64" fill="none" stroke="' + EASE_COLORS[k] + '" stroke-width="20" stroke-dasharray="' +
        len.toFixed(2) + ' ' + (C - len).toFixed(2) + '" stroke-dashoffset="' + (-off).toFixed(2) + '" transform="rotate(-90 90 90)"><title>' +
        EASE_LABELS[k] + ' · ' + tr("unit.times", { n: num(c) }) + '</title></circle>');
      off += len;
    });
    parts.push('<text x="90" y="88" text-anchor="middle" class="donut-num" font-size="25">' + esc(centerLabel) + '</text>');
    parts.push('<text x="90" y="108" text-anchor="middle" class="axis" font-size="11">' + tr("donut.retention") + '</text></svg>');
    return parts.join("");
  }
  function hourlySVG(hourly, bestHour) {
    var mx = Math.max.apply(null, hourly.concat([1])), slot = (760 - 32) / 24, w = slot * .68, out = [];
    out.push('<svg viewBox="0 0 760 150" width="100%">');
    for (var h = 0; h < 24; h++) {
      var c = hourly[h] || 0, x = 16 + h * slot + (slot - w) / 2, bh = (c / mx) * 100;
      var fill = (h === bestHour && c) ? "#e879f9" : "#7c3aed";
      out.push('<rect x="' + x.toFixed(1) + '" y="' + (118 - bh).toFixed(1) + '" width="' + w.toFixed(1) +
        '" height="' + bh.toFixed(1) + '" rx="3" fill="' + fill + '"><title>' + tr("hour.tip", { hour: h, n: c }) + '</title></rect>');
      if (h % 3 === 0) out.push('<text x="' + (x + w / 2).toFixed(1) + '" y="136" text-anchor="middle" class="axis" font-size="10">' + h + (LANG === "zh" ? "时" : "h") + '</text>');
    }
    out.push("</svg>");
    return out.join("");
  }
  function normalizeDecks(decks) {
    var list = Array.isArray(decks)
      ? decks.slice()
      : Object.keys(decks || {}).map(function (k) {
          var d = decks[k];
          return {
            name: k, reviews: d.reviews, time_ms: d.time_ms,
            cards: d.cards || 0, retention: d.retention
          };
        });
    var sc = DATA.share_config || {}, aliases = sc.aliases || {}, only = sc.only || [];
    list = list.filter(function (d) {
      if (!only.length) return true;
      return only.some(function (o) { return d.name === o || d.name.indexOf(o) === 0; });
    }).map(function (d) {
      return {
        name: aliases[d.name] || d.name,
        reviews: d.reviews, time_ms: d.time_ms, cards: d.cards || 0,
        retention: d.retention || 0
      };
    });
    return list.sort(function (a, b) { return b.reviews - a.reviews; });
  }
  function deckRanking(mode) {
    var source;
    if (mode === "day") source = (DAYS[state.day] || {}).decks;
    else if (mode === "month") source = (MONTHS[String(state.month)] || {}).decks;
    else source = Y.decks;
    return normalizeDecks(source).slice(0, 5).map(function (d, i) {
      d.rank = i + 1; return d;
    });
  }
  function deckListHTML(decks) {
    var list = normalizeDecks(decks);
    if (!list.length) return '<p style="color:var(--faint)">' + tr("day.decks_empty") + '</p>';
    var mx = Math.max.apply(null, list.map(function (d) { return d.reviews; }).concat([1]));
    return '<div class="deck-list">' + list.slice(0, 8).map(function (d, i) {
      return '<div class="deck-row"><span class="rank">' + (i + 1) + '</span><div class="deck-main">' +
        '<div class="deck-top"><span class="deck-name">' + esc(tr("rank.prefix", { rank: i + 1, name: d.name })) + '</span>' +
        '<span class="deck-meta">' + (d.cards ? tr("unit.cards", { n: num(d.cards) }) + ' · ' : '') +
        tr("unit.times", { n: num(d.reviews) }) + ' · ' + durShort(d.time_ms) + ' · ' + tr("donut.retention") + ' ' + pct(d.retention) + '</span></div>' +
        '<div class="deck-track"><div class="deck-fill" style="width:' + (d.reviews / mx * 100).toFixed(1) + '%"></div></div></div></div>';
    }).join("") + "</div>";
  }
  function kpiHTML(items) {
    return '<div class="kpi-grid">' + items.map(function (it) {
      return '<div class="kpi" style="--accent:' + (it.color || "var(--grad)") + '">' +
        '<div class="kpi-label">' + esc(it.label) + (it.delta ? '<span class="delta ' + it.deltaCls + '">' + esc(it.delta) + '</span>' : "") + '</div>' +
        '<div class="kpi-value">' + esc(it.value) + (it.unit ? '<span class="kpi-unit">' + esc(it.unit) + '</span>' : "") + '</div>' +
        '<div class="kpi-sub">' + esc(it.sub || "") + '</div></div>';
    }).join("") + "</div>";
  }
  function deltaFmt(v) {
    if (v === null || v === undefined) return tr("delta.new");
    return tr("delta.yoy", { pct: (v >= 0 ? "+" : "") + (v * 100).toFixed(0) + "%" });
  }
  function deltaCls(v) { return v === null || v === undefined ? "new" : (v >= 0 ? "up" : "down"); }
  function clockOf(ms) {
    if (!ms) return "—";
    var d = new Date(ms);
    return ("0" + d.getHours()).slice(-2) + ":" + ("0" + d.getMinutes()).slice(-2);
  }

  /* ---------- 每日视图 ---------- */
  function renderDay() {
    var iso = state.day, d = DAYS[iso];
    $("day-date").textContent = iso + " · " + weekdayOf(iso);
    $("day-input").value = iso;
    $("btn-day-prev").disabled = !dayKeys.length || iso <= dayKeys[0];
    $("btn-day-next").disabled = !dayKeys.length || iso >= dayKeys[dayKeys.length - 1];
    if (!d) {
      $("day-content").innerHTML = '<div class="card"><div class="card-head"><div><div class="card-eyebrow">NO RECORDS</div>' +
        '<h2>' + tr("day.no_records") + '</h2><p>' + tr("day.no_records_sub") + '</p></div></div></div>';
      return;
    }
    // 当月日历峰值
    var mon = Number(iso.slice(5, 7)), calPeak = 1;
    dayKeys.forEach(function (k) { if (Number(k.slice(5, 7)) === mon) calPeak = Math.max(calPeak, DAYS[k].reviews); });

    var kpis = kpiHTML([
      { label: tr("day.kpi.reviews"), value: num(d.reviews), unit: LANG === "zh" ? "次" : "",
        color: "linear-gradient(90deg,#8b5cf6,#ec4899)",
        sub: tr("day.kpi.reviews_sub", { passed: num(d.passed), failed: num(d.failed) }) },
      { label: tr("day.kpi.time"), value: durShort(d.time_ms),
        color: "linear-gradient(90deg,#22d3ee,#8b5cf6)",
        sub: tr("day.kpi.time_sub", { n: d.reviews ? (d.time_ms / 1000 / d.reviews).toFixed(1) : 0 }) },
      { label: tr("day.kpi.retention"), value: pct(d.retention),
        color: "linear-gradient(90deg,#34d399,#22d3ee)", sub: tr("day.kpi.retention_sub") },
      { label: tr("day.kpi.session"), value: durShort(d.longest_session_ms),
        color: "linear-gradient(90deg,#fbbf24,#fb7185)", sub: tr("day.kpi.session_sub", { n: d.sessions }) }
    ]);

    var first = Math.max.apply(null, d.hourly), bestH = first ? d.hourly.indexOf(first) : 0;
    var cal = calendarMonthHTML(mon, iso, calPeak);
    var highlights = [
      { icon: "🌅", label: tr("day.first"), val: clockOf(d.first_ms), sub: tr("day.first_sub") },
      { icon: "🌙", label: tr("day.last"), val: clockOf(d.last_ms), sub: tr("day.last_sub") },
      { icon: "⚡", label: tr("day.best_hour"), val: bestH + ":00", sub: tr("day.best_hour_sub", { n: first }) },
      { icon: "🃏", label: tr("day.new_cards"), val: num(d.new_cards), sub: tr("hi.new_cards_sub") },
      { icon: "🎓", label: tr("day.graduated"), val: num(d.graduated), sub: tr("day.graduated_sub") },
      { icon: "🔁", label: tr("day.lapses"), val: num(d.lapses), sub: tr("day.lapses_sub") }
    ].map(function (h) {
      return '<div class="hi"><div class="hi-icon">' + h.icon + '</div><div class="hi-label">' + h.label +
        '</div><div class="hi-val">' + esc(h.val) + '</div><div class="hi-sub">' + esc(h.sub) + '</div></div>';
    }).join("");

    $("day-content").innerHTML = kpis +
      '<div class="card"><div class="card-head"><div><div class="card-eyebrow">DAILY RHYTHM</div><h2>' + tr("day.cal", { month: mon }) + '</h2>' +
      '<p>' + tr("day.cal_sub") + '</p></div></div>' + cal + '</div>' +
      '<div class="card-grid">' +
      '<div class="card"><div class="card-head"><div><div class="card-eyebrow">RATING MIX</div><h2>' + tr("day.rating") + '</h2><p>' + tr("day.rating_sub") + '</p></div></div>' +
      '<div class="donut-wrap">' + donutHTML(d.ease, d.reviews, pct(d.retention)) + '<div class="ease-bars">' + easeBarsHTML(d.ease, d.reviews) + '</div></div></div>' +
      '<div class="card"><div class="card-head"><div><div class="card-eyebrow">BY DECK</div><h2>' + tr("day.decks") + '</h2><p>' + tr("day.decks_sub") + '</p></div></div>' + deckListHTML(d.decks, d.reviews) + '</div>' +
      '</div>' +
      '<div class="card"><div class="card-head"><div><div class="card-eyebrow">24H ACTIVITY</div><h2>' + tr("day.hourly") + '</h2><p>' + tr("day.hourly_sub") + '</p></div></div>' + hourlySVG(d.hourly, bestH) + '</div>' +
      '<div class="card"><div class="card-head"><div><div class="card-eyebrow">DAY HIGHLIGHTS</div><h2>' + tr("day.details") + '</h2></div></div><div class="hi-grid">' + highlights + '</div></div>';
  }

  function calendarMonthHTML(mon, selected, peak) {
    var yearNum = YEAR;
    var first = new Date(yearNum, mon - 1, 1);
    var offset = (first.getDay() + 6) % 7;
    var days = new Date(yearNum, mon, 0).getDate();
    var out = '<div class="cal-weekday">' + WEEKDAY.map(function (w) { return "<span>" + w + "</span>"; }).join("") + "</div><div class='cal-grid'>";
    for (var i = 0; i < offset; i++) out += '<div class="cal-cell empty"></div>';
    for (var day = 1; day <= days; day++) {
      var iso = yearNum + "-" + ("0" + mon).slice(-2) + "-" + ("0" + day).slice(-2);
      var rec = DAYS[iso], c = rec ? rec.reviews : 0;
      var bg = c ? hmColor(c, peak) : "rgba(255,255,255,.03)";
      var fg = c && level(c, peak) >= 2 ? "#fff" : "var(--muted)";
      out += '<div class="cal-cell' + (iso === selected ? " active" : "") + '" data-goto-day="' + iso +
        '" style="background:' + bg + ';color:' + fg + '">' + day + (c ? "<small>" + c + "</small>" : "") + "</div>";
    }
    return out + "</div>";
  }

  /* ---------- 每月视图 ---------- */
  function renderMonth() {
    var mon = state.month, m = MONTHS[String(mon)];
    $("month-label").textContent = tr("month.label", { year: YEAR, month: mon });
    $("btn-month-prev").disabled = !activeMonths.length || mon <= activeMonths[0];
    $("btn-month-next").disabled = !activeMonths.length || mon >= activeMonths[activeMonths.length - 1];
    if (!m) {
      $("month-content").innerHTML = '<div class="card"><div class="card-head"><div><div class="card-eyebrow">NO RECORDS</div>' +
        '<h2>' + tr("month.no_records", { month: mon }) + '</h2><p>' + tr("month.no_records_sub") + '</p></div></div></div>';
      return;
    }
    var kpis = kpiHTML([
      { label: tr("month.kpi.reviews"), value: num(m.reviews), unit: LANG === "zh" ? "次" : "",
        color: "linear-gradient(90deg,#8b5cf6,#ec4899)", sub: tr("month.kpi.reviews_sub", { n: m.avg_reviews.toFixed(1) }) },
      { label: tr("month.kpi.days"), value: num(m.days), unit: LANG === "zh" ? "天" : "",
        color: "linear-gradient(90deg,#ec4899,#fb7185)", sub: tr("month.kpi.days_sub", { n: new Date(YEAR, mon, 0).getDate() }) },
      { label: tr("month.kpi.time"), value: durShort(m.time_ms),
        color: "linear-gradient(90deg,#22d3ee,#8b5cf6)", sub: tr("month.kpi.time_sub", { n: m.reviews ? (m.time_ms / 1000 / m.reviews).toFixed(1) : 0 }) },
      { label: tr("month.kpi.retention"), value: pct(m.retention),
        color: "linear-gradient(90deg,#34d399,#22d3ee)", sub: tr("month.kpi.retention_sub", { passed: num(m.passed), failed: num(m.failed) }) }
    ]);
    var bestH = m.hourly.indexOf(Math.max.apply(null, m.hourly));
    var peak = Math.max.apply(null, m.top_days.map(function (t) { return t.reviews; }).concat([1]));
    var topHTML = m.top_days.map(function (t, i) {
      return '<div class="hi" data-goto-day="' + t.date + '" style="cursor:pointer"><div class="hi-icon">' + ["🥇", "🥈", "🥉"][i] +
        '</div><div class="hi-label">' + t.date + '</div><div class="hi-val">' + tr("unit.times", { n: num(t.reviews) }) +
        '</div><div class="hi-sub">' + durShort(t.time_ms) + ' · ' + tr("month.top_sub") + '</div></div>';
    }).join("");

    $("month-content").innerHTML = kpis +
      '<div class="card"><div class="card-head"><div><div class="card-eyebrow">MONTHLY CALENDAR</div><h2>' + tr("month.cal", { month: mon }) + '</h2>' +
      '<p>' + tr("month.cal_sub") + '</p></div></div>' + calendarMonthHTML(mon, "", peak) + '</div>' +
      '<div class="card-grid">' +
      '<div class="card"><div class="card-head"><div><div class="card-eyebrow">RATING MIX</div><h2>' + tr("month.rating") + '</h2><p>' + tr("month.rating_sub", { pct: pct(m.retention) }) + '</p></div></div>' +
      '<div class="donut-wrap">' + donutHTML(m.ease, m.reviews, pct(m.retention)) + '<div class="ease-bars">' + easeBarsHTML(m.ease, m.reviews) + '</div></div></div>' +
      '<div class="card"><div class="card-head"><div><div class="card-eyebrow">BY DECK</div><h2>' + tr("month.decks") + '</h2><p>' + tr("month.decks_sub", { n: m.decks.length }) + '</p></div></div>' + deckListHTML(m.decks, m.reviews) + '</div>' +
      '</div>' +
      '<div class="card"><div class="card-head"><div><div class="card-eyebrow">24H ACTIVITY</div><h2>' + tr("month.hourly") + '</h2><p>' + tr("card.hourly_sub_short", { hour: bestH }) + '</p></div></div>' + hourlySVG(m.hourly, bestH) + '</div>' +
      '<div class="card"><div class="card-head"><div><div class="card-eyebrow">TOP DAYS</div><h2>' + tr("month.top") + '</h2></div></div><div class="hi-grid">' + topHTML + '</div></div>';
  }

  function renderMonthTabs() {
    var html = "";
    for (var i = 1; i <= 12; i++) {
      var m = MONTHS[String(i)], c = m ? m.reviews : 0;
      html += '<button class="month-chip' + (i === state.month ? " active" : "") + '" data-month="' + i + '">' +
        tr("month.chip", { month: i }) + '<small>' + (c ? tr("unit.times", { n: num(c) }) : "—") + '</small></button>';
    }
    $("month-tabs").innerHTML = html;
  }

  function weekdaySVG(weekday) {
    var mx = Math.max.apply(null, weekday.concat([1])), slot = (340 - 24) / 7, w = slot * .56, out = [];
    out.push('<svg viewBox="0 0 340 155" width="100%" role="img" aria-label="' + tr("card.weekly") + '">');
    for (var i = 0; i < 7; i++) {
      var c = weekday[i] || 0, x = 12 + i * slot + (slot - w) / 2, bh = c / mx * 106;
      out.push('<rect x="' + x.toFixed(1) + '" y="' + (122 - bh).toFixed(1) + '" width="' + w.toFixed(1) +
        '" height="' + bh.toFixed(1) + '" rx="4" fill="#8b5cf6"><title>' +
        tr("weekday.tip", { day: WEEKDAY[i], n: c }) + '</title></rect>');
      out.push('<text x="' + (x + w / 2).toFixed(1) + '" y="140" text-anchor="middle" class="axis" font-size="10">' + WEEKDAY[i] + '</text>');
    }
    out.push('</svg>');
    return out.join("");
  }
  function yearHeatmapSVG() {
    var step = 13, left = 26, top = 22;
    var start = new Date(YEAR, 0, 1), end = new Date(YEAR, 11, 31);
    var gridStart = new Date(start); gridStart.setDate(start.getDate() - ((start.getDay() + 6) % 7));
    var totalDays = Math.round((end - gridStart) / 86400000) + 1;
    var cols = Math.ceil(totalDays / 7), width = left + cols * step + 6, height = top + 7 * step + 6;
    var peak = 1;
    Object.keys(DAYS).forEach(function (k) { peak = Math.max(peak, DAYS[k].reviews); });
    var parts = ['<svg viewBox="0 0 ' + width + ' ' + height + '" width="100%" class="clickable" role="img" aria-label="' + tr("card.heatmap") + '">'];
    [0, 2, 4, 6].forEach(function (idx, i) {
      parts.push('<text x="0" y="' + (top + i * 2 * step + 9) + '" class="axis" font-size="9">' + WEEKDAY[idx] + '</text>');
    });
    var lastMonth = -1, dayMs = 86400000;
    for (var off = 0; off < totalDays; off++) {
      var d = new Date(gridStart.getTime() + off * dayMs);
      var iso = d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2);
      var col = Math.floor(off / 7), row = off % 7;
      var x = left + col * step, y = top + row * step;
      if (d.getFullYear() !== YEAR) {
        parts.push('<rect x="' + x + '" y="' + y + '" width="11" height="11" rx="2.5" fill="rgba(255,255,255,.03)"/>');
        continue;
      }
      if (d.getMonth() + 1 !== lastMonth && d.getDate() <= 7) {
        lastMonth = d.getMonth() + 1;
        parts.push('<text x="' + x + '" y="' + (top - 7) + '" class="axis" font-size="9">' +
          tr("month.chip", { month: lastMonth }) + '</text>');
      }
      var rec = DAYS[iso], cnt = rec ? rec.reviews : 0;
      var title = tr("heat.tip", { date: iso, n: cnt, time: rec ? durShort(rec.time_ms) : "0" });
      parts.push('<rect x="' + x + '" y="' + y + '" width="11" height="11" rx="2.5" fill="' + hmColor(cnt, peak) +
        '" data-goto-day="' + iso + '"><title>' + esc(title) + '</title></rect>');
    }
    parts.push('</svg>');
    return parts.join("");
  }
  function yearMonthlySVG() {
    var vals = Y.monthly_counts || [];
    var mx = Math.max.apply(null, vals.concat([1])), out = [];
    out.push('<svg viewBox="0 0 760 210" width="100%" class="clickable" role="img" aria-label="' + tr("card.monthly") + '">');
    var slot = (760 - 40) / 12, bw = slot * .58, top = 26, bottom = 178;
    for (var i = 0; i < 12; i++) {
      var x = 20 + i * slot + (slot - bw) / 2, bh = (bottom - top) * (vals[i] || 0) / mx;
      var fill = (i + 1 === Y.busiest_month && vals[i]) ? "#f472b6" : "#a855f7";
      out.push('<rect x="' + x.toFixed(1) + '" y="' + (bottom - bh).toFixed(1) + '" width="' + bw.toFixed(1) +
        '" height="' + Math.max(bh, 0).toFixed(1) + '" rx="5" fill="' + fill + '" data-goto-month="' + (i + 1) +
        '"><title>' + tr("month.tip_short", { month: i + 1, n: vals[i] || 0 }) + '</title></rect>');
      if (vals[i]) out.push('<text x="' + (x + bw / 2).toFixed(1) + '" y="' + (bottom - bh - 6).toFixed(1) +
        '" text-anchor="middle" class="value" font-size="10">' + num(vals[i]) + '</text>');
      out.push('<text x="' + (x + bw / 2).toFixed(1) + '" y="' + (bottom + 19) + '" text-anchor="middle" class="axis" font-size="11">' +
        tr("month.chip", { month: i + 1 }) + '</text>');
    }
    out.push('</svg>');
    return out.join("");
  }
  function renderYear() {
    var host = $("view-year");
    if (!host || host.innerHTML.trim()) return; // PC 报告已由 Python 预渲染
    var y = Y, yoy = DATA.yoy || {};
    var pills = [
      tr("pill.streak", { n: y.streak }),
      tr("pill.coverage", { pct: (y.coverage * 100).toFixed(1) + "%" }),
      tr("pill.graduated", { n: num(y.graduated) }),
      tr("pill.avg_seconds", { n: y.avg_seconds.toFixed(1) })
    ];
    var hero = '<section class="hero"><div class="hero-mark">' + YEAR + '</div>' +
      '<div class="eyebrow">' + tr("hero.eyebrow") + '</div><h1>' + tr("hero.title", { year: YEAR }) + '</h1>' +
      '<p>' + esc(DATA.headline) + '</p><div class="pills">' +
      pills.map(function (p) { return '<span class="pill">' + esc(p) + '</span>'; }).join("") + '</div></section>';
    var kpis = kpiHTML([
      { label: tr("kpi.reviews"), value: num(y.reviews), unit: LANG === "zh" ? "次" : "",
        color: "linear-gradient(90deg,#8b5cf6,#ec4899)",
        delta: yoy.reviews !== undefined ? deltaFmt(yoy.reviews) : "", deltaCls: deltaCls(yoy.reviews),
        sub: tr("kpi.reviews_sub") },
      { label: tr("kpi.days"), value: num(y.days), unit: LANG === "zh" ? "天" : "",
        color: "linear-gradient(90deg,#ec4899,#fb7185)",
        delta: yoy.days !== undefined ? deltaFmt(yoy.days) : "", deltaCls: deltaCls(yoy.days),
        sub: tr("kpi.days_sub", { pct: (y.coverage * 100).toFixed(1) + "%", n: y.avg_reviews.toFixed(0) }) },
      { label: tr("kpi.time"), value: (y.time_ms / 3600000).toFixed(1), unit: LANG === "zh" ? "小时" : "h",
        color: "linear-gradient(90deg,#22d3ee,#8b5cf6)",
        delta: yoy.time_ms !== undefined ? deltaFmt(yoy.time_ms) : "", deltaCls: deltaCls(yoy.time_ms),
        sub: tr("kpi.time_sub", { n: y.avg_seconds.toFixed(1) }) },
      { label: tr("kpi.retention"), value: pct(y.retention), color: "linear-gradient(90deg,#34d399,#22d3ee)",
        sub: tr("kpi.retention_sub", { passed: num(y.passed), failed: num(y.failed) }) }
    ]);
    var legend = HEAT.map(function (c) { return '<i style="background:' + c + '"></i>'; }).join("");
    var cards = [
      '<section class="card"><div class="card-head"><div><div class="card-eyebrow">' + tr("eyebrow.heatmap") + '</div>' +
        '<h2>' + tr("card.heatmap") + '</h2><p>' + tr("card.heatmap_sub") + '</p></div>' +
        '<div class="legend">' + tr("legend.less") + ' ' + legend + ' ' + tr("legend.more") + '</div></div>' + yearHeatmapSVG() + '</section>',
      '<section class="card"><div class="card-head"><div><div class="card-eyebrow">' + tr("eyebrow.monthly") + '</div>' +
        '<h2>' + tr("card.monthly") + '</h2><p>' + tr("card.monthly_sub_short", { month: y.busiest_month, n: num(y.busiest_month_reviews) }) +
        '</p></div></div>' + yearMonthlySVG() + '</section>',
      '<section class="card-grid"><div class="card"><div class="card-head"><div><div class="card-eyebrow">' + tr("eyebrow.rating") + '</div>' +
        '<h2>' + tr("card.rating") + '</h2><p>' + tr("card.rating_sub") + '</p></div></div><div class="donut-wrap">' +
        donutHTML(y.ease, y.reviews, pct(y.retention)) + '<div class="ease-bars">' + easeBarsHTML(y.ease, y.reviews) +
        '</div></div></div><div class="card"><div class="card-head"><div><div class="card-eyebrow">' + tr("eyebrow.weekly") + '</div>' +
        '<h2>' + tr("card.weekly") + '</h2></div></div>' + weekdaySVG(y.weekday || [0,0,0,0,0,0,0]) + '</div></section>',
      '<section class="card"><div class="card-head"><div><div class="card-eyebrow">' + tr("eyebrow.hourly") + '</div>' +
        '<h2>' + tr("card.hourly") + '</h2><p>' + tr("card.hourly_sub_short", { hour: y.best_hour }) + '</p></div></div>' +
        hourlySVG(y.hourly || new Array(24).fill(0), y.best_hour) + '</section>',
      '<section class="card"><div class="card-head"><div><div class="card-eyebrow">' + tr("eyebrow.decks") + '</div>' +
        '<h2>' + tr("card.decks") + '</h2><p>' + tr("card.decks_sub_short") + '</p></div></div>' +
        deckListHTML(y.decks || []) + '</section>'
    ];
    var highlights = [
      ["📈", tr("hi.busiest"), y.busiest_day || "—", tr("hi.busiest_sub", { n: num(y.busiest_day_reviews), time: durShort(y.busiest_day_time_ms) })],
      ["🔥", tr("hi.longest_streak"), tr("unit.days", { n: y.streak }), tr("hi.longest_streak_sub")],
      ["🎯", tr("hi.current_streak"), tr("unit.days", { n: y.current_streak }), tr("hi.current_streak_sub")],
      ["⏱️", tr("hi.longest_session"), durShort(y.longest_session_ms),
       tr("hi.longest_session_sub", { date: y.longest_session_date || "—", n: y.longest_session_reviews })],
      ["🃏", tr("hi.new_cards"), num(y.new_cards), tr("hi.new_cards_sub")],
      ["🎓", tr("hi.graduated"), num(y.graduated), tr("hi.graduated_sub")]
    ].map(function (h) {
      return '<div class="hi"><div class="hi-icon">' + h[0] + '</div><div class="hi-label">' + esc(h[1]) +
        '</div><div class="hi-val">' + esc(h[2]) + '</div><div class="hi-sub">' + esc(h[3]) + '</div></div>';
    }).join("");
    cards.push('<section class="card"><div class="card-head"><div><div class="card-eyebrow">' + tr("eyebrow.highlights") + '</div>' +
      '<h2>' + tr("card.highlights") + '</h2></div></div><div class="hi-grid">' + highlights + '</div></section>');
    if (y.badges && y.badges.length) {
      cards.push('<section class="card"><div class="card-head"><div><div class="card-eyebrow">' + tr("eyebrow.badges") + '</div>' +
        '<h2>' + tr("card.badges") + '</h2><p>' + tr("card.badges_sub", { n: y.badges.length }) + '</p></div></div><div class="badge-grid">' +
        y.badges.map(function (b) {
          var p = b.params || {};
          return '<div class="badge"><span class="badge-icon">' + b.icon + '</span><div><div class="badge-title">' +
            esc(tr(b.code + ".title", p)) + '</div><div class="badge-desc">' + esc(tr(b.code + ".desc", p)) + '</div></div></div>';
        }).join("") + '</div></section>');
    }
    host.innerHTML = hero + kpis + cards.join("");
  }

  function setView(v) {
    state.view = v;
    var tabs = document.querySelectorAll(".segmented button");
    for (var i = 0; i < tabs.length; i++) tabs[i].classList.toggle("active", tabs[i].getAttribute("data-view") === v);
    ["year", "day", "month"].forEach(function (k) { $( "view-" + k ).classList.toggle("active", k === v); });
    if (v === "day") renderDay();
    if (v === "month") { renderMonthTabs(); renderMonth(); }
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  window.annualSetView = setView;

  /* ---------- 分享图（纯 Canvas 绘制） ---------- */
  function roundRect(c, x, y, w, h, r) {
    c.beginPath();
    c.moveTo(x + r, y); c.lineTo(x + w - r, y); c.quadraticCurveTo(x + w, y, x + w, y + r);
    c.lineTo(x + w, y + h - r); c.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
    c.lineTo(x + r, y + h); c.quadraticCurveTo(x, y + h, x, y + h - r);
    c.lineTo(x, y + r); c.quadraticCurveTo(x, y, x + r, y); c.closePath();
  }
  function glow(c, x, y, r, color) {
    var g = c.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, color); g.addColorStop(1, "rgba(0,0,0,0)");
    c.fillStyle = g; c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2); c.fill();
  }
  function wrapText(c, text, x, y, maxW, lh, maxLines) {
    var line = "", lines = [];
    for (var i = 0; i < text.length; i++) {
      var test = line + text[i];
      if (c.measureText(test).width > maxW && line) { lines.push(line); line = text[i]; }
      else line = test;
    }
    if (line) lines.push(line);
    lines.slice(0, maxLines || 99).forEach(function (l, idx) { c.fillText(l, x, y + idx * lh); });
    return lines.length;
  }
  // 辞书名称换行：优先在 :: / 空格 / 下划线 / 连字符等分隔符处断开，最多两行
  function wrapCanvasLines(c, text, maxW, maxLines) {
    text = String(text || "");
    var lines = [], line = "";
    for (var i = 0; i < text.length; i++) {
      var ch = text[i];
      if (c.measureText(line + ch).width > maxW && line) {
        var breakAt = -1;
        for (var j = line.length - 1; j >= Math.floor(line.length * 0.4); j--) {
          if (line.slice(j, j + 2) === "::" || line[j] === " " || line[j] === "_" ||
              line[j] === "-" || line[j] === "/" || line[j] === "." || line[j] === "：") {
            breakAt = (line.slice(j, j + 2) === "::") ? j + 2 : j + 1;
            break;
          }
        }
        if (breakAt > 0) {
          lines.push(line.slice(0, breakAt).trim());
          line = line.slice(breakAt).trim() + ch;
        } else {
          lines.push(line);
          line = ch;
        }
      } else line += ch;
    }
    if (line) lines.push(line);
    if (!lines.length) return [""];
    if (lines.length > maxLines) lines = lines.slice(0, maxLines);
    var last = lines[lines.length - 1];
    var consumed = lines.join("").length;
    if (consumed < text.length && c.measureText(last + "…").width > maxW) {
      while (last.length > 1 && c.measureText(last + "…").width > maxW) last = last.slice(0, -1);
      lines[lines.length - 1] = last + "…";
    }
    return lines;
  }
  function computeRankLayout(c, ranking) {
    var rows = [], ry = 1185;
    var nameFont = "650 19px " + FONT, metaFont = "600 16px " + FONT;
    ranking.forEach(function (d) {
      var meta = d.cards
        ? tr("poster.rank_meta", { cards: num(d.cards), reviews: num(d.reviews) })
        : tr("poster.rank_meta_short", { reviews: num(d.reviews) });
      c.font = metaFont;
      var metaW = c.measureText(meta).width;
      var nameMaxW = Math.max(160, 666 - metaW - 14 - 132);
      c.font = nameFont;
      var lines = wrapCanvasLines(c, d.name, nameMaxW, 2);
      var rowH = Math.max(56, 18 + lines.length * 24 + 14);
      rows.push({ d: d, meta: meta, metaW: metaW, lines: lines, ry: ry, rowH: rowH });
      ry += rowH + 6;
    });
    var rankH = Math.max(190, ry - 1085 + 6);
    var easeY = 1085 + rankH + 22;
    return {
      rows: rows, rankH: rankH, easeY: easeY,
      easeTextY: easeY + 34, footY: easeY + 80, waterY: easeY + 117, H: easeY + 145
    };
  }
  function posterKPI(c, x, y, label, value, unit, accent) {
    roundRect(c, x, y, 310, 130, 24);
    c.fillStyle = "rgba(255,255,255,.075)"; c.fill();
    c.strokeStyle = "rgba(255,255,255,.12)"; c.lineWidth = 1.5; c.stroke();
    c.fillStyle = accent; roundRect(c, x + 22, y + 22, 28, 4, 2); c.fill();
    c.fillStyle = "rgba(255,255,255,.62)"; c.font = "600 20px " + FONT; c.fillText(label, x + 22, y + 56);
    c.fillStyle = "#fff"; c.font = "800 46px " + FONT;
    var shown = String(value) + (unit ? " " + unit : "");
    if (c.measureText(shown).width > 265) c.font = "800 36px " + FONT;
    c.fillText(shown, x + 22, y + 108);
  }
  function drawPoster(mode) {
    var W = 750, H = 1640, cv = document.createElement("canvas");
    cv.width = W; cv.height = H;
    var c = cv.getContext("2d");
    var ranking = deckRanking(mode), rmax = ranking.length ? ranking[0].reviews : 1;
    var layout = computeRankLayout(c, ranking);
    H = layout.H;
    cv.height = H;
    var g = c.createLinearGradient(0, 0, W, H);
    g.addColorStop(0, "#120d2e"); g.addColorStop(.5, "#161138"); g.addColorStop(1, "#0a0f24");
    c.fillStyle = g; c.fillRect(0, 0, W, H);
    glow(c, 110, 120, 440, "rgba(139,92,246,.42)");
    glow(c, 680, 260, 400, "rgba(236,72,153,.32)");
    glow(c, 620, H - 140, 420, "rgba(34,211,238,.16)");

    c.fillStyle = "rgba(255,255,255,.62)"; c.font = "700 21px " + FONT;
    c.fillText("ANKI  ·  YEAR IN REVIEW", 56, 78);
    c.fillStyle = "rgba(255,255,255,.055)"; c.font = "900 250px " + FONT;
    c.fillText(String(YEAR), 410, 345);

    var title, subtitle, tag;
    if (mode === "day") {
      var dd = DAYS[state.day] || { reviews: 0, time_ms: 0, retention: 0, ease: {}, hourly: [], longest_session_ms: 0 };
      title = tr("poster.title.day", { date: state.day.replace(/-/g, " / ") });
      tag = tr("poster.tag.day");
      subtitle = dd.reviews
        ? tr("poster.sub.day", { reviews: num(dd.reviews), time: dur(dd.time_ms), pct: pct(dd.retention) })
        : tr("poster.sub.empty");
    } else if (mode === "month") {
      var mm = MONTHS[String(state.month)] || { reviews: 0, days: 0, time_ms: 0, retention: 0, ease: {}, top_days: [] };
      title = tr("poster.title.month", { year: YEAR, month: state.month });
      tag = tr("poster.tag.month");
      subtitle = mm.reviews
        ? tr("poster.sub.month", { days: mm.days, reviews: num(mm.reviews), time: dur(mm.time_ms) })
        : tr("poster.sub.empty");
    } else {
      title = tr("poster.title.year", { year: YEAR });
      tag = tr("poster.tag.year");
      subtitle = DATA.headline;
    }
    c.fillStyle = "#e9d5ff"; c.font = "800 20px " + FONT; c.fillText(tag, 56, 146);
    c.fillStyle = "#fff"; c.font = "800 58px " + FONT;
    if (c.measureText(title).width > 638) c.font = "800 46px " + FONT;
    c.fillText(title, 56, 222);
    c.fillStyle = "rgba(255,255,255,.78)"; c.font = "500 24px " + FONT;
    wrapText(c, subtitle, 56, 278, 638, 38, 3);

    var cards;
    if (mode === "day") {
      var d = DAYS[state.day] || { reviews: 0, time_ms: 0, retention: 0, longest_session_ms: 0, passed: 0, failed: 0 };
      cards = [
        [tr("poster.kpi.day_reviews"), num(d.reviews), LANG === "zh" ? "次" : "", "#a78bfa"],
        [tr("poster.kpi.time"), durShort(d.time_ms), "", "#22d3ee"],
        [tr("poster.kpi.day_retention"), pct(d.retention), "", "#34d399"],
        [tr("poster.kpi.session"), durShort(d.longest_session_ms), "", "#fbbf24"]
      ];
    } else if (mode === "month") {
      var mo = MONTHS[String(state.month)] || { reviews: 0, days: 0, time_ms: 0, retention: 0 };
      cards = [
        [tr("poster.kpi.month_reviews"), num(mo.reviews), LANG === "zh" ? "次" : "", "#a78bfa"],
        [tr("poster.kpi.days"), num(mo.days), LANG === "zh" ? "天" : "", "#f472b6"],
        [tr("poster.kpi.time"), durShort(mo.time_ms), "", "#22d3ee"],
        [tr("poster.kpi.retention"), pct(mo.retention), "", "#34d399"]
      ];
    } else {
      cards = [
        [tr("poster.kpi.year_reviews"), num(Y.reviews), LANG === "zh" ? "次" : "", "#a78bfa"],
        [tr("poster.kpi.days"), num(Y.days), LANG === "zh" ? "天" : "", "#f472b6"],
        [tr("poster.kpi.time"), Y.time_ms / 3600000 >= 10 ? (Y.time_ms / 3600000).toFixed(1) : durShort(Y.time_ms),
         Y.time_ms / 3600000 >= 10 ? (LANG === "zh" ? "小时" : "h") : "", "#22d3ee"],
        [tr("poster.kpi.retention"), pct(Y.retention), "", "#34d399"]
      ];
    }
    cards.forEach(function (it, i) { posterKPI(c, 56 + (i % 2) * 332, 430 + Math.floor(i / 2) * 150, it[0], it[1], it[2], it[3]); });

    // 图表卡片
    roundRect(c, 56, 750, 638, 310, 28);
    c.fillStyle = "rgba(255,255,255,.06)"; c.fill();
    c.strokeStyle = "rgba(255,255,255,.12)"; c.lineWidth = 1.5; c.stroke();
    c.fillStyle = "#e9d5ff"; c.font = "700 22px " + FONT;
    c.fillText(tr(mode === "year" ? "poster.chart.year" : mode === "month" ? "poster.chart.month" : "poster.chart.day"), 84, 798);
    c.fillStyle = "rgba(255,255,255,.5)"; c.font = "500 16px " + FONT;
    c.fillText(tr(mode === "year" ? "poster.chart.year_sub" : mode === "month" ? "poster.chart.month_sub" : "poster.chart.day_sub"), 84, 824);

    if (mode === "year") {
      var vals = Y.monthly_counts || [], mx = Math.max.apply(null, vals.concat([1]));
      var slot = 570 / 12, bw = slot * .56, base = 1000;
      for (var i = 0; i < 12; i++) {
        var bh = (vals[i] || 0) / mx * 165;
        var bg = c.createLinearGradient(0, base - bh, 0, base);
        bg.addColorStop(0, i + 1 === Y.busiest_month ? "#f472b6" : "#a855f7");
        bg.addColorStop(1, "#6366f1");
        roundRect(c, 90 + i * slot + (slot - bw) / 2, base - bh, bw, Math.max(bh, 3), 6);
        c.fillStyle = bg; c.fill();
        c.fillStyle = "rgba(255,255,255,.55)"; c.font = "500 16px " + FONT;
        c.fillText(tr("month.chip", { month: i + 1 }), 90 + i * slot + (slot - bw) / 2 - 2, 1028);
      }
    } else if (mode === "month") {
      var yr = YEAR, mon = state.month;
      var off = (new Date(yr, mon - 1, 1).getDay() + 6) % 7;
      var dim = new Date(yr, mon, 0).getDate(), peak = 1;
      dayKeys.forEach(function (k) { if (Number(k.slice(5, 7)) === mon) peak = Math.max(peak, DAYS[k].reviews); });
      var cell = 28, gap = 6, sx = 90, sy = 840;
      for (var day = 1; day <= dim; day++) {
        var idx = off + day - 1, col = idx % 7, row = Math.floor(idx / 7);
        var iso = yr + "-" + ("0" + mon).slice(-2) + "-" + ("0" + day).slice(-2);
        var cnt = DAYS[iso] ? DAYS[iso].reviews : 0;
        roundRect(c, sx + col * (cell + gap), sy + row * (cell + gap), cell, cell, 7);
        c.fillStyle = cnt ? hmColor(cnt, peak) : "rgba(255,255,255,.06)"; c.fill();
        c.fillStyle = cnt && level(cnt, peak) >= 2 ? "#fff" : "rgba(255,255,255,.55)";
        c.font = "600 13px " + FONT; c.textAlign = "center";
        c.fillText(String(day), sx + col * (cell + gap) + cell / 2, sy + row * (cell + gap) + 20);
        c.textAlign = "left";
      }
    } else {
      var dd2 = DAYS[state.day] || { hourly: new Array(24).fill(0), ease: {} };
      var hmax = Math.max.apply(null, dd2.hourly.concat([1])), slot2 = 560 / 24, bw2 = slot2 * .68;
      for (var h = 0; h < 24; h++) {
        var bh2 = (dd2.hourly[h] || 0) / hmax * 150;
        roundRect(c, 90 + h * slot2 + (slot2 - bw2) / 2, 1000 - bh2, bw2, Math.max(bh2, 2), 4);
        c.fillStyle = "#a855f7"; c.fill();
      }
      for (var hh = 0; hh < 24; hh += 6) {
        c.fillStyle = "rgba(255,255,255,.5)"; c.font = "500 15px " + FONT;
        c.fillText(hh + (LANG === "zh" ? "时" : "h"), 90 + hh * slot2, 1028);
      }
    }

    // 辞书 / 牌组排行 TOP 5（长名称两行换行，行高与卡片高度动态适配）
    roundRect(c, 56, 1085, 638, layout.rankH, 28);
    c.fillStyle = "rgba(255,255,255,.06)"; c.fill();
    c.strokeStyle = "rgba(255,255,255,.12)"; c.lineWidth = 1.5; c.stroke();
    c.fillStyle = "#e9d5ff"; c.font = "700 22px " + FONT;
    c.fillText(tr("poster.rank"), 84, 1132);
    c.fillStyle = "rgba(255,255,255,.5)"; c.font = "500 16px " + FONT;
    c.fillText(tr("poster.rank_sub"), 84, 1158);
    var medal = ["#fbbf24", "#cbd5e1", "#fb923c", "#a78bfa", "#a78bfa"];
    if (!layout.rows.length) {
      c.fillStyle = "rgba(255,255,255,.45)"; c.font = "500 19px " + FONT;
      c.fillText(tr("poster.rank_empty"), 84, 1250);
    } else {
      layout.rows.forEach(function (row, i) {
        var d = row.d, ry = row.ry, rowH = row.rowH;
        var badgeY = ry + (rowH - 34) / 2;
        roundRect(c, 84, badgeY, 34, 34, 10);
        c.fillStyle = medal[i] || "#8b5cf6"; c.fill();
        c.fillStyle = "#1e1b4b"; c.font = "800 18px " + FONT; c.textAlign = "center";
        c.fillText(String(d.rank), 101, badgeY + 23);
        c.textAlign = "left";
        c.font = "650 19px " + FONT;
        c.fillStyle = "#fff";
        row.lines.forEach(function (ln, k) { c.fillText(ln, 132, ry + 23 + k * 24); });
        c.font = "600 16px " + FONT;
        c.fillStyle = "rgba(255,255,255,.68)";
        c.fillText(row.meta, 666 - row.metaW, ry + 23 + (row.lines.length - 1) * 12);
        var py = ry + rowH - 10;
        roundRect(c, 132, py, 534, 5, 2.5);
        c.fillStyle = "rgba(255,255,255,.08)"; c.fill();
        roundRect(c, 132, py, Math.max(534 * d.reviews / rmax, 4), 5, 2.5);
        c.fillStyle = medal[i] || "#8b5cf6"; c.fill();
      });
    }

    // 评分条
    var ease = mode === "year" ? Y.ease : mode === "month" ? (MONTHS[String(state.month)] || {}).ease : (DAYS[state.day] || {}).ease;
    var total = mode === "year" ? Y.reviews : mode === "month" ? (MONTHS[String(state.month)] || {}).reviews : (DAYS[state.day] || {}).reviews;
    if (ease && total) {
      var bx = 84, by = layout.easeY, bw3 = 582;
      [4, 3, 2, 1].forEach(function (k) {
        var w = bw3 * ((ease[k] || 0) / total);
        if (w > 0) { c.fillStyle = EASE_COLORS[k]; roundRect(c, bx, by, Math.max(w, 2), 10, 5); c.fill(); bx += w + 4; }
      });
      c.fillStyle = "rgba(255,255,255,.55)"; c.font = "500 16px " + FONT;
      c.fillText(tr("poster.ease", { e4: ease[4] || 0, e3: ease[3] || 0, e2: ease[2] || 0, e1: ease[1] || 0 }), 84, layout.easeTextY);
    }

    // 底部亮点
    var footText;
    if (mode === "year") {
      footText = Y.badges && Y.badges.length
        ? tr("poster.foot.year", { n: Y.badges.length, streak: Y.streak })
        : tr("poster.foot.year_plain", { streak: Y.streak });
    } else if (mode === "month") {
      var mm2 = MONTHS[String(state.month)];
      footText = mm2 && mm2.top_days.length
        ? tr("poster.foot.month", { date: mm2.top_days[0].date, n: num(mm2.top_days[0].reviews) })
        : tr("poster.sub.empty");
    } else {
      footText = tr("poster.foot.day", {
        first: clockOf((DAYS[state.day] || {}).first_ms),
        last: clockOf((DAYS[state.day] || {}).last_ms)
      });
    }
    c.fillStyle = "rgba(255,255,255,.75)"; c.font = "600 20px " + FONT;
    c.fillText(footText, 56, layout.footY);
    c.fillStyle = "rgba(255,255,255,.38)"; c.font = "500 16px " + FONT;
    c.fillText(tr("poster.watermark"), 56, layout.waterY);
    return cv.toDataURL("image/png");
  }
  window.annualSharePNG = function () {
    state.poster = drawPoster(state.view);
    return state.poster;
  };
  window.annualShareFilename = function () {
    var suffix = state.view === "day" ? state.day : state.view === "month" ? YEAR + "-" + ("0" + state.month).slice(-2) : String(YEAR);
    var label = tr(state.view === "day" ? "poster.file.day" : state.view === "month" ? "poster.file.month" : "poster.file.year");
    return tr("poster.file.tpl", { suffix: suffix, label: label });
  };

  function openShareModal() {
    var url = window.annualSharePNG();
    $("poster-img").src = url;
    $("poster-download").href = url;
    $("poster-download").download = window.annualShareFilename();
    $("poster-title").textContent = tr(state.view === "day" ? "modal.day_poster" : state.view === "month" ? "modal.month_poster" : "modal.year_poster");
    $("share-modal").classList.add("show");
  }
  function closeShareModal() { $("share-modal").classList.remove("show"); }

  /* ---------- 事件绑定 ---------- */
  document.querySelectorAll(".segmented button").forEach(function (btn) {
    btn.addEventListener("click", function () { setView(btn.getAttribute("data-view")); });
  });
  $("btn-share").addEventListener("click", openShareModal);
  $("btn-close-modal").addEventListener("click", closeShareModal);
  $("share-modal").addEventListener("click", function (e) { if (e.target === $("share-modal")) closeShareModal(); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") closeShareModal(); });

  $("btn-day-prev").addEventListener("click", function () { shiftDay(-1); });
  $("btn-day-next").addEventListener("click", function () { shiftDay(1); });
  $("day-input").addEventListener("change", function () { if (this.value) { state.day = this.value; renderDay(); } });
  $("btn-day-busiest").addEventListener("click", function () { if (Y.busiest_day) { state.day = Y.busiest_day; renderDay(); } });
  $("btn-day-latest").addEventListener("click", function () { if (dayKeys.length) { state.day = dayKeys[dayKeys.length - 1]; renderDay(); } });
  $("btn-month-prev").addEventListener("click", function () { shiftMonth(-1); });
  $("btn-month-next").addEventListener("click", function () { shiftMonth(1); });
  $("month-tabs").addEventListener("click", function (e) {
    var chip = e.target.closest("[data-month]");
    if (chip) { state.month = Number(chip.getAttribute("data-month")); renderMonthTabs(); renderMonth(); }
  });
  document.addEventListener("click", function (e) {
    var cell = e.target.closest("[data-goto-day]");
    if (cell) { state.day = cell.getAttribute("data-goto-day"); setView("day"); return; }
    var hb = e.target.closest("[data-goto-month]");
    if (hb) { state.month = Number(hb.getAttribute("data-goto-month")); setView("month"); }
  });

  function shiftDay(delta) {
    if (!dayKeys.length) return;
    var idx = dayKeys.indexOf(state.day);
    if (idx < 0) idx = dayKeys.length - 1;
    idx = Math.max(0, Math.min(dayKeys.length - 1, idx + delta));
    state.day = dayKeys[idx]; renderDay();
  }
  function shiftMonth(delta) {
    var idx = activeMonths.indexOf(state.month);
    if (idx < 0) idx = activeMonths.length - 1;
    idx = Math.max(0, Math.min(activeMonths.length - 1, idx + delta));
    state.month = activeMonths[idx]; renderMonthTabs(); renderMonth();
  }

  // 懒渲染：年度视图若未预渲染（如移动端网页）则由 JS 生成，日/月视图切换时再渲染
  renderYear();
  setView("year");
};
"""
