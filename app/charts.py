"""Chart builders. Each function takes plain values (team name, filters) and
returns a HoloViews object — no widgets here, so every chart can be tested alone."""

from __future__ import annotations

from typing import Callable

import holoviews as hv
import hvplot.pandas  # noqa: F401  (registers .hvplot on DataFrames)
import numpy as np
import pandas as pd
import panel as pn

import data as d
from theme import (ACCENT, ACCENT_DIM, CHART_OPTS, GOLD, GREY, HEAT_CMAP, LIGHT_GREY, MUTED,
                   PAGE_BG, REF)
from theme import CARD_BG as CARD_BG_HEX


def message(text: str) -> pn.pane.Markdown:
    """Shown instead of an empty chart."""
    return pn.pane.Markdown(f"*{text}*", styles={"color": MUTED, "font-size": "15px"})


def clickable(points: hv.Element, data: pd.DataFrame, on_select: Callable[[str], None]) -> hv.Element:
    """Linked views: clicking a dot calls on_select(team) (which sets the focus team).

    Selection1D reports the row index of the clicked dot; `data` is the DataFrame the
    dots were drawn from, so data.iloc[index] is that team.
    """
    stream = hv.streams.Selection1D(source=points)
    stream.add_subscriber(lambda index: index and on_select(data["team"].iloc[index[0]]))
    return points.opts(tools=["tap", "hover"], nonselection_alpha=1.0)


def _filter(df: pd.DataFrame, countries: list[str]) -> pd.DataFrame:
    return df[df["league_country"].isin(countries)] if countries else df


# --- Q1 Contenders ------------------------------------------------------------------
Q1_DIMS = dict(
    kdims=[hv.Dimension("elo", label="Elo rating"), hv.Dimension("points", label="Points")],
    vdims=[hv.Dimension("team", label="Team"), hv.Dimension("league_country", label="Country"),
           hv.Dimension("goal_diff", label="Goal difference"),
           hv.Dimension("vs_expected", label="Points vs expected"),
           hv.Dimension("position", label="Table position")],
)


def q1_scatter(team, countries, matchdays, on_select):
    if matchdays[0] > d.LATEST_MD:
        return message(f"Only matchdays 1–{d.LATEST_MD} have been played — move the slider down.")
    df = d.q1_data(matchdays)
    shown = _filter(df, countries)
    others, focus = shown[shown["team"] != team], df[df["team"] == team]
    # Only the focus team gets a name label: many teams share the same points, so labelling
    # more of them overlaps. The ranking chart next to this one names the outliers; hover
    # shows every team.

    line = hv.Curve(df.sort_values("elo"), "elo", "expected", label="Expected from Elo").opts(
        color=REF, line_dash="dashed", line_width=2)
    grey = clickable(hv.Points(others, **Q1_DIMS).opts(
        color=GREY, size=11, line_color=CARD_BG_HEX, line_width=1.5), others, on_select)
    accent = hv.Points(focus, **Q1_DIMS).opts(color=ACCENT, size=18, line_color="white",
                                              line_width=2, tools=["hover"])
    labels = hv.Labels(focus, ["elo", "points"], "team").opts(
        text_font_size="10pt", yoffset=0.6, text_color=ACCENT, text_font_style="bold")
    md = f"MD {matchdays[0]}–{min(matchdays[1], d.LATEST_MD)}"
    return (line * grey * accent * labels).opts(
        title=f"Who beats their Elo? Points vs Elo rating ({md})",
        xlabel="Elo rating (rating points)", ylabel=f"Points won ({md})",
        # Extra room at the top (0.12) so the label of the leading team is not cut off.
        height=460, show_legend=True, legend_position="top_left", padding=(0.06, (0.06, 0.12)),
        **CHART_OPTS)


