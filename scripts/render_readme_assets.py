"""Render theme-aware SVG hero banners and executive dashboards from docs/kpis.json.

Outputs:
  - docs/assets/hero-dark.svg
  - docs/assets/hero-light.svg
  - docs/assets/hero.svg (dark default alias)
  - docs/assets/dashboard-dark.svg
  - docs/assets/dashboard-light.svg
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]

FONT_STACK = "-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif"

PALETTES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#0D192B",
        "bg_grad": "#132238",
        "card": "#162740",
        "card_alt": "#1B304E",
        "border": "#263D5E",
        "text": "#F4F6F9",
        "muted": "#9AB0CC",
        "subtle": "#6E85A3",
        "accent": "#C2553D",
        "accent_bright": "#E07A5F",
        "accent_soft": "#3D2224",
        "secondary": "#4FA3B8",
        "grid": "#223654",
        "ok": "#4BBF8B",
        "warn": "#E07A5F",
    },
    "light": {
        "bg": "#FAF8F5",
        "bg_grad": "#F3EFE9",
        "card": "#FFFFFF",
        "card_alt": "#F6F1EB",
        "border": "#DFD7CC",
        "text": "#132238",
        "muted": "#4B5D73",
        "subtle": "#728296",
        "accent": "#C2553D",
        "accent_bright": "#C2553D",
        "accent_soft": "#FBEBE7",
        "secondary": "#1E5B70",
        "grid": "#E8E1D7",
        "ok": "#217A53",
        "warn": "#B93D24",
    },
}


def fmt_usd_compact(value: float) -> str:
    if value >= 1_000_000:
        return f"${value / 1_000_000:,.2f}M"
    if value >= 1_000:
        return f"${value / 1_000:,.1f}k"
    return f"${value:,.0f}"


def fmt_usd(value: float) -> str:
    return f"${value:,.0f}"


def fmt_pct(value: float, digits: int = 1) -> str:
    return f"{value * 100:.{digits}f}%"


def title_label(slug: str) -> str:
    return slug.replace("_", " ").title()


def render_hero(kpis: dict[str, Any], theme: str) -> str:
    p = PALETTES[theme]
    q = kpis["quality_gates"]
    w = 1080
    h = 260

    stages = [
        ("11 Raw Seeds", "Synthetic 24M"),
        ("11 Staging", "Casts & Rules"),
        ("SCD2 + Fee Join", "Range & History"),
        ("6 Marts", "Enforced Contracts"),
        ("Semantic Layer", "MetricFlow + SV"),
    ]

    nodes_svg: list[str] = []
    start_x = 44
    box_w = 172
    gap = 33
    y = 172

    for i, (title, sub) in enumerate(stages):
        x = start_x + i * (box_w + gap)
        delay = f"{i * 0.35:.2f}s"
        if i < len(stages) - 1:
            x1 = x + box_w
            x2 = x1 + gap
            nodes_svg.append(
                f'<line x1="{x1}" y1="{y + 26}" x2="{x2}" y2="{y + 26}" '
                f'class="flow-line" style="animation-delay:{delay}"/>'
            )
        nodes_svg.append(
            f'<g class="stage-box" style="animation-delay:{delay}">'
            f'<rect x="{x}" y="{y}" width="{box_w}" height="52" rx="10" '
            f'fill="{p["card"]}" stroke="{p["border"]}" stroke-width="1.4"/>'
            f'<rect x="{x}" y="{y}" width="5" height="52" rx="2.5" fill="{p["accent"]}"/>'
            f'<text x="{x + 18}" y="{y + 23}" font-family="{FONT_STACK}" font-size="13.5" '
            f'font-weight="700" fill="{p["text"]}">{escape(title)}</text>'
            f'<text x="{x + 18}" y="{y + 41}" font-family="{FONT_STACK}" font-size="11.5" '
            f'fill="{p["muted"]}">{escape(sub)}</text>'
            f"</g>"
        )

    pill_text = (
        f"{q['models']} MODELS  ·  {q['data_tests']} DATA TESTS  ·  "
        f"{q['unit_tests']} UNIT TESTS  ·  {q['enforced_contracts']} CONTRACTS"
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Kestrelloom Market Analytics Engineering Banner ({theme})">
<defs>
  <linearGradient id="hero-bg-{theme}" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="{p['bg']}"/>
    <stop offset="100%" stop-color="{p['bg_grad']}"/>
  </linearGradient>
  <linearGradient id="accent-bar-{theme}" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%" stop-color="{p['accent']}"/>
    <stop offset="65%" stop-color="{p['accent_bright']}"/>
    <stop offset="100%" stop-color="{p['secondary']}"/>
  </linearGradient>
</defs>
<style>
  @keyframes pulseBar {{
    0%, 100% {{ transform: scaleX(0.45); opacity: 0.75; }}
    50% {{ transform: scaleX(1.0); opacity: 1; }}
  }}
  @keyframes dashFlow {{
    from {{ stroke-dashoffset: 24; }}
    to {{ stroke-dashoffset: 0; }}
  }}
  @keyframes subtleLift {{
    0%, 100% {{ opacity: 0.88; }}
    50% {{ opacity: 1; }}
  }}
  @keyframes beacon {{
    0%, 100% {{ opacity: 0.35; }}
    50% {{ opacity: 1; }}
  }}
  .accent-pulse {{
    transform-origin: 44px 134px;
    animation: pulseBar 4.5s ease-in-out infinite;
  }}
  .flow-line {{
    stroke: {p['accent_bright']};
    stroke-width: 2;
    stroke-dasharray: 6 6;
    animation: dashFlow 1.6s linear infinite;
  }}
  .stage-box {{
    animation: subtleLift 3.8s ease-in-out infinite;
  }}
  .beacon {{
    animation: beacon 2.4s ease-in-out infinite;
  }}
</style>
<rect width="{w}" height="{h}" rx="16" fill="url(#hero-bg-{theme})" stroke="{p['border']}" stroke-width="1.5"/>
<rect x="0" y="0" width="{w}" height="5" rx="2.5" fill="url(#accent-bar-{theme})"/>

<!-- Brand mark (woven loom diamond) -->
<g transform="translate(44, 34)">
  <rect x="0" y="0" width="44" height="44" rx="11" fill="{p['accent']}"/>
  <path d="M22 9 L35 22 L22 35 L9 22 Z" fill="none" stroke="#FFFFFF" stroke-width="2.4"/>
  <path d="M15 22 L29 22 M22 15 L22 29" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round"/>
</g>

<text x="104" y="54" font-family="{FONT_STACK}" font-size="13" font-weight="700" letter-spacing="1.6" fill="{p['accent_bright']}">KESTRELLOOM MARKET  ·  MARKETPLACE ANALYTICS</text>
<text x="104" y="92" font-family="{FONT_STACK}" font-size="34" font-weight="800" fill="{p['text']}">Two-Sided Marketplace Analytics</text>
<text x="44" y="120" font-family="{FONT_STACK}" font-size="15" fill="{p['muted']}">dbt Core 1.12 + Snowflake Semantic View &amp; DMFs + DuckDB local/CI  ·  Effective-dated take rates, SCD2 seller health &amp; cohorts</text>
<rect x="44" y="132" width="160" height="4" rx="2" fill="{p['accent_bright']}" class="accent-pulse"/>

<!-- Right status pill -->
<rect x="646" y="34" width="390" height="32" rx="16" fill="{p['card']}" stroke="{p['border']}" stroke-width="1.2"/>
<circle cx="666" cy="50" r="4.5" fill="{p['ok']}" class="beacon"/>
<text x="680" y="54.5" font-family="{FONT_STACK}" font-size="11.5" font-weight="600" letter-spacing="0.4" fill="{p['text']}">{escape(pill_text)}</text>

{''.join(nodes_svg)}
</svg>
"""


