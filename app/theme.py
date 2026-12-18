"""Copernicus / Bloomberg Green inspired theme for the EU-27 climate dashboard.

Light mode ("Alpine Daylight"): calm mineral-mist canvas (#F4F7F5), crisp white cards,
deep botanical forest ink (#10231E), and a deep pine navigation rail (#0F2924) accented
with ocean teal (#0D9488).
Dark mode ("Deep Atmosphere"): deep forest-charcoal canvas (#0B1210), layered spruce-slate
surfaces (#131E1B), crisp off-white ink (#EDF4F2), and luminous teal (#2DD4BF).

What this does NOT touch: the data colours *inside* the charts. Their meanings are fixed
by the design rules (blue-grey-red anomalies, sequential reds, El Nino orange / La Nina blue)
and stay in src/config.py.
"""

from functools import lru_cache
from pathlib import Path

import panel as pn
from bokeh.models import ColorBar

KIT = Path(__file__).resolve().parents[1] / "design" / "snow-ui"
ICONS = KIT / "assets" / "icons" / "phosphor"

LIGHT = {
    "TEXT": "#10231E",           # deep forest charcoal
    "TEXT_2": "#536761",         # muted sage-slate
    "TEXT_FAINT": "#8A9C96",     # subtle axis / grid ink
    "INK_BODY": "#243832",       # readable body ink
    "BORDER": "#DCE4E0",         # mineral hairline border
    "BORDER_SOFT": "#EAF0ED",    # subtle inner divider
    "BORDER_STRONG": "#10231E",  # crisp accent ink
    "HOVER": "#EDF2EF",          # soft mist fill / hover
    "PAGE": "#F4F7F5",           # calm alpine daylight canvas
    "CARD": "#FFFFFF",           # crisp white card surface
    "CARD_2": "#F7FAF8",         # subtle callout / header tint
    "ROW_ALT": "#F9FBFA",        # soft table zebra tint
    "SELECTED": "#E6F7F5",       # soft ocean-teal selection tint
    "ACCENT": "#0D9488",         # calm scientific ocean teal (UI chrome)
    "RAIL_BG": "#0F2924",        # deep alpine pine rail
    "RAIL_TEXT": "#EDF4F2",      # crisp ice-white on pine rail
    "RAIL_MUTED": "#8CA8A0",     # soft eucalyptus secondary
    "RAIL_BORDER": "#1D3C36",    # pine hairline
    "RAIL_HOVER": "#163630",     # pine hover surface
    "RAIL_ACTIVE": "#14B8A6",    # bright teal active indicator
    "SHADOW": "rgba(16, 35, 30, 0.05)",
}

DARK = {
    "TEXT": "#EDF4F2",           # crisp ice-white
    "TEXT_2": "#8FA69F",         # calm muted mint-grey
    "TEXT_FAINT": "#5B706A",     # subtle grid ink
    "INK_BODY": "#D3E0DC",       # body copy
    "BORDER": "#21332E",         # deep spruce hairline
    "BORDER_SOFT": "#1A2925",    # inner divider
    "BORDER_STRONG": "#EDF4F2",  # high-contrast ink
    "HOVER": "#1B2C27",          # elevated hover surface
    "PAGE": "#0B1210",           # deep atmosphere charcoal
    "CARD": "#131E1B",           # layered spruce-slate card
    "CARD_2": "#182622",         # callout / table header surface
    "ROW_ALT": "#16221F",        # subtle zebra tint
    "SELECTED": "#143530",       # deep teal selection tint
    "ACCENT": "#2DD4BF",         # luminous teal (Bloomberg Green style)
    "RAIL_BG": "#070D0B",        # abyssal pine rail
    "RAIL_TEXT": "#EDF4F2",
    "RAIL_MUTED": "#7C968E",
    "RAIL_BORDER": "#192924",
    "RAIL_HOVER": "#111F1B",
    "RAIL_ACTIVE": "#2DD4BF",
    "SHADOW": "rgba(0, 0, 0, 0.35)",
}


def is_dark() -> bool:
    """True when the current Bokeh session requested the dark theme (?theme=dark)."""
    return bool(pn.state.session_args and pn.state.session_args.get("theme") == [b"dark"])