def q1_lollipop(team, countries, matchdays):
    """Ranking of over/under-performance: the 8 biggest each way (+ focus team)."""
    if matchdays[0] > d.LATEST_MD:
        return message("No matches in this range yet.")
    df = _filter(d.q1_data(matchdays), countries)
    df = pd.concat([df.nlargest(8, "vs_expected"), df.nsmallest(8, "vs_expected"),
                    d.q1_data(matchdays).query("team == @team")])
    df = df.drop_duplicates("team").sort_values("vs_expected").reset_index(drop=True)
    df["row"] = np.arange(len(df))
    df["colour"] = np.where(df["team"].eq(team), ACCENT, np.where(df["vs_expected"] > 0, LIGHT_GREY, GREY))

    stems = hv.Segments(df.assign(zero=0), ["zero", "row", "vs_expected", "row"]).opts(
        color="colour", line_width=3)
    dots = hv.Points(df, ["vs_expected", "row"], ["team", "points", "colour"]).opts(
        color="colour", size=12, tools=["hover"], line_color=None,
        hover_tooltips=[("Team", "@team"), ("Points", "@points"), ("Vs expected", "@vs_expected")])
    zero = hv.VLine(0).opts(color=REF, line_width=1)
    return (stems * dots * zero).opts(
        title="Points above / below Elo expectation",
        xlabel="Points above (+) or below (−) expectation", ylabel="",
        yticks=list(zip(df["row"], df["team"])), height=460, **CHART_OPTS)


# --- Q2 Early form --------------------------------------------------------------------
def q2_strip(team, on_select):
    df = d.q2_outcomes.copy()
    offset = {d.Q2_SEASONS[0]: -0.15, d.Q2_SEASONS[-1]: 0.15}
    markers = {d.Q2_SEASONS[0]: "circle", d.Q2_SEASONS[-1]: "triangle"}
    df["round_pos"] = df["round_idx"] + df["season"].map(offset)
    tips = dict(hover_cols=["team", "season", "position_md4", "furthest"],
                hover_tooltips=[("Team", "@team"), ("Season", "@season"),
                                ("Position after MD4", "@position_md4"),
                                ("Furthest round", "@furthest")])
    layers = []
    for season, marker in markers.items():
        s = df[df["season"].eq(season) & df["team"].ne(team)]
        layers.append(clickable(s.hvplot.scatter(
            x="position_md4", y="round_pos", color=GREY, marker=marker, size=80, label=season,
            responsive=True, **tips), s, on_select))
    for season, marker in markers.items():
        s = df[df["season"].eq(season) & df["team"].eq(team)]
        if not s.empty:
            layers.append(s.hvplot.scatter(x="position_md4", y="round_pos", color=ACCENT, marker=marker,
                                           size=200, line_color="white", responsive=True, **tips))
    cut = (hv.VLine(8.5) * hv.VLine(24.5)).opts(hv.opts.VLine(color=REF, line_dash="dashed"))
    return hv.Overlay(layers + [cut]).opts(
        title="Position after matchday 4 vs furthest round",
        xlabel="Table position after matchday 4", ylabel="Furthest round reached",
        yticks=list(enumerate(d.Q2_ROUNDS)), xticks=[1, 8, 16, 24, 36], xlim=(0, 37),
        ylim=(-0.6, len(d.Q2_ROUNDS) - 0.4), height=440, legend_position="top_right",
        **CHART_OPTS)


