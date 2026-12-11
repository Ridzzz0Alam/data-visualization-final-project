"""Smoke tests:  python -m pytest -q

Build the synthetic sample, run the pipeline, check key data rules, and render every
dashboard view under several filter combinations. Never touches data/raw/.
"""

import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import clean_temperature  # noqa: E402


def test_trend_recovers_known_slope():
    years = np.arange(1980, 2026)
    slope, se, n = clean_temperature.trend(years, 0.05 * years + 3)
    assert abs(slope - 0.5) < 1e-9 and n == len(years)


def test_december_belongs_to_next_winter(processed):
    m = pd.read_parquet(processed / "temperature_monthly.parquet")
    dec = m[m["month"] == 12].iloc[0]
    assert dec["season"] == "DJF" and dec["season_year"] == dec["year"] + 1


@pytest.fixture(scope="module")
def processed():
    subprocess.run([sys.executable, "scripts/make_sample_data.py"], cwd=ROOT, check=True)
    subprocess.run([sys.executable, "-m", "src.prepare", "--sample"], cwd=ROOT, check=True)
    return ROOT / "data" / "processed"


def test_processed_rules(processed):
    m = pd.read_parquet(processed / "temperature_monthly.parquet")
    eu = m[~m["country"].isin(["World", "Europe", "EU-27 mean"])]
    assert eu["country"].nunique() == 27
    assert not m.duplicated(["country", "date"]).any()
    losses = pd.read_parquet(processed / "losses_country.parquet")
    assert losses["country"].is_unique and len(losses) <= 27
    assert (losses["losses_per_capita_eur"] > 0).all()
    co2 = pd.read_parquet(processed / "drivers_monthly.parquet")["co2_ppm"].dropna()
    assert (co2 > 0).all()


def test_dashboard_renders(processed):
    import app.app as dash
    combos = [(1980, "Annual", [], "1991–2020", "All"), (1950, "JJA", ["Southern Europe"], "1951–1980", "Last 6"),
              (2000, "DJF", ["Northern Europe", "Eastern Europe"], "1991–2020", "Last 30")]
    for start, season, regions, base, years in combos:
        for country in ["Hungary", "Malta"]:
            for view in (dash.tiles(country, start, season),
                         dash.q1(start, season, regions, base, country, years, "Geographic"),
                         dash.q1(start, season, regions, base, country, years, "Tile grid"),
                         dash.q2(start, regions, base, country, years)):
                view.get_root()
            for metric in dash.METRICS:
                dash.q3(metric, regions, country, years, "Geographic").get_root()
                dash.q3(metric, regions, country, years, "Tile grid").get_root()
                dash.q4(start, season, metric, regions, country).get_root()
    for series in dash.w_q5_series.options:
        for years in dash.YEARS_SHOWN:
            dash.q5(series, years).get_root()
    dash.sources_tab().get_root()
