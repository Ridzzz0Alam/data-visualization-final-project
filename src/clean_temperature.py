"""Copernicus ERA5 monthly temperature anomalies by country (via Our World in Data).

Main steps
1. find the columns (OWID's CSV headers differ between 'short' and 'long' names)
2. keep the EU-27 countries + 'World' (+ 'Europe' if present) for comparison
3. parse dates, derive year / month / season (December counts towards NEXT year's winter)
4. aggregate to annual and seasonal means, flagging incomplete years
5. compute warming trends (degC per decade) per country and season
"""

from pathlib import Path

import numpy as np
import pandas as pd

from src import config, reference
from src.prep_log import PrepLog

DATASET = "temp"


def _find(columns, *keywords):
    for col in columns:
        low = col.lower()
        if any(k in low for k in keywords):
            return col
    return None


def load_raw(raw_dir: Path) -> pd.DataFrame:
    path = raw_dir / config.TEMP_FILE
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run `python scripts/fetch_data.py`.")
    return pd.read_csv(path, low_memory=False)


def clean(raw: pd.DataFrame, log: PrepLog) -> pd.DataFrame:
    n0 = len(raw)
    entity = _find(raw.columns, "entity", "country")
    time = _find(raw.columns, "day", "date", "month", "year")
    value = _find(raw.columns, "anomal")
    if not (entity and time and value):
        raise KeyError(f"Could not identify entity/date/anomaly columns in {list(raw.columns)}")
    df = raw[[entity, time, value]].rename(columns={entity: "entity", time: "date", value: "anomaly"})
    log.add(DATASET, "load ERA5 country anomalies", n0, len(df),
            f"columns used: '{entity}', '{time}', '{value}'; {raw[entity].nunique()} entities")

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["anomaly"] = pd.to_numeric(df["anomaly"], errors="coerce")
    before = len(df)
    df = df.dropna(subset=["date", "anomaly"])
    log.add(DATASET, "drop unparseable dates / values", before, len(df))

    # keep EU-27 (canonical names) plus global/continental comparisons
    df["country"] = reference.to_country(df["entity"])
    comparison = df["entity"].isin(["World", "Europe"])
    before = len(df)
    df = df[df["country"].notna() | comparison].copy()
    df.loc[comparison, "country"] = df.loc[comparison, "entity"]
    found = df.loc[~comparison, "country"].nunique()
    log.add(DATASET, "keep EU-27 + World/Europe", before, len(df),
            f"{found} of 27 EU countries found; comparison series: {sorted(df.loc[comparison, 'entity'].unique())}")
    if found < 27:
        missing = set(reference.eu27()["country"]) - set(df["country"])
        log.add(DATASET, "WARNING missing EU countries", len(df), len(df), ", ".join(sorted(missing)))

    # monthly records may be stamped on any day of the month -> normalise to the 1st
    df["date"] = df["date"].dt.to_period("M").dt.to_timestamp()
    before = len(df)
    df = df.drop_duplicates(["country", "date"])
    log.add(DATASET, "one value per country-month", before, len(df))

    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["season"] = df["month"].map(config.SEASONS)
    # December belongs to the winter that continues into the next year (Dec 2025 -> winter 2026)
    df["season_year"] = np.where(df["month"] == 12, df["year"] + 1, df["year"])
    df["decade"] = (df["year"] // 10) * 10
    log.add(DATASET, "derive year, month, season, decade", len(df), len(df), "December counted in next year's winter")
    return df[["country", "date", "year", "month", "season", "season_year", "decade", "anomaly"]].sort_values(
        ["country", "date"]).reset_index(drop=True)


def add_eu_mean(monthly: pd.DataFrame, log: PrepLog) -> pd.DataFrame:
    """Simple (unweighted) mean of the EU-27 countries for each month, stored as country 'EU-27 mean'."""
    eu = monthly[~monthly["country"].isin(["World", "Europe"])]
    counts = eu.groupby("date")["country"].nunique()
    full_months = counts[counts == counts.max()].index
    mean = (eu[eu["date"].isin(full_months)].groupby("date", as_index=False)["anomaly"].mean())
    template = eu.drop_duplicates("date").set_index("date")[["year", "month", "season", "season_year", "decade"]]
    mean = mean.join(template, on="date").assign(country="EU-27 mean")
    log.add(DATASET, "derive EU-27 mean (unweighted)", len(monthly), len(monthly) + len(mean),
            "simple average of countries; only months where all countries have data")
    return pd.concat([monthly, mean[monthly.columns]], ignore_index=True)


def annual(monthly: pd.DataFrame, log: PrepLog) -> pd.DataFrame:
    """Calendar-year means; a year is 'complete' only with 12 months."""
    a = (monthly.groupby(["country", "year"])
         .agg(anomaly=("anomaly", "mean"), months=("anomaly", "size")).reset_index())
    a["complete"] = a["months"] == 12
    log.add(DATASET, "aggregate to annual means", len(monthly), len(a),
            f"{(~a['complete']).sum()} incomplete country-years flagged (e.g. current year)")
    return a


def seasonal(monthly: pd.DataFrame) -> pd.DataFrame:
    s = (monthly.groupby(["country", "season", "season_year"])
         .agg(anomaly=("anomaly", "mean"), months=("anomaly", "size")).reset_index()
         .rename(columns={"season_year": "year"}))
    s["complete"] = s["months"] == 3
    return s


def rebaseline(df: pd.DataFrame, start: int, end: int, value: str = "anomaly", by=("country",)) -> pd.Series:
    """Express anomalies relative to another baseline period (e.g. 1951-1980) per country."""
    base = df[df["year"].between(start, end)].groupby(list(by))[value].mean()
    return df[value] - df.set_index(list(by)).index.map(base).to_numpy()


def trend(years: pd.Series, values: pd.Series) -> tuple:
    """OLS slope in degC per decade and its standard error."""
    x, y = np.asarray(years, float), np.asarray(values, float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    if len(x) < 10:
        return np.nan, np.nan, len(x)
    slope, intercept = np.polyfit(x, y, 1)
    resid = y - (slope * x + intercept)
    se = np.sqrt(resid.var(ddof=2) / ((x - x.mean()) ** 2).sum())
    return slope * 10, se * 10, len(x)


def trends(annual_df: pd.DataFrame, seasonal_df: pd.DataFrame, start: int, end: int | None = None) -> pd.DataFrame:
    """Warming rate per country for the whole year and each season, using complete periods only."""
    rows = []
    frames = {"Annual": annual_df}
    frames.update({s: seasonal_df[seasonal_df["season"] == s] for s in ["DJF", "MAM", "JJA", "SON"]})
    for season, frame in frames.items():
        f = frame[frame["complete"] & (frame["year"] >= start)]
        if end:
            f = f[f["year"] <= end]
        for country, g in f.groupby("country"):
            slope, se, n = trend(g["year"], g["anomaly"])
            rows.append({"country": country, "season": season, "start": start,
                         "trend_per_decade": slope, "trend_se": se, "n_years": n})
    return pd.DataFrame(rows)
