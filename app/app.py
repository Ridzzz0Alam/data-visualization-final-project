"""Europe's climate: why it is warming, where it warms fastest, and what it costs.

Panel + hvPlot/HoloViews (Bokeh). Run from the project root:
    panel serve app/app.py --show --autoreload

Reads only data/processed/ (build it with `python -m src.prepare`).

Layout
    sidebar  focus country (also set by clicking the tile maps), trend window, season,
             region filter, temperature baseline, loss metric
    header   four stat tiles for the focus country
    tabs     Q1 where | Q2 seasons | Q3 costs | Q4 warming vs losses | Q5 why | data & sources
"""

import json
import sys
from pathlib import Path

import holoviews as hv
import hvplot.pandas  # noqa: F401
import numpy as np
import pandas as pd
import panel as pn
from holoviews import dim
from panel.custom import JSComponent

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from src import clean_temperature, config  # noqa: E402
import theme  # noqa: E402  (SnowUI look for the frame: header, sidebar, cards, tabs, icons)

pn.extension("tabulator", sizing_mode="stretch_width", notifications=True)
hv.extension("bokeh")
# Each chart keeps its own axes: without this, charts on different tabs that share a dimension
# name (e.g. 'country' or 'year') would silently share ranges and category order.
# theme.style_bokeh gives every chart the SnowUI frame and keeps mouse-wheel zoom switched off.
hv.opts.defaults(*[getattr(hv.opts, e)(shared_axes=False, hooks=[theme.style_bokeh]) for e in
                   ["Curve", "Scatter", "HeatMap", "Rectangles", "Polygons", "Segments", "Labels", "Area", "Points", "VLine", "Overlay"]])

PLOT = dict(responsive=True, height=430, toolbar="above", fontscale=1.05, show_grid=True)

# Light or dark: the header toggle reloads the page with ?theme=dark, so this is decided per session.
# Data colours (anomalies, reds, El Nino) are the same in both modes. Only the "ink" colours change:
# the focus marker is black on a light page and near-white on a dark one, so it stays the
# highest-contrast mark either way.
DARK = theme.is_dark()
_P = theme.palette()
INK = _P["TEXT"] if DARK else config.HIGHLIGHT           # focus country outline / dot / marker
SECOND = _P["TEXT_2"] if DARK else config.TEXT_SECONDARY  # reference lines, labels
MUTED = "#6b7a93" if DARK else config.MUTED               # whiskers, stems, single years (mid grey on dark)
GAP = _P["CARD"]                                          # outline that separates marks


# ================================================================== data
def _load():
    d = config.PROCESSED_DIR
    if not (d / "temperature_monthly.parquet").exists():
        raise SystemExit("No processed data. Run: python -m src.prepare")
    names = ["temperature_monthly", "temperature_annual", "temperature_seasonal", "losses_country",
             "losses_year_hazard", "drivers_monthly", "drivers_annual", "lag_correlation", "eu27"]
    data = {}
    # optional table: older prepared folders may not have it -> empty table, the view falls back
    hz = d / "losses_hazard_totals.parquet"
    data["losses_hazard_totals"] = pd.read_parquet(hz) if hz.exists() else pd.DataFrame()
    for n in names:
        df = pd.read_parquet(d / f"{n}.parquet")
        data[n] = df.astype({c: object for c in df.columns if str(df[c].dtype) in ("string", "str")})
    data["log"] = pd.read_csv(d / "prep_log.csv")
    data["meta"] = json.loads((d / "metadata.json").read_text())
    return data


D = _load()
META = D["meta"]
EU = D["eu27"]


def _load_geo() -> dict:
    """Load simplified EU-27 country polygons (EPSG:3035 LAEA Europe) into NaN-separated rings."""
    path = config.REFERENCE_DIR / "eu27_geo.geojson"
    if not path.exists():
        return {}
    gj = json.loads(path.read_text(encoding="utf-8"))
    out = {}
    for feat in gj.get("features", []):
        c = feat["properties"]["country"]
        polys = feat["geometry"]["coordinates"]
        # HoloViews MultiPolygon format: exterior rings separated by NaN (no trailing NaN)
        xs = np.concatenate([np.append([p[0] for p in poly[0]], np.nan) for poly in polys])[:-1]
        ys = np.concatenate([np.append([p[1] for p in poly[0]], np.nan) for poly in polys])[:-1]
        out[c] = (xs, ys)
    return out


EU_GEO = _load_geo()
COUNTRIES = sorted(EU["country"])
REGIONS = sorted(EU["region"].unique())
MONTHLY, ANNUAL, SEASONAL = D["temperature_monthly"], D["temperature_annual"], D["temperature_seasonal"]
YEAR_MAX = int(ANNUAL.loc[ANNUAL["complete"], "year"].max())
COMPARE = [c for c in ["EU-27 mean", "World"] if c in set(ANNUAL["country"])]

METRICS = {
    "Losses per person (EUR)": ("losses_per_capita_eur", "EUR per person, {p}"),
    "Losses as % of GDP (yearly average)": ("losses_pct_gdp", "% of GDP per year, {p}"),
    "Total losses (million EUR)": ("losses_eur_m", "million EUR, {p}"),
    "Deaths per million people": ("fatalities_per_million", "deaths per million, {p}"),
}
PERIOD = f"{config.LOSSES_PERIOD[0]}–{config.LOSSES_PERIOD[1]}"

# ================================================================== widgets
w_country = pn.widgets.Select(name="", options=COUNTRIES,   # section label in the sidebar says what it is
                              value="Hungary" if "Hungary" in COUNTRIES else COUNTRIES[0])
w_start = pn.widgets.IntSlider(label="starts in", start=1950, end=2000, step=5,
                               value=config.DEFAULT_TREND_START)
w_season = pn.widgets.RadioButtonGroup(label="Season", options=list(config.SEASON_NAMES),
                                       value="Annual", button_type="light")
w_region = pn.widgets.MultiChoice(name="", options=REGIONS, placeholder="All EU-27")
w_baseline = pn.widgets.RadioButtonGroup(label="Temperature baseline",
                                         options=["1991–2020", "1951–1980"], value="1991–2020", button_type="light")
