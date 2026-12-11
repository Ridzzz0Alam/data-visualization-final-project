"""Print the structure of the EEA losses workbook so you can write the
two tidy CSV files the pipeline expects. Reads only; changes nothing.

Run:  python -I scripts/inspect_eea_excel.py            (finds data/raw/eea/*.xls*)

Target files (create them in data/raw/eea/):
  losses_country.csv      columns: country, losses_eur_m, insured_eur_m, fatalities
                          one row per country, totals for the whole period (e.g. 1980-2025)
  losses_year_hazard.csv  columns: year, hazard, losses_eur_m, fatalities
                          one row per year and hazard type for the EU-27
                          (hazard e.g. 'Meteorological', 'Hydrological', 'Climatological - heatwaves',
                           'Climatological - other')
Values in million EUR. Keep the price base the EEA states (e.g. 2024 prices) and note it in README.md.
"""

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
files = sorted((ROOT / "data" / "raw" / "eea").glob("*.xls*"))
if not files:
    sys.exit("No Excel file in data/raw/eea/. Download it from the EEA indicator page first.")
for f in files:
    print(f"=== {f.name}")
    for sheet, df in pd.read_excel(f, sheet_name=None, header=None).items():
        print(f"\n--- sheet '{sheet}'  shape={df.shape}")
        print(df.head(15).to_string(max_colwidth=28))