def palette() -> dict:
    return DARK if is_dark() else LIGHT


def root_css() -> str:
    """Defines CSS variables for this session (also pierces Bokeh widget shadow DOMs)."""
    return ":root { " + " ".join(f"--{k.lower().replace('_', '-')}: {v};" for k, v in palette().items()) + " }"


TEXT, TEXT_2, TEXT_FAINT = "var(--text)", "var(--text-2)", "var(--text-faint)"
INK_BODY = "var(--ink-body)"
BORDER, BORDER_SOFT, BORDER_STRONG = "var(--border)", "var(--border-soft)", "var(--border-strong)"
HOVER, PAGE, CARD, CARD_2 = "var(--hover)", "var(--page)", "var(--card)", "var(--card-2)"
ROW_ALT, SELECTED, ACCENT = "var(--row-alt)", "var(--selected)", "var(--accent)"
RAIL_BG, RAIL_TEXT, RAIL_MUTED = "var(--rail-bg)", "var(--rail-text)", "var(--rail-muted)"
RAIL_BORDER, RAIL_HOVER, RAIL_ACTIVE = "var(--rail-border)", "var(--rail-hover)", "var(--rail-active)"
WARM_ACCENT = "#ec4647"   # matches config.WARM (used sparingly for warming callouts)

# Modern scientific typography: Plus Jakarta Sans + JetBrains Mono
FONT = "'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif"
FONT_MONO = "'JetBrains Mono', Consolas, monospace"
FONT_URL = (
    "https://fonts.googleapis.com/css2?"
    "family=Plus+Jakarta+Sans:wght@400;500;600;700&"
    "family=JetBrains+Mono:wght@400;500;600&display=swap"
)


def tint(color: str, pct: int = 12) -> str:
    return f"color-mix(in srgb, {color} {pct}%, var(--card))"


# Clean, calm, high-legibility surfaces (Copernicus / OWID inspired)
CHART_CARD_STYLES = {
    "background": CARD,
    "border": f"1px solid {BORDER}",
    "border-radius": "10px",
    "padding": "16px 18px 12px 18px",
    "box-shadow": "0 1px 2px var(--shadow)",
}

FILTER_BAR_STYLES = {
    "background": CARD,
    "border": f"1px solid {BORDER}",
    "border-radius": "10px",
    "padding": "8px 16px 8px 16px",   # kept tight: the bar is sticky and should not hide the charts
    "box-shadow": "0 1px 2px var(--shadow)",
}


@lru_cache
def icon(name: str, size: int = 16) -> str:
    """Inline Phosphor icon (e.g. 'thermometer'); inherits currentColor. Empty if not found."""
    f = ICONS / f"{name}-regular.svg"
    if not f.exists():
        return ""
    svg = f.read_text(encoding="utf-8")
    return svg.replace('width="32" height="32"', f'width="{size}" height="{size}"', 1).replace(
        "<svg ", '<svg style="flex:none;vertical-align:middle" ', 1)


def kpi_ledger(items: list[tuple[str, str, str, str]], headline: str = "") -> str:
    """Copernicus-style macro headline anchored above a crisp 4-column metric strip."""
    head_html = (
        f'<div style="padding:12px 20px;border-bottom:1px solid {BORDER_SOFT};background:{CARD_2};'
        f'display:flex;align-items:center;gap:10px;font:500 13.5px/20px {FONT};color:{INK_BODY}">'
        f'<span style="width:8px;height:8px;border-radius:50%;background:{ACCENT};flex:none"></span>'
        f'<span>{headline}</span></div>'
        if headline else ""
    )
    cols = []
    for idx, (code, label, value, note) in enumerate(items):
        # First metric (warming rate) carries subtle warm highlight; others stay calm neutral
        val_color = WARM_ACCENT if idx == 0 else TEXT
        cols.append(f"""
        <div class="atlas-kpi-cell" style="padding:16px 20px;min-width:190px;flex:1 1 200px;
                    display:flex;flex-direction:column;justify-content:space-between">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;
                      font:600 10.5px/14px {FONT_MONO};text-transform:uppercase;letter-spacing:.07em;color:{TEXT_2}">
            <span>{label}</span>
            <span style="color:{TEXT_FAINT}">{code}</span>
          </div>
          <div style="font:700 30px/36px {FONT};letter-spacing:-.025em;font-variant-numeric:tabular-nums;
                      color:{val_color};margin:8px 0 4px 0">{value}</div>
          <div style="font:400 12px/17px {FONT};color:{TEXT_2}">{note}</div>
        </div>""")
    return f"""
    <div class="atlas-kpi-ledger" style="background:{CARD};border:1px solid {BORDER};
                border-radius:10px;overflow:hidden;width:100%;box-sizing:border-box;
                box-shadow:0 1px 2px var(--shadow)">
      {head_html}
      <div style="display:flex;flex-wrap:wrap;width:100%">
        {"".join(cols)}
      </div>
    </div>"""


