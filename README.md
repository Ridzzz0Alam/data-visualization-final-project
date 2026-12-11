# Europe's Climate Atlas

An interactive data-visualisation dashboard built with **Panel, hvPlot, HoloViews, and Bokeh** (all listed on
[PyViz.org](https://pyviz.org)) that explores official climate, emissions-driver, and economic-impact data across
the 27 EU member states. It focuses on why Europe is warming, where it warms fastest, and what climate extremes cost.

| # | Analytical question | Main views |
|---|---|---|
| Q1 | Where in Europe is it warming fastest? | clickable EU geographic choropleth (EPSG:3035) and equal-area tile grid (°C/decade), ranked dot plot with ±2 SE whiskers, country × year climate stripes |
| Q2 | Which seasons are changing most? | month × decade heatmap (focus country), country × season warming-rate heatmap, four shared-axis seasonal small multiples |
| Q3 | What do climate extremes cost, and who pays most relative to their size? | clickable geographic or tile map and lollipop ranking (per person, % of GDP, total EUR, deaths per million), EU-27 annual losses with 10-year rolling mean, hazard × year heatmap |
| Q4 | Do the fastest-warming countries lose the most? | log-scale scatter with Spearman ρ and box-selection linked to a paginated table |
| Q5 | Why is the climate changing so fast? | CO₂ vs. temperature scatter coloured by El Niño / La Niña phase (with a last-12-months star), detrended ENSO lag correlation, Europe vs. World 10-year rolling comparison |

The layout pairs collapsible left-rail chapter navigation (`01` to `06`) with a persistent top filter bar for focus country,
regions, trend window, season, baseline (`1991–2020` or `1951–1980`), years shown (`All`, `Last 30`, `Last 10`, or `Last 6`),
map style (`Geographic` or `Tile grid`), and loss measure. A live macro headline and KPI strip sit right above the charts,
clicking any country on either map updates every view, box-selection on Q4 filters the table below it, hover tooltips work
on every chart, and a header switch toggles light and dark mode.

## Screenshots

### Q1 · Where it warms (Light and Dark mode)
![Q1 Where it warms in light mode](docs/screenshots/q1.png)

![Q1 Where it warms in dark mode](docs/screenshots/q1_dark.png)

### Q2 · Changing seasons
![Q2 Changing seasons](docs/screenshots/q2.png)

### Q3 · Climate costs
![Q3 Climate costs](docs/screenshots/q3.png)

### Q4 · Warming vs. losses
![Q4 Warming vs losses](docs/screenshots/q4.png)

### Q5 · Why it warms
![Q5 Why it warms](docs/screenshots/q5.png)

## Key insights from the prepared data
- **Q1 (Where)** Since 1980, the EU-27 mean has warmed at **+0.47 °C/decade**, which is **2.2× the global rate** of +0.21 °C/decade. Inland Central and Alpine Europe warms fastest, led by **Austria (+0.62 °C/decade)**, **Slovakia (+0.58)**, and **Romania (+0.57)**, while maritime Atlantic states such as **Ireland (+0.17)** and **Portugal (+0.24)** warm more slowly. **Hungary** sits above the EU average at **+0.51 °C/decade**.
- **Q2 (Seasons)** Warming is strongly seasonal. In **Hungary**, **Summer (+0.67 °C/decade)** and **Winter (+0.62 °C/decade)** are warming nearly twice as fast as **Spring (+0.34)** and **Autumn (+0.38)**.
- **Q3 (Costs, 1980–2025)** The largest economies lead in **total losses** with **Germany (€196B)**, **Italy (€163B)**, and **France (€156B)** at the top, while **per-person losses** flip the ranking completely to **Slovenia (€9,554/person)**, **Spain (€3,327)**, and **Luxembourg (€3,082)**. By hazard, **Hydrological** events (floods) drive the largest share of economic damage (**€405B**, ~44%), whereas **Climatological** events (heatwaves and droughts) account for **~98% of fatalities** (~392k of ~400k deaths).
- **Q4 (Warming vs. losses)** The Spearman rank correlation between warming rate and losses per person is **ρ = −0.18** (and **−0.04** for total losses), which shows that extreme-weather damages depend heavily on river basins, storms, exposure, and asset wealth rather than average warming rate alone.
- **Q5 (Why)** Temperature rises steadily with Mauna Loa CO₂, while El Niño years sit systematically above the CO₂ trend line and La Niña years sit below it. After removing the CO₂ trend, temperature responds to the NOAA **RONI** El Niño index with a peak lag of **3 months (r = 0.42)**.

## Data sources

| Data | Provider | Access | Licence |
|---|---|---|---|
| Monthly temperature anomalies by country (ERA5 reanalysis) | Copernicus Climate Change Service, country averages by [Our World in Data](https://ourworldindata.org/grapher/monthly-temperature-anomalies) | `scripts/fetch_data.py` | CC BY ("Contains modified Copernicus Climate Change Service information") |
| Atmospheric CO₂, Mauna Loa monthly | [NOAA Global Monitoring Laboratory](https://gml.noaa.gov/ccgg/trends/) | `scripts/fetch_data.py` | public domain |
| El Niño index (RONI, with ONI as fallback) | [NOAA Climate Prediction Center](https://www.cpc.ncep.noaa.gov/) | `scripts/fetch_data.py` | public domain |
| Population on 1 January (`demo_gind`), GDP current prices (`nama_10_gdp`) | [Eurostat](https://ec.europa.eu/eurostat) | `scripts/fetch_data.py` | CC BY 4.0 |
| Economic losses and fatalities from weather- and climate-related extremes | [European Environment Agency](https://www.eea.europa.eu/en/analysis/indicators/economic-losses-from-climate-related) | manual download of 3 chart CSVs (Fig. 1 per year, Fig. 2 per country, per-hazard sub-figure) and `scripts/convert_eea.py` | EEA reuse policy |
| EU-27 country codes, regions (UN M49, with Cyprus grouped in Southern Europe), tile-map positions | made for this project | `data/reference/eu27.csv` | project file |
| EU-27 geographic boundaries (1:20M, EPSG:3035 LAEA Europe) | [Eurostat GISCO](https://ec.europa.eu/eurostat/web/gisco/geodata/administrative-units/countries) (© EuroGeographics) | `scripts/fetch_eu_boundaries.py` → `data/reference/eu27_geo.geojson` | Eurostat GISCO administrative boundaries licence |

All datasets were downloaded on **2026-12-11** (including the EEA CSVs published on 16 Nov 2026). The EEA figures use **2025 prices (EUR, GDP-deflator adjusted)**, temperatures run through **2026-11**, and CO₂ and RONI run through **2026-10**.

Background reading for Q5 explanations comes from the Copernicus/WMO *European State of the Climate 2025* report at
https://climate.copernicus.eu/esotc/2025.

## Data preparation summary
1. **Temperature** detects OWID column names, keeps the EU-27 and World (26 EU countries are present because Malta is absent from the ERA5 grid and left missing rather than filled), parses dates, enforces one value per country-month, derives year, month, season (counting December in the next year's winter), and decade, computes the unweighted EU-27 mean, builds annual and seasonal means with an incomplete-year flag, supports rebaselining to 1951–1980, and calculates OLS warming trends (°C/decade ± SE).
2. **Drivers** loads the CO₂ file with its comment header and negative missing-value codes, maps ENSO 3-month seasons to their centre months, assigns phase labels (±0.5), joins the monthly series with an outer join, aggregates annual means for complete years, and computes the lag correlation after removing the CO₂ trend.
3. **Economy and losses** reads Eurostat SDMX-CSV files while removing aggregates (`EU27_2020`, `EA20`) and harmonising Greece (`EL`), averages population and GDP over 1980–2025, converts the EEA CSVs into tidy country, year × hazard, and hazard-total tables, and derives per-person, % of GDP, and deaths-per-million ratios.
4. Every step is logged with row counts before and after in `data/processed/prep_log.csv`, which is also shown in the app's **06 · Data & sources** view.

See the full walkthrough and saved outputs in [notebooks/01_data_preparation.ipynb](notebooks/01_data_preparation.ipynb) and [docs/data_dictionary.md](docs/data_dictionary.md).

## Run
```bash
pip install -r requirements.txt
python scripts/fetch_data.py
python scripts/fetch_eu_boundaries.py
# EEA: download the 3 chart CSVs into data/raw/eea/ (see scripts/convert_eea.py), then run
python -I scripts/convert_eea.py
python -m src.prepare
panel serve app/app.py --show
```

To test without downloads using synthetic data (which shows a red warning banner in the app and is never used for results), run the following command.
```bash
python scripts/make_sample_data.py && python -m src.prepare --sample && python -m pytest -q
```

## Limitations
- Country temperatures are area averages of gridded reanalysis data, so very small countries cover few grid cells (Malta is absent from the OWID/ERA5 country series and kept only in the EEA and Eurostat loss views).
- The EU-27 mean is an unweighted country average.
- Trend standard errors (±2 SE) ignore autocorrelation and are therefore somewhat too narrow.
- Loss data depend on exposure, wealth, and reporting rather than climate alone.
- The dashboard shows associations, while attribution of physical causes relies on climate-science literature as noted on Q5.