def render_dashboard(kpis: dict[str, Any], theme: str) -> str:
    p = PALETTES[theme]
    h_data = kpis["headline"]
    latest = kpis["latest_month"]
    story = kpis["story"]
    cohorts = kpis["cohorts"]
    trend = kpis["monthly_trend"]
    categories = kpis["categories"]

    w = 1080
    h = 630

    # --- 4 KPI cards ---
    m1_ret = cohorts.get("m1", {}).get("retention_rate", 0.0)
    cards = [
        (
            "24M Gross Merchandise Value",
            fmt_usd_compact(h_data["total_gmv_24m_usd"]),
            f"{h_data['total_orders_24m']:,} orders  ·  AOV ${h_data['aov_24m_usd']:,.2f}",
            p["accent_bright"],
        ),
        (
            "24M Net Revenue",
            fmt_usd_compact(h_data["total_net_revenue_24m_usd"]),
            f"Effective take rate {fmt_pct(h_data['effective_take_rate_24m'], 2)}  ·  Nov {fmt_usd_compact(latest['net_revenue_usd'])}",
            p["secondary"],
        ),
        (
            "Active Buyers & Repeat Rate",
            f"{latest['active_buyers']:,}",
            f"Nov repeat buyers {fmt_pct(latest['repeat_buyer_rate'], 1)}  ·  M1 cohort {fmt_pct(m1_ret, 1)}",
            p["ok"],
        ),
        (
            "Refund Rate (Latest Month)",
            fmt_pct(latest["refund_rate"], 2),
            f"24M avg {fmt_pct(h_data['refund_rate_24m'], 2)}  ·  {latest['at_risk_sellers']} at-risk sellers",
            p["warn"],
        ),
    ]

    cards_svg: list[str] = []
    card_w = 242
    card_gap = 16
    card_x0 = 32
    card_y = 68
    for idx, (label, val, sub, bar_color) in enumerate(cards):
        cx = card_x0 + idx * (card_w + card_gap)
        cards_svg.append(
            f'<g>'
            f'<rect x="{cx}" y="{card_y}" width="{card_w}" height="106" rx="12" '
            f'fill="{p["card"]}" stroke="{p["border"]}" stroke-width="1.2"/>'
            f'<rect x="{cx}" y="{card_y + 14}" width="4" height="78" rx="2" fill="{bar_color}"/>'
            f'<text x="{cx + 18}" y="{card_y + 28}" font-family="{FONT_STACK}" font-size="12" '
            f'font-weight="600" fill="{p["muted"]}">{escape(label)}</text>'
            f'<text x="{cx + 18}" y="{card_y + 66}" font-family="{FONT_STACK}" font-size="28" '
            f'font-weight="800" fill="{p["text"]}">{escape(val)}</text>'
            f'<text x="{cx + 18}" y="{card_y + 89}" font-family="{FONT_STACK}" font-size="11" '
            f'fill="{p["subtle"]}">{escape(sub)}</text>'
            f"</g>"
        )

    # --- Chart 1 (Left): 24-Month GMV & Net Revenue Trend ---
    c1_x, c1_y, c1_w, c1_h = 32, 194, 520, 290
    plot_x0, plot_y0 = c1_x + 56, c1_y + 58
    plot_w, plot_h = c1_w - 78, 178

    max_gmv = max((row["gmv_usd"] for row in trend), default=1.0) * 1.12
    gmv_pts: list[tuple[float, float]] = []
    rev_pts: list[tuple[float, float]] = []
    n_pts = max(len(trend), 1)
    for i, row in enumerate(trend):
        px = plot_x0 + (plot_w * i / max(n_pts - 1, 1))
        py_gmv = plot_y0 + plot_h - (row["gmv_usd"] / max_gmv) * plot_h
        py_rev = plot_y0 + plot_h - (row["net_revenue_usd"] / max_gmv) * plot_h
        gmv_pts.append((px, py_gmv))
        rev_pts.append((px, py_rev))

    gmv_poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in gmv_pts)
    rev_poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in rev_pts)
    gmv_area = (
        f"M {gmv_pts[0][0]:.1f},{plot_y0 + plot_h:.1f} "
        + " ".join(f"L {x:.1f},{y:.1f}" for x, y in gmv_pts)
        + f" L {gmv_pts[-1][0]:.1f},{plot_y0 + plot_h:.1f} Z"
    )

    # Highlight band for last 3 months (Sep-Nov 2026)
    band_x = gmv_pts[-3][0] if len(gmv_pts) >= 3 else plot_x0
    band_w = (gmv_pts[-1][0] - band_x) + 4 if len(gmv_pts) >= 3 else 0

    grid_lines: list[str] = []
    for step in range(4):
        frac = step / 3
        gy = plot_y0 + plot_h - frac * plot_h
        tick_val = max_gmv * frac
        grid_lines.append(
            f'<line x1="{plot_x0}" y1="{gy:.1f}" x2="{plot_x0 + plot_w}" y2="{gy:.1f}" '
            f'stroke="{p["grid"]}" stroke-width="1"/>'
            f'<text x="{plot_x0 - 8}" y="{gy + 4:.1f}" text-anchor="end" font-family="{FONT_STACK}" '
            f'font-size="10.5" fill="{p["subtle"]}">{escape(fmt_usd_compact(tick_val))}</text>'
        )

    x_labels: list[str] = []
    for idx_lbl in (0, 6, 12, 18, len(trend) - 1):
        if 0 <= idx_lbl < len(trend):
            lx = gmv_pts[idx_lbl][0]
            x_labels.append(
                f'<text x="{lx:.1f}" y="{plot_y0 + plot_h + 18}" text-anchor="middle" '
                f'font-family="{FONT_STACK}" font-size="10.5" fill="{p["subtle"]}">{escape(trend[idx_lbl]["month"])}</text>'
            )

    # --- Chart 2 (Right): Last-3M Refund Rate by Category ---
    c2_x, c2_y, c2_w, c2_h = 568, 194, 480, 290
    bar_x0 = c2_x + 114
    bar_max_w = c2_w - 196
    max_rate = max((c["last_3m_refund_rate"] for c in categories), default=0.10) * 1.18

    bars_svg: list[str] = []
    for idx, cat in enumerate(categories[:8]):
        by = c2_y + 62 + idx * 26.5
        rate = cat["last_3m_refund_rate"]
        bw = max((rate / max_rate) * bar_max_w, 4.0)
        is_story_cat = cat["category"] == story["category"]
        bar_fill = p["accent"] if is_story_cat else p["secondary"]
        lbl_weight = "700" if is_story_cat else "500"
        lbl_color = p["accent_bright"] if is_story_cat else p["muted"]
        bars_svg.append(
            f'<text x="{bar_x0 - 10}" y="{by + 12:.1f}" text-anchor="end" font-family="{FONT_STACK}" '
            f'font-size="11.5" font-weight="{lbl_weight}" fill="{lbl_color}">{escape(title_label(cat["category"]))}</text>'
            f'<rect x="{bar_x0}" y="{by:.1f}" width="{bar_max_w}" height="16" rx="4" fill="{p["card_alt"]}"/>'
            f'<rect x="{bar_x0}" y="{by:.1f}" width="{bw:.1f}" height="16" rx="4" fill="{bar_fill}" class="bar-grow"/>'
            f'<text x="{bar_x0 + bw + 8:.1f}" y="{by + 12:.1f}" font-family="{FONT_STACK}" '
            f'font-size="11.5" font-weight="{lbl_weight}" fill="{p["text"]}">{fmt_pct(rate, 1)}</text>'
        )

    # --- Decision Callout Banner ---
    call_y = 502
    story_cat_label = title_label(story["category"])
    story_reg_label = title_label(story["region"])
    callout_headline = (
        f"DECISION CALLOUT  ·  {story_cat_label} ({story_reg_label}) breakage spike in Sep–Nov 2026"
    )
    callout_line1 = (
        f"{story_cat_label} refunds from {story_reg_label} studios jumped from "
        f"{fmt_pct(story['prior_refund_rate'], 1)} to {fmt_pct(story['last_3m_refund_rate'], 1)} "
        f"(+{story['refund_rate_delta_pp']:.1f} pp) — {fmt_pct(story['damaged_in_transit_share_last_3m'], 0)} "
        f"coded damaged_in_transit ({fmt_usd(story['last_3m_refund_usd'])} refunded in 3M)."
    )
    callout_line2 = (
        f"Avg seller health fell from {story['prior_avg_health_score']:.1f} to {story['last_3m_avg_health_score']:.1f} "
        f"with {story['at_risk_sellers_nov']}/{story['active_sellers_nov']} studios downgraded to at_risk. "
        f"Action: audit {story_reg_label} parcel consolidation packaging & pause automated tier penalties."
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Kestrelloom Market Executive KPI Dashboard ({theme})">
<defs>
  <linearGradient id="area-grad-{theme}" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="{p['accent']}" stop-opacity="0.32"/>
    <stop offset="100%" stop-color="{p['accent']}" stop-opacity="0.02"/>
  </linearGradient>
</defs>
<style>
  @keyframes growX {{
    from {{ transform: scaleX(0); }}
    to {{ transform: scaleX(1); }}
  }}
  .bar-grow {{
    transform-origin: {bar_x0}px 0px;
    animation: growX 1.1s ease-out both;
  }}
</style>
<rect width="{w}" height="{h}" rx="16" fill="{p['bg']}" stroke="{p['border']}" stroke-width="1.5"/>

<!-- Header -->
<text x="32" y="38" font-family="{FONT_STACK}" font-size="18" font-weight="800" fill="{p['text']}">Kestrelloom Market — Executive Snapshot</text>
<text x="1048" y="38" text-anchor="end" font-family="{FONT_STACK}" font-size="12" fill="{p['muted']}">Synthetic 24M window: Dec 2024 – Nov 2026  ·  Source: docs/kpis.json</text>

<!-- KPI Cards -->
{''.join(cards_svg)}

<!-- Chart 1: Monthly GMV & Net Revenue -->
<rect x="{c1_x}" y="{c1_y}" width="{c1_w}" height="{c1_h}" rx="12" fill="{p['card']}" stroke="{p['border']}" stroke-width="1.2"/>
<text x="{c1_x + 18}" y="{c1_y + 28}" font-family="{FONT_STACK}" font-size="14" font-weight="700" fill="{p['text']}">Monthly GMV &amp; Net Revenue (24 Months)</text>
<circle cx="{c1_x + 356}" cy="{c1_y + 24}" r="4.5" fill="{p['accent_bright']}"/>
<text x="{c1_x + 366}" y="{c1_y + 28}" font-family="{FONT_STACK}" font-size="11" fill="{p['muted']}">GMV</text>
<circle cx="{c1_x + 412}" cy="{c1_y + 24}" r="4.5" fill="{p['secondary']}"/>
<text x="{c1_x + 422}" y="{c1_y + 28}" font-family="{FONT_STACK}" font-size="11" fill="{p['muted']}">Net Revenue</text>

<rect x="{band_x:.1f}" y="{plot_y0}" width="{band_w:.1f}" height="{plot_h}" fill="{p['accent']}" opacity="0.10"/>
<text x="{band_x + band_w / 2:.1f}" y="{plot_y0 + 14}" text-anchor="middle" font-family="{FONT_STACK}" font-size="9.5" font-weight="700" fill="{p['accent_bright']}">Q4 SPIKE</text>
{''.join(grid_lines)}
<path d="{gmv_area}" fill="url(#area-grad-{theme})"/>
<polyline points="{gmv_poly}" fill="none" stroke="{p['accent_bright']}" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"/>
<polyline points="{rev_poly}" fill="none" stroke="{p['secondary']}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/>
{''.join(x_labels)}

<!-- Chart 2: Refund Rate by Category (Last 3 Months) -->
<rect x="{c2_x}" y="{c2_y}" width="{c2_w}" height="{c2_h}" rx="12" fill="{p['card']}" stroke="{p['border']}" stroke-width="1.2"/>
<text x="{c2_x + 18}" y="{c2_y + 28}" font-family="{FONT_STACK}" font-size="14" font-weight="700" fill="{p['text']}">Trailing 3-Month Refund Rate by Category</text>
<text x="{c2_x + 18}" y="{c2_y + 46}" font-family="{FONT_STACK}" font-size="11" fill="{p['subtle']}">Sep–Nov 2026 (% of GMV refunded; Ceramics highlighted in terracotta)</text>
{''.join(bars_svg)}

<!-- Decision Callout -->
<rect x="32" y="{call_y}" width="1016" height="102" rx="12" fill="{p['accent_soft']}" stroke="{p['accent']}" stroke-width="1.5"/>
<rect x="32" y="{call_y}" width="6" height="102" rx="3" fill="{p['accent']}"/>
<text x="54" y="{call_y + 28}" font-family="{FONT_STACK}" font-size="12.5" font-weight="800" letter-spacing="0.5" fill="{p['accent_bright']}">{escape(callout_headline)}</text>
<text x="54" y="{call_y + 55}" font-family="{FONT_STACK}" font-size="13" font-weight="600" fill="{p['text']}">{escape(callout_line1)}</text>
<text x="54" y="{call_y + 80}" font-family="{FONT_STACK}" font-size="12.5" fill="{p['muted']}">{escape(callout_line2)}</text>
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kpis", type=Path, default=ROOT / "docs" / "kpis.json")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "docs" / "assets")
    args = parser.parse_args()

    kpis = json.loads(args.kpis.read_text(encoding="utf-8"))
    args.output_dir.mkdir(parents=True, exist_ok=True)

    hero_dark = render_hero(kpis, "dark")
    hero_light = render_hero(kpis, "light")
    dash_dark = render_dashboard(kpis, "dark")
    dash_light = render_dashboard(kpis, "light")

    outputs = {
        "hero-dark.svg": hero_dark,
        "hero-light.svg": hero_light,
        "hero.svg": hero_dark,
        "dashboard-dark.svg": dash_dark,
        "dashboard-light.svg": dash_light,
    }
    for name, content in outputs.items():
        target = args.output_dir / name
        target.write_text(content, encoding="utf-8")
        print(f"Wrote {target}")


if __name__ == "__main__":
    main()
