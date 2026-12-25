// 轻量 DOM / Canvas 桩，验证 PC 报告与同步数据网页版内嵌 JS 的逻辑
const fs = require("fs");
const path = require("path");

function makeCtx() {
  const grad = { addColorStop() {} };
  return {
    createLinearGradient: () => grad,
    createRadialGradient: () => grad,
    fillRect() {}, fillText() {}, stroke() {}, fill() {},
    beginPath() {}, moveTo() {}, lineTo() {}, quadraticCurveTo() {}, closePath() {}, arc() {},
    measureText: (t) => ({ width: String(t).length * 22 }),
  };
}
function makeEl(id) {
  return {
    id, value: "", src: "", href: "", download: "", textContent: "", innerHTML: "", disabled: false, style: {},
    classList: { toggle() {}, add() {}, remove() {} },
    addEventListener() {}, setAttribute() {}, getAttribute() { return null; },
    querySelectorAll() { return []; },
  };
}
function makeEnv(dataText, i18nText) {
  const els = {};
  const document = {
    getElementById(id) {
      if (id === "report-data") return { textContent: dataText };
      if (id === "i18n-data") return { textContent: i18nText || "{}" };
      return (els[id] = els[id] || makeEl(id));
    },
    querySelectorAll() {
      return ["year", "day", "month"].map((v) => ({
        getAttribute() { return v; }, classList: { toggle() {} }, addEventListener() {},
      }));
    },
    addEventListener() {},
    createElement(tag) {
      if (tag === "canvas") return { width: 0, height: 0, getContext: makeCtx, toDataURL: () => "data:image/png;base64,STUB" };
      return makeEl(tag);
    },
  };
  const windowObj = { scrollTo() {}, location: { search: "" } };
  return { els, document, windowObj };
}
function testPage(file, label, bootWithData, expectedFile) {
  const html = fs.readFileSync(path.join(__dirname, file), "utf8");
  const dataMatch = html.match(/<script id="report-data" type="application\/json">([\s\S]*?)<\/script>/);
  const i18nMatch = html.match(/<script id="i18n-data" type="application\/json">([\s\S]*?)<\/script>/);
  const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
  if (!dataMatch || !i18nMatch || !scripts.length) throw new Error(label + ": 未找到内嵌脚本");
  const data = JSON.parse(dataMatch[1]);
  const i18nData = JSON.parse(i18nMatch[1]);
  if (!i18nData["poster.file.tpl"] || !i18nData["day.kpi.reviews"]) {
    throw new Error(label + ": 语言包不完整");
  }
  scripts.forEach((s) => new Function(s)); // 语法检查
  const env = makeEnv(dataMatch[1], i18nMatch[1]);
  scripts.forEach((s) => new Function("window", "document", s)(env.windowObj, env.document));
  if (bootWithData) env.windowObj.annualBoot(data);
  else env.windowObj.annualBoot();

  for (const view of ["year", "day", "month"]) {
    env.windowObj.annualSetView(view);
    const png = env.windowObj.annualSharePNG();
    const name = env.windowObj.annualShareFilename();
    if (png !== "data:image/png;base64,STUB") throw new Error(label + " 分享图生成失败: " + view);
    if (!name.endsWith(".png")) throw new Error(label + " 分享图文件名异常: " + name);
    if (expectedFile && view === "year" && !name.includes(expectedFile)) {
      throw new Error(`${label} 分享图文件名语言异常: ${name} (expected ${expectedFile})`);
    }
  }
  const isEn = expectedFile && expectedFile.indexOf("Annual") >= 0;
  const dayToken = isEn ? "Day Reviews" : "当日复习";
  const monthToken = isEn ? "Month Reviews" : "本月复习";
  const yearToken = isEn ? "Annual Review" : "年度学习总结";
  if (!env.els["day-content"].innerHTML.includes(dayToken)) throw new Error(label + " 每日视图为空");
  if (!env.els["month-content"].innerHTML.includes(monthToken)) throw new Error(label + " 每月视图为空");
  if (!env.els["view-year"].innerHTML.includes(yearToken)) throw new Error(label + " 年度视图为空");
  console.log(`[OK] ${label}：三视图渲染 + 年度/每日/每月分享图生成（含辞书排行）全部通过`);
}

testPage("示例_Anki_2026年度学习总结.html", "PC 中文报告", false, "年度总结");
testPage("示例_Anki_2026_Annual_Review_EN.html", "PC English Report", false, "Annual Summary");
testPage("示例_同步数据版_手机查看.html", "移动端中文同步数据网页", true, "年度总结");
testPage("示例_同步数据版_EN.html", "Mobile English Synced Viewer", true, "Annual Summary");