w_metric = pn.widgets.Select(name="", options=list(METRICS))
# Zooms only the charts that have years on their axis. Warming RATES keep the long trend window:
# over 6-10 years a trend mostly measures weather noise and El Nino, not climate change.
YEARS_SHOWN = {"All": None, "Last 30": 30, "Last 10": 10, "Last 6": 6}
w_years = pn.widgets.RadioButtonGroup(label="Years shown", options=list(YEARS_SHOWN), value="All",
                                      button_type="light")
w_map_mode = pn.widgets.RadioButtonGroup(label="Map style", options=["Geographic", "Tile grid"],
                                         value="Geographic" if EU_GEO else "Tile grid", button_type="light")
# fixed width: with the app-wide stretch_width the button took a whole line of the sticky bar
w_reset = pn.widgets.Button(label="Reset filters", stylesheets=[theme.BUTTON_CSS],
                            sizing_mode="fixed", width=130)
for _w in (w_country, w_start, w_season, w_region, w_baseline, w_metric, w_years, w_map_mode):
    _w.stylesheets = [theme.WIDGET_CSS]


def _reset(_):
    w_start.value, w_season.value, w_region.value = config.DEFAULT_TREND_START, "Annual", []
    w_baseline.value, w_metric.value, w_years.value = "1991–2020", list(METRICS)[0], "All"
    w_map_mode.value = "Geographic" if EU_GEO else "Tile grid"


w_reset.on_click(_reset)


def set_focus(country):
    """Map click -> focus country (the watcher below shows the notification)."""
    if country in COUNTRIES and country != w_country.value:
        w_country.value = country


def _announce_focus(event):
    # Watching the widget (not only map clicks) so the dropdown also confirms the new focus country
    if pn.state.notifications is not None:
        pn.state.notifications.info(f"Focus: {event.new}", duration=3000)


w_country.param.watch(_announce_focus, "value")


class KeepScroll(JSComponent):
    """Invisible helper: keeps the page's scroll position when a filter change rebuilds the views,
    but sends the page back to the top when a new chapter is opened from the sidebar.

    Why: each filter change replaces the charts, the page is briefly shorter, and the browser
    jumps back to the top - which defeats the sticky filter bar. This remembers where the *user*
    scrolled to and restores it once the new charts have their height again.
    """
    _esm = """
    export function render() {
      const main = document.getElementById('main');
      if (!main || main.dataset.keepScroll) return document.createElement('span');
      main.dataset.keepScroll = '1';
      let saved = main.scrollTop, userAt = 0;
      const mark = () => { userAt = Date.now(); };
      main.addEventListener('wheel', mark, {passive: true});
      main.addEventListener('touchmove', mark, {passive: true});
      // dragging the scrollbar (the click lands on #main itself) or scroll keys outside form fields
      main.addEventListener('mousedown', (e) => { if (e.target === main) mark(); });
      document.addEventListener('keydown', (e) => {
        const k = ['PageUp', 'PageDown', 'Home', 'End', 'ArrowUp', 'ArrowDown', ' '];
        // composedPath()[0] is the real target, even inside a widget's shadow DOM
        const t = e.composedPath()[0];
        if (k.includes(e.key) && !/INPUT|SELECT|TEXTAREA/.test(t?.tagName || '')) mark();
      });
      // a chapter link in the sidebar: the new chapter should start at the top, not keep the old position
      document.addEventListener('click', (e) => {
        if (e.composedPath().some((n) => n.classList && n.classList.contains('atlas-nav'))) {
          saved = 0;
          main.scrollTop = 0;
        }
      }, true);
      const userScrolling = () => Date.now() - userAt < 800;
      const restore = () => {
        if (!userScrolling() && Math.abs(main.scrollTop - saved) > 2) main.scrollTop = saved;
      };
      main.addEventListener('scroll', () => { if (userScrolling()) saved = main.scrollTop; else restore(); });
      // when rebuilt charts grow the page back, put the user where they were
      const ro = new ResizeObserver(restore);
      main.querySelectorAll('.card-margin').forEach((el) => ro.observe(el));
      return document.createElement('span');
    }
    """


# ================================================================== helpers
@pn.cache(max_items=40)
def trends_for(start: int) -> pd.DataFrame:
    t = clean_temperature.trends(ANNUAL, SEASONAL, start)
    return t.merge(EU[["country", "region", "iso2_eurostat", "tile_x", "tile_y"]], on="country", how="left")


def in_regions(df, regions):
    return df if not regions else df[df["region"].isin(regions)]


def baseline_adjust(df, baseline, value="anomaly"):
    if baseline == "1951–1980":
        return clean_temperature.rebaseline(df, 1951, 1980, value=value)
    return df[value]


def last_years(df, choice, col="year"):
    """Keep only the last N years of a table for display (N from the "Years shown" control).
    Rolling means are computed on the full series BEFORE this, so they are still 10-year means."""
    n = YEARS_SHOWN[choice]
    if n is None or df.empty:
        return df
    return df[df[col] > df[col].max() - n]


def empty(msg="Nothing to show for the current filters."):
    return pn.pane.Alert(msg, alert_type="light")


def chart_card(*items, **kwargs):
    """Vellum editorial plate for one chart (or a small group of related elements)."""
    return pn.Column(*items, styles=theme.CHART_CARD_STYLES, sizing_mode="stretch_width", **kwargs)


def callout_box(html, accent=theme.ACCENT):
    """Styled takeaway / reading-guide callout below a chart."""
    return pn.pane.HTML(theme.callout(html, accent=accent), sizing_mode="stretch_width")