def q2_replay_frame(season, team, matchday):
    """One frame of the 'replay the season' bump chart: lines grow up to `matchday`.

    Used inside a DynamicMap, so every frame must have the SAME layers (HoloViews then
    updates the data in place instead of redrawing -> smooth animation). That is why the
    focus layers are drawn even when empty, and the x-axis is fixed at matchdays 1-8.
    """
    df = d.league_tables[d.league_tables["season"].eq(season)]
    md = min(matchday, int(df["matchday"].max()))          # current season: only 4 played
    df = df[df["matchday"].le(md)]
    others, focus = df[df["team"] != team], df[df["team"] == team]
    heads = df[df["matchday"].eq(md)]
    head_focus = heads[heads["team"].eq(team)]

    kd = [hv.Dimension("matchday", label="League matchday"),
          hv.Dimension("position", label="Table position")]
    paths = hv.Path([{"matchday": g["matchday"].to_numpy(), "position": g["position"].to_numpy(),
                      "team": t} for t, g in others.groupby("team")], kd, vdims=["team"]).opts(
        color=GREY, line_width=1.5, alpha=0.55, tools=["hover"])
    line = hv.Curve(focus, kd[0], [kd[1], "team", "points"]).opts(color=ACCENT, line_width=5)
    tips = [("Team", "@team"), ("Position", "@position"), ("Points", "@points")]
    dots = hv.Points(heads, kd, ["team", "points"]).opts(
        color=GREY, size=7, tools=["hover"], hover_tooltips=tips)
    dot = hv.Points(head_focus, kd, ["team", "points"]).opts(
        color=ACCENT, size=16, line_color="white", line_width=2, tools=["hover"], hover_tooltips=tips)
    name = hv.Labels(head_focus.assign(text=head_focus["team"] + "  " + head_focus["position"]
                                       .astype(str) + "."), kd, "text").opts(
        text_color=ACCENT, text_font_style="bold", text_font_size="10pt", text_align="left",
        xoffset=0.18)
    # kdims named explicitly: hv.Text defaults to 'x'/'y', and Panel links the axes of all
    # charts sharing a dimension name (that squashed other charts).
    stamp = hv.Text(9.4, 35.5, f"Matchday {md}", halign="right", valign="bottom",
                    kdims=kd).opts(
        color=REF, text_font_size="22pt", text_alpha=0.5)
    cut = (hv.HLine(8.5) * hv.HLine(24.5)).opts(hv.opts.HLine(color=REF, line_dash="dashed"))
    return (paths * line * dots * dot * name * stamp * cut).opts(
        title=f"Replay the {season} league phase — table position after each matchday",
        xlabel="League matchday", ylabel="Table position (1 = top)", invert_yaxis=True,
        xlim=(0.7, 9.5), ylim=(0, 37), xticks=list(range(1, 9)), yticks=[1, 8, 16, 24, 36],
        height=440, show_legend=False, **CHART_OPTS)


def _steps(x, y):
    """Step coordinates: a rating stays flat until the next match, then jumps."""
    x, y = np.asarray(x), np.asarray(y, dtype=float)
    return np.repeat(x, 2)[1:], np.repeat(y, 2)[:-1]


def elo_lines(team):
    """How did today's ratings come about? Every club's Elo after each UCL match, 2021 -> now.

    One static chart instead of an animated 'bar-chart race': the whole history is visible at
    once, so trends can be compared directly, and it can be zoomed and hovered. All 80 clubs
    are thin grey lines (context); the focus team is the one cyan line.
    """
    df = d.elo_history.sort_values("date")
    # Unique dimension names: Panel links the axes of charts that share a dimension name,
    # and the Q1 scatter on the same tab has an 'elo' axis.
    kd = [hv.Dimension("elo_line_date", label="Date"), hv.Dimension("elo_line", label="Elo rating")]
    paths = []
    for t, g in df[df["team"] != team].groupby("team"):
        x, y = _steps(g["date"], g["elo_after"])
        paths.append({"elo_line_date": x, "elo_line": y, "team": t})
    others = hv.Path(paths, kd, vdims=[hv.Dimension("team", label="Team")]).opts(
        color=GREY, line_width=1, alpha=0.6, tools=["hover"], hover_tooltips=[("Team", "@team")])

    focus = df[df["team"].eq(team)].rename(columns={"date": "elo_line_date", "elo_after": "elo_line"})
    tips = [("Team", "@team"), ("Date", "@elo_line_date{%d %b %Y}"), ("Elo", "@elo_line{0}"),
            ("Opponent", "@opponent")]
    line = hv.Curve(focus, kd[0], [kd[1], "team", "opponent"]).opts(
        color=ACCENT, line_width=3, interpolation="steps-post")
    dots = hv.Scatter(focus, kd[0], [kd[1], "team", "opponent"]).opts(
        color=ACCENT, size=5, tools=["hover"], hover_tooltips=tips,
        hover_formatters={"@elo_line_date": "datetime"})
    start = hv.HLine(1500).opts(color=REF, line_dash="dotted", line_width=1)
    title = ("How did today's ratings come about? Elo after every UCL match, 2021-22 → today "
             f"({team} in cyan)")
    return (others * start * line * dots).opts(
        title=title, xlabel="Date", ylabel="Elo rating (1500 = starting rating)",
        height=440, show_legend=False, **CHART_OPTS)


# --- Q3 Countries ----------------------------------------------------------------------
Q3_METRICS = {"Points per match": "points_per_match", "Average Elo": "mean_elo",
              "Win rate": "win_rate", "Clubs in R16": "clubs_in_r16"}


