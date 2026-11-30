"""Visual design: one dark 'UCL night' palette, CSS, and a chart-style hook.

Colour rules (same in every view):
  ACCENT (cyan)  = the focus team        GOLD = the second team in head-to-head
  GREY (slate)   = every other team      REF  = reference lines / neutral marks

Style goal: look like a real sports-data product (calm, flat, dense, readable),
not a glossy demo. So: near-neutral deep navy, one accent colour, small corner
radii, thin borders, a neutral sans-serif font with equal-width digits.
"""

from __future__ import annotations

from bokeh.models import ColorBar
from bokeh.palettes import interp_palette

# --- Palette ---------------------------------------------------------------------
PAGE_BG = "#070b1c"
CARD_BG = "#0c1128"
RAISED = "#121a3a"      # table header, hover, buttons: one step lighter than a card
CARD_BORDER = "#1c2546"
HEADER_BG = "#0a1035"   # solid header (a thin blue line underneath keeps the UCL hint)
HEADER_LINE = "#2f45ff"
TEXT = "#e7eaf6"
MUTED = "#8a93b8"
GRIDLINE = "#19213f"
ACCENT = "#22d3ee"      # focus team
ACCENT_DIM = "#0e7490"  # focus team, older/background marks (3D skyline)
GOLD = "#fbbf24"        # second team (head-to-head) / favourite
GREY = "#3f4878"        # other teams
LIGHT_GREY = "#9aa6d1"  # other teams, highlighted group (e.g. over-performers)
REF = "#7f8ac4"         # reference lines
BAR = "#2c3870"         # neutral in-table bars (cyan is reserved for the focus team)
WIN, DRAW, LOSS = "#34d399", "#94a3b8", "#f87171"
# Smooth 256-step scale (5 colours alone give hard blocks). It stops at mid-blue, so
# white numbers stay readable on every cell.
HEAT_CMAP = list(interp_palette(["#0e1433", "#1e3a8a", "#2563eb", "#3b9be8"], 256))
FONT = "Inter, 'Segoe UI', system-ui, sans-serif"


def dark_style(plot, element) -> None:
    """Bokeh hook applied to every chart: dark card background, light text, soft grid."""
    fig = plot.state
    fig.background_fill_color = CARD_BG
    fig.border_fill_color = CARD_BG
    fig.outline_line_color = None
    fig.toolbar.autohide = True      # tools appear only when the mouse is over the chart
    fig.title.text_color = TEXT
    fig.title.text_font = FONT
    fig.title.text_font_size = "13.5px"
    fig.title.text_font_style = "bold"
    fig.title.align = "left"
    for ax in fig.axis:
        ax.axis_label_text_color = MUTED
        ax.axis_label_text_font = FONT
        ax.axis_label_text_font_size = "12px"
        ax.axis_label_text_font_style = "normal"
        ax.major_label_text_color = MUTED
        ax.major_label_text_font = FONT
        ax.major_label_text_font_size = "11.5px"
        ax.axis_line_color = GRIDLINE
        ax.major_tick_line_color = None
        ax.minor_tick_line_color = None
    for grid in fig.grid:
        grid.grid_line_color = GRIDLINE
        grid.grid_line_alpha = 1
    for legend in fig.legend:
        legend.background_fill_alpha = 0
        legend.border_line_color = None
        legend.label_text_color = MUTED
        legend.label_text_font = FONT
        legend.label_text_font_size = "12px"
    for obj in fig.right:            # heatmap colour bar
        if isinstance(obj, ColorBar):
            obj.background_fill_color = CARD_BG
            obj.major_label_text_color = MUTED
            obj.title_text_color = MUTED


CHART_OPTS = dict(hooks=[dark_style], toolbar="above", responsive=True)

# Shared settings for the Plotly (3D) charts, so they match the Bokeh ones.
PLOTLY_AXIS = dict(backgroundcolor=CARD_BG, gridcolor=GRIDLINE, zerolinecolor=GRIDLINE,
                   color=MUTED, showspikes=False)
PLOTLY_FONT = dict(family=FONT, color=MUTED)