def tile_map(df, value_col, title, cmap, clabel, fmt="{:+.2f}", symmetric=False):
    """EU-27 tile grid map: one square per country, clickable to set the focus country."""
    d = df.dropna(subset=["tile_x"]).copy()
    d["x0"], d["x1"] = d["tile_x"] - 0.46, d["tile_x"] + 0.46
    d["y0"], d["y1"] = -d["tile_y"] - 0.46, -d["tile_y"] + 0.46
    d["label"] = d["iso2_eurostat"] + "\n" + d[value_col].map(lambda v: "–" if pd.isna(v) else fmt.format(v))
    lo, hi = np.nanmin(d[value_col]), np.nanmax(d[value_col])
    dark = (d[value_col] - lo) / (hi - lo if hi > lo else 1) > 0.6       # white text on dark tiles
    d["text_color"] = np.where(dark, "#ffffff", "#191919")
    vmax = np.nanmax(np.abs(d[value_col])) if symmetric else None
    rects = hv.Rectangles(d, ["x0", "y0", "x1", "y1"], [value_col, "country", "region"]).opts(
        color=value_col, cmap=cmap, colorbar=True, clabel=clabel, line_color=GAP, line_width=2,
        tools=["hover", "tap"], nonselection_alpha=1.0, selection_line_color=INK,
        clim=(-vmax, vmax) if symmetric and np.isfinite(vmax) else (None, None),
    )
    focus = d[d["country"] == w_country.value]
    ring = hv.Rectangles(focus, ["x0", "y0", "x1", "y1"]).opts(
        fill_alpha=0, line_color=INK, line_width=4)
    labels = hv.Labels(d.assign(cx=d["tile_x"], cy=-d["tile_y"]), ["cx", "cy"], ["label", "text_color"]).opts(
        text_font_size="8.5pt", text_color="text_color")
    stream = hv.streams.Selection1D(source=rects)

    def on_tap(index):
        if index:
            set_focus(d.iloc[index[0]]["country"])
    stream.add_subscriber(on_tap)
    return (rects * ring * labels).opts(
        title=title, xaxis=None, yaxis=None, show_grid=False, frame_height=410,
        toolbar="above", data_aspect=1, show_frame=False)


def geo_map(df, value_col, title, cmap, clabel, symmetric=False):
    """Official EU-27 equal-area choropleth (Eurostat GISCO EPSG:3035), clickable to set focus."""
    if not EU_GEO:
        return tile_map(df, value_col, title, cmap, clabel, symmetric=symmetric)
    d = df[df["country"].isin(EU_GEO) & df[value_col].notna()].reset_index(drop=True)
    # Faint silhouette of all 27 EU countries underneath so regional filters keep geographic context
    base_items = [{"x": xs, "y": ys} for xs, ys in EU_GEO.values()]
    base = hv.Polygons(base_items).opts(
        fill_color=_P["HOVER"], line_color=_P["BORDER"], line_width=0.7, tools=[])
    items = []
    for _, r in d.iterrows():
        xs, ys = EU_GEO[r["country"]]
        items.append({"x": xs, "y": ys, value_col: float(r[value_col]),
                      "country": r["country"], "region": r["region"]})
    vmax = np.nanmax(np.abs(d[value_col])) if symmetric and len(d) else None
    polys = hv.Polygons(items, vdims=[value_col, "country", "region"]).opts(
        color=value_col, cmap=cmap, colorbar=True, clabel=clabel,
        line_color=GAP, line_width=0.9, tools=["hover", "tap"],
        nonselection_alpha=1.0, selection_line_color=INK,
        clim=(-vmax, vmax) if symmetric and vmax is not None and np.isfinite(vmax) else (None, None),
    )
    focus_items = [it for it in items if it["country"] == w_country.value]
    ring = (hv.Polygons(focus_items).opts(fill_alpha=0, line_color=INK, line_width=2.8, tools=[])
            if focus_items else hv.Overlay())
    stream = hv.streams.Selection1D(source=polys)

    def on_tap(index):
        if index and index[0] < len(d):
            set_focus(d.iloc[index[0]]["country"])
    stream.add_subscriber(on_tap)
    return (base * polys * ring).opts(
        title=title, xaxis=None, yaxis=None, show_grid=False, frame_height=410,
        toolbar="above", data_aspect=1, show_frame=False)


def eu_map(df, value_col, title, cmap, clabel, fmt="{:+.2f}", symmetric=False, map_mode="Geographic"):
    if map_mode == "Geographic" and EU_GEO:
        return geo_map(df, value_col, title, cmap, clabel, symmetric=symmetric)
    return tile_map(df, value_col, title, cmap, clabel, fmt=fmt, symmetric=symmetric)


# ================================================================== stat tiles
def tiles(country, start, season):
    t = trends_for(start)
    row = t[(t["country"] == country) & (t["season"] == season)]
    eu = t[(t["country"] == "EU-27 mean") & (t["season"] == season)]
    rate = f"{row['trend_per_decade'].iloc[0]:+.2f} °C" if len(row) else "n/a"
    rate_note = (f"per decade since {start} (± {2 * row['trend_se'].iloc[0]:.2f}), {config.SEASON_NAMES[season].lower()}"
                 if len(row) else "")
    eu_rate = f"{eu['trend_per_decade'].iloc[0]:+.2f} °C" if len(eu) else "n/a"
    m = MONTHLY[MONTHLY["country"] == country].sort_values("date").tail(12)
    last12 = f"{m['anomaly'].mean():+.2f} °C" if len(m) == 12 else "n/a"
    last12_note = f"{m['date'].min():%b %Y} – {m['date'].max():%b %Y} vs 1991–2020" if len(m) == 12 else ""
    dm = D["drivers_monthly"].dropna(subset=["co2_ppm"]).tail(1)
    de = D["drivers_monthly"].dropna(subset=["enso"]).tail(1)
    co2 = f"{dm['co2_ppm'].iloc[0]:.1f} ppm" if len(dm) else "n/a"
    enso_note = f"{META['enso_index']} {de['enso'].iloc[0]:+.1f} ({de['phase'].iloc[0]}) in {de['date'].iloc[0]:%b %Y}" if len(de) else ""
    co2_label = f"Atmospheric CO₂ · {dm['date'].iloc[0]:%b %Y}" if len(dm) else "Atmospheric CO₂"
    ratio = _ratio_text(t, season)
    season_txt = config.SEASON_NAMES[season].lower()
    if len(row) and len(m) == 12:
        headline = (
            f"<strong>{country}</strong> is warming at <strong>{rate}/decade</strong> since {start} "
            f"({season_txt}), while the EU-27 average is {eu_rate}/decade"
            + (f" ({ratio})" if ratio else "")
            + f", with the last 12 months at <strong>{last12}</strong> vs 1991–2020."
        )
    else:
        headline = f"EU-27 average warming rate since {start} ({season_txt}) is <strong>{eu_rate}/decade</strong>."
    return pn.pane.HTML(
        theme.kpi_ledger([
            ("01", f"{country} · warming rate", rate, rate_note),
            ("02", "EU-27 average rate", eu_rate, f"same window and season, {ratio}" if ratio else "same window and season"),
            ("03", f"{country} · last 12 months", last12, last12_note),
            ("04", co2_label, co2, enso_note),
        ], headline=headline),
        sizing_mode="stretch_width",
    )