def callout(html: str, accent: str = ACCENT) -> str:
    """Calm, high-clarity reading guide / contextual guardrail below a chart."""
    return (f'<div style="background:{CARD_2};border:1px solid {BORDER};border-left:3px solid {accent};'
            f'border-radius:8px;padding:12px 16px;font:400 13px/20px {FONT};color:{INK_BODY}">'
            f'{html}</div>')


def filter_label(text: str, icon_name: str = "") -> str:
    """Crisp monospaced micro-label above a control in the top filter bar."""
    ico = icon(icon_name, 13)
    ico_html = f'<span style="color:{ACCENT};display:inline-flex">{ico}</span>' if ico else ""
    return (f'<div style="display:flex;align-items:center;gap:5px;color:{TEXT_2};'
            f'font:600 10.5px/14px {FONT_MONO};text-transform:uppercase;letter-spacing:.05em;'
            f'margin-bottom:3px">{ico_html}{text}</div>')


def stripe_bar() -> str:
    """Thin 3px climate-spectrum accent rule (ice blue -> ocean teal -> warm coral)."""
    grad = ("linear-gradient(90deg,#257de0 0%,#0d9488 38%,#e5c158 68%,#ec4647 100%)")
    return f'<div style="height:3px;border-radius:999px;background:{grad};margin-bottom:6px"></div>'


def rail_brand(title: str, subtitle: str) -> str:
    """Masthead at top of the deep alpine pine left rail."""
    return f"""
    <div style="padding:4px 4px 16px 4px;border-bottom:1px solid {RAIL_BORDER};font-family:{FONT}">
      <div style="display:inline-flex;align-items:center;gap:6px;font:600 10px/14px {FONT_MONO};
                  letter-spacing:.12em;text-transform:uppercase;color:{RAIL_ACTIVE};margin-bottom:6px">
        <span style="width:6px;height:6px;border-radius:50%;background:{RAIL_ACTIVE}"></span>
        EU-27 CLIMATE MONITOR
      </div>
      <div style="font:700 19px/24px {FONT};color:{RAIL_TEXT};letter-spacing:-.02em">{title}</div>
      <div style="font:400 12px/17px {FONT};color:{RAIL_MUTED};margin-top:3px">{subtitle}</div>
    </div>"""


def rail_group(text: str) -> str:
    """Monospaced section kicker on the pine left rail."""
    return (f'<div style="color:{RAIL_MUTED};font:600 10px/14px {FONT_MONO};text-transform:uppercase;'
            f'letter-spacing:.10em;padding:14px 4px 4px 4px">{text}</div>')


def rail_note(html: str, icon_name: str = "database") -> str:
    """Subtle dark footnote box on the pine left rail."""
    ico = icon(icon_name, 14)
    return (f'<div style="background:{RAIL_HOVER};border:1px solid {RAIL_BORDER};border-radius:8px;'
            f'padding:10px 12px;display:flex;gap:8px;align-items:flex-start;'
            f'font:400 11.5px/17px {FONT};color:{RAIL_MUTED}">'
            f'<span style="color:{RAIL_ACTIVE};margin-top:1px">{ico}</span><span>{html}</span></div>')


