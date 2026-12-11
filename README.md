# Europe's climate: why it is warming, where it warms fastest, and what it costs

Interactive data-visualisation dashboard (Panel + hvPlot / HoloViews on Bokeh — libraries listed on
[PyViz.org](https://pyviz.org)) about climate change in the 27 EU countries.

| # | Analytical question | Main views |
|---|---|---|
| Q1 | Where in Europe is it warming fastest? | clickable EU tile map (°C per decade), ranking with uncertainty, climate stripes for every country |
| Q2 | Which seasons are changing most? | month × decade heatmap, season × country trend heatmap, seasonal small multiples |
| Q3 | What do climate extremes cost, and who pays most relative to their size? | tile map + ranking (per person, % of GDP, total, deaths per million), EU losses per year, hazard × year heatmap |
| Q4 | Do the fastest-warming countries lose the most? | scatter with box-selection → table, rank correlation |
| Q5 | Why is the climate changing so fast? | CO₂ vs temperature coloured by El Niño/La Niña, El Niño lag correlation, Europe vs World |

**Interaction:** focus country (dropdown or click any map tile) updates every view; trend window, season,
region and temperature-baseline controls; loss measure selector; hover everywhere; zoom; box-select.

## Data sources

| Data | Provider | Access | Licence |
|---|---|---|---|
| Monthly temperature anomalies by country (ERA5 reanalysis) | Copernicus Climate Change Service, country averages by [Our World in Data](https://ourworldindata.org/grapher/monthly-temperature-anomalies) | `scripts/fetch_data.py` | CC BY ("Contains modified Copernicus Climate Change Service information") |
| Atmospheric CO₂, Mauna Loa monthly | [NOAA Global Monitoring Laboratory](https://gml.noaa.gov/ccgg/trends/) | script | public domain |
| El Niño index (RONI; ONI as fallback) | [NOAA Climate Prediction Center](https://www.cpc.ncep.noaa.gov/) | script | public domain |
| Population on 1 January (`demo_gind`), GDP current prices (`nama_10_gdp`) | [Eurostat](https://ec.europa.eu/eurostat) | script | CC BY 4.0 |
| Economic losses and fatalities from weather- and climate-related extremes | [European Environment Agency](https://www.eea.europa.eu/en/analysis/indicators/economic-losses-from-climate-related) | manual download of 3 chart CSVs (Fig. 1 per year, Fig. 2 per country, per-hazard sub-figure) + `scripts/convert_eea.py` | EEA reuse policy |
| EU-27 country codes, regions (UN M49; Cyprus grouped with Southern Europe), tile-map positions | made for this project | `data/reference/eu27.csv` | — |
| EU-27 geographic boundaries (1:20M, EPSG:3035 LAEA Europe) | [Eurostat GISCO](https://ec.europa.eu/eurostat/web/gisco/geodata/administrative-units/countries) (© EuroGeographics) | `scripts/fetch_eu_boundaries.py` → `data/reference/eu27_geo.geojson` | Eurostat GISCO administrative boundaries licence |

Data downloaded on: **2026-12-11** (EEA CSVs too; EEA indicator published 16 Nov 2026) · EEA price base: **2025 prices (EUR, GDP-deflator adjusted)**

Background reading for Q5 explanations: Copernicus/WMO *European State of the Climate 2025*
(https://climate.copernicus.eu/esotc/2025).

## Data preparation (summary)
1. **Temperature:** detect OWID column names; keep EU-27 + World; parse dates; one value per country-month;
   derive year, month, season (December counted in the *next* year's winter), decade; EU-27 mean; annual and seasonal
   means with an *incomplete-year* flag; optional rebaselining to 1951–1980; OLS warming trends (°C/decade ± SE).
2. **Drivers:** CO₂ file with comment header and negative missing-value codes; ENSO 3-month seasons mapped to
   centre months; phase labels (±0.5); monthly outer join; annual means for complete years; lag correlation after
   removing the CO₂ trend.
3. **Economy & losses:** Eurostat SDMX-CSV → remove aggregates (EU27_2020, EA20), Greece `EL`; average population/GDP
   over the loss period; EEA workbook → two tidy tables; per-person, % of GDP and deaths-per-million ratios.
4. Every step is logged with row counts (`data/processed/prep_log.csv`, shown in the app).

Details: `notebooks/01_data_preparation.ipynb`, `docs/data_dictionary.md`.

## Run
```bash
pip install -r requirements.txt
python scripts/fetch_data.py
#  EEA: download the 3 chart CSVs into data/raw/eea/ (see scripts/convert_eea.py), then:
python -I scripts/convert_eea.py
python -m src.prepare
panel serve app/app.py --show
```
Testing without downloads (synthetic data; red banner in the app; never use for results):
```bash
python scripts/make_sample_data.py && python -m src.prepare --sample && python -m pytest -q
```

## Limitations
- Country temperatures are area averages of gridded data; small countries are covered by few grid cells.
- The EU-27 mean is an unweighted country average.
- Trend standard errors ignore autocorrelation (somewhat too narrow).
- Losses depend on exposure and reporting, not only on climate.
- The dashboard shows associations; attribution of causes relies on climate science (see Q5 note).

## Screenshots
_Add after loading the real data: docs/screenshots/q1.png …_