def _ratio_text(t, season):
    eu = t[(t["country"] == "EU-27 mean") & (t["season"] == season)]["trend_per_decade"]
    w = t[(t["country"] == "World") & (t["season"] == season)]["trend_per_decade"]
    if len(eu) and len(w) and w.iloc[0] > 0:
        return f"{eu.iloc[0] / w.iloc[0]:.1f}× the global rate"
    return ""


# ================================================================== Q1 where
def q1(start, season, regions, baseline, country, years, map_mode="Geographic"):
    t = trends_for(start)
    s = t[t["season"] == season]
    countries = in_regions(s[s["region"].notna()], regions)
    if countries.empty:
        return empty()
    title_map = f"Q1 · Warming rate {config.SEASON_NAMES[season].lower()}, °C per decade since {start} (click a country)"
    m = eu_map(countries, "trend_per_decade", title_map, config.SEQ_REDS, "°C / decade", map_mode=map_mode)

    ranked = countries.sort_values("trend_per_decade")
    ranked = ranked.assign(lo=ranked["trend_per_decade"] - 2 * ranked["trend_se"],
                           hi=ranked["trend_per_decade"] + 2 * ranked["trend_se"],
                           is_focus=ranked["country"] == country)
    whiskers = hv.Segments(ranked, ["lo", "country", "hi", "country"]).opts(color=MUTED, line_width=2)
    dots = hv.Scatter(ranked, "trend_per_decade", ["country", "is_focus", "trend_se", "n_years"]).opts(
        color=dim("is_focus").categorize({True: INK, False: config.WARM}),
        size=dim("is_focus").categorize({True: 13, False: 8}), tools=["hover"])
    refs = []
    for name, dash in [("EU-27 mean", "dashed"), ("World", "dotted")]:
        r = s[s["country"] == name]
        if len(r):
            refs.append(hv.VLine(r["trend_per_decade"].iloc[0]).opts(color=SECOND, line_dash=dash))
            refs.append(hv.Text(r["trend_per_decade"].iloc[0], ranked["country"].iloc[0], f" {name}",
                                halign="left", fontsize=9).opts(color=SECOND))
    whiskers, dots = whiskers.redim.values(country=ranked["country"].tolist()), dots.redim.values(country=ranked["country"].tolist())
    rank_plot = (whiskers * dots * hv.Overlay(refs)).opts(
        **{**PLOT, "height": 560}, title="Ranking (whiskers = ±2 standard errors)",
        xlabel="°C per decade", ylabel="")

    a = ANNUAL[ANNUAL["complete"] & ANNUAL["country"].isin(countries["country"])].copy()
    a["value"] = baseline_adjust(a, baseline)
    a["row"] = a["country"].map(lambda c: f"▶ {c}" if c == country else c)    # mark the focus country
    order = [f"▶ {c}" if c == country else c for c in ranked["country"]]
    vmax = np.nanpercentile(np.abs(a["value"]), 98)     # from all years, so colours mean the same in every zoom
    a = last_years(a, years)
    stripes = a.hvplot.heatmap(
        x="year", y="row", C="value", cmap=config.DIVERGING, clim=(-vmax, vmax), colorbar=True,
        responsive=True, height=max(320, 22 * len(order)), clabel=f"°C vs {baseline}",
        title=f"Climate stripes: every country, every year since {int(a['year'].min())} (sorted by warming rate)",
        xlabel="", ylabel="", hover_cols=["value"],
    ).opts(toolbar="above").redim.values(row=order)
    return pn.Column(
        pn.Row(chart_card(pn.pane.HoloViews(m)), chart_card(pn.pane.HoloViews(rank_plot)), styles={"gap": "16px"}),
        chart_card(
            pn.pane.HoloViews(stripes),
            callout_box(
                "<strong>How to read climate stripes:</strong> each vertical bar is one year's average temperature compared with "
                "the baseline (blue = cooler, red = warmer; white gaps are years with missing months, left out rather than guessed). "
                "Rows are sorted by warming rate, so the fastest-warming countries sit at the top. "
                "The focus country is marked with <strong>▶</strong>."
            ),
        ),
        styles={"gap": "16px", "padding-top": "14px"},
    )


# ================================================================== Q2 seasons
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def q2(start, regions, baseline, country, years):
    m = MONTHLY[MONTHLY["country"] == country].copy()
    if m.empty:
        return empty()
    m["value"] = baseline_adjust(m, baseline)
    by = m.groupby(["decade", "month"], as_index=False)["value"].mean()
    by["month_name"] = by["month"].map(lambda i: MONTH_NAMES[i - 1])
    by["decade_label"] = by["decade"].astype(str) + "s"
    vmax = np.nanmax(np.abs(by["value"]))
    heat = by.hvplot.heatmap(
        x="month_name", y="decade_label", C="value", cmap=config.DIVERGING, clim=(-vmax, vmax),
        responsive=True, height=430, colorbar=True, clabel=f"°C vs {baseline}",
        title=f"Q2 · {country}: average anomaly by month and decade", xlabel="", ylabel="",
    ).redim.values(month_name=MONTH_NAMES).opts(toolbar="above")

    t = trends_for(start)
    s = in_regions(t[(t["season"] != "Annual") & t["region"].notna()], regions)
    short = {"DJF": "Winter", "MAM": "Spring", "JJA": "Summer", "SON": "Autumn"}
    s = s.assign(season_short=s["season"].map(short),
                 row=s["country"].map(lambda c: f"▶ {c}" if c == country else c))
    order = (s[s["season"] == "JJA"].sort_values("trend_per_decade")["row"].tolist())
    smax = np.nanmax(np.abs(s["trend_per_decade"])) if len(s) else 1
    season_map = s.hvplot.heatmap(
        x="season_short", y="row", C="trend_per_decade", cmap=config.DIVERGING, clim=(-smax, smax),
        responsive=True, height=max(430, 20 * len(order)), colorbar=True, clabel="°C / decade",
        title=f"Warming rate by season since {start} (sorted by summer)", xlabel="", ylabel="",
    ).redim.values(season_short=list(short.values()),
                   row=order).opts(toolbar="above")

    ss = SEASONAL[(SEASONAL["country"] == country) & SEASONAL["complete"]].copy()
    ss["value"] = baseline_adjust(ss, baseline, value="anomaly")
    panels = []
    for code in ["DJF", "MAM", "JJA", "SON"]:
        g = ss[ss["season"] == code].sort_values("year")
        g = g.assign(rolling=g["value"].rolling(10, center=True, min_periods=5).mean())
        g = last_years(g, years)
        pts = hv.Scatter(g, "year", ["value"]).opts(color=MUTED, size=4, tools=["hover"])
        line = hv.Curve(g, "year", "rolling").opts(color=config.WARM, line_width=2.5)
        panels.append((pts * line).opts(title=config.SEASON_NAMES[code], height=230, responsive=True,
                                        xlabel="", ylabel="°C", show_grid=True, toolbar=None))
    small = hv.Layout(panels).cols(4).opts(shared_axes=True)
    return pn.Column(
        pn.Row(chart_card(pn.pane.HoloViews(heat)), chart_card(pn.pane.HoloViews(season_map)), styles={"gap": "16px"}),
        chart_card(
            callout_box(
                f"<strong>{country}, season by season:</strong> grey dots show individual years and the red curve is a "
                "10-year rolling mean. Axes are shared across all four seasons so magnitudes compare directly."
            ),
            pn.pane.HoloViews(small),
        ),
        styles={"gap": "16px", "padding-top": "14px"},
    )