def q3_heatmap(metric_label, team, countries):
    metric = Q3_METRICS[metric_label]
    df = d.country_season[d.country_season["league_country"].isin(
        countries or d.Q3_DEFAULT_COUNTRIES)].copy()
    df["value"] = df[metric].round(0 if metric == "mean_elo" else 2)
    order = df.groupby("league_country")["value"].mean().sort_values().index.tolist()
    played = d.team_matches.loc[d.team_matches["team"].eq(team), ["league_country", "season"]]
    df = df.merge(played.drop_duplicates().assign(is_team=True), how="left")
    df["is_team"] = df["is_team"].fillna(False).astype(bool)
    fmt = {"win_rate": "{:.0%}", "mean_elo": "{:.0f}", "clubs_in_r16": "{:.0f}"}.get(metric, "{:.2f}")
    df["text"] = df["value"].map(fmt.format)

    kdims = [hv.Dimension("season", label="Season"), hv.Dimension("league_country", label="Country")]
    vdims = [hv.Dimension("value", label=metric_label), hv.Dimension("clubs", label="Clubs"),
             hv.Dimension("matches", label="Matches"), hv.Dimension("titles", label="Titles")]
    heat = hv.HeatMap(df, kdims, vdims).redim.values(league_country=order).opts(
        cmap=HEAT_CMAP, colorbar=True, tools=["hover"], line_color=PAGE_BG, line_width=3,
        clabel=metric_label)
    labels = hv.Labels(df[~df["is_team"]], kdims, "text").opts(
        text_font_size="9pt", text_color="white")
    plot = heat * labels
    focus = df[df["is_team"]]
    if not focus.empty:
        # Focus team: same cells drawn again with no fill, only a cyan outline, + bold numbers.
        outline = hv.HeatMap(focus, kdims, vdims).redim.values(league_country=order).opts(
            fill_alpha=0, line_color=ACCENT, line_width=3, colorbar=False, tools=[])
        bold = hv.Labels(focus, kdims, "text").opts(
            text_font_size="10pt", text_color="white", text_font_style="bold")
        plot = plot * outline * bold
    return plot.opts(
        title=f"Which leagues are strongest? {metric_label} by season",
        xlabel="Season (2026-27 in progress)", ylabel="", height=max(340, 46 * len(order) + 110),
        **CHART_OPTS)


# --- Q4 Title odds --------------------------------------------------------------------
Q4_STAGES = {"Win the title": "p_win", "Reach the final": "p_final", "Reach the semis": "p_sf",
             "Reach the quarters": "p_qf", "Reach the Round of 16": "p_r16",
             "Finish top 8": "p_top8", "Reach the knockouts": "p_knockouts"}
_sim = d.simulation.assign(**{c.replace("p_", "pct_"): (d.simulation[c] * 100).round(1)
                              for c in Q4_STAGES.values()})


def q4_bars(stage, team, top_n=16):
    col = Q4_STAGES[stage].replace("p_", "pct_")
    df = pd.concat([_sim.nlargest(top_n, col), _sim[_sim["team"].eq(team)]])
    df = df.drop_duplicates("team").sort_values(col)
    df["colour"] = np.where(df["team"].eq(team), ACCENT, GREY)
    tips = [("Team", "@team"), ("Points now", "@points")] + [
        (k, f"@{v.replace('p_', 'pct_')}{{0.0}}%") for k, v in Q4_STAGES.items()]
    return df.hvplot.barh(x="team", y=col, color="colour", line_color=None, responsive=True,
                          hover_cols=["points", *[v.replace("p_", "pct_") for v in Q4_STAGES.values()]],
                          hover_tooltips=tips).opts(
        title=f"Chance to {stage.lower()} (% of 10,000 simulated seasons)",
        xlabel="", ylabel="Probability (%)", height=max(360, 26 * len(df) + 100), **CHART_OPTS)


ROAD = [("Knockouts", "p_knockouts"), ("Round of 16", "p_r16"), ("Quarters", "p_qf"),
        ("Semis", "p_sf"), ("Final", "p_final"), ("Champion", "p_win")]