def header_dateline(last_month: str) -> str:
    """Right-side scientific provenance strip in the top header."""
    return (f'<div style="display:flex;align-items:center;gap:12px;font-family:{FONT_MONO}">'
            f'<span style="font-size:11px;letter-spacing:.05em;color:{TEXT_2}">'
            f'ERA5 · NOAA · EEA · EUROSTAT</span>'
            f'<span style="font-size:11px;font-weight:600;letter-spacing:.04em;'
            f'padding:4px 10px;border-radius:999px;background:{SELECTED};'
            f'border:1px solid {tint("#0d9488", 35)};color:{ACCENT}">'
            f'DATA TO {last_month}</span>'
            f'</div>')


# Top filter-bar & inline controls
WIDGET_CSS = f"""
:host {{ font-family: {FONT}; }}
label, .bk-slider-title {{ font: 500 11.5px/16px {FONT_MONO}; color: {TEXT_2}; }}
.bk-slider-title span {{ color: {TEXT}; font-weight: 600; }}
select.bk-input, .bk-input {{ background: {HOVER}; border: 1px solid {BORDER}; border-radius: 7px;
    font: 500 13px/18px {FONT}; color: {TEXT}; min-height: 34px; padding: 4px 10px;
    transition: border-color .15s ease, background .15s ease; }}
select.bk-input:hover, .bk-input:hover {{ border-color: {ACCENT}; background: {CARD}; }}
select.bk-input:focus, .bk-input:focus {{ border-color: {ACCENT}; background: {CARD};
    box-shadow: 0 0 0 3px {tint("#0d9488", 18)}; outline: none; }}
.choices__inner {{ background: {HOVER} !important; border: 1px solid {BORDER} !important;
    border-radius: 7px !important; font: 400 13px/18px {FONT}; min-height: 34px; padding: 3px 8px !important;
    color: {TEXT} !important; }}
.choices__input {{ background: transparent !important; color: {TEXT} !important; }}
.choices__list--dropdown {{ background: {CARD} !important; border: 1px solid {BORDER} !important;
    color: {TEXT} !important; border-radius: 7px !important; }}
.choices__list--dropdown .choices__item--selectable.is-highlighted {{ background: {HOVER} !important; color: {TEXT} !important; }}
.choices__list--multiple .choices__item {{ background: {SELECTED} !important; color: {ACCENT} !important;
    border: 1px solid {tint("#0d9488", 35)} !important; border-radius: 999px !important;
    font: 600 11px/15px {FONT_MONO}; padding: 2px 8px !important; }}
.choices__list--multiple .choices__button {{ border-left-color: {tint("#0d9488", 35)} !important; }}
.noUi-target {{ background: {BORDER}; border: none; box-shadow: none; height: 5px; border-radius: 999px; }}
.noUi-connect {{ background: {ACCENT}; border-radius: 999px; }}
.noUi-handle {{ background: {CARD} !important; border: 2px solid {ACCENT} !important;
    box-shadow: 0 1px 3px var(--shadow) !important; border-radius: 50% !important; }}
.bk-btn-group {{ background: {HOVER}; border: 1px solid {BORDER}; border-radius: 7px; padding: 2px; gap: 2px; }}
.bk-btn-group .bk-btn {{ background: transparent; border: none !important; border-radius: 5px !important;
    color: {TEXT_2}; font: 500 12px/18px {FONT}; box-shadow: none; padding: 4px 9px;
    transition: background .14s ease, color .14s ease; }}
.bk-btn-group .bk-btn:hover {{ color: {TEXT}; background: {CARD}; }}
.bk-btn-group .bk-btn.bk-active {{ background: {CARD}; color: {ACCENT}; font-weight: 600;
    box-shadow: 0 1px 2px var(--shadow); }}
"""

BUTTON_CSS = f"""
.bk-btn {{ background: {CARD} !important; border: 1px solid {BORDER} !important; border-radius: 7px;
    color: {TEXT}; font: 600 11.5px/18px {FONT_MONO}; text-transform: uppercase; letter-spacing: .04em;
    padding: 6px 12px; box-shadow: 0 1px 2px var(--shadow) !important;
    transition: background .15s ease, border-color .15s ease, color .15s ease; }}
.bk-btn:hover {{ background: {SELECTED} !important; border-color: {ACCENT} !important; color: {ACCENT} !important; }}
"""

