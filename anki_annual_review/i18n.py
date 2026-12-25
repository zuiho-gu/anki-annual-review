"""中英双语支持：自动跟随 Anki 界面语言，也可在插件配置中手动指定。

配置 language（config.json）：
    "auto"（默认）跟随 Anki 界面语言；"zh" 简体中文；"en" English。
所有用户可见文案（Qt 菜单 / 弹窗 / 报告 / 分享图 / 同步数据网页）集中在此。
"""

from __future__ import annotations

import json
import os
from typing import Dict, Optional

SUPPORTED = ("zh", "en")

STRINGS: Dict[str, Dict[str, str]] = {
    "zh": {
        # 菜单与配置
        "menu.report": "年度学习总结…",
        "menu.export": "导出云端数据包（供手机查看）…",
        "menu.upload": "上传数据包到云端…",
        "menu.language": "语言 / Language…",
        "lang.auto": "跟随 Anki 语言（自动）",
        "lang.zh": "简体中文",
        "lang.en": "English",
        "lang.title": "选择显示语言",
        "lang.prompt": "插件语言：",
        "lang.changed": "语言已切换为：{lang}\n请重启 Anki 以更新菜单文案；报告窗口可直接切换。",
        "dialog.year_title": "Anki 年度学习总结",
        "dialog.year_prompt": "选择要总结的年份：",
        "dialog.this_year": "（今年）",
        "dialog.window_title": "Anki {year} 年度学习总结",
        "dialog.share": "✦ 生成分享图",
        "dialog.switch_year": "换一年",
        "dialog.switch_lang": "中 / EN",
        "dialog.export_html": "导出 HTML",
        "dialog.open_browser": "浏览器打开",
        "dialog.close": "关闭",
        "dialog.export_html_title": "导出年度总结（可传至手机浏览器查看）",
        "dialog.export_pkg_title": "导出同步数据包（供 Android / iOS 使用）",
        "dialog.save_png_title": "保存分享图",
        "dialog.no_collection": "请先打开一个牌库（Collection）。",
        "dialog.export_ok": "已导出到：\n{path}",
        "dialog.export_fail": "导出失败：{err}",
        "dialog.share_fail": "保存分享图失败：{err}",
        "dialog.share_no_data": "页面未返回有效的图片数据",
        "dialog.share_ok": "分享图已保存：\n{path}",
        "dialog.noweb": "当前 Anki 未启用内置网页视图，已在浏览器中打开报告。\n请在页面点击「生成分享图」后下载 PNG。",
        "dialog.noweb_tip": "当前 Anki 未启用内置网页视图，将使用系统浏览器打开报告。",
        "dialog.report_fail": "生成年度总结失败：{err}",
        "dialog.pkg_ok": "同步数据包已导出：\n{path}（{size} KB）\n\n用法：把本包放到你的云盘 / 静态托管，手机浏览器打开\nsync_viewer.html?data=<数据包URL>，或直接选择本文件导入。\n含手机端复习记录（先确保 Anki 已与 AnkiWeb 同步）。",
        "dialog.pkg_fail": "导出同步数据包失败：{err}",
        "dialog.upload_no_url": "尚未配置云端上传地址。\n\n在插件配置（工具 → 插件 → 配置）中填写：\n  upload_url：你的 WebDAV / 预签名 URL / 自建 API 地址\n  upload_method：PUT 或 POST（默认 PUT）\n  upload_headers：可选请求头，如 {{\"Authorization\": \"...\"}}\n  upload_filename：可选文件名模板，默认 anki_{{year}}_sync.json.gz\n  viewer_base：sync_viewer.html 的公开访问地址\n  public_data_url：数据包公开访问地址，可用 {{filename}}\n\n如暂不配置，可直接用「导出云端数据包…」手动上传文件。",
        "dialog.upload_ok": "同步数据包已上传（HTTP {status}，{filename}）。{hint}\n响应：{resp}",
        "dialog.upload_fail": "上传同步数据包失败：{err}",
        "dialog.upload_link": "\n\n手机打开链接：\n{url}",

        # 报告通用
        "brand": "ANKI · 年度回顾",
        "tab.year": "年度总览",
        "tab.day": "每日",
        "tab.month": "每月",
        "btn.share": "✦ 生成分享图",
        "btn.prev_day": "上一天",
        "btn.next_day": "下一天",
        "btn.prev_month": "上一个月",
        "btn.next_month": "下一个月",
        "btn.busiest": "🔥 最忙的一天",
        "btn.latest": "最近学习日",
        "btn.download_png": "下载 PNG",
        "btn.close": "关闭",
        "modal.share_title": "分享图",
        "modal.year_poster": "年度分享图",
        "modal.month_poster": "月度分享图",
        "modal.day_poster": "当日分享图",
        "modal.tip": "电脑端点击「下载 PNG」保存图片；手机端可长按图片保存到相册，再分享到微信 / 小红书等应用。",
        "modal.tip_mobile": "手机端可长按图片保存到相册，再分享到微信 / 小红书等应用。",
        "footer.stat": "统计口径：排除手动重排与 0 分记录；保持率 = 评分 ≥ 困难 的次数 / 有效复习次数；",
        "footer.rollover": "学习日按 Anki 的 rollover 设置（当地 {hour}:00）划分；卡片归属牌组取当前状态。",
        "footer.sync": "PC 端同步 AnkiWeb 后生成报告，可将导出的 HTML 传到 Android / iOS 手机浏览器查看并生成分享图。",
        "footer.viewer1": "统计口径：排除手动重排与 0 分记录；保持率 = 评分 ≥ 困难 的次数 / 有效复习次数。",
        "footer.viewer2": "数据来自 AnkiWeb 同步后的牌库统计包，仅含聚合数据，不含卡片正文与图片。",
        "footer.viewer3": "手机端可点击「生成分享图」后长按图片保存到相册。",
        "footer.viewer_src": "数据来源：{source} · 生成于 {time}",

        # 年度总览
        "hero.eyebrow": "ANKI · YEAR IN REVIEW",
        "hero.title": "<em>{year}</em> 年度学习总结",
        "hero.headline_empty": "{year} 年还没有留下复习记录，新的开始随时可以发生。",
        "hero.headline": "{year} 年，你用 {days} 天完成了 {reviews} 次复习，累计投入 {time}，把 {graduated} 张卡片送进了长期记忆。",
        "pill.streak": "🔥 最长连续 {n} 天",
        "pill.coverage": "📅 覆盖全年 {pct}",
        "pill.graduated": "🎓 {n} 张卡进入长期记忆",
        "pill.avg_seconds": "⏱ 平均每次 {n} 秒",
        "kpi.reviews": "总复习次数",
        "kpi.reviews_sub": "每次按下评分按钮都是一次记忆加固",
        "kpi.days": "学习天数",
        "kpi.days_sub": "占全年 {pct}，日均 {n} 次",
        "kpi.time": "学习时长",
        "kpi.time_sub": "平均每次 {n} 秒",
        "kpi.retention": "总体保持率",
        "kpi.retention_sub": "顺利 {passed} 次 · 重来 {failed} 次",
        "delta.yoy": "{pct} 同比",
        "delta.new": "新增",
        "eyebrow.heatmap": "YEARLY HEATMAP",
        "eyebrow.monthly": "MONTHLY MOMENTUM",
        "eyebrow.rating": "RATING MIX",
        "eyebrow.weekly": "WEEKLY RHYTHM",
        "eyebrow.hourly": "24H ACTIVITY",
        "eyebrow.decks": "DECK RANKING",
        "eyebrow.highlights": "HIGHLIGHTS",
        "eyebrow.badges": "ACHIEVEMENTS",
        "card.heatmap": "全年打卡热力图",
        "card.heatmap_sub": "每一格是一天，颜色越深代表当天复习越密集；点击格子直达当日日报",
        "card.monthly": "月度复习节奏",
        "card.monthly_sub": "最高产的是 {month} 月（{n} 次）；点击柱形直达该月月报",
        "card.monthly_sub_short": "最高产的是 {month} 月（{n} 次）；点击柱形直达月报",
        "card.rating": "评分按钮分布",
        "card.rating_sub": "四个按钮背后的记忆轨迹",
        "card.weekly": "一周学习节奏",
        "card.weekly_sub": "看看哪一天最投入",
        "card.hourly": "一天中的学习时段",
        "card.hourly_sub": "你最活跃的时段是 {hour}:00–{hour}:59（品红高亮）",
        "card.hourly_sub_short": "最活跃 {hour}:00",
        "card.decks": "辞书 / 牌组排行",
        "card.decks_sub": "按当前卡片所属牌组统计，共活跃 {n} 个牌组；分享图中也会展示这份排行",
        "card.decks_sub_short": "每本书背了多少张卡、排第几；分享图中也会展示",
        "card.highlights": "年度之最",
        "card.highlights_sub": "这些数字记录了 {year} 年每一个认真学习的瞬间",
        "card.badges": "年度成就",
        "card.badges_sub": "解锁 {n} 枚徽章",
        "legend.less": "少",
        "legend.more": "多",
        "donut.retention": "总体保持率",
        "ease.1": "重来 Again",
        "ease.2": "困难 Hard",
        "ease.3": "良好 Good",
        "ease.4": "简单 Easy",
        "weekday.0": "周一", "weekday.1": "周二", "weekday.2": "周三",
        "weekday.3": "周四", "weekday.4": "周五", "weekday.5": "周六", "weekday.6": "周日",
        "unit.cards": "{n} 张卡",
        "unit.times": "{n} 次",
        "unit.days": "{n} 天",
        "unit.hours": "{n} 小时",
        "heat.tip": "{date} · {n} 次复习 · {time}（点击查看日报）",
        "heat.tip_short": "{date} · {n} 次复习（点击查看日报）",
        "month.tip": "{month}月：{n} 次复习，{days} 天，{time}（点击查看月报）",
        "month.tip_short": "{month}月 · {n} 次（点击查看月报）",
        "hour.tip": "{hour}:00–{hour}:59 · {n} 次复习",
        "weekday.tip": "{day} · {n} 次复习",
        "rank.prefix": "第 {rank} 名 · {name}",
        "fallback.deck": "牌组 {did}",

        # 年度之最
        "hi.busiest": "最忙碌的一天",
        "hi.busiest_sub": "{n} 次复习 · {time}",
        "hi.longest_streak": "最长连续打卡",
        "hi.longest_streak_sub": "中间没有一天中断",
        "hi.current_streak": "当前连续打卡",
        "hi.current_streak_sub": "保持住这个节奏",
        "hi.longest_session": "最长一次专注",
        "hi.longest_session_sub": "{date} · {n} 次复习",
        "hi.new_cards": "新学卡片",
        "hi.new_cards_sub": "首次进入学习队列",
        "hi.graduated": "进入长期记忆",
        "hi.graduated_sub": "间隔突破 21 天的卡片",
        "hi.total_cards": "牌库规模",
        "hi.total_cards_sub": "当前卡片总数",
        "hi.mature_cards": "成熟卡片",
        "hi.mature_cards_sub": "当前间隔 ≥ 21 天",
        "hi.created": "今年新建卡片",
        "hi.created_sub": "卡片创建时间统计",

        # 徽章
        "badge.master.title": "万次回顾",
        "badge.master.desc": "一年按下超过一万次评分按钮",
        "badge.thousand.title": "千锤百炼",
        "badge.thousand.desc": "一年完成超过一千次复习",
        "badge.allyear.title": "全年无休",
        "badge.allyear.desc": "一年中 300 天以上都在学习",
        "badge.hundreddays.title": "百日筑基",
        "badge.hundreddays.desc": "坚持学习超过 100 天",
        "badge.streak100.title": "百日连击",
        "badge.streak100.desc": "最长连续打卡 {n} 天",
        "badge.streak30.title": "习惯养成",
        "badge.streak30.desc": "最长连续打卡 {n} 天",
        "badge.memory500.title": "记忆大师",
        "badge.memory500.desc": "本年度 {n} 张卡片进入长期记忆",
        "badge.memory100.title": "单词收割机",
        "badge.memory100.desc": "本年度 {n} 张卡片毕业",
        "badge.perfect.title": "过目不忘",
        "badge.perfect.desc": "保持率 {pct}，且复习量可观",
        "badge.steady.title": "稳扎稳打",
        "badge.steady.desc": "保持率 {pct}",
        "badge.time100.title": "时间收藏家",
        "badge.time100.desc": "累计投入超过 {n} 小时",
        "badge.time30.title": "日积月累",
        "badge.time30.desc": "累计投入 {n} 小时",
        "badge.focus.title": "深度专注",
        "badge.focus.desc": "单次连续学习超过 1 小时",
        "badge.early.title": "早起鸟",
        "badge.early.desc": "最活跃时段是 {hour}:00",
        "badge.night.title": "夜猫子",
        "badge.night.desc": "最活跃时段是 {hour}:00",
        "badge.multi.title": "博采众长",
        "badge.multi.desc": "同时经营 {n} 个牌组",
        "badge.start.title": "新的开始",
        "badge.start.desc": "完成了今年的第一次复习，一切从现在开始",

        # 每日视图
        "day.no_records": "这一天没有复习记录",
        "day.no_records_sub": "换个日期，或点击「最忙的一天」看看最投入的那天。",
        "day.kpi.reviews": "当日复习",
        "day.kpi.reviews_sub": "顺利回忆 {passed} 次 · 重来 {failed} 次",
        "day.kpi.time": "投入时长",
        "day.kpi.time_sub": "平均每次 {n} 秒",
        "day.kpi.retention": "当日保持率",
        "day.kpi.retention_sub": "评分 ≥ 困难 占比",
        "day.kpi.session": "最长专注",
        "day.kpi.session_sub": "共 {n} 段连续学习",
        "day.cal": "{month} 月学习日历",
        "day.cal_sub": "颜色越亮代表当天复习越多，点击任意一天查看详情",
        "day.rating": "当天评分分布",
        "day.rating_sub": "四个按钮勾勒出这一天的记忆轨迹",
        "day.decks": "当天牌组投入",
        "day.decks_sub": "按卡片当前所属牌组统计",
        "day.decks_empty": "这一天还没有牌组记录",
        "day.hourly": "当天时段分布",
        "day.hourly_sub": "紫色高亮为最活跃的时段",
        "day.details": "这一天的细节",
        "day.first": "首次复习",
        "day.first_sub": "当天第一次按下评分",
        "day.last": "最后复习",
        "day.last_sub": "当天最后一次按下评分",
        "day.best_hour": "最活跃时段",
        "day.best_hour_sub": "该时段复习 {n} 次",
        "day.new_cards": "新学卡片",
        "day.graduated": "毕业卡片",
        "day.graduated_sub": "间隔突破 21 天",
        "day.lapses": "复习遗忘",
        "day.lapses_sub": "旧卡片按下重来",

        # 每月视图
        "month.no_records": "{month} 月没有复习记录",
        "month.no_records_sub": "选择其他月份查看月报，或在年度总览中查看整年数据。",
        "month.kpi.reviews": "本月复习",
        "month.kpi.reviews_sub": "日均 {n} 次（按学习日）",
        "month.kpi.days": "学习天数",
        "month.kpi.days_sub": "本月共 {n} 天",
        "month.kpi.time": "投入时长",
        "month.kpi.time_sub": "平均每次 {n} 秒",
        "month.kpi.retention": "本月保持率",
        "month.kpi.retention_sub": "顺利 {passed} · 重来 {failed}",
        "month.cal": "{month} 月打卡热力图",
        "month.cal_sub": "点击任意格子查看当日详情",
        "month.rating": "本月评分分布",
        "month.rating_sub": "保持率 {pct}",
        "month.decks": "本月牌组排行",
        "month.decks_sub": "共投入 {n} 个牌组",
        "month.hourly": "本月时段分布",
        "month.top": "本月高产日 Top 3",
        "month.top_sub": "点击进入日报",
        "month.chip": "{month} 月",
        "month.label": "{year} 年 {month} 月",

        # 分享图
        "poster.tag.year": "ANNUAL REPORT",
        "poster.tag.month": "MONTHLY REPORT",
        "poster.tag.day": "DAILY REPORT",
        "poster.title.year": "{year}  年度学习总结",
        "poster.title.month": "{year} 年 {month} 月  学习月报",
        "poster.title.day": "{date}  学习日报",
        "poster.sub.year": "{year} 年，你用 {days} 天完成了 {reviews} 次复习，投入 {time}，把 {graduated} 张卡片送进了长期记忆。",
        "poster.sub.month": "这个月坚持了 {days} 天，完成 {reviews} 次复习，累计投入 {time}。",
        "poster.sub.day": "这一天完成 {reviews} 次复习，投入 {time}，保持率 {pct}。每一次按键，都是对记忆的一次加固。",
        "poster.sub.empty": "这一时段暂未留下复习记录。",
        "poster.kpi.year_reviews": "总复习次数",
        "poster.kpi.month_reviews": "本月复习",
        "poster.kpi.day_reviews": "当日复习",
        "poster.kpi.days": "学习天数",
        "poster.kpi.time": "投入时长",
        "poster.kpi.retention": "总体保持率",
        "poster.kpi.day_retention": "当日保持率",
        "poster.kpi.session": "最长专注",
        "poster.chart.year": "月度复习趋势",
        "poster.chart.year_sub": "MONTHLY MOMENTUM",
        "poster.chart.month": "本月每日打卡",
        "poster.chart.month_sub": "DAILY HEATMAP",
        "poster.chart.day": "当天时段分布",
        "poster.chart.day_sub": "24H ACTIVITY",
        "poster.rank": "辞书排行 · TOP 5",
        "poster.rank_sub": "DECK RANKING · 每本书背了多少 / 排第几",
        "poster.rank_empty": "暂无辞书 / 牌组记录",
        "poster.rank_meta": "{cards} 张卡 · {reviews} 次",
        "poster.rank_meta_short": "{reviews} 次",
        "poster.ease": "简单 {e4}   ·   良好 {e3}   ·   困难 {e2}   ·   重来 {e1}",
        "poster.foot.year": "解锁 {n} 枚成就徽章  ·  最长连续打卡 {streak} 天",
        "poster.foot.year_plain": "最长连续打卡 {streak} 天",
        "poster.foot.month": "本月高产日：{date}（{n} 次）",
        "poster.foot.day": "首次复习 {first}  ·  最后复习 {last}",
        "poster.watermark": "GENERATED WITH ANKI · 年度学习总结插件",
        "poster.file.year": "年度总结",
        "poster.file.month": "学习月报",
        "poster.file.day": "学习日报",
        "poster.file.tpl": "Anki_{suffix}_{label}分享图.png",

        # 同步数据网页
        "viewer.title": "Anki 学习总结 · 同步数据版",
        "viewer.loader.eyebrow": "ANKI · SYNCED DATA",
        "viewer.loader.title": "读取 AnkiWeb 同步数据包",
        "viewer.loader.desc": "粘贴云端数据包 URL，或选择从 PC 导出的 .json / .json.gz 文件。数据来自你自己同步后的 Anki 牌库，无需安装插件、无需电脑在线。",
        "viewer.loader.url": "https://.../anki_2026.json.gz",
        "viewer.loader.btn": "加载",
        "viewer.loader.loading": "正在读取云端同步数据包…",
        "viewer.loader.parsing": "正在解析本地数据包…",
        "viewer.loader.bad_format": "数据包格式不正确，缺少年度统计字段",
        "viewer.loader.http": "网络请求失败（HTTP {status}）",
        "viewer.loader.cors": "加载失败：{err}（请确认链接允许跨域访问 CORS）",
        "viewer.loader.file_fail": "读取文件失败",
        "viewer.loader.parse_fail": "解析失败：{err}",
        "viewer.loader.gzip_unsupported": "当前浏览器不支持 gzip 解压，请在 PC 端导出未压缩的 .json 数据包",
    },
    "en": {
        # Menu & config
        "menu.report": "Annual Review...",
        "menu.export": "Export Cloud Data Package (for Mobile)...",
        "menu.upload": "Upload Data Package to Cloud...",
        "menu.language": "Language / 语言…",
        "lang.auto": "Follow Anki language (Auto)",
        "lang.zh": "简体中文",
        "lang.en": "English",
        "lang.title": "Choose Display Language",
        "lang.prompt": "Add-on language:",
        "lang.changed": "Language set to: {lang}\nRestart Anki to update menu labels; the report dialog can switch immediately.",
        "dialog.year_title": "Anki Annual Review",
        "dialog.year_prompt": "Choose a year to summarize:",
        "dialog.this_year": " (this year)",
        "dialog.window_title": "Anki {year} Annual Review",
        "dialog.share": "✦ Share Image",
        "dialog.switch_year": "Change Year",
        "dialog.switch_lang": "中 / EN",
        "dialog.export_html": "Export HTML",
        "dialog.open_browser": "Open in Browser",
        "dialog.close": "Close",
        "dialog.export_html_title": "Export report (viewable on mobile browsers)",
        "dialog.export_pkg_title": "Export synced data package (Android / iOS)",
        "dialog.save_png_title": "Save Share Image",
        "dialog.no_collection": "Please open a collection first.",
        "dialog.export_ok": "Exported to:\n{path}",
        "dialog.export_fail": "Export failed: {err}",
        "dialog.share_fail": "Failed to save share image: {err}",
        "dialog.share_no_data": "No valid image data returned from the page",
        "dialog.share_ok": "Share image saved:\n{path}",
        "dialog.noweb": "Built-in web view is unavailable in this Anki build. The report has been opened in your browser;\nclick \"Share Image\" there to download the PNG.",
        "dialog.noweb_tip": "Built-in web view is unavailable; the report will open in your system browser.",
        "dialog.report_fail": "Failed to generate annual review: {err}",
        "dialog.pkg_ok": "Synced data package exported:\n{path} ({size} KB)\n\nUpload it to your cloud drive / static hosting and open\nsync_viewer.html?data=<URL> on your phone, or import this file directly.\nIncludes mobile reviews (sync with AnkiWeb first).",
        "dialog.pkg_fail": "Failed to export data package: {err}",
        "dialog.upload_no_url": "No cloud upload URL configured.\n\nAdd these keys in Add-on Config (Tools → Add-ons → Config):\n  upload_url: your WebDAV / presigned URL / custom API\n  upload_method: PUT or POST (default PUT)\n  upload_headers: optional headers, e.g. {{\"Authorization\": \"...\"}}\n  upload_filename: optional filename template, default anki_{{year}}_sync.json.gz\n  viewer_base: public URL of sync_viewer.html\n  public_data_url: public URL of the data package, supports {{filename}}\n\nOr use \"Export Cloud Data Package\" to upload manually.",
        "dialog.upload_ok": "Data package uploaded (HTTP {status}, {filename}).{hint}\nResponse: {resp}",
        "dialog.upload_fail": "Upload failed: {err}",
        "dialog.upload_link": "\n\nOpen on your phone:\n{url}",

        # Report common
        "brand": "ANKI · YEAR IN REVIEW",
        "tab.year": "Annual",
        "tab.day": "Daily",
        "tab.month": "Monthly",
        "btn.share": "✦ Share Image",
        "btn.prev_day": "Previous day",
        "btn.next_day": "Next day",
        "btn.prev_month": "Previous month",
        "btn.next_month": "Next month",
        "btn.busiest": "🔥 Busiest Day",
        "btn.latest": "Latest Study Day",
        "btn.download_png": "Download PNG",
        "btn.close": "Close",
        "modal.share_title": "Share Image",
        "modal.year_poster": "Annual Share Image",
        "modal.month_poster": "Monthly Share Image",
        "modal.day_poster": "Daily Share Image",
        "modal.tip": "On PC, click \"Download PNG\". On mobile, long-press the image to save it to your album and share it.",
        "modal.tip_mobile": "Long-press the image to save it to your album, then share it.",
        "footer.stat": "Counting: manual reschedules and 0-score entries excluded; retention = ratings ≥ Hard / valid reviews;",
        "footer.rollover": "Study day follows Anki's rollover setting (local {hour}:00); deck attribution reflects current card assignment.",
        "footer.sync": "Sync with AnkiWeb on PC, then export the HTML to view and share on Android / iOS browsers.",
        "footer.viewer1": "Counting: manual reschedules and 0-score entries excluded; retention = ratings ≥ Hard / valid reviews.",
        "footer.viewer2": "Data comes from your AnkiWeb-synced collection; aggregated statistics only, no card content or images.",
        "footer.viewer3": "On mobile, tap \"Share Image\" and long-press to save the PNG.",
        "footer.viewer_src": "Source: {source} · Generated at {time}",

        # Annual
        "hero.eyebrow": "ANKI · YEAR IN REVIEW",
        "hero.title": "<em>{year}</em> Annual Review",
        "hero.headline_empty": "No reviews recorded in {year}. Whenever you're ready, a new beginning awaits.",
        "hero.headline": "In {year}, you studied {days} days, completed {reviews} reviews, spent {time}, and moved {graduated} cards into long-term memory.",
        "pill.streak": "🔥 Longest streak {n} days",
        "pill.coverage": "📅 {pct} of the year",
        "pill.graduated": "🎓 {n} cards graduated",
        "pill.avg_seconds": "⏱ {n}s per review on average",
        "kpi.reviews": "Total Reviews",
        "kpi.reviews_sub": "Every tap reinforces a memory",
        "kpi.days": "Days Studied",
        "kpi.days_sub": "{pct} of the year · {n} reviews/day on average",
        "kpi.time": "Study Time",
        "kpi.time_sub": "{n}s per review on average",
        "kpi.retention": "Retention",
        "kpi.retention_sub": "{passed} passed · {failed} again",
        "delta.yoy": "{pct} vs last year",
        "delta.new": "New",
        "eyebrow.heatmap": "YEARLY HEATMAP",
        "eyebrow.monthly": "MONTHLY MOMENTUM",
        "eyebrow.rating": "RATING MIX",
        "eyebrow.weekly": "WEEKLY RHYTHM",
        "eyebrow.hourly": "24H ACTIVITY",
        "eyebrow.decks": "DECK RANKING",
        "eyebrow.highlights": "HIGHLIGHTS",
        "eyebrow.badges": "ACHIEVEMENTS",
        "card.heatmap": "Yearly Check-in Heatmap",
        "card.heatmap_sub": "Each square is a day; brighter means more reviews. Click a day for its daily report.",
        "card.monthly": "Monthly Momentum",
        "card.monthly_sub": "Best month: {month} ({n} reviews); click a bar for its monthly report",
        "card.monthly_sub_short": "Best month: {month} ({n} reviews); click a bar for details",
        "card.rating": "Rating Distribution",
        "card.rating_sub": "The four buttons behind your memory journey",
        "card.weekly": "Weekly Rhythm",
        "card.weekly_sub": "See which day of the week you study most",
        "card.hourly": "Time of Day",
        "card.hourly_sub": "Your most active hour is {hour}:00–{hour}:59 (highlighted)",
        "card.hourly_sub_short": "Peak hour {hour}:00",
        "card.decks": "Deck Ranking",
        "card.decks_sub": "By current card deck; {n} active decks. Also shown in your share image.",
        "card.decks_sub_short": "Cards learned and rank per book; also shown in your share image",
        "card.highlights": "Year Highlights",
        "card.highlights_sub": "Numbers behind every focused moment in {year}",
        "card.badges": "Achievements",
        "card.badges_sub": "{n} badges unlocked",
        "legend.less": "Less",
        "legend.more": "More",
        "donut.retention": "Retention",
        "ease.1": "Again",
        "ease.2": "Hard",
        "ease.3": "Good",
        "ease.4": "Easy",
        "weekday.0": "Mon", "weekday.1": "Tue", "weekday.2": "Wed",
        "weekday.3": "Thu", "weekday.4": "Fri", "weekday.5": "Sat", "weekday.6": "Sun",
        "unit.cards": "{n} cards",
        "unit.times": "{n} reviews",
        "unit.days": "{n} days",
        "unit.hours": "{n} hours",
        "heat.tip": "{date} · {n} reviews · {time} (click for daily report)",
        "heat.tip_short": "{date} · {n} reviews (click for daily report)",
        "month.tip": "Month {month}: {n} reviews, {days} days, {time} (click for monthly report)",
        "month.tip_short": "Month {month} · {n} reviews (click for monthly report)",
        "hour.tip": "{hour}:00–{hour}:59 · {n} reviews",
        "weekday.tip": "{day} · {n} reviews",
        "rank.prefix": "#{rank} · {name}",
        "fallback.deck": "Deck {did}",

        # Highlights
        "hi.busiest": "Busiest Day",
        "hi.busiest_sub": "{n} reviews · {time}",
        "hi.longest_streak": "Longest Streak",
        "hi.longest_streak_sub": "Not a single day missed",
        "hi.current_streak": "Current Streak",
        "hi.current_streak_sub": "Keep the momentum going",
        "hi.longest_session": "Longest Focus Session",
        "hi.longest_session_sub": "{date} · {n} reviews",
        "hi.new_cards": "New Cards Learned",
        "hi.new_cards_sub": "Entered the learning queue for the first time",
        "hi.graduated": "Cards Graduated",
        "hi.graduated_sub": "Interval passed 21 days",
        "hi.total_cards": "Collection Size",
        "hi.total_cards_sub": "Total cards currently",
        "hi.mature_cards": "Mature Cards",
        "hi.mature_cards_sub": "Current interval ≥ 21 days",
        "hi.created": "Cards Created This Year",
        "hi.created_sub": "By card creation timestamp",

        # Badges
        "badge.master.title": "Ten Thousand",
        "badge.master.desc": "Over 10,000 rating taps in one year",
        "badge.thousand.title": "Well Tempered",
        "badge.thousand.desc": "Over 1,000 reviews in one year",
        "badge.allyear.title": "All Year Round",
        "badge.allyear.desc": "Studied on 300+ days this year",
        "badge.hundreddays.title": "Hundred-Day Foundation",
        "badge.hundreddays.desc": "Studied on more than 100 days",
        "badge.streak100.title": "100-Day Streak",
        "badge.streak100.desc": "Longest streak: {n} days",
        "badge.streak30.title": "Habit Formed",
        "badge.streak30.desc": "Longest streak: {n} days",
        "badge.memory500.title": "Memory Master",
        "badge.memory500.desc": "{n} cards entered long-term memory this year",
        "badge.memory100.title": "Word Harvester",
        "badge.memory100.desc": "{n} cards graduated this year",
        "badge.perfect.title": "Photographic Memory",
        "badge.perfect.desc": "{pct} retention with a solid review volume",
        "badge.steady.title": "Steady Progress",
        "badge.steady.desc": "{pct} retention",
        "badge.time100.title": "Time Collector",
        "badge.time100.desc": "Over {n} hours invested",
        "badge.time30.title": "Little by Little",
        "badge.time30.desc": "{n} hours invested",
        "badge.focus.title": "Deep Focus",
        "badge.focus.desc": "A single focus session over 1 hour",
        "badge.early.title": "Early Bird",
        "badge.early.desc": "Most active at {hour}:00",
        "badge.night.title": "Night Owl",
        "badge.night.desc": "Most active at {hour}:00",
        "badge.multi.title": "Jack of All Decks",
        "badge.multi.desc": "{n} active decks",
        "badge.start.title": "A New Beginning",
        "badge.start.desc": "Completed your first review of the year",

        # Daily
        "day.no_records": "No reviews on this day",
        "day.no_records_sub": "Pick another date, or jump to your busiest day.",
        "day.kpi.reviews": "Day Reviews",
        "day.kpi.reviews_sub": "{passed} passed · {failed} again",
        "day.kpi.time": "Study Time",
        "day.kpi.time_sub": "{n}s per review on average",
        "day.kpi.retention": "Day Retention",
        "day.kpi.retention_sub": "Share of ratings ≥ Hard",
        "day.kpi.session": "Longest Focus",
        "day.kpi.session_sub": "{n} focus sessions",
        "day.cal": "{month} Calendar",
        "day.cal_sub": "Brighter squares mean more reviews; click any day for details",
        "day.rating": "Daily Rating Mix",
        "day.rating_sub": "The four buttons that shaped this day",
        "day.decks": "Daily Deck Activity",
        "day.decks_sub": "By current card deck",
        "day.decks_empty": "No deck records for this day",
        "day.hourly": "Hourly Activity",
        "day.hourly_sub": "Highlighted bar is your most active hour",
        "day.details": "Day Details",
        "day.first": "First Review",
        "day.first_sub": "First rating tap of the day",
        "day.last": "Last Review",
        "day.last_sub": "Last rating tap of the day",
        "day.best_hour": "Peak Hour",
        "day.best_hour_sub": "{n} reviews in this hour",
        "day.new_cards": "New Cards",
        "day.graduated": "Graduated Cards",
        "day.graduated_sub": "Interval passed 21 days",
        "day.lapses": "Lapses",
        "day.lapses_sub": "Old cards rated Again",

        # Monthly
        "month.no_records": "No reviews in {month}",
        "month.no_records_sub": "Pick another month, or see the annual overview.",
        "month.kpi.reviews": "Month Reviews",
        "month.kpi.reviews_sub": "{n} reviews/day on study days",
        "month.kpi.days": "Days Studied",
        "month.kpi.days_sub": "Out of {n} days in the month",
        "month.kpi.time": "Study Time",
        "month.kpi.time_sub": "{n}s per review on average",
        "month.kpi.retention": "Month Retention",
        "month.kpi.retention_sub": "{passed} passed · {failed} again",
        "month.cal": "{month} Check-in Heatmap",
        "month.cal_sub": "Click any square for its daily report",
        "month.rating": "Monthly Rating Mix",
        "month.rating_sub": "Retention {pct}",
        "month.decks": "Monthly Deck Ranking",
        "month.decks_sub": "{n} active decks",
        "month.hourly": "Hourly Activity",
        "month.top": "Top 3 Days",
        "month.top_sub": "Click to open daily report",
        "month.chip": "{month}",
        "month.label": "{year} · Month {month}",

        # Share poster
        "poster.tag.year": "ANNUAL REPORT",
        "poster.tag.month": "MONTHLY REPORT",
        "poster.tag.day": "DAILY REPORT",
        "poster.title.year": "{year}  Annual Review",
        "poster.title.month": "{year}  Month {month}  Monthly Report",
        "poster.title.day": "{date}  Daily Report",
        "poster.sub.year": "In {year}, you studied {days} days and completed {reviews} reviews, spending {time} and moving {graduated} cards into long-term memory.",
        "poster.sub.month": "This month you studied {days} days, completed {reviews} reviews and spent {time}.",
        "poster.sub.day": "Today you completed {reviews} reviews and spent {time} with a {pct} retention rate. Every tap strengthens your memory.",
        "poster.sub.empty": "No reviews recorded for this period.",
        "poster.kpi.year_reviews": "Total Reviews",
        "poster.kpi.month_reviews": "Month Reviews",
        "poster.kpi.day_reviews": "Day Reviews",
        "poster.kpi.days": "Days Studied",
        "poster.kpi.time": "Study Time",
        "poster.kpi.retention": "Retention",
        "poster.kpi.day_retention": "Day Retention",
        "poster.kpi.session": "Longest Focus",
        "poster.chart.year": "Monthly Momentum",
        "poster.chart.year_sub": "MONTHLY MOMENTUM",
        "poster.chart.month": "Daily Check-ins",
        "poster.chart.month_sub": "DAILY HEATMAP",
        "poster.chart.day": "24H Activity",
        "poster.chart.day_sub": "24H ACTIVITY",
        "poster.rank": "Deck Ranking · TOP 5",
        "poster.rank_sub": "DECK RANKING · CARDS LEARNED / RANK",
        "poster.rank_empty": "No deck records",
        "poster.rank_meta": "{cards} cards · {reviews} reviews",
        "poster.rank_meta_short": "{reviews} reviews",
        "poster.ease": "Easy {e4}   ·   Good {e3}   ·   Hard {e2}   ·   Again {e1}",
        "poster.foot.year": "{n} badges unlocked  ·  Longest streak {streak} days",
        "poster.foot.year_plain": "Longest streak {streak} days",
        "poster.foot.month": "Best day: {date} ({n} reviews)",
        "poster.foot.day": "First {first}  ·  Last {last}",
        "poster.watermark": "GENERATED WITH ANKI · ANNUAL REVIEW ADD-ON",
        "poster.file.year": "Annual Summary",
        "poster.file.month": "Monthly Report",
        "poster.file.day": "Daily Report",
        "poster.file.tpl": "Anki_{suffix}_{label}.png",

        # Standalone viewer
        "viewer.title": "Anki Review Summary · Synced Data",
        "viewer.loader.eyebrow": "ANKI · SYNCED DATA",
        "viewer.loader.title": "Load AnkiWeb Synced Data",
        "viewer.loader.desc": "Paste a cloud data URL, or choose a .json / .json.gz file exported from the PC add-on. Data comes from your own synced collection — no add-on or PC connection required.",
        "viewer.loader.url": "https://.../anki_2026.json.gz",
        "viewer.loader.btn": "Load",
        "viewer.loader.loading": "Loading synced data package…",
        "viewer.loader.parsing": "Parsing local data package…",
        "viewer.loader.bad_format": "Invalid data package: missing annual summary fields",
        "viewer.loader.http": "Network error (HTTP {status})",
        "viewer.loader.cors": "Load failed: {err} (confirm the URL allows CORS)",
        "viewer.loader.file_fail": "Failed to read file",
        "viewer.loader.parse_fail": "Parse failed: {err}",
        "viewer.loader.gzip_unsupported": "This browser does not support gzip decompression. Please export an uncompressed .json package.",
    },
}

