# Data dictionary for data/processed/

| File | One row per | Key columns |
|---|---|---|
| temperature_monthly | country × month | country (EU-27, `EU-27 mean`, `World`), date, year, month, season (DJF/MAM/JJA/SON), season_year (Dec → next year), decade, anomaly (°C vs 1991–2020) |
| temperature_annual | country × year | anomaly (mean of months), months, complete (12 months) |
| temperature_seasonal | country × season × season-year | anomaly, months, complete (3 months) |
| country_trends | country × season (Annual + 4) | trend_per_decade (°C, OLS), trend_se, n_years, start (default 1980, recomputed in the app for any start year) |
| losses_country | EU country | losses_eur_m, insured_eur_m, fatalities (period totals from EEA), population_avg, gdp_avg_eur_m, gdp_years (Eurostat), and derived losses_per_capita_eur, losses_pct_gdp, fatalities_per_million, insured_share |
| losses_year_hazard | year × hazard (EU-27) | losses_eur_m, fatalities |
| drivers_monthly | month | co2_ppm, enso, phase, temp_world, temp_eu27_mean |
| drivers_annual | complete year | co2_ppm, enso (annual mean), phase (≥ +0.5 El Niño, ≤ −0.5 La Niña), temp_world, temp_eu27_mean |
| lag_correlation | lag 0–12 months | correlation between ENSO and temperature residual after removing the log(CO₂) trend |
| eu27 | EU country | iso2_eurostat, iso3, region, tile_x, tile_y, aliases |
| prep_log.csv | pipeline step | dataset, step, rows_before, rows_after, rows_removed, note |
| metadata.json | single JSON object | sample flag, last months per source, ENSO index used, best lag, sources |
