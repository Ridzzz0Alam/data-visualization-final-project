# Project memory — progress log

Read this together with `CLAUDE.md` at the start of every session. Update it at the end of each phase.

## Status (last updated 2026-11-17, all phases built)

| Phase | Status |
|---|---|
| 0 Setup | ✅ Done. Git repo pushed to `git@github.com:Ridzzz0Alam/data-visualization-final-project.git` (`main`) |
| 1 Get data | ✅ Done (`python scripts/fetch_data.py`) |
| 2 Explore raw data | ✅ Done (findings below). Student still to write own "Datasets" bullets in `docs/defense_notes.md` |
| 3a Parser `src/parse_openfootball.py` | ✅ Done: 753 matches, 5 seasons, counts match headers |
| 3b `src/team_names.py` | ✅ Done: 125 spellings → 80 clubs, 28 countries; checks via `python src/team_names.py` |
| 3c `src/prepare.py` (+ `src/elo.py`) | ✅ Done: 7 parquet files in `data/processed/` (see below) |
| 4 Notebook `01_data_preparation.ipynb` | ✅ Done: 10 steps + missing-values table + decision log; executes clean, writes identical Parquet |
| 5 Dashboard skeleton `app/app.py` | ✅ Done (FastListTemplate, 4 filters, Q1–Q4 cards, sources footer) |
| 6a Q1 scatter Elo vs points | ✅ Done: expected line = least-squares fit on all 36 teams; labels = selected + 4 most over/under; always current season |
| 6b Bump chart (Q2 card) | ✅ Done: league seasons only (message for 2021-24), cut-off lines at 8.5/24.5; NB ylim=(0,37)+invert_yaxis (ylim reversed + invert = double flip) |
| 6c Q2 strip plot MD4 position vs furthest round | ✅ Done. 2024-26 only (72 teams); summary line: top-8 75% R16 / 31% SF |
| 6d Q3 heatmap country × season | ✅ Done. Metric toggle (pts/match, mean Elo, win rate, clubs in R16); default rows = 8 countries with ≥50 matches; selected team's cells in red |
| 6e Match explorer (Tabulator) | ✅ Done. Full-width card; follows team selector, 'show all teams' checkbox, header filters per column |
| 6f Linking | ✅ Done. `click_selects_team()` = Selection1D + tap on Q1 scatter and Q2 strip dots → sets team_w → all views update |
| 7 Monte Carlo `src/simulate.py` + Q4 card | ✅ Done. 10k sims, seed 2027, draw rate 16.5% from data, frozen Elo, fixed bracket (seed k v winner of (17-k) v (16+k)); writes `simulation_2026.parquet` — run AFTER prepare.py. Top: PSG 15.9%, Bayern 14.9%, Real 14.0%, Arsenal 13.6% |
| 8 Polish, README, defense notes | ✅ Done. Polish: sidebar 'which filter affects what', readable bump hover, hvPlot charts responsive=True (else fixed 700px), footer cites Elo method + model. README rewritten. defense_notes.md = DRAFT for student to rewrite. |
| 9 Redesign (student feedback: 'looks like the 90s') | ✅ Done. Student chose: dark 'UCL night', tabs (Overview, Contenders, Early form, Countries, Title odds, Head-to-head, Matches), + head-to-head. app/ split into data.py, theme.py, charts.py, app.py. Focus team in header drives all tabs. Palette now cyan #22d3ee focus, gold #fbbf24 2nd team, slate #46527a others. NB width without sizing_mode='fixed' (else Bokeh W-1005). Template: theme_toggle=False (design is dark-only), busy_indicator=None (header spinner flickered) |
| 10 Flat style + chart fixes | ✅ Done. Flat style = commit `4cf1569` ON ITS OWN: to bring back the glossy look run `git revert 4cf1569` (chart fixes are in the next commit and stay). Chart fix lesson: Panel links axes of HoloViews panes sharing a dimension name → never use generic dim names like 'y'. Also: heatmap smooth 256-step palette, toolbar autohide, dark header search box, only focus team labelled in Q1 scatter |
| 11a Top scorers (2026-11-23) | ✅ Commit `eb55c77`. `/scorers?limit=100` → `cl_2026_scorers.json` → `scorers_2026.parquet` (prepare step 10, notebook 9b). Null assists/pens → 0; goal_share vs OUR team goals (both MD1–4). Context only, NOT a model input (double counting, no history). Views: scorer cards + "one-man teams" scatter (Title odds), scorers table (Matches). Bodø/Glimt has no top-100 scorer → not in scatter |
| 11b Animations (2026-11-23) | ✅ Commit `4695d88`, revertible on its own (`git revert 4695d88`). Elo race (Contenders, 163 match dates) + league-phase replay (Early form; replaced range slider + q2_bump). DynamicMap(pn.bind(...)) + pn.widgets.Player → in-place updates. Every frame must have the same layers. Lesson again: hv.Text defaults to x/y dims and 'elo' clashed with Q1 → unique dim names |
| 11c 3D (Plotly) | ✅ Commit `591c61a` (student approved `plotly`, now in requirements). Title odds tab: Elo × points × title %, stems to z=0, only focus team labelled. ONE pn.pane.Plotly whose `.object` is swapped on focus change (keeps the click_data watcher); uirevision keeps rotation. NB browser automation can't click 3D dots (needs real mouse move), real clicks work |
| 11d Focus-team dropdown | ✅ Student asked for a dropdown instead of typing. pn.widgets.Select with `groups` (this season's 36, then 44 other clubs), also for head-to-head. Select CSS needs !important (Panel's default = white on white) |
| 12 Story tab (2026-11-23) | ✅ Guided 6-step story (tab 1, after Overview): step buttons + Back/Next + ← → keys (controls.ArrowKeys JSComponent), steps keep the user's focus team and nothing auto-plays (student request: one team, Play only on click). Step 1 = 3D season skyline (Plotly Mesh3d, numpy cubes, plain-dict figure: 24 ms / ~70 KB per frame → smooth stacking, 16 frames x 260 ms). Student found Panel's Player "complicated" → app/controls.py: PlayButton (one Play/Pause) + SimplePlayer (button + labelled DiscreteSlider), used everywhere |
| 13 UCL-inspired look (2026-11-23) | ✅ Commit `9739ad6`, revertible on its own. Royal-blue→navy header gradient, bluer palette tokens, rounder cards, cyan outline buttons, blue Tabulator rows (!important), Matchday-5 fixtures strip (data.next_fixtures: same odds rule as simulate.py). NO UEFA logo/wordmark/font/artwork + footer 'unofficial, not affiliated with UEFA'. Commit `a85fc8a`: default focus team = table leader (PSG), head-to-head = next favourite |
| 14 PENDING: market odds (2026-11-23) | NOT built, student paused. Twitter/X crawling rejected (ToS, paid API, not reproducible, selection bias, privacy). Best free source found: Polymarket public Gamma API, no key: `https://gamma-api.polymarket.com/events?slug=uefa-champions-league-2027-champion-20260701202025549` (36 real club markets + placeholders 'Team H-L'/'Other' with volume 0 -> drop; prices sum ~1.03 -> normalise; names need team_names.py; save raw JSON with timestamp). 23 Nov snapshot: Barcelona 22% vs our 6% (Elo = UCL-only limitation), PSG/Real/Arsenal/Bayern/City close to our model. Plan if approved: fetch + cleaning step + notebook section + dumbbell 'model vs market' chart on Title odds. Student should check with lecturer re betting/crypto source; fallback = mention as future work in defense_notes |
| 15 Realistic restyle (2026-11-30) | ✅ Commit `df3f9d3`, revertible on its own (`git revert df3f9d3`). Desaturated navy, Inter + tabular digits, small radii, no gradients; solid header + thin blue line; compact fixtures ticker; underline tabs; quiet buttons; SEGMENT_CSS for RadioButtonGroups; table sort arrows only on sorted column (needs !important); Title % bars neutral (cyan = focus team only); chart titles left-aligned; all chart colours from theme tokens (PLOTLY_AXIS/PLOTLY_FONT) |
| 16 MD5 refresh (2026-11-30) | ✅ Commit `e2e75f9`. fetch_data → prepare → simulate → notebook re-run. MD5 table = API. Leader Real Madrid 15 pts; title odds Real 15.5%, PSG 15.1%, Arsenal 12.3%, Bayern 10.9% (Bayern top-8 chance 74%→42%). Over-performer Como +4.9, under-performer Bayern −5.0. FotMob requested for extra team stats: NOT used yet (no public API, ToS forbids automated collection, signed request header) — asked student to choose a legitimate alternative |
| 17 Chart-fit review vs PROJECT.md (2026-11-30) | ✅ Commit `33910bc`, revertible (`git revert 33910bc`). Student chose all 3 recommendations: 3D skyline → 2D season build-up (c.season_build, Segments, no zoom tools — needs default_tools=[] on EACH layer); Elo race → static elo_lines (step paths, focus cyan, zoomable); 3D scatter removed, story step 6 = q4_bars. Plotly dropped from requirements. Kept + justified: Q1 scatter/lollipop, Q2 bump replay (stop at MD4 = the question's moment) + strip, Q3 heatmap, Q4 bars/road/dependence. Plan after this: (2) Tabulator header filters for search, (3) defense notes + dry-run, (4) maybe API-Football for Q1 |
| 18 Story tab removed + table search (2026-11-30) | ✅ Commit `fe27316`. Student: Story tab added little. Removed with its own code (season_build, ArrowKeys, ELO_WIDE, .story CSS); tabs now Overview, Contenders, Early form, Countries, Title odds, Head-to-head, Matches (go_to indices 1-5). League table: header filters Team (input) + Country (list); on_click still picks the right team when filtered. Next: defense notes + dry-run |
| 19 Speed + ClubElo check (2026-11-30) | ✅ Slow tabs: hv.Path with many per-team lines is very slow (one dataset per path) → c.line_segments() + ONE hv.Segments. Contenders 6.7s→1.6s, Early form 3.2s→1.6s, all tabs < 1.7s. ClubElo 30 Nov: website clubelo.com up (200), api.clubelo.com still times out → keep own Elo |
| NEXT (later, student's request) | More creative, realistic not glossy. Student may ask to revert 11b if animations aren't good enough |
| Student to do | Screenshot → docs/screenshot.png; rewrite defense_notes in own words; full demo dry-run |

**Processed files** (`python src/prepare.py`): matches (897 = 753 + 144 incl. 72 unplayed), team_matches (long, 1650), elo_history (1650), league_tables (cumulative per matchday, 36-team seasons), season_outcomes (furthest round + reached_* flags, position_md4/final), standings_2026 (+ elo, elo_rank, rank_gap), country_season (Q3).
- Elo: start 1500, K=20, home advantage 50 (not in final), shoot-out = draw. Current top: Bayern, PSG, Arsenal, Real Madrid.
- Knockout progress = "appears in next round"; only the final's winner is computed (goals, then pens).
- Verified: 2024-25 final table and all 5 champions correct; 2026 MD4 table identical to API.
- Smart App Control blocked pyarrow's DLL; the user allowed it (2026-11-16). If Parquet errors return, that's the cause.

Note: 97 *distinct* raw spellings (the "125" above counts names in both sources twice).
Q2 preview (2024-26, MD4 position → reached R16): top-8 75%, 9–24 56%, 25–36 8%.

Name decisions: short canonical names for chart labels (e.g. "PSG", "Man City", "Bayern Munich"). Country = football-data spelling ("England"); `league_country()` maps Monaco → France for Q3 (AS Monaco plays in Ligue 1).

Dashboard: team selector lists all 80 clubs (not per season) so a selection survives season changes; cards warn if the team didn't play that season. Palette: accent #d62728, grey #c7c7c7, navy #1f3a93.

**Python on this PC:** `python` is the Windows Store stub and hangs. Use `C:\Users\ridz\AppData\Local\Python\bin\python.exe` (add `-X utf8`).
| 6–8 Views, simulation, polish | To do |

## Decisions made (and why)

1. **FootyStats dropped**: its match CSV needs a premium account.
2. **football-data.org used for 2026/27**: openfootball has no 2026-27 file (repo last updated July 2026). Free tier includes the Champions League.
   - API key is in `.env` (git-ignored), read by `fetch_data.py`. Never put it in code.
   - Downloads: `data/raw/footballdata/cl_2026_{matches,standings,teams}.json`.
3. **ClubElo dropped**: `api.clubelo.com` returned HTTP 502 for over a week.
   - **We compute our own Elo** in `src/elo.py` from all UCL matches 2021-22 → 2026-27.
   - Formula: new = old + K × (actual − expected), expected = 1 / (1 + 10^(−diff/400)), K ≈ 20 (to confirm).
   - Limitation: UCL-only matches (~8–17 per team per season), so less precise than ClubElo.
   - Defense answer: "ClubElo's API was down, so I applied the same Elo method to my own match data."
4. `CLAUDE.md`, `README.md` and `scripts/fetch_data.py` are updated to reflect 1–3.

## Data inventory (Phase 2 findings)

**openfootball** `data/raw/openfootball/<season>/cl.txt`, seasons 2021-22 … 2025-26
- 2021-23: 32 teams, 125 matches, sections `Group A`…`Group F`, `Gruppe G/H` (German!), then bare `Round of 16 / Quarterfinals / Semifinals / Final`. **No matchday numbers**; each group restarts in September.
- 2023-24: 32 teams, 125 matches, `Group, Matchday 1–6` (no group letter), then `Finals, …`.
- 2024-26: 36 teams, 189 matches, `League, Matchday 1–8`, `Playoffs, Matchday 1–2`, then Finals.
- Line format: `  [HH:MM]  Home Team (CTY) v Away Team (CTY)  <score>`. Date lines (`Wed Sep 17`) rarely carry a year → parser infers it from the season (Jul–Dec = first year), checking it against any year that is written.
- Score shapes: `2-1 (1-0)` · `0-0` (no half-time) · `3-1 a.e.t. (2-1, 0-0)` · `4-3 pen. 1-1 a.e.t. (1-1, 0-1)`.
- Header match counts equal the parsed line counts, so nothing is missing (test regex: `^\s+(?:\d\d:\d\d\s+)?(.+?)\s+v\s+(.+?)\s{2,}(\d+-\d+.*)$`).
- Knockouts are two separate legs with no aggregate score; who advanced must be derived.
- Times are local (CET). Use dates only.

**football-data.org** 2026/27 (read JSON with `encoding="utf-8"`)
- matches: 144 league-stage matches; MD1–4 `FINISHED` (72), MD5–8 `TIMED` (72), 8 Sep 2026 → 27 Jan 2027. Fields: utcDate, status, matchday, stage, homeTeam/awayTeam {id, name, shortName, tla}, score {winner, duration, fullTime, halfTime}. No missing scores. Odds paywalled (not needed).
- standings: 3 tables (TOTAL, HOME, AWAY); rows: position, team, playedGames, form, W/D/L, points, goalsFor/Against, goalDifference. After MD4 the leaders are PSG and Real Madrid (12 pts each), then Arsenal (10).
- teams: 36 teams with `area.name` (country, full name e.g. "England").

**Cleaning problems to solve in Phase 3**
1. Team names inconsistent *within* openfootball (e.g. "Real Madrid" vs "Real Madrid CF", "Inter" vs "FC Internazionale Milano", also Man City, Man Utd, PSG, Juventus, Bayern, Atalanta, Tottenham, Shakhtar, Dinamo Zagreb). 89 distinct spellings → `src/team_names.py`.
2. Country codes: openfootball `ENG` vs football-data `England` → need a code↔name lookup.
3. Year inference, the three score formats, and deriving knockout winners (aggregate, extra time, penalties).
4. Two competition formats (groups 2021-24 vs league 2024-26). Q2 uses only 2024-26; Q3 and Elo use all seasons.
