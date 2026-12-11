"""Eurostat population and GDP (SDMX-CSV format) and EEA climate-related losses.

Eurostat quirks handled here:
* the file contains aggregates (EU27_2020, EA20 ...) next to countries -> removed
* Greece is 'EL' (not ISO 'GR') -> the reference table uses Eurostat codes
* values can carry flags ('p' provisional, 'e' estimated) in a separate column -> kept for transparency

EEA losses: the EEA publishes an Excel workbook whose layout changes between editions.
We read two TIDY CSV files that are created from it once (by scripts/convert_eea.py):
    eea/losses_country.csv       country, losses_eur_m, insured_eur_m, fatalities   (totals for the period)
    eea/losses_year_hazard.csv   year, hazard, losses_eur_m, fatalities              (EU-27 per year)
"""

from pathlib import Path

import pandas as pd

from src import config, reference
from src.prep_log import PrepLog


def read_eurostat(path: Path, name: str, log: PrepLog) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run `python scripts/fetch_data.py`.")
    raw = pd.read_csv(path)
    cols = {c.lower(): c for c in raw.columns}
    df = pd.DataFrame({
        "geo": raw[cols["geo"]].astype("string"),
        "year": pd.to_numeric(raw[cols["time_period"]], errors="coerce"),
        "value": pd.to_numeric(raw[cols["obs_value"]], errors="coerce"),
        "flag": raw[cols["obs_flag"]].astype("string") if "obs_flag" in cols else pd.NA,
    })
    n0 = len(df)
    codes = reference.eu27().set_index("iso2_eurostat")["country"]
    df["country"] = df["geo"].map(codes)
    aggregates = sorted(df.loc[df["country"].isna(), "geo"].dropna().unique())[:6]
    df = df.dropna(subset=["country", "year", "value"])
    log.add(name, "keep EU-27 countries (Eurostat codes)", n0, len(df),
            f"removed aggregates / non-EU e.g. {aggregates}; Greece = 'EL'")
    return df[["country", "year", "value", "flag"]]


def period_means(pop: pd.DataFrame, gdp: pd.DataFrame, start: int, end: int, log: PrepLog) -> pd.DataFrame:
    p = pop[pop["year"].between(start, end)].groupby("country")["value"].agg(["mean", "count"])
    g = gdp[gdp["year"].between(start, end)].groupby("country")["value"].agg(["mean", "count", "min"])
    out = pd.DataFrame({
        "population_avg": p["mean"], "population_years": p["count"],
        "gdp_avg_eur_m": g["mean"], "gdp_years": g["count"],
    }).reset_index()
    latest_pop = pop.sort_values("year").groupby("country")["value"].last().rename("population_latest")
    out = out.merge(latest_pop, on="country", how="left")
    log.add("econ", f"average population & GDP over {start}-{end}", len(pop) + len(gdp), len(out),
            "GDP series often start in 1995: the average uses the years available (see gdp_years)")
    return out


def load_losses(raw_dir: Path, log: PrepLog):
    c_path, y_path = raw_dir / config.LOSSES_COUNTRY_FILE, raw_dir / config.LOSSES_YEAR_FILE
    if not (c_path.exists() and y_path.exists()):
        raise FileNotFoundError(
            f"Missing tidy EEA files {c_path.name} / {y_path.name} in {c_path.parent}. "
            "Download the EEA workbook and run scripts/convert_eea.py to create them."
        )
    country = pd.read_csv(c_path)
    n0 = len(country)
    country["country"] = reference.to_country(country["country"])
    unmatched = n0 - country["country"].notna().sum()
    country = country.dropna(subset=["country"])
    for col in ["losses_eur_m", "insured_eur_m", "fatalities"]:
        if col in country:
            country[col] = pd.to_numeric(country[col], errors="coerce")
    log.add("losses", "load EEA country totals", n0, len(country),
            f"{unmatched} non-EU / aggregate rows removed (EEA covers EEA-38 countries)")

    year = pd.read_csv(y_path)
    year["year"] = pd.to_numeric(year["year"], errors="coerce")
    for col in ["losses_eur_m", "fatalities"]:
        year[col] = pd.to_numeric(year[col], errors="coerce")
    year["hazard"] = year["hazard"].astype("string").str.strip()
    log.add("losses", "load EEA EU-27 losses by year and hazard", len(year), len(year),
            f"hazards: {sorted(year['hazard'].dropna().unique())}")
    return country, year


def losses_per_country(country: pd.DataFrame, econ: pd.DataFrame, log: PrepLog) -> pd.DataFrame:
    years = config.LOSSES_PERIOD[1] - config.LOSSES_PERIOD[0] + 1
    d = country.merge(econ, on="country", how="left")
    d["losses_per_capita_eur"] = d["losses_eur_m"] * 1e6 / d["population_avg"]
    d["losses_pct_gdp"] = (d["losses_eur_m"] / years) / d["gdp_avg_eur_m"] * 100
    d["fatalities_per_million"] = d["fatalities"] / d["population_avg"] * 1e6
    if "insured_eur_m" in d:
        d["insured_share"] = d["insured_eur_m"] / d["losses_eur_m"]
    log.add("losses", "derive per-person, % of GDP, deaths per million", len(country), len(d),
            "% of GDP = average yearly loss / average yearly GDP")
    return d


def load_hazard_totals(raw_dir: Path, log: PrepLog) -> pd.DataFrame:
    """Optional: EU-27 losses and deaths per hazard for the whole period. The EEA publishes deaths per
    hazard only as period totals (not per year), so this table answers "most deaths vs most damage"."""
    path = raw_dir / config.LOSSES_HAZARD_FILE
    cols = ["hazard", "losses_eur_m", "insured_eur_m", "fatalities"]
    if not path.exists():
        log.add("losses", "per-hazard totals not found (optional)", 0, 0, f"{path.name} missing")
        return pd.DataFrame(columns=cols)
    h = pd.read_csv(path)
    h["hazard"] = h["hazard"].astype("string").str.strip()
    log.add("losses", "load EEA EU-27 totals per hazard", len(h), len(h),
            "deaths per hazard exist only as period totals, so yearly deaths stay empty")
    return h[cols]