def q4_road(team):
    """Road to the final: chance of reaching each stage, focus team vs the favourite."""
    fav = d.simulation.iloc[0]["team"]
    if team not in set(d.simulation["team"]):
        return message(f"{team} is not in the {d.CURRENT_SEASON} Champions League.")
    rows = []
    for t in dict.fromkeys([team, fav]):               # keeps order, drops duplicate
        r = d.simulation.set_index("team").loc[t]
        rows += [{"team": t, "stage": s, "pct": round(r[c] * 100, 1)} for s, c in ROAD]
    df = pd.DataFrame(rows)
    plots = []
    for t, colour in zip(dict.fromkeys([team, fav]), [ACCENT, GOLD]):
        sub = df[df["team"].eq(t)]
        plots.append(hv.Area(sub, "stage", "pct").opts(color=colour, alpha=0.12, line_alpha=0))
        plots.append(hv.Curve(sub, "stage", "pct", label=t).opts(color=colour, line_width=3))
        plots.append(hv.Scatter(sub, "stage", ["pct", "team"]).opts(
            color=colour, size=10, tools=["hover"],
            hover_tooltips=[("Team", "@team"), ("Stage", "@stage"), ("Chance", "@pct{0.0}%")]))
    return hv.Overlay(plots).opts(
        title=f"Road to the final: {team}" + (f" vs favourite {fav}" if team != fav else " (favourite)"),
        xlabel="", ylabel="Chance to reach (%)", ylim=(0, 105), height=360,
        legend_position="top_right", **CHART_OPTS)


def q4_dependence(team, on_select):
    """'One-man team?': team goals vs the share scored by its best scorer.
    Dot size = title chance, so fragile contenders (big dot, high share) stand out."""
    df = d.dependence.dropna(subset=["top_share"]).reset_index(drop=True)
    df["dot"] = 8 + df["title_pct"] * 1.6           # px; 0% -> 8px, 16% -> ~34px
    dims = dict(kdims=[hv.Dimension("goals_for", label=f"Team goals (MD 1–{d.LATEST_MD})"),
                       hv.Dimension("top_share", label="Share by top scorer (%)")],
                vdims=[hv.Dimension("team", label="Team"),
                       hv.Dimension("top_scorer", label="Top scorer"),
                       hv.Dimension("top_goals", label="His goals"),
                       hv.Dimension("title_pct", label="Title chance (%)"), "dot"])
    others, focus = df[df["team"] != team], df[df["team"] == team]
    grey = clickable(hv.Points(others, **dims).opts(
        color=GREY, size="dot", alpha=0.85, line_color=CARD_BG_HEX, line_width=1.5), others, on_select)
    accent = hv.Points(focus, **dims).opts(color=ACCENT, size="dot", line_color="white",
                                           line_width=2, tools=["hover"])
    labels = hv.Labels(focus, ["goals_for", "top_share"], "top_scorer").opts(
        text_font_size="9pt", text_color=ACCENT, yoffset=7, text_font_style="bold")
    avg = hv.HLine(df["top_share"].median()).opts(color=REF, line_dash="dashed", line_width=1)
    return (grey * accent * labels * avg).opts(
        title="One-man teams? Goals scored vs share from the top scorer (dot size = title chance)",
        xlabel=f"Team goals (matchdays 1–{d.LATEST_MD})",
        ylabel="Share of team goals by its top scorer (%)",
        height=420, padding=0.08, **CHART_OPTS)


SEASON_BUILD_N = 12                               # top 12 of the current table


