"""Generate SYNTHETIC raw files with the same formats as the real downloads.

!! Every number here is invented. The files exist only so the pipeline, tests and dashboard can
!! be built and checked without downloading. NEVER present results from this data. The dashboard
!! shows a red banner whenever it runs on sample data.

Run:  python scripts/make_sample_data.py      -> data/sample_raw/
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import config, reference  # noqa: E402

rng = np.random.default_rng(7)
months = pd.date_range("1940-01-01", "2026-11-01", freq="MS")
t = months.year + (months.month - 0.5) / 12


def enso_series() -> pd.Series:
    x = np.zeros(len(months))
    for i in range(1, len(months)):
        x[i] = 0.93 * x[i - 1] + rng.normal(0, 0.28)
    s = pd.Series(x, index=months)
    ramp = (months >= "2026-03-01") & (months <= "2026-11-01")          # a strong recent event
    s[ramp] = np.linspace(0.2, 2.6, ramp.sum())
    return s


def co2_series() -> pd.Series:
    base = 280 + 35 * np.exp((t - 1958) / 48)                         # accelerating rise
    return pd.Series(base + 3 * np.sin(2 * np.pi * (months.month - 2) / 12), index=months)


def main() -> None:
    out = config.SAMPLE_RAW_DIR
    for sub in ["owid", "noaa", "eurostat", "eea"]:
        (out / sub).mkdir(parents=True, exist_ok=True)
    (out / config.SAMPLE_MARKER).write_text("SYNTHETIC DATA - scripts/make_sample_data.py - testing only.\n")
    eu = reference.eu27()
    enso, co2 = enso_series(), co2_series()
    forcing = 1.6 * np.log(co2 / co2[(months.year >= 1991) & (months.year <= 2020)].mean())
    enso_lag3 = enso.shift(3).fillna(0).to_numpy()

    # ---------------- OWID-style temperature CSV (long column names, mid-month dates)
    rows = []
    world = forcing + 0.10 * enso_lag3 + rng.normal(0, 0.08, len(months))
    for name, code, series in [("World", "OWID_WRL", world)]:
        rows.append(pd.DataFrame({"Entity": name, "Code": code, "Day": months + pd.Timedelta(days=14),
                                  "Temperature anomaly": series}))
    for _, c in eu.iterrows():
        amp = rng.uniform(1.6, 2.6)
        summer = 0.6 if c["region"] == "Southern Europe" else 0.1
        winter = 0.7 if c["region"] == "Northern Europe" else 0.1
        season_amp = np.where(np.isin(months.month, [6, 7, 8]), summer,
                              np.where(np.isin(months.month, [12, 1, 2]), winter, 0.0))
        series = amp * forcing * (1 + season_amp) + 0.15 * enso_lag3 + rng.normal(0, 0.9, len(months))
        name = "Czechia" if c["country"] == "Czechia" else c["country"]
        rows.append(pd.DataFrame({"Entity": name, "Code": c["iso3"], "Day": months + pd.Timedelta(days=14),
                                  "Temperature anomaly": series}))
    for extra in ["Norway", "Switzerland", "Turkey"]:                    # non-EU rows the cleaner must drop
        rows.append(pd.DataFrame({"Entity": extra, "Code": "XXX", "Day": months + pd.Timedelta(days=14),
                                  "Temperature anomaly": rng.normal(0, 1, len(months))}))
    temp = pd.concat(rows)
    temp.loc[temp.sample(5, random_state=1).index, "Temperature anomaly"] = np.nan
    temp.to_csv(out / config.TEMP_FILE, index=False)

    # ---------------- NOAA CO2 CSV (comment header, -99.99 missing codes, starts March 1958)
    m = months[months >= "1958-03-01"]
    c = co2[m].to_numpy() + rng.normal(0, 0.2, len(m))
    c[[2, 5, 9]] = -99.99
    lines = ["# --------------------------------------------------------------",
             "# SYNTHETIC sample in the format of NOAA GML co2_mm_mlo.csv", "#"]
    body = pd.DataFrame({"year": m.year, "month": m.month, "decimal date": (m.year + (m.month - 0.5) / 12).round(4),
                         "average": c.round(2), "deseasonalized": (c - 0).round(2), "ndays": 25,
                         "sdev": 0.4, "unc": 0.15})
    (out / config.CO2_FILE).write_text("\n".join(lines) + "\n" + body.to_csv(index=False))

    # ---------------- NOAA ONI-style text (3-month seasons from 1950)
    seasons = ["DJF", "JFM", "FMA", "MAM", "AMJ", "MJJ", "JJA", "JAS", "ASO", "SON", "OND", "NDJ"]
    e = enso[enso.index >= "1950-01-01"]
    txt = ["# ONI (SYNTHETIC sample)", "SEAS  YR   TOTAL   ANOM"]
    txt += [f"{seasons[d.month - 1]:>4} {d.year:>5} {26.5 + v:7.2f} {v:7.2f}" for d, v in e.items()]
    (out / config.ENSO_FILE).write_text("\n".join(txt) + "\n")

    # ---------------- Eurostat SDMX-CSV (with EU aggregate rows and 'EL' for Greece)
    def sdmx(dataflow, dims, start, gen):
        recs = []
        for geo in list(eu["iso2_eurostat"]) + ["EU27_2020", "EA20"]:
            scale = rng.uniform(0.5, 80)
            for y in range(start, 2026):
                flag = "p" if y == 2025 else ""
                recs.append({"DATAFLOW": dataflow, "LAST UPDATE": "01/11/26 23:00", "freq": "A", **dims,
                             "geo": geo, "TIME_PERIOD": y, "OBS_VALUE": round(gen(scale, y), 1), "OBS_FLAG": flag})
        return pd.DataFrame(recs)
    sdmx("ESTAT:DEMO_GIND(1.0)", {"indic_de": "JAN"}, 1980,
         lambda s, y: s * 1e6 * (1 + 0.002 * (y - 1980))).to_csv(out / config.POP_FILE, index=False)
    sdmx("ESTAT:NAMA_10_GDP(1.0)", {"unit": "CP_MEUR", "na_item": "B1GQ"}, 1995,
         lambda s, y: s * 25000 * (1.035 ** (y - 1995))).to_csv(out / config.GDP_FILE, index=False)

    # ---------------- EEA tidy files (as produced by scripts/convert_eea.py)
    names = list(eu["country"].replace({"Czechia": "Czech Republic"})) + ["Norway", "Switzerland", "Türkiye", "EU-27"]
    pd.DataFrame({
        "country": names,
        "losses_eur_m": rng.lognormal(8, 1.3, len(names)).round(0),
        "insured_eur_m": rng.lognormal(6.5, 1.5, len(names)).round(0),
        "fatalities": rng.lognormal(5, 1.4, len(names)).round(0),
    }).to_csv(out / config.LOSSES_COUNTRY_FILE, index=False)
    hz = []
    for y in range(1980, 2026):
        for h, base in [("Meteorological", 3000), ("Hydrological", 5000),
                        ("Climatological - heatwaves", 800), ("Climatological - other", 1500)]:
            hz.append({"year": y, "hazard": h,
                       "losses_eur_m": round(base * (1 + 0.03 * (y - 1980)) * rng.lognormal(0, 0.7)),
                       "fatalities": round((60 if "heat" in h else 15) * rng.lognormal(0, 1.2))})
    pd.DataFrame(hz).to_csv(out / config.LOSSES_YEAR_FILE, index=False)
    print(f"Synthetic sample written to {out.relative_to(config.ROOT)}/")


if __name__ == "__main__":
    main()