# Deep alpine pine left-rail chapter navigation
NAV_CSS = f"""
:host {{ font-family: {FONT}; width: 100%; }}
.bk-btn-group {{ display: flex !important; flex-direction: column !important; gap: 4px !important;
    background: transparent !important; border: none !important; padding: 0 !important; width: 100% !important; }}
.bk-btn-group .bk-btn {{ width: 100% !important; text-align: left !important; justify-content: flex-start !important;
    background: transparent !important; border: 1px solid transparent !important;
    border-left: 3px solid transparent !important; border-radius: 7px !important;
    color: {RAIL_MUTED} !important; font: 500 13.5px/20px {FONT} !important;
    padding: 10px 12px !important; box-shadow: none !important;
    transition: background .14s ease, color .14s ease, border-color .14s ease; }}
.bk-btn-group .bk-btn:hover {{ background: {RAIL_HOVER} !important; color: {RAIL_TEXT} !important; }}
.bk-btn-group .bk-btn.bk-active {{ background: rgba(20, 184, 166, 0.14) !important; color: {RAIL_TEXT} !important;
    font-weight: 600 !important; border-color: rgba(20, 184, 166, 0.25) !important;
    border-left: 3px solid {RAIL_ACTIVE} !important; }}
"""

# Clean scientific table styling
TABLE_CSS = f"""
:host .tabulator {{ border: 1px solid {BORDER} !important; border-radius: 8px !important;
    overflow: hidden !important; background: {CARD} !important;
    font: 400 13px/19px {FONT} !important; color: {TEXT} !important; }}
.tabulator .tabulator-header {{ background: {CARD_2} !important; border-bottom: 1px solid {BORDER} !important;
    color: {TEXT_2} !important; font: 600 11px/15px {FONT_MONO} !important;
    text-transform: uppercase !important; letter-spacing: .04em !important; }}
.tabulator .tabulator-header .tabulator-col {{ background: transparent !important; border-right: none !important; }}
.tabulator .tabulator-header .tabulator-col .tabulator-col-content {{ padding: 10px 12px !important; }}
.tabulator-col-title {{ font-weight: 600 !important; white-space: normal !important; }}
.tabulator .tabulator-tableholder {{ background: {CARD} !important; }}
.tabulator .tabulator-tableholder .tabulator-table {{ background: {CARD} !important; color: {TEXT} !important; }}
.tabulator-row, .tabulator-row.tabulator-row-even {{ background: {CARD} !important;
    border-bottom: 1px solid {BORDER_SOFT} !important; }}
.tabulator-row.tabulator-row-even {{ background: {ROW_ALT} !important; }}
.tabulator-row .tabulator-cell {{ border-right: none !important; padding: 9px 12px !important;
    font-variant-numeric: tabular-nums; }}
.tabulator-row.tabulator-selectable:hover, .tabulator-row:hover {{ background: {HOVER} !important;
    cursor: default !important; color: {TEXT} !important; }}
.tabulator-row:hover .tabulator-cell, .tabulator-row.tabulator-selected .tabulator-cell {{ color: {TEXT} !important; }}
.tabulator-row.tabulator-selected {{ background: {SELECTED} !important; }}
.tabulator .tabulator-footer {{ background: {CARD_2} !important; border-top: 1px solid {BORDER} !important;
    color: {TEXT} !important; padding: 6px 10px !important; }}
.tabulator .tabulator-footer .tabulator-page {{ background: transparent !important; border: 1px solid transparent !important;
    border-radius: 6px !important; color: {TEXT_2} !important; font: 500 12px/16px {FONT_MONO} !important;
    padding: 4px 9px !important; }}
.tabulator .tabulator-footer .tabulator-page:not(.disabled):hover {{ background: {HOVER} !important; color: {TEXT} !important; }}
.tabulator .tabulator-footer .tabulator-page.active {{ background: {SELECTED} !important; color: {ACCENT} !important;
    border-color: {tint("#0d9488", 35)} !important; font-weight: 600 !important; }}
"""
TABLE_KW = dict(theme="simple", stylesheets=[TABLE_CSS])

