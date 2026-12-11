"""Convert the EEA chart downloads (CSV) into the tidy files the pipeline reads.

The EEA indicator "Economic losses from weather- and climate-related extremes in Europe" offers its
data per figure ("Download -> CSV"), not as one workbook. Save these three downloads in data/raw/eea/:

  eea_fig1_annual_by_hazard.csv   Figure 1: EU-27 losses per year, 3 hazard groups   (billion EUR)
  eea_fig2_per_country.csv        Figure 2: per country, 1980-2025 totals            (million EUR, deaths)
  eea_per_hazard_totals.csv       sub-figure: losses + deaths per hazard, 1980-2024  (billion EUR, deaths)

Writes (data/raw/eea/):
  losses_country.csv        country, losses_eur_m, insured_eur_m, fatalities
  losses_year_hazard.csv    year, hazard, losses_eur_m, fatalities   (fatalities EMPTY: EEA gives no yearly deaths)
  losses_hazard_totals.csv  hazard, losses_eur_m, insured_eur_m, fatalities  (whole period, 3 hazard groups)

Every number comes from the downloads; the script only reshapes, removes thousands separators and
converts billion -> million EUR. Price base (EEA methodology text): 2025 prices, GDP-deflator adjusted.

Run:  python -I scripts/convert_eea.py
"""

import io
import re
from pathlib import Path

import pandas as pd

EEA = Path(__file__).resolve().parents[1] / "data" / "raw" / "eea"
FIG1, FIG2, HAZ = "eea_fig1_annual_by_hazard.csv", "eea_fig2_per_country.csv", "eea_per_hazard_totals.csv"


def read_eea_csv(name: str, first_header_word: str) -> pd.DataFrame:
    """EEA downloads start with metadata lines (publisher, coverage ...); the table starts at the
    line whose first cell is `first_header_word`. HTML tags (<b>, <Br>) are removed from the text."""
    lines = (EEA / name).read_text(encoding="utf-8-sig").splitlines()
    clean = [re.sub(r"<[^>]+>", " ", line) for line in lines]
    start = next(i for i, line in enumerate(clean) if line.strip().startswith(first_header_word))
    df = pd.read_csv(io.StringIO("\n".join(clean[start:])), thousands=",")
    df.columns = [" ".join(str(c).split()) for c in df.columns]   # collapse spaces left by <Br>
    return df


def short_hazard(label: str) -> str:
    """'Hydrological (floods)' -> 'Hydrological'; 'Climatological - Wildfire events' -> 'Climatological'."""
    return re.split(r"[ (]", label.strip(), maxsplit=1)[0]


def main():
    missing = [f for f in (FIG1, FIG2, HAZ) if not (EEA / f).exists()]
    if missing:
        raise SystemExit(f"Missing in {EEA}: {missing}. Download them from the EEA indicator page (see docstring).")

    # ---- per country (Figure 2), already in million EUR
    c = read_eea_csv(FIG2, "Country")
    c["Country"] = c["Country"].str.strip()
    total_row = c[c["Country"].str.startswith("Total")]
    c = c[~c["Country"].str.startswith("Total")]
    country = pd.DataFrame({
        "country": c["Country"],
        "losses_eur_m": c["Total losses million EUR"],
        "insured_eur_m": c["Insured losses million EUR"],
        "fatalities": c["Fatalities"],
    })
    country.to_csv(EEA / "losses_country.csv", index=False)
    # non-EU rows (Norway, Switzerland ...) are kept here; the pipeline removes them via eu27.csv and logs it
    print(f"losses_country.csv      {len(country)} rows (incl. non-EU EEA members)")
    if len(total_row):   # cross-check: EEA's own EU-27 total row vs our sum of the EU-27 rows
        print(f"  EEA 'Total EU-27' row: {total_row['Total losses million EUR'].iloc[0]:,} million EUR")

    # ---- per year x hazard (Figure 1), billion -> million EUR
    y = read_eea_csv(FIG1, "Year")
    hazard_cols = [col for col in y.columns if col != "Year" and "moving average" not in col]
    year = y.melt(id_vars="Year", value_vars=hazard_cols, var_name="hazard", value_name="losses_eur_bn")
    year = pd.DataFrame({
        "year": year["Year"],
        "hazard": year["hazard"].map(short_hazard),
        "losses_eur_m": year["losses_eur_bn"] * 1000,
        "fatalities": pd.NA,          # not published per year by the EEA: left empty, never filled
    })
    year.to_csv(EEA / "losses_year_hazard.csv", index=False)
    print(f"losses_year_hazard.csv  {len(year)} rows, {year['year'].min()}-{year['year'].max()}, "
          f"hazards {sorted(year['hazard'].unique())}, sum {year['losses_eur_m'].sum():,.0f} million EUR")

    # ---- per hazard totals (sub-figure), 6 categories -> the 3 groups of Figure 1, billion -> million EUR
    h = read_eea_csv(HAZ, "Category")
    h["hazard"] = h["Category"].map(short_hazard)
    deaths_col = next(col for col in h.columns if col.startswith("Fatalities"))  # EEA labels it "(billion EUR)" by mistake
    g = h.groupby("hazard")[["Total economic losses (billion EUR)", "Insured economic losses (billion EUR)", deaths_col]].sum()
    hazard = pd.DataFrame({
        "hazard": g.index,
        "losses_eur_m": g["Total economic losses (billion EUR)"].values * 1000,
        "insured_eur_m": g["Insured economic losses (billion EUR)"].values * 1000,
        "fatalities": g[deaths_col].values,
    })
    hazard.to_csv(EEA / "losses_hazard_totals.csv", index=False)
    print(f"losses_hazard_totals.csv {len(hazard)} rows (1980-2024 per the EEA), fatalities sum {hazard['fatalities'].sum():,}")
    print("Price base: 2025 prices (EUR), GDP-deflator adjusted - as stated in the EEA methodology.")


if __name__ == "__main__":
    main()
