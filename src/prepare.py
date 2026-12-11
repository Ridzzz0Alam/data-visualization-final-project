"""Full data-preparation pipeline: data/raw -> data/processed

Run from the project root:
    python -m src.prepare            # real data in data/raw/
    python -m src.prepare --sample   # synthetic test data in data/sample_raw/

Outputs (data/processed/)
    temperature_monthly.parquet   country x month anomalies (EU-27, EU-27 mean, World)
    temperature_annual.parquet    country x year means, with 'complete' flag
    temperature_seasonal.parquet  country x season x year means
    country_trends.parquet        warming rate degC/decade per country and season (default window)
    losses_country.parquet        EEA losses + Eurostat population/GDP + derived ratios
    losses_year_hazard.parquet    EU-27 losses per year and hazard
    losses_hazard_totals.parquet  EU-27 losses + deaths per hazard, whole period (empty if not downloaded)
    drivers_monthly.parquet       CO2, ENSO, World/EU temperatures per month
    drivers_annual.parquet        the same per complete year, with ENSO phase
    lag_correlation.parquet       ENSO -> temperature correlation for lags 0-12 months
    eu27.parquet                  reference table (regions, tile-map positions)
    prep_log.csv, metadata.json
"""

import argparse
import json
from datetime import date

import pandas as pd

from src import clean_drivers, clean_economy, clean_temperature, config, reference
from src.prep_log import PrepLog


def main(sample: bool = False) -> dict:
    raw = config.SAMPLE_RAW_DIR if sample else config.RAW_DIR
    is_sample = (raw / config.SAMPLE_MARKER).exists()
    out = config.PROCESSED_DIR
    out.mkdir(parents=True, exist_ok=True)
    log = PrepLog()
    print(f"Reading {raw.relative_to(config.ROOT)}" + ("  [SYNTHETIC SAMPLE]" if is_sample else ""))

    # --- temperatures
    monthly = clean_temperature.clean(clean_temperature.load_raw(raw), log)
    monthly = clean_temperature.add_eu_mean(monthly, log)
    annual = clean_temperature.annual(monthly, log)
    seasonal = clean_temperature.seasonal(monthly)
    trends = clean_temperature.trends(annual, seasonal, config.DEFAULT_TREND_START)
    log.add("temp", f"warming trends since {config.DEFAULT_TREND_START}", len(annual), len(trends),
            "OLS slope per country x season, complete years only")

    # --- drivers
    co2 = clean_drivers.load_co2(raw, log)
    enso = clean_drivers.load_enso(raw, log)
    drivers_m = clean_drivers.build_monthly(monthly, co2, enso, log)
    drivers_a = clean_drivers.build_annual(drivers_m, annual, log)
    temp_col = "temp_world" if "temp_world" in drivers_m else "temp_eu27_mean"
    lags = clean_drivers.lag_correlation(drivers_m, temp_col)
    best = lags.loc[lags["correlation"].idxmax()] if len(lags) else None

    # --- economy + losses
    pop = clean_economy.read_eurostat(raw / config.POP_FILE, "pop", log)
    gdp = clean_economy.read_eurostat(raw / config.GDP_FILE, "gdp", log)
    econ = clean_economy.period_means(pop, gdp, *config.LOSSES_PERIOD, log)
    losses_c, losses_y = clean_economy.load_losses(raw, log)
    losses = clean_economy.losses_per_country(losses_c, econ, log)
    losses_h = clean_economy.load_hazard_totals(raw, log)

    # --- write
    eu = reference.eu27()
    tables = {
        "temperature_monthly": monthly, "temperature_annual": annual, "temperature_seasonal": seasonal,
        "country_trends": trends, "losses_country": losses, "losses_year_hazard": losses_y,
        "losses_hazard_totals": losses_h, "drivers_monthly": drivers_m, "drivers_annual": drivers_a, "lag_correlation": lags, "eu27": eu,
    }
    for name, df in tables.items():
        df.to_parquet(out / f"{name}.parquet", index=False)
    log.to_frame().to_csv(out / "prep_log.csv", index=False)

    last_month = monthly.loc[monthly["country"] != "World", "date"].max()
    meta = {
        "is_sample": is_sample,
        "prepared_on": date.today().isoformat(),
        "temperature_last_month": f"{last_month:%Y-%m}",
        "temperature_first_year": int(monthly["year"].min()),
        "co2_last_month": f"{co2['date'].max():%Y-%m}",
        "enso_index": str(enso["index_name"].iloc[0]),
        "enso_last_month": f"{enso['date'].max():%Y-%m}",
        "has_world": bool("World" in set(monthly["country"])),
        "lag_temp_series": temp_col,
        "best_lag_months": int(best["lag_months"]) if best is not None else None,
        "best_lag_corr": round(float(best["correlation"]), 2) if best is not None else None,
        "losses_period": list(config.LOSSES_PERIOD),
        "countries_with_losses": int(losses["country"].nunique()),
        "sources": {
            "temperature": config.OWID_TEMP_PAGE, "co2": config.CO2_PAGE, "enso": config.ENSO_PAGE,
            "losses": config.EEA_LOSSES_PAGE, "eurostat": "https://ec.europa.eu/eurostat (demo_gind, nama_10_gdp)",
        },
    }
    (out / "metadata.json").write_text(json.dumps(meta, indent=2))
    print("\nPreparation log:")
    log.print()
    print(json.dumps(meta, indent=2))
    return meta


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sample", action="store_true", help="use synthetic data in data/sample_raw/")
    main(sample=p.parse_args().sample)