# ================================================================== Q3 costs
def q3(metric, regions, country, years, map_mode="Geographic"):
    col, unit = METRICS[metric]
    lc = D["losses_country"].merge(EU[["country", "region", "iso2_eurostat", "tile_x", "tile_y"]], on="country")
    lc = in_regions(lc, regions)
    if lc.empty:
        return empty()
    fmt = "{:,.0f}" if lc[col].abs().max() >= 10 else "{:.2f}"
    m = eu_map(lc, col, f"Q3 · {metric}, {PERIOD} (click a country)", config.SEQ_REDS, unit.format(p=PERIOD),
               fmt=fmt, map_mode=map_mode)

    r = lc.sort_values(col).assign(is_focus=lambda x: x["country"] == country, zero=0.0)
    stems = hv.Segments(r, ["zero", "country", col, "country"]).opts(color=MUTED, line_width=2)
    hover = [c for c in ["country", "is_focus", "losses_eur_m", "fatalities", "population_avg"] if c != col]
    dots = hv.Scatter(r, col, hover).opts(
        color=dim("is_focus").categorize({True: INK, False: config.WARM}),
        size=dim("is_focus").categorize({True: 13, False: 8}), tools=["hover"])
    order = r["country"].tolist()
    stems, dots = stems.redim.values(country=order), dots.redim.values(country=order)
    lolli = (stems * dots).opts(**{**PLOT, "height": 560}, title=f"Ranking: {metric.lower()}",
                                xlabel=unit.format(p=PERIOD), ylabel="")

    y = D["losses_year_hazard"].copy()
    hz_order = sorted(y["hazard"].unique())
    heat = last_years(y, years).hvplot.heatmap(x="year", y="hazard", C="losses_eur_m", cmap=config.SEQ_REDS, colorbar=True,
                            responsive=True, height=260, clabel="million EUR", xlabel="", ylabel="",
                            title="EU-27 losses per year by type of hazard").redim.values(hazard=hz_order).opts(toolbar="above")
    # min_count=1: a year with no recorded deaths stays empty (NaN) instead of showing 0
    tot = y.groupby("year", as_index=False)[["losses_eur_m", "fatalities"]].sum(min_count=1)
    tot["rolling"] = tot["losses_eur_m"].rolling(10, min_periods=5).mean()
    tot = last_years(tot, years)
    tot_vdims = ["losses_eur_m"] + (["fatalities"] if tot["fatalities"].notna().any() else [])
    total = (hv.Scatter(tot, "year", tot_vdims).opts(color=MUTED, size=6, tools=["hover"])
             * hv.Curve(tot, "year", "rolling", label="10-year rolling mean").opts(color=config.WARM, line_width=2.5)).opts(
        responsive=True, height=280, title="EU-27 total losses per year (dots) and 10-year rolling mean",
        xlabel="", ylabel="million EUR", show_grid=True, toolbar="above", legend_position="top_left")
    # The EEA gives deaths per hazard only as period totals -> use that table when present
    ht = D["losses_hazard_totals"]
    by_h = (ht.set_index("hazard")[["losses_eur_m", "fatalities"]] if len(ht)
            else y.groupby("hazard")[["losses_eur_m", "fatalities"]].sum(min_count=1))
    share = (by_h / by_h.sum() * 100).round(0)
    has_deaths = share["fatalities"].notna().all()
    note_html = " &nbsp;·&nbsp; ".join(
        f"<strong>{h}:</strong> {share.loc[h, 'losses_eur_m']:.0f}% of losses"
        + (f", {share.loc[h, 'fatalities']:.0f}% of deaths" if has_deaths else "")
        for h in share.index
    )
    note_html = "<strong>Share of EU-27 total (whole period):</strong> " + note_html + ("" if has_deaths else " (no death data per hazard)")
    return pn.Column(
        pn.Row(chart_card(pn.pane.HoloViews(m)), chart_card(pn.pane.HoloViews(lolli)), styles={"gap": "16px"}),
        chart_card(pn.pane.HoloViews(total)),
        chart_card(pn.pane.HoloViews(heat), callout_box(note_html)),
        styles={"gap": "16px", "padding-top": "14px"},
    )


