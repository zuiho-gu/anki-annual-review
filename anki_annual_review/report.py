"""把 AnnualStats 渲染为自包含、离线可用的现代 HTML 年度总结报告。

包含「年度总览 / 每日 / 每月」三个可切换视图与纯 Canvas 分享图生成；
所有图表均为内联 SVG，不依赖任何外部 CDN 或 JS 库，PC / Android / iOS 浏览器均可打开。
"""

from __future__ import annotations

import html
import json
from datetime import date, timedelta
from typing import Dict, List, Optional

from . import frontend, i18n
from .stats import AnnualStats, WEEKDAY_NAMES

EASE_COLORS = {1: "#fb7185", 2: "#fbbf24", 3: "#60a5fa", 4: "#34d399"}
HEAT_LEVELS = ("#1b2038", "#3b226e", "#6d28d9", "#a855f7", "#e879f9")


def tr(key: str, lang: Optional[str] = None, **kwargs: object) -> str:
    """按给定语言取文案（不传则跟随当前语言）。"""
    d = i18n.dictionary(lang)
    text = d.get(key, i18n.STRINGS["en"].get(key, key))
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, ValueError):
            return text
    return text


def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def fmt_num(n: float) -> str:
    return f"{int(round(n)):,}"


def fmt_duration(ms: int, lang: Optional[str] = None) -> str:
    lang = lang or i18n.current_lang()
    minutes = ms / 60_000.0
    if lang != "zh":
        if minutes < 1:
            return f"{max(0, int(round(ms / 1000.0)))}s"
        hours = int(minutes // 60)
        rem = int(round(minutes - hours * 60))
        if hours and rem:
            return f"{hours}h {rem}m"
        return f"{hours}h" if hours else f"{rem}m"
    if minutes < 1:
        return f"{max(0, int(round(ms / 1000.0)))} 秒"
    hours = int(minutes // 60)
    rem = int(round(minutes - hours * 60))
    if hours and rem:
        return f"{hours} 小时 {rem} 分"
    if hours:
        return f"{hours} 小时"
    return f"{rem} 分钟"


def fmt_delta(value: Optional[float], lang: Optional[str] = None) -> str:
    if value is None:
        return tr("delta.new", lang)
    return tr("delta.yoy", lang, pct=f"{'+' if value >= 0 else ''}{value:.0%}")


def delta_class(value: Optional[float]) -> str:
    if value is None:
        return "new"
    return "up" if value >= 0 else "down"


def _heat_level(count: int, peak: int) -> int:
    if count <= 0 or peak <= 0:
        return 0
    ratio = count / peak
    if ratio >= 0.75:
        return 4
    if ratio >= 0.45:
        return 3
    if ratio >= 0.20:
        return 2
    return 1


def heatmap_svg(m: AnnualStats, lang: Optional[str] = None) -> str:
    """全年 GitHub 风格学习热力图（可点击格子跳转到每日视图）。"""
    step = 13
    left, top = 26, 22
    start = date(m.year, 1, 1)
    end = date(m.year, 12, 31)
    grid_start = start - timedelta(days=start.weekday())
    total_days = (end - grid_start).days + 1
    cols = (total_days + 6) // 7
    width = left + cols * step + 6
    height = top + 7 * step + 6
    peak = max((b["reviews"] for b in m.daily.values()), default=0)

    parts: List[str] = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" class="clickable" role="img" aria-label="{tr("card.heatmap", lang)}">'
    ]
    for idx, wd in enumerate((0, 2, 4, 6)):
        parts.append(
            f'<text x="0" y="{top + idx * step + 9}" class="axis" font-size="9">{WEEKDAY_NAMES[wd][1]}</text>'
        )

    last_month = -1
    for offset in range(total_days):
        d = grid_start + timedelta(days=offset)
        col, row = divmod(offset, 7)
        x, y = left + col * step, top + row * step
        if d.year != m.year:
            parts.append(f'<rect x="{x}" y="{y}" width="11" height="11" rx="2.5" fill="rgba(255,255,255,.03)"/>')
            continue
        if d.month != last_month and d.day <= 7:
            last_month = d.month
            parts.append(
                f'<text x="{x}" y="{top - 7}" class="axis" font-size="9">{tr("month.chip", lang, month=d.month)}</text>'
            )
        bucket = m.daily.get(d, {"reviews": 0, "time_ms": 0})
        count = bucket["reviews"]
        level = _heat_level(count, peak)
        title = tr("heat.tip", lang, date=d.isoformat(), n=count, time=fmt_duration(bucket["time_ms"], lang))
        parts.append(
            f'<rect x="{x}" y="{y}" width="11" height="11" rx="2.5" fill="{HEAT_LEVELS[level]}" '
            f'data-goto-day="{d.isoformat()}"><title>{esc(title)}</title></rect>'
        )
    parts.append("</svg>")
    return "".join(parts)


def monthly_svg(m: AnnualStats, lang: Optional[str] = None) -> str:
    """月度复习量柱状图（点击柱子跳转到每月视图）。"""
    width, height = 760, 210
    top, bottom = 26, 178
    max_v = max((r["reviews"] for r in m.monthly), default=1) or 1
    slot = (width - 40) / 12
    bar_w = slot * 0.58
    parts = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" class="clickable" role="img" aria-label="{tr("card.monthly", lang)}">',
        '<defs><linearGradient id="mgrad" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#a855f7"/><stop offset="100%" stop-color="#4f46e5"/></linearGradient>'
        '<linearGradient id="mgradTop" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#f472b6"/><stop offset="100%" stop-color="#9333ea"/></linearGradient></defs>',
    ]
    for i in (0, 0.5, 1):
        y = bottom - (bottom - top) * i
        parts.append(
            f'<line x1="20" y1="{y:.1f}" x2="{width - 20}" y2="{y:.1f}" stroke="rgba(255,255,255,.08)" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="14" y="{y + 3:.1f}" text-anchor="end" class="axis" font-size="9">{int(max_v * i):,}</text>'
        )
    for idx, item in enumerate(m.monthly):
        x = 20 + idx * slot + (slot - bar_w) / 2
        bar_h = (bottom - top) * item["reviews"] / max_v if item["reviews"] else 0
        y = bottom - bar_h
        fill = "url(#mgradTop)" if item["month"] == m.busiest_month and item["reviews"] else "url(#mgrad)"
        title = tr("month.tip", lang, month=item["month"], n=fmt_num(item["reviews"]),
                   days=item["days"], time=fmt_duration(item["time_ms"], lang))
        parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{max(bar_h, 0):.1f}" rx="5" '
            f'fill="{fill}" data-goto-month="{item["month"]}"><title>{esc(title)}</title></rect>'
        )
        if item["reviews"]:
            parts.append(
                f'<text x="{x + bar_w / 2:.1f}" y="{y - 6:.1f}" text-anchor="middle" '
                f'class="value" font-size="10">{fmt_num(item["reviews"])}</text>'
            )
        parts.append(
            f'<text x="{x + bar_w / 2:.1f}" y="{bottom + 19}" text-anchor="middle" '
            f'class="axis" font-size="11">{tr("month.chip", lang, month=item["month"])}</text>'
        )
        parts.append(
            f'<text x="{x + bar_w / 2:.1f}" y="{bottom + 33}" text-anchor="middle" '
            f'class="axis" font-size="9">{item["time_ms"] / 3_600_000:.1f}h</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def donut_svg(m: AnnualStats, lang: Optional[str] = None) -> str:
    r, cx, cy = 64, 90, 90
    circumference = 2 * 3.141592653589793 * r
    parts = [
        f'<svg viewBox="0 0 180 180" width="180" height="180" role="img" aria-label="{tr("card.rating", lang)}">',
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="rgba(255,255,255,.09)" stroke-width="20"/>',
    ]
    offset = 0.0
    for ease in (4, 3, 2, 1):
        count = m.ease_counts.get(ease, 0)
        if not m.total_reviews or not count:
            continue
        length = circumference * count / m.total_reviews
        parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{EASE_COLORS[ease]}" '
            f'stroke-width="20" stroke-dasharray="{length:.2f} {circumference - length:.2f}" '
            f'stroke-dashoffset="{-offset:.2f}" transform="rotate(-90 {cx} {cy})">'
            f'<title>{tr("ease." + str(ease), lang)} · {tr("unit.times", lang, n=fmt_num(count))}</title></circle>'
        )
        offset += length
    parts.append(
        f'<text x="{cx}" y="{cy - 2}" text-anchor="middle" class="donut-num" font-size="26">{m.retention:.0%}</text>'
    )
    parts.append(
        f'<text x="{cx}" y="{cy + 18}" text-anchor="middle" class="axis" font-size="11">{tr("donut.retention", lang)}</text>'
    )
    parts.append("</svg>")
    return "".join(parts)