# --- CSS -------------------------------------------------------------------------------
# Page-level CSS (template, fonts). Component internals use the stylesheets below,
# because Panel renders each component inside its own shadow DOM.
# 'tnum' = tabular numbers: every digit has the same width, so columns of numbers line up.
PAGE_CSS = f"""
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
body, #main, .main {{ background: {PAGE_BG} !important; }}
body {{ font-family: {FONT}; color: {TEXT}; font-feature-settings: "tnum"; }}
/* Solid navy header with a thin royal-blue line: a nod to the competition's colours
   only (no UEFA logo, wordmark, typeface or artwork, which are UEFA's trademarks). */
#header {{ background: {HEADER_BG} !important; border-bottom: 2px solid {HEADER_LINE};
          box-shadow: none !important; }}
.app-header .title {{ font-family: {FONT}; font-weight: 600 !important; font-size: 19px !important;
                     letter-spacing: -.2px; }}
"""

TABS_CSS = f"""
:host {{ --surface-color: transparent; }}
.bk-header {{ border-bottom: 1px solid {CARD_BORDER} !important; gap: 2px; }}
.bk-tab {{ font-family: {FONT}; font-size: 14px; font-weight: 500; color: {MUTED} !important;
          padding: 10px 14px !important; border: none !important; border-radius: 0;
          background: transparent !important; transition: color .12s; }}
.bk-tab:hover {{ color: {TEXT} !important; }}
.bk-tab.bk-active {{ color: {TEXT} !important; font-weight: 600;
                    box-shadow: inset 0 -2px 0 {ACCENT}; }}
"""

CARD_CSS = f"""
:host {{ background: {CARD_BG}; border: 1px solid {CARD_BORDER}; border-radius: 8px;
        padding: 14px 16px; }}
"""

