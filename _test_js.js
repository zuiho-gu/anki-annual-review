// 轻量 DOM / Canvas 桩，验证 PC 报告与同步数据网页版内嵌 JS 的逻辑
const fs = require("fs");
const path = require("path");

function makeCtx(texts) {
  const grad = { addColorStop() {} };
  return {
    createLinearGradient: () => grad,
    createRadialGradient: () => grad,
    fillRect() {}, fillText(text, x, y) { texts.push({ text: String(text), x, y }); },
    stroke() {}, fill() {},
    beginPath() {}, moveTo() {}, lineTo() {}, quadraticCurveTo() {}, closePath() {}, arc() {},
    measureText: (t) => {
      let w = 0;
      for (const ch of String(t)) w += /[\u4e00-\u9fff]/.test(ch) ? 19 : 10;
      return { width: w };
    },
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
  const els = {}, canvases = [];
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
      if (tag === "canvas") {
        const texts = [], canvas = {
          width: 0, height: 0, texts,
          getContext: () => makeCtx(texts),
          toDataURL: () => "data:image/png;base64,STUB",
        };
        canvases.push(canvas);
        return canvas;
      }
      return makeEl(tag);
    },
  };
  const windowObj = { scrollTo() {}, location: { search: "" } };
  return { els, document, windowObj, canvases };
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

function testLongDeckWrapping() {
  const file = "示例_Anki_2026年度学习总结.html";
  const html = fs.readFileSync(path.join(__dirname, file), "utf8");
  const dataText = html.match(/<script id="report-data" type="application\/json">([\s\S]*?)<\/script>/)[1];
  const i18nText = html.match(/<script id="i18n-data" type="application\/json">([\s\S]*?)<\/script>/)[1];
  const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
  const data = JSON.parse(dataText);
  const longName = "eggrolls-JLPT10k-v3.5::5-N1::核心词汇与惯用表达精解";
  data.year_summary.decks = data.year_summary.decks.slice(0, 5).map((d, i) =>
    Object.assign({}, d, { name: longName + " " + (i + 1) }));
  const env = makeEnv(JSON.stringify(data), i18nText);
  scripts.forEach((s) => new Function("window", "document", s)(env.windowObj, env.document));
  env.windowObj.annualBoot(data);
  env.windowObj.annualSetView("year");
  env.windowObj.annualSharePNG();
  const canvas = env.canvases[env.canvases.length - 1];
  if (canvas.height <= 1640) throw new Error("长名称未触发画布高度自适应: " + canvas.height);
  const overflow = canvas.texts.filter((t) => t.y > canvas.height - 5);
  if (overflow.length) throw new Error("存在超出画布高度的文字: " + JSON.stringify(overflow[0]));
  const rankTexts = canvas.texts.filter((t) => t.y >= 1180);
  const truncated = rankTexts.filter((t) => t.text.endsWith("…"));
  if (truncated.length) throw new Error("长辞书名称仍被截断: " + JSON.stringify(truncated[0]));
  const nameLines = rankTexts.filter((t) => /eggrolls|JLPT10k|N1|核心词汇/.test(t.text));
  if (nameLines.length <= 5) throw new Error("长辞书名称未正确换行: " + nameLines.length);
  console.log(`[OK] 长辞书名称换行通过：动态高度 ${canvas.height}px，${nameLines.length} 行名称无截断`);
}

testPage("示例_Anki_2026年度学习总结.html", "PC 中文报告", false, "年度总结");
testPage("示例_Anki_2026_Annual_Review_EN.html", "PC English Report", false, "Annual Summary");
testPage("示例_同步数据版_手机查看.html", "移动端中文同步数据网页", true, "年度总结");
testPage("示例_同步数据版_EN.html", "Mobile English Synced Viewer", true, "Annual Summary");
testLongDeckWrapping();