# Page-level CSS: crisp header, deep pine collapsible sidebar (cleanly collapses on .hidden),
# calm alpine canvas, and hairline-divided KPI strip
RAW_CSS = f"""
#header {{ border-bottom: 1px solid {BORDER}; box-shadow: 0 1px 2px var(--shadow) !important; }}
#header .title {{ font: 700 16px/20px {FONT} !important; letter-spacing: -.02em; color: {TEXT} !important; }}
#sidebar-button {{ color: {TEXT} !important; opacity: 0.85; }}
#sidebar-button:hover {{ opacity: 1; }}
#sidebar {{ background: {RAIL_BG} !important; color: {RAIL_TEXT} !important; }}
#sidebar:not(.hidden) {{ border-right: 1px solid {RAIL_BORDER}; padding: 20px 16px; }}
#sidebar.hidden {{ padding: 0 !important; border: 0 !important; margin: 0 !important;
    width: 0 !important; min-width: 0 !important; max-width: 0 !important; overflow: hidden !important; }}
body, .bk-root {{ font-family: {FONT}; background: {PAGE}; color: {TEXT}; }}
#main {{ padding: 18px 24px 32px 24px !important; background: {PAGE}; }}
#main fast-card.pn-wrapper {{ background: transparent !important; box-shadow: none !important;
    border: none !important; padding: 0 !important; margin-bottom: 16px !important; }}
/* Sticky filter bar: #main is the scrolling box, and the template wraps each main item in its own
   .card-margin, so the wrapper (not the bar itself) must be sticky. Page-coloured background hides
   charts scrolling underneath; z-index keeps it above Bokeh canvases. */
#main .card-margin:has(.atlas-filter-bar) {{ position: sticky; top: -18px; z-index: 100;
    background: {PAGE}; padding-top: 18px; margin-top: -18px; }}
#main .card-margin:has(.atlas-filter-bar) .fullscreen-button {{ display: none; }}
#main .fullscreen-button {{ opacity: 0; transition: opacity .2s; }}
#main fast-card.pn-wrapper:hover .fullscreen-button {{ opacity: .5; }}
.atlas-kpi-cell + .atlas-kpi-cell {{ border-left: 1px solid {BORDER_SOFT}; }}
@media (max-width: 820px) {{
    .atlas-kpi-cell + .atlas-kpi-cell {{ border-left: none; border-top: 1px solid {BORDER_SOFT}; }}
}}
"""


def style_bokeh(plot, element):
    """HoloViews hook: calm scientific chart frame (Copernicus / OWID inspired).
    Also keeps mouse-wheel zoom switched off so scrolling moves the page."""
    c = palette()
    fig = plot.state
    fig.toolbar.active_scroll = None
    if not hasattr(fig, "background_fill_color"):
        return
    fig.background_fill_color = fig.border_fill_color = c["CARD"]
    fig.outline_line_color = None
    if fig.title is not None:
        fig.title.text_font = FONT
        fig.title.text_color = c["TEXT"]
        fig.title.text_font_style = "bold"
        fig.title.text_font_size = "13px"
    for ax in fig.axis:
        ax.major_label_text_font = FONT_MONO
        ax.axis_label_text_font = FONT
        ax.major_label_text_color = c["TEXT_2"]
        ax.major_label_text_font_size = "10.5px"
        ax.axis_label_text_color = c["INK_BODY"]
        ax.axis_label_text_font_size = "12px"
        ax.axis_label_text_font_style = "normal"
        ax.axis_line_color = ax.major_tick_line_color = c["BORDER"]
        ax.minor_tick_line_color = None
    for g in fig.grid:
        if g.grid_line_color is not None:          # charts that hide their grid keep it hidden
            g.grid_line_color = c["TEXT_FAINT"]
            g.grid_line_alpha = 0.20
            g.grid_line_dash = [2, 3]
    for leg in fig.legend:
        leg.label_text_font = FONT
        leg.label_text_color = c["INK_BODY"]
        leg.label_text_font_size = "11.5px"
        leg.background_fill_color = c["CARD"]
        leg.background_fill_alpha = 0.92
        leg.border_line_color = c["BORDER"]
        leg.border_line_alpha = 1.0
    for cb in fig.select(type=ColorBar):           # colour-bar frame only; its colours stay the data's
        cb.background_fill_color = c["CARD"]
        cb.major_label_text_font = FONT_MONO
        cb.major_label_text_color = c["TEXT_2"]
        cb.title_text_font = FONT
        cb.title_text_color = c["INK_BODY"]