HTML_CSS = f"""
:host {{ font-family: {FONT}; color: {TEXT}; font-feature-settings: "tnum"; }}
.hero h1 {{ font-size: 26px; font-weight: 700; margin: 4px 0 4px; letter-spacing: -.5px;
           color: {TEXT}; }}
.hero p {{ color: {MUTED}; margin: 0; font-size: 14px; }}
.tiles {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 10px; }}
.tile {{ background: {CARD_BG}; border: 1px solid {CARD_BORDER}; border-radius: 8px;
        padding: 12px 14px; }}
.tile .label {{ color: {MUTED}; font-size: 11px; font-weight: 600; letter-spacing: .7px;
               text-transform: uppercase; }}
.tile .value {{ font-size: 26px; font-weight: 600; color: {TEXT}; line-height: 1.2;
               margin-top: 6px; letter-spacing: -.5px; }}
.tile .sub {{ color: {MUTED}; font-weight: 500; font-size: 13px; }}
.takeaway {{ border-left: 2px solid {ACCENT}; background: {CARD_BG}; padding: 8px 14px;
            font-size: 14px; border-radius: 0 6px 6px 0; }}
.takeaway b {{ color: {TEXT}; font-weight: 600; }}
.muted {{ color: {MUTED}; font-size: 13px; }}
.section {{ font-size: 15px; font-weight: 600; }}
.focus .eyebrow {{ color: {MUTED}; font-size: 11px; font-weight: 600; letter-spacing: .7px; }}
.focus h2 {{ margin: 0; font-size: 26px; font-weight: 700; letter-spacing: -.4px; }}
.focus .country {{ color: {MUTED}; }}
.chips {{ display: flex; gap: 4px; margin-top: 8px; }}
.chip {{ width: 24px; height: 24px; border-radius: 4px; display: grid; place-items: center;
        font-weight: 700; font-size: 12px; color: #06101f; }}
.chip.W {{ background: {WIN}; }} .chip.D {{ background: {DRAW}; }} .chip.L {{ background: {LOSS}; }}
.stats {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px 16px; margin-top: 14px; }}
.stats div {{ border-top: 1px solid {CARD_BORDER}; padding-top: 6px; }}
.stats div span {{ display: block; color: {MUTED}; font-size: 11px; font-weight: 600;
                   text-transform: uppercase; letter-spacing: .7px; }}
.stats div b {{ font-size: 20px; font-weight: 600; }}
.vs {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
.vs td {{ padding: 8px 6px; border-bottom: 1px solid {CARD_BORDER}; }}
.vs td.a {{ text-align: right; color: {ACCENT}; width: 35%; }}
.vs td.b {{ text-align: left; color: {GOLD}; width: 35%; }}
.vs td.k {{ text-align: center; color: {MUTED}; font-size: 11px; font-weight: 600;
           text-transform: uppercase; letter-spacing: .7px; }}
.vs td.win {{ font-weight: 700; font-size: 16px; }}
.vs th {{ font-size: 20px; font-weight: 700; padding-bottom: 8px; }}
.vs th.a {{ text-align: right; color: {ACCENT}; }} .vs th.b {{ text-align: left; color: {GOLD}; }}
.oddsbar {{ display: flex; height: 34px; border-radius: 6px; overflow: hidden; font-weight: 700;
           font-size: 13px; margin: 8px 0 4px; }}
.oddsbar div {{ display: grid; place-items: center; color: #06101f; }}
.scards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 10px; }}
.scard {{ border: 1px solid {CARD_BORDER}; border-radius: 6px; padding: 10px 12px; }}
.scard.focus-team {{ border-color: {ACCENT}; }}
.scard h4 {{ margin: 0; font-size: 15px; font-weight: 600; display: flex;
            justify-content: space-between; }}
.scard h4 span {{ color: {MUTED}; font-weight: 400; font-size: 13px; }}
.srow {{ display: grid; grid-template-columns: 1fr auto; font-size: 13px; margin-top: 7px; }}
.srow .bar {{ grid-column: 1 / 3; height: 3px; background: {GRIDLINE}; border-radius: 2px; margin-top: 3px; }}
.srow .bar div {{ height: 3px; background: {REF}; border-radius: 2px; }}
.scard.focus-team .srow .bar div {{ background: {ACCENT}; }}
.story .step {{ color: {MUTED}; font-size: 11px; font-weight: 600; letter-spacing: .7px;
                display: flex; justify-content: space-between; }}
.story .tag {{ color: {ACCENT}; border: 1px solid {ACCENT}; border-radius: 3px; padding: 1px 6px;
               font-size: 10.5px; }}
.story h3 {{ font-size: 21px; font-weight: 700; letter-spacing: -.3px; margin: 10px 0 8px; }}
.story p {{ font-size: 14px; line-height: 1.55; color: {TEXT}; opacity: .9; }}
.story .notice {{ background: {RAISED}; border-left: 2px solid {ACCENT}; border-radius: 0 6px 6px 0;
                  padding: 10px 12px; font-size: 13.5px; color: {TEXT}; }}
.story .notice b {{ color: {ACCENT}; font-size: 10.5px; letter-spacing: .7px; }}
.footer {{ color: {MUTED}; font-size: 12px; text-align: center; padding: 12px 8px;
          border-top: 1px solid {CARD_BORDER}; margin-top: 8px; }}
.footer a {{ color: {TEXT}; text-decoration: underline; text-decoration-color: {CARD_BORDER}; }}
/* Fixtures ticker (next matchday, our own data + Elo odds): one compact row */
.fx {{ display: flex; align-items: stretch; gap: 10px; }}
.fx-head {{ flex: 0 0 auto; display: flex; flex-direction: column; justify-content: center;
            padding-right: 10px; border-right: 1px solid {CARD_BORDER}; font-size: 11px;
            color: {MUTED}; letter-spacing: .6px; line-height: 1.4; }}
.fx-head b {{ color: {TEXT}; font-size: 13px; letter-spacing: .3px; }}
.fx-row {{ display: flex; gap: 8px; overflow-x: auto; padding-bottom: 4px; flex: 1;
           scrollbar-width: thin; scrollbar-color: {CARD_BORDER} transparent; }}
.fx-card {{ flex: 0 0 158px; background: {CARD_BG}; border: 1px solid {CARD_BORDER};
            border-radius: 6px; padding: 6px 9px; font-size: 12.5px; }}
.fx-card.focus-team {{ border-color: {ACCENT}; }}
.fx-date {{ color: {MUTED}; font-size: 10.5px; margin-bottom: 2px; text-transform: uppercase;
            letter-spacing: .5px; display: flex; justify-content: space-between; }}
.fx-team {{ display: flex; justify-content: space-between; gap: 6px; line-height: 1.5; }}
.fx-team span {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.fx-team b {{ font-weight: 500; color: {MUTED}; }}
.fx-team.fav b {{ color: {TEXT}; font-weight: 600; }}
.fx-team.focus span, .fx-team.focus b {{ color: {ACCENT}; font-weight: 600; }}
"""