# 校验中英字典键完全对齐
assert set(STRINGS["zh"]) == set(STRINGS["en"]), "i18n keys mismatch"


def _plugin_config() -> Dict[str, object]:
    try:
        from aqt import mw
        return mw.addonManager.getConfig(__package__) or {}
    except Exception:
        return {}


def _detect_anki_lang() -> str:
    """尽力探测 Anki 当前界面语言，失败时返回空串。"""
    try:
        from aqt import mw
        lang = getattr(getattr(mw, "pm", None), "lang", None)
        if lang:
            return str(lang)
    except Exception:
        pass
    try:
        import anki.lang as al
        lang = getattr(al, "current_lang", None)
        if not lang and hasattr(al, "getLang"):
            lang = al.getLang()
        if lang:
            return str(lang)
    except Exception:
        pass
    try:
        from aqt.qt import QLocale
        name = QLocale().name()
        if name:
            return str(name)
    except Exception:
        pass
    try:
        return str(os.environ.get("LANG") or "")
    except Exception:
        return ""


def normalize_lang(code: Optional[str]) -> str:
    c = (code or "").replace("-", "_").lower()
    return "zh" if c.startswith("zh") else "en"


def current_lang() -> str:
    cfg = _plugin_config()
    choice = str(cfg.get("language") or "auto").lower()
    if choice in SUPPORTED:
        return choice
    return normalize_lang(_detect_anki_lang() or "zh")


def t(key: str, **kwargs: object) -> str:
    """按当前语言取文案并替换 {placeholder}。"""
    lang = current_lang()
    text = STRINGS[lang].get(key, STRINGS["en"].get(key, key))
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, ValueError):
            return text
    return text


def dictionary(lang: Optional[str] = None) -> Dict[str, str]:
    return dict(STRINGS[normalize_lang(lang or current_lang())])


def language_choice_label(lang: str) -> str:
    if lang == "auto":
        return t("lang.auto")
    return t("lang.zh") if lang == "zh" else t("lang.en")


def set_language(choice: str) -> str:
    """写入插件配置并清空缓存，返回规范化的语言代码。"""
    from aqt import mw
    cfg = _plugin_config()
    cfg["language"] = choice
    mw.addonManager.writeConfig(__package__, cfg)
    try:
        from . import ui
        ui._HTML_CACHE.clear()
    except Exception:
        pass
    return current_lang()


def frontend_json(lang: Optional[str] = None) -> str:
    """供 HTML 内嵌的 JSON 字符串（转义 < 防止注入）。"""
    return json.dumps(dictionary(lang), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