def hourly_svg(m: AnnualStats, lang: Optional[str] = None) -> str:
    width, height = 760, 150
    top, bottom = 16, 118
    max_v = max(m.hourly, default=1) or 1
    slot = (width - 32) / 24
    bar_w = slot * 0.68
    parts = [f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="{tr("card.hourly", lang)}">']
    for h, count in enumerate(m.hourly):
        x = 16 + h * slot + (slot - bar_w) / 2
        bar_h = (bottom - top) * count / max_v if count else 0
        fill = "#e879f9" if h == m.best_hour and count else "#7c3aed"
        parts.append(
            f'<rect x="{x:.1f}" y="{bottom - bar_h:.1f}" width="{bar_w:.1f}" height="{max(bar_h, 0):.1f}" '
            f'rx="3" fill="{fill}"><title>{tr("hour.tip", lang, hour=h, n=count)}</title></rect>'
        )
        if h % 3 == 0:
            parts.append(
                f'<text x="{x + bar_w / 2:.1f}" y="{bottom + 17}" text-anchor="middle" class="axis" font-size="10">{h}{"时" if lang == "zh" else "h"}</text>'
            )
    parts.append("</svg>")
    return "".join(parts)


def weekday_svg(m: AnnualStats, lang: Optional[str] = None) -> str:
    width, height = 340, 155
    top, bottom = 16, 122
    max_v = max(m.weekday, default=1) or 1
    slot = (width - 24) / 7
    bar_w = slot * 0.56
    parts = [f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="{tr("card.weekly", lang)}">']
    for i, count in enumerate(m.weekday):
        x = 12 + i * slot + (slot - bar_w) / 2
        bar_h = (bottom - top) * count / max_v if count else 0
        parts.append(
            f'<rect x="{x:.1f}" y="{bottom - bar_h:.1f}" width="{bar_w:.1f}" height="{max(bar_h, 0):.1f}" '
            f'rx="4" fill="#8b5cf6"><title>{tr("weekday.tip", lang, day=tr("weekday." + str(i), lang), n=count)}</title></rect>'
        )
        parts.append(
            f'<text x="{x + bar_w / 2:.1f}" y="{bottom + 18}" text-anchor="middle" class="axis" font-size="10">{tr("weekday." + str(i), lang)}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def headline(m: AnnualStats, lang: Optional[str] = None) -> str:
    if m.total_reviews == 0:
        return tr("hero.headline_empty", lang, year=m.year)
    return tr(
        "hero.headline", lang, year=m.year, days=fmt_num(m.days_studied),
        reviews=fmt_num(m.total_reviews), time=fmt_duration(m.total_time_ms, lang),
        graduated=fmt_num(m.graduated_cards),
    )


def _year_view(m: AnnualStats, yoy: Dict[str, Optional[float]], lang: Optional[str] = None) -> str:
    """年度总览视图（静态 HTML，无 JS 时也可完整阅读）。"""
    lang = lang or i18n.current_lang()
    zh = lang == "zh"
    pills = [
        tr("pill.streak", lang, n=m.longest_streak),
        tr("pill.coverage", lang, pct=f"{m.coverage:.1%}"),
        tr("pill.graduated", lang, n=fmt_num(m.graduated_cards)),
        tr("pill.avg_seconds", lang, n=f"{m.avg_seconds_per_review:.1f}"),
    ]
    hero = (
        '<section class="hero">'
        f'<div class="hero-mark">{m.year}</div>'
        f'<div class="eyebrow">{tr("hero.eyebrow", lang)}</div>'
        f'<h1>{tr("hero.title", lang, year=m.year)}</h1>'
        f'<p>{esc(headline(m, lang))}</p>'
        '<div class="pills">' + "".join(f'<span class="pill">{esc(p)}</span>' for p in pills) + "</div>"
        "</section>"
    )

    kpis = [
        (tr("kpi.reviews", lang), fmt_num(m.total_reviews), "次" if zh else "",
         yoy.get("reviews"), tr("kpi.reviews_sub", lang), "linear-gradient(90deg,#8b5cf6,#ec4899)"),
        (tr("kpi.days", lang), fmt_num(m.days_studied), "天" if zh else "",
         yoy.get("days"), tr("kpi.days_sub", lang, pct=f"{m.coverage:.1%}", n=fmt_num(m.avg_reviews_per_day)),
         "linear-gradient(90deg,#ec4899,#fb7185)"),
        (tr("kpi.time", lang), f"{m.total_hours:.1f}", "小时" if zh else "h",
         yoy.get("time_ms"), tr("kpi.time_sub", lang, n=f"{m.avg_seconds_per_review:.1f}"),
         "linear-gradient(90deg,#22d3ee,#8b5cf6)"),
        (tr("kpi.retention", lang), f"{m.retention:.1%}", "", None,
         tr("kpi.retention_sub", lang, passed=fmt_num(m.passed), failed=fmt_num(m.failed)),
         "linear-gradient(90deg,#34d399,#22d3ee)"),
    ]
    kpi_html = '<div class="kpi-grid">' + "".join(
        f'<div class="kpi" style="--accent:{accent}">'
        f'<div class="kpi-label">{esc(label)}'
        + (f'<span class="{delta_class(delta)}">{fmt_delta(delta, lang)}</span>' if delta is not None else "")
        + "</div>"
        f'<div class="kpi-value">{esc(value)}'
        + (f'<span class="kpi-unit">{esc(unit)}</span>' if unit else "")
        + f'</div><div class="kpi-sub">{esc(sub)}</div></div>'
        for label, value, unit, delta, sub, accent in kpis
    ) + "</div>"

    legend = "".join(f'<i style="background:{c}"></i>' for c in HEAT_LEVELS)
    cards: List[str] = [
        '<section class="card"><div class="card-head"><div>'
        f'<div class="card-eyebrow">{tr("eyebrow.heatmap", lang)}</div>'
        f'<h2>{tr("card.heatmap", lang)}</h2><p>{tr("card.heatmap_sub", lang)}</p>'
        f'</div><div class="legend">{tr("legend.less", lang)} {legend} {tr("legend.more", lang)}</div></div>'
        f'{heatmap_svg(m, lang)}</section>',
        '<section class="card"><div class="card-head"><div>'
        f'<div class="card-eyebrow">{tr("eyebrow.monthly", lang)}</div>'
        f'<h2>{tr("card.monthly", lang)}</h2>'
        f'<p>{tr("card.monthly_sub", lang, month=m.busiest_month, n=fmt_num(m.busiest_month_reviews))}</p>'
        f'</div></div>{monthly_svg(m, lang)}</section>',
    ]

    ease_rows = "".join(
        f'<div class="bar-row"><span class="dot" style="background:{EASE_COLORS[ease]}"></span>'
        f'<span class="bar-name">{tr("ease." + str(ease), lang)}</span>'
        f'<div class="bar-track"><div class="bar-fill" style="width:{(m.ease_counts.get(ease, 0) / m.total_reviews * 100 if m.total_reviews else 0):.1f}%;background:{EASE_COLORS[ease]}"></div></div>'
        f'<span class="bar-val">{fmt_num(m.ease_counts.get(ease, 0))} · {(m.ease_counts.get(ease, 0) / m.total_reviews if m.total_reviews else 0):.1%}</span></div>'
        for ease in (4, 3, 2, 1)
    )
    cards.append(
        '<section class="card-grid">'
        '<div class="card"><div class="card-head"><div>'
        f'<div class="card-eyebrow">{tr("eyebrow.rating", lang)}</div>'
        f'<h2>{tr("card.rating", lang)}</h2><p>{tr("card.rating_sub", lang)}</p></div></div>'
        f'<div class="donut-wrap">{donut_svg(m, lang)}<div class="ease-bars">{ease_rows}</div></div></div>'
        '<div class="card"><div class="card-head"><div>'
        f'<div class="card-eyebrow">{tr("eyebrow.weekly", lang)}</div>'
        f'<h2>{tr("card.weekly", lang)}</h2><p>{tr("card.weekly_sub", lang)}</p></div></div>'
        f'{weekday_svg(m, lang)}</div>'
        '</section>'
    )
    cards.append(
        '<section class="card"><div class="card-head"><div>'
        f'<div class="card-eyebrow">{tr("eyebrow.hourly", lang)}</div>'
        f'<h2>{tr("card.hourly", lang)}</h2>'
        f'<p>{tr("card.hourly_sub", lang, hour=m.best_hour)}</p>'
        f'</div></div>{hourly_svg(m, lang)}</section>'
    )

    if m.deck_stats:
        max_reviews = max(int(d["reviews"]) for d in m.deck_stats)
        deck_rows = "".join(
            f'<div class="deck-row"><span class="rank">{idx}</span>'
            f'<div class="deck-main"><div class="deck-top"><span class="deck-name">'
            f'{esc(tr("rank.prefix", lang, rank=idx, name=d["name"]))}</span>'
            f'<span class="deck-meta">'
            + (f'{tr("unit.cards", lang, n=fmt_num(int(d["cards"])))} · ' if d.get("cards") is not None else "")
            + f'{tr("unit.times", lang, n=fmt_num(int(d["reviews"])))} · {fmt_duration(int(d["time_ms"]), lang)} · '
            + f'{tr("donut.retention", lang)} {d["retention"]:.0%}</span></div>'
            f'<div class="deck-track"><div class="deck-fill" style="width:{int(d["reviews"]) / max_reviews * 100:.1f}%"></div></div></div></div>'
            for idx, d in enumerate(m.deck_stats[:8], 1)
        )
        cards.append(
            '<section class="card"><div class="card-head"><div>'
            f'<div class="card-eyebrow">{tr("eyebrow.decks", lang)}</div>'
            f'<h2>{tr("card.decks", lang)}</h2>'
            f'<p>{tr("card.decks_sub", lang, n=m.active_decks)}</p>'
            f'</div></div><div class="deck-list">{deck_rows}</div></section>'
        )

    highlights = []
    if m.busiest_day:
        d, cnt, t = m.busiest_day
        highlights.append(("📈", tr("hi.busiest", lang), d.isoformat(),
                           tr("hi.busiest_sub", lang, n=fmt_num(cnt), time=fmt_duration(t, lang))))
    highlights.append(("🔥", tr("hi.longest_streak", lang),
                       tr("unit.days", lang, n=m.longest_streak), tr("hi.longest_streak_sub", lang)))
    highlights.append(("🎯", tr("hi.current_streak", lang),
                       tr("unit.days", lang, n=m.current_streak), tr("hi.current_streak_sub", lang)))
    if m.longest_session:
        s = m.longest_session
        highlights.append(("⏱️", tr("hi.longest_session", lang),
                           fmt_duration(int(s["duration_ms"]), lang),
                           tr("hi.longest_session_sub", lang, date=s["date"].isoformat(), n=fmt_num(int(s["reviews"])))))
    highlights.append(("🃏", tr("hi.new_cards", lang), fmt_num(m.new_learned_cards), tr("hi.new_cards_sub", lang)))
    highlights.append(("🎓", tr("hi.graduated", lang), fmt_num(m.graduated_cards), tr("hi.graduated_sub", lang)))
    if "total_cards" in m.card_stats:
        highlights.append(("🗂️", tr("hi.total_cards", lang), fmt_num(m.card_stats["total_cards"]), tr("hi.total_cards_sub", lang)))
    if "mature_cards" in m.card_stats:
        highlights.append(("🧠", tr("hi.mature_cards", lang), fmt_num(m.card_stats["mature_cards"]), tr("hi.mature_cards_sub", lang)))
    if "created_this_year" in m.card_stats:
        highlights.append(("✍️", tr("hi.created", lang), fmt_num(m.card_stats["created_this_year"]), tr("hi.created_sub", lang)))
    hi_html = "".join(
        f'<div class="hi"><div class="hi-icon">{icon}</div><div class="hi-label">{esc(label)}</div>'
        f'<div class="hi-val">{esc(val)}</div><div class="hi-sub">{esc(sub)}</div></div>'
        for icon, label, val, sub in highlights
    )
    cards.append(
        '<section class="card"><div class="card-head"><div>'
        f'<div class="card-eyebrow">{tr("eyebrow.highlights", lang)}</div>'
        f'<h2>{tr("card.highlights", lang)}</h2><p>{tr("card.highlights_sub", lang, year=m.year)}</p></div>'
        f'</div><div class="hi-grid">{hi_html}</div></section>'
    )

    if m.badges:
        badge_html = "".join(
            f'<div class="badge"><span class="badge-icon">{b["icon"]}</span>'
            f'<div><div class="badge-title">{esc(tr(str(b["code"]) + ".title", lang, **(b.get("params") or {})))}</div>'
            f'<div class="badge-desc">{esc(tr(str(b["code"]) + ".desc", lang, **(b.get("params") or {})))}</div></div></div>'
            for b in m.badges
        )
        cards.append(
            '<section class="card"><div class="card-head"><div>'
            f'<div class="card-eyebrow">{tr("eyebrow.badges", lang)}</div>'
            f'<h2>{tr("card.badges", lang)}</h2><p>{tr("card.badges_sub", lang, n=len(m.badges))}</p></div></div>'
            f'<div class="badge-grid">{badge_html}</div></section>'
        )

    return hero + kpi_html + "".join(cards)


def build_payload(
    m: AnnualStats,
    yoy: Optional[Dict[str, Optional[float]]] = None,
    share_config: Optional[Dict[str, object]] = None,
    lang: Optional[str] = None,
) -> Dict[str, object]:
    """构造与前端 / 云端数据包完全同构的 payload。"""
    yoy = yoy or {}
    share_config = share_config or {}
    lang = lang or i18n.current_lang()
    default_day = m.busiest_day[0].isoformat() if m.busiest_day else ""
    return {
        "year": m.year,
        "lang": lang,
        "rollover_hour": m.rollover_hour,
        "headline": headline(m, lang),
        "default_day": default_day,
        "default_month": m.busiest_month,
        "daily": {d.isoformat(): v for d, v in m.daily_detail.items()},
        "monthly": {str(k): v for k, v in m.monthly_detail.items()},
        "year_summary": {
            "reviews": m.total_reviews,
            "days": m.days_studied,
            "time_ms": m.total_time_ms,
            "retention": m.retention,
            "passed": m.passed,
            "failed": m.failed,
            "lapses": m.lapses,
            "streak": m.longest_streak,
            "current_streak": m.current_streak,
            "coverage": m.coverage,
            "avg_reviews": m.avg_reviews_per_day,
            "avg_seconds": m.avg_seconds_per_review,
            "graduated": m.graduated_cards,
            "new_cards": m.new_learned_cards,
            "active_decks": m.active_decks,
            "busiest_day_reviews": m.busiest_day[1] if m.busiest_day else 0,
            "busiest_day_time_ms": m.busiest_day[2] if m.busiest_day else 0,
            "longest_session_ms": int(m.longest_session["duration_ms"]) if m.longest_session else 0,
            "longest_session_date": m.longest_session["date"].isoformat() if m.longest_session else "",
            "longest_session_reviews": int(m.longest_session["reviews"]) if m.longest_session else 0,
            "ease": m.ease_counts,
            "hourly": m.hourly,
            "weekday": m.weekday,
            "monthly_counts": [r["reviews"] for r in m.monthly],
            "busiest_month": m.busiest_month,
            "busiest_month_reviews": m.busiest_month_reviews,
            "busiest_day": default_day,
            "best_hour": m.best_hour,
            "badges": m.badges,
            "decks": [
                {
                    "name": d["name"],
                    "reviews": int(d["reviews"]),
                    "time_ms": int(d["time_ms"]),
                    "cards": int(d["cards"]) if d.get("cards") is not None else 0,
                    "retention": float(d["retention"]),
                }
                for d in m.deck_stats
            ],
        },
        "yoy": yoy,
        "card_stats": m.card_stats,
        "share_config": {
            "aliases": share_config.get("share_deck_aliases") or {},
            "only": share_config.get("share_deck_only") or [],
        },
    }


def render_html(
    m: AnnualStats,
    yoy: Optional[Dict[str, Optional[float]]] = None,
    share_config: Optional[Dict[str, object]] = None,
    lang: Optional[str] = None,
) -> str:
    """生成完整自包含 HTML 文档（年度 + 每日 + 每月 + 分享图）。"""
    yoy = yoy or {}
    lang = lang or i18n.current_lang()
    payload = build_payload(m, yoy, share_config, lang)
    payload_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")

    year_view = _year_view(m, yoy, lang)
    template = """<!DOCTYPE html>
<html lang="__HTML_LANG__">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#080b18">
<title>__TITLE__</title>
<style>__CSS__</style>
</head>
<body>
<div class="wrap">
  <header class="topbar">
    <div class="brand">__BRAND__</div>
    <nav class="segmented" role="tablist" aria-label="__TAB_YEAR__ / __TAB_DAY__ / __TAB_MONTH__">
      <button type="button" data-view="year" class="active">__TAB_YEAR__</button>
      <button type="button" data-view="day">__TAB_DAY__</button>
      <button type="button" data-view="month">__TAB_MONTH__</button>
    </nav>
    <button type="button" id="btn-share" class="btn btn-primary">__BTN_SHARE__</button>
  </header>

  <div id="view-year" class="view active">__YEAR_VIEW__</div>

  <div id="view-day" class="view">
    <div class="toolbar">
      <div class="date-nav">
        <button type="button" id="btn-day-prev" class="icon-btn" aria-label="__BTN_PREV_DAY__">‹</button>
        <strong id="day-date"></strong>
        <button type="button" id="btn-day-next" class="icon-btn" aria-label="__BTN_NEXT_DAY__">›</button>
        <input type="date" id="day-input" aria-label="__BTN_NEXT_DAY__">
      </div>
      <div class="quick-actions">
        <button type="button" id="btn-day-busiest" class="btn btn-sm">__BTN_BUSIEST__</button>
        <button type="button" id="btn-day-latest" class="btn btn-sm">__BTN_LATEST__</button>
      </div>
    </div>
    <div id="day-content"></div>
  </div>

  <div id="view-month" class="view">
    <div class="toolbar">
      <div class="date-nav">
        <button type="button" id="btn-month-prev" class="icon-btn" aria-label="__BTN_PREV_MONTH__">‹</button>
        <strong id="month-label"></strong>
        <button type="button" id="btn-month-next" class="icon-btn" aria-label="__BTN_NEXT_MONTH__">›</button>
      </div>
    </div>
    <div class="month-tabs" id="month-tabs"></div>
    <div id="month-content" style="margin-top:16px"></div>
  </div>

  <div class="foot">
    __FOOTER_STAT__<br>
    __FOOTER_ROLLOVER__<br>
    __FOOTER_SYNC__
  </div>
</div>

<div id="share-modal" class="modal-mask" role="dialog" aria-modal="true" aria-label="__MODAL_TITLE__">
  <div class="modal">
    <div class="modal-head"><strong id="poster-title">__MODAL_TITLE__</strong>
      <button type="button" id="btn-close-modal" class="icon-btn" aria-label="__BTN_CLOSE__">×</button></div>
    <img id="poster-img" class="poster-img" alt="Anki">
    <div class="modal-actions">
      <a id="poster-download" class="btn btn-primary" download>__BTN_DOWNLOAD__</a>
      <button type="button" class="btn" onclick="document.getElementById('share-modal').classList.remove('show')">__BTN_CLOSE__</button>
    </div>
    <p>__MODAL_TIP__</p>
  </div>
</div>

<script id="i18n-data" type="application/json">__I18N_JSON__</script>
<script id="report-data" type="application/json">__PAYLOAD__</script>
<script>__JS__</script>
<script>window.annualBoot();</script>
</body>
</html>"""
    replacements = {
        "__HTML_LANG__": "zh-CN" if lang == "zh" else "en",
        "__TITLE__": esc(tr("dialog.window_title", lang, year=m.year)),
        "__BRAND__": "ANKI <span>· " + esc("年度回顾" if lang == "zh" else "Year in Review") + "</span>",
        "__TAB_YEAR__": esc(tr("tab.year", lang)),
        "__TAB_DAY__": esc(tr("tab.day", lang)),
        "__TAB_MONTH__": esc(tr("tab.month", lang)),
        "__BTN_SHARE__": esc(tr("btn.share", lang)),
        "__BTN_PREV_DAY__": esc(tr("btn.prev_day", lang)),
        "__BTN_NEXT_DAY__": esc(tr("btn.next_day", lang)),
        "__BTN_BUSIEST__": esc(tr("btn.busiest", lang)),
        "__BTN_LATEST__": esc(tr("btn.latest", lang)),
        "__BTN_PREV_MONTH__": esc(tr("btn.prev_month", lang)),
        "__BTN_NEXT_MONTH__": esc(tr("btn.next_month", lang)),
        "__FOOTER_STAT__": esc(tr("footer.stat", lang)),
        "__FOOTER_ROLLOVER__": esc(tr("footer.rollover", lang, hour=m.rollover_hour)),
        "__FOOTER_SYNC__": esc(tr("footer.sync", lang)),
        "__MODAL_TITLE__": esc(tr("modal.share_title", lang)),
        "__BTN_CLOSE__": esc(tr("btn.close", lang)),
        "__BTN_DOWNLOAD__": esc(tr("btn.download_png", lang)),
        "__MODAL_TIP__": esc(tr("modal.tip", lang)),
        "__I18N_JSON__": i18n.frontend_json(lang),
        "__CSS__": frontend.PAGE_CSS,
        "__YEAR_VIEW__": year_view,
        "__PAYLOAD__": payload_json,
        "__JS__": frontend.PAGE_JS,
    }
    for key, value in replacements.items():
        template = template.replace(key, value)
    return template


VIEWER_CSS = r"""
.data-source { text-align:center; font-size:11px; color:var(--faint); margin:0 0 12px; }
.loader { position:fixed; inset:0; z-index:60; display:flex; align-items:center; justify-content:center;
  padding:20px; background:rgba(8,11,24,.88); backdrop-filter:blur(12px); }
.loader-card { width:min(560px,100%); border-radius:24px; padding:30px 28px;
  background:linear-gradient(145deg,rgba(76,29,149,.35),rgba(18,22,43,.95));
  border:1px solid rgba(255,255,255,.14); box-shadow:0 24px 60px rgba(0,0,0,.45); }
.loader-card h2 { margin:12px 0 8px; font-size:24px; }
.loader-card p { margin:0 0 18px; font-size:13px; color:var(--muted); line-height:1.7; }
.loader-row { display:flex; gap:8px; margin-bottom:12px; flex-wrap:wrap; }
.loader-row input[type="url"] { flex:1; min-width:200px; }
.loader-row input { background:rgba(255,255,255,.08); border:1px solid var(--line);
  color:var(--text); border-radius:12px; padding:10px 12px; font-family:inherit; font-size:13px; }
.loader-row input[type="file"] { width:100%; cursor:pointer; }
.loader-status { font-size:12px; color:#fda4af; min-height:18px; margin-top:6px; }
.loader-status.ok { color:#6ee7b7; }
"""


VIEWER_JS = r"""
(function () {
  var tr = window.tr;
  var statusEl = document.getElementById("loader-status");
  function setStatus(msg, ok) {
    statusEl.textContent = msg || "";
    statusEl.className = "loader-status" + (ok ? " ok" : "");
  }
  async function parseGzip(buf) {
    if (typeof DecompressionStream === "undefined") {
      throw new Error(tr("viewer.loader.gzip_unsupported"));
    }
    var stream = new Blob([buf]).stream().pipeThrough(new DecompressionStream("gzip"));
    return await new Response(stream).text();
  }
  function applyData(text) {
    var data = JSON.parse(text);
    if (!data || !data.year || !data.year_summary) throw new Error(tr("viewer.loader.bad_format"));
    window.annualBoot(data);
    document.getElementById("data-loader").style.display = "none";
    document.getElementById("data-source").textContent = tr("footer.viewer_src", {
      source: data.source || "AnkiWeb", time: data.generated_at || "—"
    });
  }
  async function loadDataUrl(url) {
    try {
      setStatus(tr("viewer.loader.loading"));
      var resp = await fetch(url, { cache: "no-store" });
      if (!resp.ok) throw new Error(tr("viewer.loader.http", { status: resp.status }));
      var text = /\.gz(\?|$)/i.test(url) || (resp.headers.get("content-encoding") || "").toLowerCase() === "gzip"
        ? await parseGzip(await resp.arrayBuffer()) : await resp.text();
      applyData(text);
    } catch (e) { setStatus(tr("viewer.loader.cors", { err: e.message })); }
  }
  function loadLocalFile(file) {
    if (!file) return;
    setStatus(tr("viewer.loader.parsing"));
    var reader = new FileReader();
    reader.onload = async function () {
      try {
        var buf = reader.result, bytes = new Uint8Array(buf);
        var text = (bytes[0] === 0x1f && bytes[1] === 0x8b)
          ? await parseGzip(buf) : new TextDecoder().decode(buf);
        applyData(text);
      } catch (e) { setStatus(tr("viewer.loader.parse_fail", { err: e.message })); }
    };
    reader.onerror = function () { setStatus(tr("viewer.loader.file_fail")); };
    reader.readAsArrayBuffer(file);
  }
  document.getElementById("btn-load-url").addEventListener("click", function () {
    var u = document.getElementById("data-url").value.trim();
    if (u) loadDataUrl(u);
  });
  document.getElementById("data-file").addEventListener("change", function (e) {
    loadLocalFile(e.target.files && e.target.files[0]);
  });
  var params = new URLSearchParams(window.location.search);
  var autoUrl = params.get("data");
  if (autoUrl) {
    document.getElementById("data-url").value = autoUrl;
    loadDataUrl(autoUrl);
  }
})();
"""


def render_viewer_html(lang: Optional[str] = None) -> str:
    """生成 Android / iOS 浏览器可独立打开的同步数据网页版（支持中英切换）。"""
    lang = lang or i18n.current_lang()
    template = """<!DOCTYPE html>
<html lang="__HTML_LANG__">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#080b18">
<title>__TITLE__</title>
<style>__CSS__</style>
<style>__VIEWER_CSS__</style>
</head>
<body>
<div class="wrap">
  <header class="topbar">
    <div class="brand">__BRAND__</div>
    <nav class="segmented" role="tablist" aria-label="__TAB_YEAR__ / __TAB_DAY__ / __TAB_MONTH__">
      <button type="button" data-view="year" class="active">__TAB_YEAR__</button>
      <button type="button" data-view="day">__TAB_DAY__</button>
      <button type="button" data-view="month">__TAB_MONTH__</button>
    </nav>
    <button type="button" id="btn-viewer-lang" class="btn btn-sm">__SWITCH_LANG__</button>
    <button type="button" id="btn-share" class="btn btn-primary">__BTN_SHARE__</button>
  </header>
  <div id="data-source" class="data-source"></div>
  <div id="view-year" class="view active"></div>
  <div id="view-day" class="view">
    <div class="toolbar">
      <div class="date-nav">
        <button type="button" id="btn-day-prev" class="icon-btn" aria-label="__BTN_PREV_DAY__">‹</button>
        <strong id="day-date"></strong>
        <button type="button" id="btn-day-next" class="icon-btn" aria-label="__BTN_NEXT_DAY__">›</button>
        <input type="date" id="day-input" aria-label="__BTN_NEXT_DAY__">
      </div>
      <div class="quick-actions">
        <button type="button" id="btn-day-busiest" class="btn btn-sm">__BTN_BUSIEST__</button>
        <button type="button" id="btn-day-latest" class="btn btn-sm">__BTN_LATEST__</button>
      </div>
    </div>
    <div id="day-content"></div>
  </div>
  <div id="view-month" class="view">
    <div class="toolbar">
      <div class="date-nav">
        <button type="button" id="btn-month-prev" class="icon-btn" aria-label="__BTN_PREV_MONTH__">‹</button>
        <strong id="month-label"></strong>
        <button type="button" id="btn-month-next" class="icon-btn" aria-label="__BTN_NEXT_MONTH__">›</button>
      </div>
    </div>
    <div class="month-tabs" id="month-tabs"></div>
    <div id="month-content" style="margin-top:16px"></div>
  </div>
  <div class="foot">
    __FOOTER_VIEWER1__<br>
    __FOOTER_VIEWER2__<br>
    __FOOTER_VIEWER3__
  </div>
</div>

<div id="data-loader" class="loader">
  <div class="loader-card">
    <div class="eyebrow">__LOADER_EYEBROW__</div>
    <h2>__LOADER_TITLE__</h2>
    <p>__LOADER_DESC__</p>
    <div class="loader-row">
      <input id="data-url" type="url" placeholder="__LOADER_URL__">
      <button type="button" id="btn-load-url" class="btn btn-primary">__LOADER_BTN__</button>
    </div>
    <div class="loader-row"><input id="data-file" type="file" accept=".json,.gz,application/json,application/gzip"></div>
    <div id="loader-status" class="loader-status"></div>
  </div>
</div>

<div id="share-modal" class="modal-mask" role="dialog" aria-modal="true" aria-label="__MODAL_TITLE__">
  <div class="modal">
    <div class="modal-head"><strong id="poster-title">__MODAL_TITLE__</strong>
      <button type="button" id="btn-close-modal" class="icon-btn" aria-label="__BTN_CLOSE__">×</button></div>
    <img id="poster-img" class="poster-img" alt="Anki">
    <div class="modal-actions">
      <a id="poster-download" class="btn btn-primary" download>__BTN_DOWNLOAD__</a>
      <button type="button" class="btn" onclick="document.getElementById('share-modal').classList.remove('show')">__BTN_CLOSE__</button>
    </div>
    <p>__MODAL_TIP_MOBILE__</p>
  </div>
</div>

<script id="i18n-data" type="application/json">__I18N_JSON__</script>
<script id="report-data" type="application/json">{}</script>
<script>__JS__</script>
<script>__VIEWER_JS__</script>
<script>document.getElementById("btn-viewer-lang").addEventListener("click", function () {
  var p = new URLSearchParams(window.location.search);
  p.set("lang", "__OTHER_LANG__");
  window.location.search = p.toString();
});</script>
</body>
</html>"""
    replacements = {
        "__HTML_LANG__": "zh-CN" if lang == "zh" else "en",
        "__TITLE__": esc(tr("viewer.title", lang)),
        "__BRAND__": "ANKI <span>· " + esc("年度回顾" if lang == "zh" else "Year in Review") + "</span>",
        "__TAB_YEAR__": esc(tr("tab.year", lang)),
        "__TAB_DAY__": esc(tr("tab.day", lang)),
        "__TAB_MONTH__": esc(tr("tab.month", lang)),
        "__BTN_SHARE__": esc(tr("btn.share", lang)),
        "__SWITCH_LANG__": "EN" if lang == "zh" else "中文",
        "__OTHER_LANG__": "en" if lang == "zh" else "zh",
        "__BTN_PREV_DAY__": esc(tr("btn.prev_day", lang)),
        "__BTN_NEXT_DAY__": esc(tr("btn.next_day", lang)),
        "__BTN_BUSIEST__": esc(tr("btn.busiest", lang)),
        "__BTN_LATEST__": esc(tr("btn.latest", lang)),
        "__BTN_PREV_MONTH__": esc(tr("btn.prev_month", lang)),
        "__BTN_NEXT_MONTH__": esc(tr("btn.next_month", lang)),
        "__FOOTER_VIEWER1__": esc(tr("footer.viewer1", lang)),
        "__FOOTER_VIEWER2__": esc(tr("footer.viewer2", lang)),
        "__FOOTER_VIEWER3__": esc(tr("footer.viewer3", lang)),
        "__LOADER_EYEBROW__": esc(tr("viewer.loader.eyebrow", lang)),
        "__LOADER_TITLE__": esc(tr("viewer.loader.title", lang)),
        "__LOADER_DESC__": esc(tr("viewer.loader.desc", lang)),
        "__LOADER_URL__": esc(tr("viewer.loader.url", lang)),
        "__LOADER_BTN__": esc(tr("viewer.loader.btn", lang)),
        "__MODAL_TITLE__": esc(tr("modal.share_title", lang)),
        "__BTN_CLOSE__": esc(tr("btn.close", lang)),
        "__BTN_DOWNLOAD__": esc(tr("btn.download_png", lang)),
        "__MODAL_TIP_MOBILE__": esc(tr("modal.tip_mobile", lang)),
        "__I18N_JSON__": i18n.frontend_json(lang),
        "__CSS__": frontend.PAGE_CSS,
        "__VIEWER_CSS__": VIEWER_CSS,
        "__JS__": frontend.PAGE_JS,
        "__VIEWER_JS__": VIEWER_JS,
    }
    for key, value in replacements.items():
        template = template.replace(key, value)
    return template