# Quiet buttons (raised surface, thin border); the accent shows only on hover/focus.
BUTTON_CSS = f"""
:host(.solid) .bk-btn, .bk-btn {{ font-family: {FONT}; font-weight: 500; font-size: 13.5px;
    border-radius: 6px; background: {RAISED} !important; color: {TEXT} !important;
    border: 1px solid {CARD_BORDER}; padding: 8px 12px; transition: border-color .12s; }}
.bk-btn:hover {{ border-color: {ACCENT}; color: {ACCENT} !important; }}
.bk-btn:disabled {{ color: {MUTED} !important; opacity: .5; }}
"""

# Dark inputs (Panel's defaults are white-on-white in this template).
SEARCH_CSS = f"""
input.bk-input {{ background: {CARD_BG}; color: {TEXT}; border: 1px solid {CARD_BORDER};
                  border-radius: 6px; font-family: {FONT}; font-size: 14px; }}
input.bk-input:focus {{ border-color: {ACCENT}; }}
/* !important: Panel's own select stylesheet otherwise wins (white text on white). */
select.bk-input {{ background-color: {RAISED} !important; color: {TEXT} !important;
                   border: 1px solid {CARD_BORDER}; border-radius: 6px; font-family: {FONT};
                   font-size: 14px; font-weight: 500; cursor: pointer; }}
select.bk-input:focus {{ border-color: {ACCENT}; }}
select.bk-input option, select.bk-input optgroup {{ background: {CARD_BG}; color: {TEXT}; }}
select.bk-input optgroup {{ color: {MUTED}; font-style: normal; }}
.bk-menu {{ background: {CARD_BG}; color: {TEXT}; border: 1px solid {CARD_BORDER}; }}
.bk-menu > .bk-active, .bk-menu > *:hover {{ background: {RAISED}; }}
"""

# League table (Tabulator). !important: the 'midnight' theme otherwise paints rows grey.
# Sort arrows show only on the sorted column, so short headers ('W', 'GD') aren't cut off.
TABLE_CSS = f"""
.tabulator {{ background: {CARD_BG}; border: none; font-family: {FONT}; font-size: 13.5px;
             font-feature-settings: "tnum"; }}
.tabulator .tabulator-header, .tabulator .tabulator-header .tabulator-col {{
    background: {CARD_BG} !important; color: {MUTED} !important; border-color: {CARD_BORDER} !important;
    font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: .6px; }}
.tabulator .tabulator-header {{ border-bottom: 1px solid {CARD_BORDER} !important; }}
.tabulator .tabulator-col .tabulator-col-sorter {{ display: none !important; }}
.tabulator .tabulator-col[aria-sort="ascending"] .tabulator-col-sorter,
.tabulator .tabulator-col[aria-sort="descending"] .tabulator-col-sorter {{ display: flex !important; }}
.tabulator .tabulator-col.tabulator-sortable .tabulator-col-title {{ padding-right: 0 !important; }}
.tabulator .tabulator-col .tabulator-col-content {{ padding: 8px 6px; }}
.tabulator-tableholder, .tabulator-table {{ background: {CARD_BG} !important; }}
.tabulator-row {{ background: {CARD_BG} !important; color: {TEXT}; border-bottom: 1px solid {GRIDLINE};
                 min-height: 34px; }}
.tabulator-row .tabulator-cell {{ border-right: none !important; padding: 7px 6px; }}
.tabulator-row.tabulator-row-even {{ background: {CARD_BG} !important; }}
.tabulator-row.tabulator-selected {{ background: #0c2a3a !important; box-shadow: inset 3px 0 0 {ACCENT}; }}
.tabulator-row:hover {{ background: {RAISED} !important; cursor: pointer; }}
.tabulator .tabulator-footer {{ background: {CARD_BG}; color: {MUTED}; border-color: {CARD_BORDER}; }}
"""

# Segmented controls (RadioButtonGroup): one quiet strip; the chosen option is a raised
# segment with cyan text, instead of Panel's solid-blue fill.
SEGMENT_CSS = f"""
.bk-btn-group .bk-btn, :host(.outline) .bk-btn {{ font-family: {FONT}; font-weight: 500;
    font-size: 13px; background: {CARD_BG} !important; color: {MUTED} !important;
    border: 1px solid {CARD_BORDER} !important; padding: 6px 12px; box-shadow: none !important; }}
.bk-btn-group .bk-btn:hover {{ color: {TEXT} !important; }}
.bk-btn-group .bk-btn.bk-active {{ background: {RAISED} !important; color: {ACCENT} !important;
    font-weight: 600; box-shadow: inset 0 -2px 0 {ACCENT} !important; }}
"""