# ================================================================== Q4 warming vs losses
def q4(start, season, metric, regions, country):
    col, unit = METRICS[metric]
    t = trends_for(start)
    d = (t[t["season"] == season][["country", "trend_per_decade", "region", "iso2_eurostat"]]
         .merge(D["losses_country"], on="country"))
    d = in_regions(d, regions).dropna(subset=["trend_per_decade", col])
    if len(d) < 3:
        return empty("Too few countries for a comparison with these filters.")
    rho = d["trend_per_decade"].rank().corr(d[col].rank())
    ls = hv.link_selections.instance(unselected_alpha=0.15)
    pts = d.hvplot.scatter(x="trend_per_decade", y=col, logy=True, color=config.WARM, size=90,
                           hover_cols=[c for c in ["country", "region", "losses_eur_m", "fatalities"] if c != col],
                           responsive=True, height=480, line_color=GAP,
                           xlabel=f"Warming rate since {start}, °C per decade ({config.SEASON_NAMES[season].lower()})",
                           ylabel=unit.format(p=PERIOD) + " (log scale)",
                           title=f"Q4 · Do the fastest-warming countries lose the most?  Spearman ρ = {rho:.2f}, n = {len(d)}")
    linked = ls(pts)
    # Labels go right of the dot; if that box would overlap a label already placed, try the left
    # side. A box is an x-interval of about one label width; "same row" = close in log y.
    xr = d["trend_per_decade"].max() - d["trend_per_decade"].min() or 1
    w, gap = 0.035 * xr, 0.006 * xr          # label width and gap between dot and label (x units)
    pos = d.assign(ly=np.log10(d[col].clip(lower=1e-9))).sort_values("trend_per_decade")
    boxes, side = [], {}

    def free(x0, x1, y):
        return all(not (x0 < b1 and b0 < x1 and abs(y - by) < 0.05) for b0, b1, by in boxes)

    for i, r in pos.iterrows():
        x, y = r["trend_per_decade"], r["ly"]
        right, left = (x + gap, x + gap + w), (x - gap - w, x - gap)
        side[i] = "right" if free(*right, y) or not free(*left, y) else "left"
        boxes.append((*(right if side[i] == "right" else left), y))
    d = d.assign(side=pd.Series(side))
    lab_opts = dict(text_font_size="8pt", text_color=SECOND)
    labels = (hv.Labels(d[d["side"] == "right"], ["trend_per_decade", col], "iso2_eurostat")
              .opts(xoffset=gap, text_align="left", **lab_opts)
              * hv.Labels(d[d["side"] == "left"], ["trend_per_decade", col], "iso2_eurostat")
              .opts(xoffset=-gap, text_align="right", **lab_opts))
    f = d[d["country"] == country]
    ring = hv.Scatter(f, "trend_per_decade", col).opts(size=22, fill_alpha=0, line_color=INK, line_width=3)
    plot = (linked * labels * ring).opts(toolbar="above", show_grid=True)

    def table(_):
        sel = ls.filter(d) if ls.selection_expr is not None else d
        cols = list(dict.fromkeys(["country", "region", "trend_per_decade", col, "losses_eur_m", "fatalities", "population_avg"]))
        # readable headings; the chosen loss measure uses its dropdown name (last, so it wins if it repeats a column)
        titles = {"country": "Country", "region": "Region", "trend_per_decade": f"°C / decade since {start}",
                  "losses_eur_m": f"Total losses {PERIOD}, M EUR", "fatalities": f"Deaths {PERIOD}",
                  "population_avg": "Population (average)", col: metric}
        return pn.Column(pn.pane.Markdown(f"**{len(sel)} countries selected** - drag a box on the chart; double-click to clear."),
                         pn.widgets.Tabulator(sel[cols].sort_values(col, ascending=False)
                                              .round({"trend_per_decade": 3, col: 2, "losses_eur_m": 0, "fatalities": 0, "population_avg": 0}),
                                              show_index=False, formatters={"population_avg": {"type": "money", "precision": 0}},
                                              titles=titles,
                                              disabled=True, layout="fit_columns", page_size=10, pagination="local",
                                              **theme.TABLE_KW))
    note_html = (
        "<strong>Why Spearman rank correlation?</strong> With 27 countries and heavily skewed losses, rank correlation is robust to outliers. "
        "Losses also depend heavily on exposure, wealth, river floods, and storms, so a weak correlation with warming rate is itself an insight."
    )
    return pn.Column(
        chart_card(pn.pane.HoloViews(plot), callout_box(note_html, accent="#2563eb")),
        chart_card(pn.bind(table, ls.param.selection_expr)),
        styles={"gap": "16px", "padding-top": "14px"},
    )


# ================================================================== Q5 why
w_q5_series = pn.widgets.RadioButtonGroup(
    label="Temperature series", options=[c for c in ["EU-27 mean", "World"] if c in COMPARE],
    button_type="light", stylesheets=[theme.WIDGET_CSS], width=240)


