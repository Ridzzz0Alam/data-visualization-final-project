"""The 'why' data: atmospheric CO2 (NOAA Mauna Loa) and the El Nino index (NOAA RONI / ONI).

CO2: monthly CSV with '#' comment lines; missing values are coded as negative numbers.
ENSO: plain-text table of overlapping 3-month seasons ('DJF', 'JFM', ...); each value is
      assigned to the middle month of its season (DJF -> January).
"""

from pathlib import Path

import numpy as np
import pandas as pd

from src import config
from src.prep_log import PrepLog

SEASON_CENTER = {"DJF": 1, "JFM": 2, "FMA": 3, "MAM": 4, "AMJ": 5, "MJJ": 6,
                 "JJA": 7, "JAS": 8, "ASO": 9, "SON": 10, "OND": 11, "NDJ": 12}


def load_co2(raw_dir: Path, log: PrepLog) -> pd.DataFrame:
    path = raw_dir / config.CO2_FILE
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run `python scripts/fetch_data.py`.")
    raw = pd.read_csv(path, comment="#")
    raw.columns = [c.strip().lower() for c in raw.columns]
    n0 = len(raw)
    value_col = "average" if "average" in raw.columns else raw.columns[3]
    df = pd.DataFrame({
        "date": pd.to_datetime(dict(year=raw["year"], month=raw["month"], day=1), errors="coerce"),
        "co2_ppm": pd.to_numeric(raw[value_col], errors="coerce"),
        "co2_deseasonalized": pd.to_numeric(raw.get("deseasonalized", raw[value_col]), errors="coerce"),
    })
    bad = (df["co2_ppm"] <= 0).sum()
    df.loc[df["co2_ppm"] <= 0, "co2_ppm"] = np.nan          # NOAA codes missing months as -99.99
    df = df.dropna(subset=["date", "co2_ppm"])
    log.add("co2", "load Mauna Loa monthly CO2", n0, len(df),
            f"{bad} missing-value codes (negative numbers) removed; {df['date'].min():%Y-%m} -> {df['date'].max():%Y-%m}")
    return df


def load_enso(raw_dir: Path, log: PrepLog) -> pd.DataFrame:
    path = raw_dir / config.ENSO_FILE
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run `python scripts/fetch_data.py`.")
    first = path.read_text().splitlines()[0]
    index_name = "RONI" if "RONI" in first.upper() or "# RONI" in first.upper() else "ONI"
    raw = pd.read_csv(path, sep=r"\s+", comment="#")
    raw.columns = [c.strip().upper() for c in raw.columns]
    n0 = len(raw)
    df = pd.DataFrame({
        "year": pd.to_numeric(raw["YR"], errors="coerce"),
        "month": raw["SEAS"].str.upper().map(SEASON_CENTER),
        "enso": pd.to_numeric(raw[raw.columns[-1]], errors="coerce"),   # last column = anomaly
    }).dropna()
    df["date"] = pd.to_datetime(dict(year=df["year"].astype(int), month=df["month"].astype(int), day=1))
    df["phase"] = np.select([df["enso"] >= config.ENSO_THRESHOLD, df["enso"] <= -config.ENSO_THRESHOLD],
                            ["El Niño", "La Niña"], "Neutral")
    log.add("enso", f"load NOAA {index_name} (3-month seasons)", n0, len(df),
            "each season assigned to its middle month; phase = El Niño >= +0.5, La Niña <= -0.5")
    return df[["date", "enso", "phase"]].assign(index_name=index_name)


def build_monthly(temp_monthly: pd.DataFrame, co2: pd.DataFrame, enso: pd.DataFrame, log: PrepLog) -> pd.DataFrame:
    """One row per month: CO2, ENSO, World and EU-27 temperature anomalies."""
    wide = (temp_monthly[temp_monthly["country"].isin(["World", "EU-27 mean", "Europe"])]
            .pivot_table(index="date", columns="country", values="anomaly"))
    wide.columns = [f"temp_{c.lower().replace('-', '').replace(' ', '_')}" for c in wide.columns]
    out = (co2.set_index("date")[["co2_ppm"]]
           .join(enso.set_index("date")[["enso", "phase"]], how="outer")
           .join(wide, how="outer").reset_index().sort_values("date"))
    log.add("drivers", "join CO2 + ENSO + temperatures by month", len(co2), len(out),
            "outer join: months missing in one source stay as gaps, not zeros")
    return out


def build_annual(monthly: pd.DataFrame, temp_annual: pd.DataFrame, log: PrepLog) -> pd.DataFrame:
    m = monthly.assign(year=monthly["date"].dt.year)
    a = m.groupby("year").agg(co2_ppm=("co2_ppm", "mean"), enso=("enso", "mean"),
                              n_co2=("co2_ppm", "count"), n_enso=("enso", "count")).reset_index()
    a = a[(a["n_co2"] == 12) & (a["n_enso"] == 12)]
    a["phase"] = np.select([a["enso"] >= config.ENSO_THRESHOLD, a["enso"] <= -config.ENSO_THRESHOLD],
                           ["El Niño", "La Niña"], "Neutral")
    temps = (temp_annual[temp_annual["complete"]]
             .pivot_table(index="year", columns="country", values="anomaly"))
    keep = [c for c in ["World", "EU-27 mean", "Europe"] if c in temps.columns]
    temps = temps[keep]
    temps.columns = [f"temp_{c.lower().replace('-', '').replace(' ', '_')}" for c in temps.columns]
    out = a.drop(columns=["n_co2", "n_enso"]).merge(temps, left_on="year", right_index=True, how="inner")
    log.add("drivers", "annual means (complete years only)", len(m), len(out),
            "a year needs 12 months of CO2 and ENSO; phase from the annual mean index")
    return out


def lag_correlation(monthly: pd.DataFrame, temp_col: str, max_lag: int = config.MAX_LAG_MONTHS) -> pd.DataFrame:
    """Correlation between ENSO and temperature *after removing the CO2-driven trend*, for lags 0..max_lag.

    Step 1: regress temperature on log(CO2) - the long-term, greenhouse-driven part.
    Step 2: correlate what is left over (the residual) with ENSO shifted by k months.
    A peak at k = 3 means temperature responds to El Nino about three months later.
    """
    d = monthly[["date", "co2_ppm", "enso", temp_col]].dropna().sort_values("date").reset_index(drop=True)
    if len(d) < 36:
        return pd.DataFrame(columns=["lag_months", "correlation"])
    slope, intercept = np.polyfit(np.log(d["co2_ppm"]), d[temp_col], 1)
    d["residual"] = d[temp_col] - (slope * np.log(d["co2_ppm"]) + intercept)
    rows = [{"lag_months": k, "correlation": d["residual"].corr(d["enso"].shift(k))} for k in range(max_lag + 1)]
    return pd.DataFrame(rows)