def season_build(team, matchday):
    """Who's on top? Points of today's top 12, built up matchday by matchday (2D).

    One row per club, one bar segment per matchday: segment length = points won that day
    (3 = win, 1 = draw, a loss adds nothing). The segments of `matchday` itself are bright,
    earlier ones dim, so Play shows the table being built. Rows stay in today's order, so the
    chart doesn't jump between frames; the labels give each club's points and position then.
    """
    tbl = d.CURRENT_TABLES
    order = d.standings.head(SEASON_BUILD_N)["team"].tolist()
    if team in set(d.standings["team"]) and team not in order:
        order[-1] = team                                       # always show the focus team
    md = min(matchday, d.LATEST_MD)
    cum = tbl.pivot_table(index="team", columns="matchday", values="points").loc[order]
    pos = tbl.pivot_table(index="team", columns="matchday", values="position").loc[order]
    result = {3: "win", 1: "draw", 0: "loss"}

    segs = []
    for row, t in enumerate(order, start=1):
        for m in range(1, md + 1):
            before = 0 if m == 1 else cum.loc[t, m - 1]
            won = int(cum.loc[t, m] - before)
            if won == 0:
                continue                                       # a loss adds no segment
            new = m == md
            colour = (ACCENT if new else ACCENT_DIM) if t == team else (LIGHT_GREY if new else GREY)
            # 0.15 gap at the end of each segment, so the separate matchdays stay visible
            segs.append(dict(team=t, md=f"MD {m}", result=result[won], x0=before, x1=before + won - 0.15,
                             row=row, colour=colour, total=int(cum.loc[t, m])))
    segs = pd.DataFrame(segs, columns=["team", "md", "result", "x0", "x1", "row", "colour", "total"])

    ends = pd.DataFrame({"row": range(1, len(order) + 1), "team": order,
                         "x": [cum.loc[t, md] + 0.3 for t in order],
                         "text": [f"{int(cum.loc[t, md])} pts · {int(pos.loc[t, md])}." for t in order]})
    ends["colour"] = np.where(ends["team"].eq(team), ACCENT, MUTED)

    # Unique dimension names (sb_*): see elo_lines.
    bars = hv.Segments(segs.rename(columns={"x0": "sb_x0", "x1": "sb_x1", "row": "sb_row"}).assign(
        sb_row1=lambda x: x["sb_row"]), ["sb_x0", "sb_row", "sb_x1", "sb_row1"],
        [hv.Dimension("team", label="Team"), hv.Dimension("md", label="Matchday"),
         hv.Dimension("result", label="Result"), hv.Dimension("total", label="Points after"),
         "colour"]).opts(color="colour", line_width=20, tools=["hover"],
                         hover_tooltips=[("Team", "@team"), ("Matchday", "@md"),
                                         ("Result", "@result"), ("Points after", "@total")])
    labels = hv.Labels(ends.rename(columns={"x": "sb_x0", "row": "sb_row"}), ["sb_x0", "sb_row"],
                       ["text", "colour"]).opts(text_color="colour", text_font_size="10pt",
                                                text_align="left")
    stamp = hv.Text(3 * d.LATEST_MD + 4.5, len(order) + 0.4, f"After matchday {md}",
                    halign="right", valign="bottom", kdims=["sb_x0", "sb_row"]).opts(
        color=REF, text_font_size="16pt", text_alpha=0.6)
    no_zoom = dict(default_tools=[], active_tools=[])      # see the comment below
    return (bars.opts(**no_zoom) * labels.opts(**no_zoom) * stamp.opts(**no_zoom)).opts(
        title=f"Who's on top? Points of today's top {len(order)}, built up matchday by matchday",
        xlabel="Points (each segment = one matchday: 3 = win, 1 = draw)", ylabel="",
        invert_yaxis=True, yticks=list(enumerate(order, start=1)),
        xlim=(0, 3 * d.LATEST_MD + 4.6), ylim=(0.4, len(order) + 0.6),
        # No zoom/pan: a fixed 12-row table gains nothing from it, and scrolling the page over
        # the chart would otherwise zoom it by accident. Hover still works.
        default_tools=[], active_tools=[], height=470, show_legend=False, **CHART_OPTS)


# --- Head-to-head ------------------------------------------------------------------------
def h2h_elo(team_a, team_b):
    df = d.elo_history[d.elo_history["team"].isin([team_a, team_b])]
    plots = [hv.HLine(1500).opts(color=REF, line_dash="dotted", line_width=1)]
    for t, colour in [(team_a, ACCENT), (team_b, GOLD)]:
        sub = df[df["team"].eq(t)].sort_values("date")
        if sub.empty:
            continue
        plots.append(sub.hvplot.step(x="date", y="elo_after", color=colour, line_width=3, label=t,
                                     where="post", responsive=True, hover_cols=["team", "season", "opponent"],
                                     hover_tooltips=[("Team", "@team"), ("Season", "@season"),
                                                     ("Elo", "@elo_after{0}"), ("Opponent", "@opponent")]))
    return hv.Overlay(plots).opts(
        title="Elo rating over time (every UCL match since 2021-22; 1500 = starting rating)",
        xlabel="Date", ylabel="Elo rating", height=380, legend_position="top_left", **CHART_OPTS)