def q5(series, years):
    a = D["drivers_annual"].copy()
    col = "temp_" + series.lower().replace("-", "").replace(" ", "_")
    if col not in a or a[col].dropna().empty:
        return empty("Temperature series not available.")
    a = a.dropna(subset=[col, "co2_ppm"])
    slope, intercept = np.polyfit(a["co2_ppm"], a[col], 1)
    xs = np.linspace(a["co2_ppm"].min(), a["co2_ppm"].max(), 20)
    fit = hv.Curve((xs, slope * xs + intercept), "co2_ppm", col, label="trend with CO₂").opts(
        color=SECOND, line_dash="dashed")
    pts = hv.Scatter(a, "co2_ppm", [col, "year", "enso", "phase"]).opts(
        color="phase", cmap=config.PHASE_COLORS, size=9, line_color=GAP, tools=["hover"], legend_position="top_left",
        show_legend=True)
    a["residual"] = a[col] - (slope * a["co2_ppm"] + intercept)
    above = a.groupby("phase")["residual"].mean()
    m = D["drivers_monthly"].dropna(subset=["co2_ppm", col]).tail(12)
    star = hv.Overlay()
    if len(m) == 12:
        last = pd.DataFrame({"co2_ppm": [m["co2_ppm"].mean()], col: [m[col].mean()],
                             "label": [f"last 12 months\n({m['date'].min():%b %Y}–{m['date'].max():%b %Y})"]})
        star = (hv.Scatter(last, "co2_ppm", col).opts(marker="star", size=22, color=INK)
                * hv.Labels(last, ["co2_ppm", col], "label").opts(text_align="right", xoffset=-1.5, text_font_size="9pt",
                                                                    text_color=INK))
    scatter = (fit * pts * star).opts(
        **PLOT, padding=0.08, title=f"Q5 · {series} temperature rises with CO₂ while El Niño years sit above the line",
        xlabel="Atmospheric CO₂ (ppm, annual mean, Mauna Loa)", ylabel="°C vs 1991–2020")

    lags = D["lag_correlation"]
    best = lags.loc[lags["correlation"].idxmax()] if len(lags) else None
    lag_plot = (hv.Curve(lags, "lag_months", "correlation").opts(color=config.PHASE_COLORS["El Niño"], line_width=2.5)
                * hv.Scatter(lags, "lag_months", "correlation").opts(color=config.PHASE_COLORS["El Niño"], size=7, tools=["hover"])
                * (hv.VLine(best["lag_months"]).opts(color=SECOND, line_dash="dotted") if best is not None else hv.Overlay())
                ).opts(responsive=True, height=300, show_grid=True, toolbar="above",
                       title=f"Temperature responds to El Niño after ~{int(best['lag_months'])} months" if best is not None else "",
                       xlabel="months after the El Niño index", ylabel="correlation (CO₂ trend removed)")

    ann = ANNUAL[ANNUAL["complete"] & ANNUAL["country"].isin(COMPARE)].copy()
    ann["rolling"] = ann.groupby("country")["anomaly"].transform(lambda s: s.rolling(10, center=True, min_periods=5).mean())
    ann = last_years(ann, years)
    colors = {"EU-27 mean": config.WARM, "World": SECOND}
    curves = [hv.Curve(g, "year", "rolling", label=f"{c} (10-yr mean)").opts(color=colors[c], line_width=2.5)
              * hv.Scatter(g, "year", "anomaly").opts(color=colors[c], alpha=0.35, size=4, tools=["hover"])
              for c, g in ann.groupby("country")]
    europe_vs_world = hv.Overlay(curves).opts(
        responsive=True, height=300, show_grid=True, toolbar="above", legend_position="top_left",
        title="Europe warms faster than the world", xlabel="", ylabel="°C vs 1991–2020")

    meta_lag = (f"In this data, temperature (after removing the CO₂ trend) correlates most strongly with the El Niño index "
                f"<strong>{int(best['lag_months'])} months later</strong> (r = {best['correlation']:.2f}). " if best is not None else "")
    phase_txt = " · ".join(f"{p}: <strong>{above.get(p, np.nan):+.2f} °C</strong>" for p in ["El Niño", "Neutral", "La Niña"] if p in above)
    explain_html = f"""
    <div style="display:grid;gap:8px">
      <div><strong>Reading these charts</strong></div>
      <ul style="margin:0;padding-left:18px;display:grid;gap:4px">
        <li><strong>Long-term cause:</strong> temperature climbs with atmospheric CO₂ (dashed line). Greenhouse gases trap more heat every year.</li>
        <li><strong>Short-term boost:</strong> years are coloured by the El Niño index. Average distance from the CO₂ line by phase: {phase_txt}. {meta_lag}</li>
        <li><strong>Europe vs the world:</strong> see the bottom-right chart and the "EU-27 average rate" KPI card.</li>
      </ul>
      <div style="padding-top:6px;border-top:1px solid {theme.BORDER};color:{theme.TEXT_2}">
        <strong>Correlation ≠ causation:</strong> a dashboard shows that these series move <em>together</em>; proving cause and effect
        relies on climate-science attribution studies. The main scientific explanations for Europe's faster warming
        (land warming faster than ocean, the nearby fast-warming Arctic, cleaner air letting more sunlight through, and
        changing weather patterns) come from the literature cited in the README, not from these charts alone.
      </div>
    </div>"""
    series_bar = pn.Row(
        pn.pane.HTML(f'<span style="font:600 12.5px/20px {theme.FONT};color:{theme.TEXT_2};'
                     f'text-transform:uppercase;letter-spacing:.04em">Temperature series</span>',
                     margin=(8, 8, 0, 0)),
        w_q5_series,
        align="center",
    )
    return pn.Column(
        chart_card(series_bar, pn.pane.HoloViews(scatter)),
        pn.Row(chart_card(pn.pane.HoloViews(lag_plot)), chart_card(pn.pane.HoloViews(europe_vs_world)), styles={"gap": "16px"}),
        callout_box(explain_html, accent="#0d9488"),
        styles={"gap": "16px", "padding-top": "14px"},
    )


# ================================================================== data & sources
def sources_tab():
    m = META
    md = f"""
### Data sources
| Data | Provider | Coverage in this build |
|---|---|---|
| Monthly 2 m temperature anomalies by country (ERA5 reanalysis) | Copernicus Climate Change Service, processed by [Our World in Data]({m['sources']['temperature']}) | {m['temperature_first_year']} → {m['temperature_last_month']} |
| Atmospheric CO₂, Mauna Loa | [NOAA Global Monitoring Laboratory]({m['sources']['co2']}) | → {m['co2_last_month']} |
| El Niño index ({m['enso_index']}) | [NOAA Climate Prediction Center]({m['sources']['enso']}) | → {m['enso_last_month']} |
| Economic losses and fatalities from weather- and climate-related extremes | [European Environment Agency]({m['sources']['losses']}) | {m['losses_period'][0]}–{m['losses_period'][1]}, {m['countries_with_losses']} EU countries |
| Population on 1 January; GDP at current prices | {m['sources']['eurostat']} | used for per-person and % of GDP measures |
| EU-27 country boundaries (1:20M, EPSG:3035 LAEA Europe) | [Eurostat GISCO](https://ec.europa.eu/eurostat/web/gisco/geodata/administrative-units/countries) (© EuroGeographics) | 27 EU member states (overseas territories excluded for Europe frame) |

Prepared on {m['prepared_on']}. Anomalies are relative to 1991–2020 unless the baseline switch says otherwise.

### Limitations
* Country temperatures are area averages of a gridded reanalysis; small countries (Malta, Luxembourg, Cyprus) are covered by few grid cells.
* The EU-27 mean is a simple average of countries (not area-weighted).
* Trend uncertainty (±2 standard errors) ignores autocorrelation, so it is somewhat too narrow.
* Loss data depend on reporting and exposure (more assets = more to lose); per-person and % of GDP measures reduce, but do not remove, this effect.
* Correlation is not causation: see the note under Q5.
"""
    return pn.Column(
        chart_card(pn.pane.Markdown(md)),
        chart_card(
            pn.pane.Markdown("### Data-preparation log"),
            pn.widgets.Tabulator(D["log"], show_index=False, disabled=True, layout="fit_data_table",
                                 titles={c: c.replace("_", " ").capitalize() for c in D["log"].columns},
                                 **theme.TABLE_KW),
        ),
        styles={"gap": "16px", "padding-top": "14px"},
    )


