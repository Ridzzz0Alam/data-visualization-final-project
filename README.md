# Europe's Climate Atlas: why it is warming, where it warms fastest, and what it costs

Interactive data-visualisation dashboard built with **Panel + hvPlot / HoloViews on Bokeh** (all listed on
[PyViz.org](https://pyviz.org)) exploring official climate, emissions-driver, and economic-impact data across
the 27 EU member states.

| # | Analytical question | Main views |
|---|---|---|
| Q1 | Where in Europe is it warming fastest? | clickable EU geographic choropleth (EPSG:3035) & equal-area tile grid (°C/decade), ranked dot plot with ±2 SE whiskers, country × year climate stripes |
| Q2 | Which seasons are changing most? | month × decade heatmap (focus country), country × season warming-rate heatmap, four shared-axis seasonal small multiples |
| Q3 | What do climate extremes cost, and who pays most relative to size? | clickable geographic / tile map + lollipop ranking (per person, % of GDP, total EUR, deaths per million), EU-27 annual losses with 10-year rolling mean, hazard × year heatmap |
| Q4 | Do the fastest-warming countries lose the most? | log-scale scatter with Spearman ρ and box-selection linked to a paginated table |
| Q5 | Why is the climate changing so fast? | CO₂ vs. temperature scatter coloured by El Niño / La Niña phase (with last-12-months star), detrended ENSO lag correlation, Europe vs. World 10-year rolling comparison |

**Interaction & UI:** collapsible left-rail chapter navigation (`01`–`06`), persistent top filter bar (focus country,
regions, trend window, season, baseline `1991–2020` / `1951–1980`, `Years shown` zoom `All / Last 30 / Last 10 / Last 6`,
`Geographic | Tile grid` map toggle, and loss measure), live Copernicus-style macro headline + KPI strip,
click-to-focus on both map styles, box-select linked table, hover tooltips everywhere, and light/dark mode toggle.

## Screenshots

### Q1 · Where it warms (Light & Dark mode)
![Q1 Where it warms — light mode](docs/screenshots/q1.png)

![Q1 Where it warms — dark mode](docs/screenshots/q1_dark.png)

### Q2 · Changing seasons
![Q2 Changing seasons](docs/screenshots/q2.png)

### Q3 · Climate costs
![Q3 Climate costs](docs/screenshots/q3.png)

### Q4 · Warming vs. losses
![Q4 Warming vs losses](docs/screenshots/q4.png)

### Q5 · Why it warms
![Q5 Why it warms](docs/screenshots/q5.png)

## Key insights (from the prepared data)
- **Q1 (Where):** Since 1980, the EU-27 mean has warmed at **+0.47 °C/decade** (**2.2× the global rate** of +0.21 °C/decade). Inland Central and Alpine Europe warms fastest — led by **Austria (+0.62 °C/decade)**, **Slovakia (+0.58)**, and **Romania (+0.57)** — while maritime Atlantic states such as **Ireland (+0.17)** and **Portugal (+0.24)** warm more slowly. **Hungary** sits above the EU average at **+0.51 °C/decade**.
- **Q2 (Seasons):** Warming is strongly seasonal. In **Hungary**, **Summer (+0.67 °C/decade)** and **Winter (+0.62 °C/decade)** are warming nearly twice as fast as **Spring (+0.34)** and **Autumn (+0.38)**.
- **Q3 (Costs, 1980–2025):** Largest economies lead in **total losses** (**Germany €196B**, **Italy €163B**, **France €156B**), but **per-person losses** flip the ranking completely (**Slovenia €9,554/person**, **Spain €3,327**, **Luxembourg €3,082**). By hazard, **Hydrological** events (floods) drive the largest share of economic damage (**€405B**, ~44%), while **Climatological** events (heatwaves, droughts) account for **~98% of fatalities** (~392k of ~400k deaths).
- **Q4 (Warming vs. losses):** Spearman rank correlation between warming rate and losses per person is **ρ = −0.18** (**−0.04** for total losses) — showing that extreme-weather damages depend heavily on river basins, storms, exposure, and asset wealth, not average warming rate alone.
- **Q5 (Why):** Temperature rises steadily with Mauna Loa CO₂; El Niño years sit systematically above the CO₂ trend line and La Niña years below it. After removing the CO₂ trend, temperature responds to the NOAA **RONI** El Niño index with a peak lag of **3 months (r = 0.42)**.

## Data sources

| Data | Provider | Access | Licence |
|---|---|---|---|
| Monthly temperature anomalies by country (ERA5 reanalysis) | Copernicus Climate Change Service, country averages by [Our World in Data](https://ourworldindata.org/grapher/monthly-temperature-anomalies) | `scripts/fetch_data.py` | CC BY ("Contains modified Copernicus Climate Change Service information") |
| Atmospheric CO₂, Mauna Loa monthly | [NOAA Global Monitoring Laboratory](https://gml.noaa.gov/ccgg/trends/) | `scripts/fetch_data.py` | public domain |
| El Niño index (RONI; ONI as fallback) | [NOAA Climate Prediction Center](https://www.cpc.ncep.noaa.gov/) | `scripts/fetch_data.py` | public domain |
| Population on 1 January (`demo_gind`), GDP current prices (`nama_10_gdp`) | [Eurostat](https://ec.europa.eu/eurostat) | `scripts/fetch_data.py` | CC BY 4.0 |
| Economic losses and fatalities from weather- and climate-related extremes | [European Environment Agency](https://www.eea.europa.eu/en/analysis/indicators/economic-losses-from-climate-related) | manual download of 3 chart CSVs (Fig. 1 per year, Fig. 2 per country, per-hazard sub-figure) + `scripts/convert_eea.py` | EEA reuse policy |
| EU-27 country codes, regions (UN M49; Cyprus grouped with Southern Europe), tile-map positions | made for this project | `data/reference/eu27.csv` | — |
| EU-27 geographic boundaries (1:20M, EPSG:3035 LAEA Europe) | [Eurostat GISCO](https://ec.europa.eu/eurostat/web/gisco/geodata/administrative-units/countries) (© EuroGeographics) | `scripts/fetch_eu_boundaries.py` → `data/reference/eu27_geo.geojson` | Eurostat GISCO administrative boundaries licence |

Data downloaded on: **2026-12-11** (EEA CSVs too; EEA indicator published 16 Nov 2026) · EEA price base: **2025 prices (EUR, GDP-deflator adjusted)** · Temperatures through **2026-11**, CO₂ & RONI through **2026-10**.

Background reading for Q5 explanations: Copernicus/WMO *European State of the Climate 2025*
(https://climate.copernicus.eu/esotc/2025).

## Data preparation (summary)
1. **Temperature:** detect OWID column names; keep EU-27 + World (26 EU countries present; Malta is absent from the ERA5 grid and left missing, never filled); parse dates; one value per country-month; derive year, month, season (December counted in the *next* year's winter), decade; EU-27 unweighted mean; annual and seasonal means with an *incomplete-year* flag; optional rebaselining to 1951–1980; OLS warming trends (°C/decade ± SE).
2. **Drivers:** CO₂ file with comment header and negative missing-value codes; ENSO 3-month seasons mapped to centre months; phase labels (±0.5); monthly outer join; annual means for complete years; lag correlation after removing the CO₂ trend.
3. **Economy & losses:** Eurostat SDMX-CSV → remove aggregates (`EU27_2020`, `EA20`), harmonise Greece (`EL`); average population/GDP over 1980–2025; EEA CSVs → tidy country, year × hazard, and hazard-total tables; derive per-person, % of GDP, and deaths-per-million ratios.
4. Every step is logged with row counts before/after (`data/processed/prep_log.csv`, also displayed in the app's **06 · Data & sources** view).

Full walkthrough and executed outputs: [notebooks/01_data_preparation.ipynb](notebooks/01_data_preparation.ipynb) and [docs/data_dictionary.md](docs/data_dictionary.md).

## Run
```bash
pip install -r requirements.txt
python scripts/fetch_data.py
python scripts/fetch_eu_boundaries.py
# EEA: download the 3 chart CSVs into data/raw/eea/ (see scripts/convert_eea.py), then:
python -I scripts/convert_eea.py
python -m src.prepare
panel serve app/app.py --show
```

Testing without downloads (synthetic data; red banner in the app; never use for results):
```bash
python scripts/make_sample_data.py && python -m src.prepare --sample && python -m pytest -q
```

## Limitations
- Country temperatures are area averages of gridded reanalysis data; very small countries cover few grid cells (Malta is absent from the OWID/ERA5 country series and kept only in the EEA/Eurostat loss views).
- The EU-27 mean is an unweighted country average.
- Trend standard errors (±2 SE) ignore autocorrelation (somewhat too narrow).
- Loss data depend on exposure, wealth, and reporting, not only on climate.
- The dashboard shows associations; attribution of physical causes relies on climate-science literature (noted on Q5).