# ================================================================== layout
def _fctrl(label, icon, widget, min_width=160):
    """One labeled control inside the top horizontal filter bar."""
    return pn.Column(
        pn.pane.HTML(theme.filter_label(label, icon), margin=(0, 0, 0, 0)),
        widget,
        margin=(0, 0, 0, 0),
        styles={"flex": f"1 1 {min_width}px", "min-width": f"{min_width}px", "gap": "2px"},
    )


filter_bar = pn.Column(
    pn.pane.HTML(theme.stripe_bar(), margin=(0, 0, 0, 0)),
    pn.FlexBox(
        _fctrl("Focus country · or click a map", "mappin", w_country, min_width=190),
        _fctrl("Regions", "globehemisphereeast", w_region, min_width=220),
        _fctrl("Trend window", "calendar", w_start, min_width=210),
        pn.Column(
            pn.Spacer(height=12),
            w_reset,
            margin=(0, 0, 0, 0), sizing_mode="fixed", width=130,
            styles={"flex": "0 0 auto"},
        ),
        flex_wrap="wrap",
        align_items="flex-start",
        styles={"gap": "12px 16px", "width": "100%"},
    ),
    pn.FlexBox(
        _fctrl("Season", "sun", w_season, min_width=230),
        _fctrl("Baseline", "thermometer", w_baseline, min_width=175),
        _fctrl("Years shown", "chartline", w_years, min_width=220),
        _fctrl("Map style (Q1, Q3)", "mappin", w_map_mode, min_width=175),
        _fctrl("Loss measure (Q3, Q4)", "coins", w_metric, min_width=215),
        flex_wrap="wrap",
        align_items="flex-start",
        styles={"gap": "8px 16px", "width": "100%", "margin-top": "6px",
                "padding-top": "6px", "border-top": f"1px solid {theme.BORDER_SOFT}"},
    ),
    styles=theme.FILTER_BAR_STYLES,
    sizing_mode="stretch_width",
    # class is the hook for the sticky rule in theme.RAW_CSS: the bar stays visible while scrolling,
    # so filters can be changed without scrolling back to the top
    css_classes=["atlas-filter-bar"],
)

# Left-sidebar editorial chapter navigation (replaces the old horizontal tabs)
NAV_PAGES = [
    "01 · Where it warms",
    "02 · Changing seasons",
    "03 · Climate costs",
    "04 · Warming vs losses",
    "05 · Why it warms",
    "06 · Data & sources",
]
_PAGE_KEYS = {"q1": 0, "q2": 1, "q3": 2, "q4": 3, "q5": 4, "sources": 5}
_arg_page = (pn.state.session_args.get("page", [b""])[0].decode("utf-8", "ignore").lower()
             if pn.state.session_args else "")
w_page = pn.widgets.RadioButtonGroup(
    label="Navigation", options=NAV_PAGES, value=NAV_PAGES[_PAGE_KEYS.get(_arg_page, 0)],
    orientation="vertical", button_type="light",
    stylesheets=[theme.NAV_CSS], sizing_mode="stretch_width",
    css_classes=["atlas-nav"],   # KeepScroll uses this: a new chapter starts at the top of the page
)
PAGES = {
    "01 · Where it warms": pn.bind(q1, w_start, w_season, w_region, w_baseline, w_country, w_years, w_map_mode),
    "02 · Changing seasons": pn.bind(q2, w_start, w_region, w_baseline, w_country, w_years),
    "03 · Climate costs": pn.bind(q3, w_metric, w_region, w_country, w_years, w_map_mode),
    "04 · Warming vs losses": pn.bind(q4, w_start, w_season, w_metric, w_region, w_country),
    "05 · Why it warms": pn.bind(q5, w_q5_series, w_years),
    "06 · Data & sources": sources_tab(),
}


def _active_page(page):
    return PAGES[page]


main = [
    filter_bar,
    pn.bind(tiles, w_country, w_start, w_season),
    pn.bind(_active_page, w_page),
]
if META.get("is_sample"):
    main.insert(0, pn.pane.Alert(
        "**SYNTHETIC SAMPLE DATA** - invented numbers for testing only. Run `python scripts/fetch_data.py`, "
        "create the EEA files (`python scripts/convert_eea.py`) and `python -m src.prepare` to load the real data.", alert_type="danger"))


header_right = pn.pane.HTML(theme.header_dateline(META["temperature_last_month"]), margin=(0, 8))

template = pn.template.FastListTemplate(
    title="Europe's Climate Atlas",
    header=[header_right, KeepScroll(width=0, height=0, margin=0, sizing_mode="fixed")],
    sidebar=[
        pn.pane.HTML(theme.rail_brand("Europe's Climate", "Warming, seasons & costs across the EU-27"), margin=(0, 2, 4, 2)),
        pn.pane.HTML(theme.rail_group("Index · Chapters"), margin=(4, 2, 2, 2)),
        w_page,
        pn.pane.HTML(theme.rail_note(
            "<strong style='color:var(--rail-text)'>Map focus:</strong> click any country tile to update every view.",
            icon_name="mappin",
        ), margin=(14, 2, 0, 2)),
        pn.pane.HTML(theme.rail_note(
            "Copernicus ERA5 (OWID), NOAA, EEA, Eurostat. "
            f"Temperatures through {META['temperature_last_month']}.",
        ), margin=(8, 2, 8, 2)),
    ],
    main=main, accent=_P["ACCENT"],
    # the red header stays as the unmistakable SAMPLE warning
    header_background="#b42318" if META.get("is_sample") else _P["CARD"],
    header_color="#ffffff" if META.get("is_sample") else _P["TEXT"],
    background_color=_P["PAGE"], font=theme.FONT, font_url=theme.FONT_URL,
    shadow=False, theme_toggle=True,    # sun/moon button in the header switches light <-> dark
    raw_css=[theme.root_css(), theme.RAW_CSS],   # root_css: this session's colour variables
    sidebar_width=264,
)
template.servable()
