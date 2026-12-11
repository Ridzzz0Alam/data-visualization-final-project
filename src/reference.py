"""The EU-27 lookup table: one place that translates every country name / code used by the sources.

The three sources name countries differently:
    Our World in Data   'Czechia', ISO-3 code 'CZE'
    Eurostat            ISO-2 code, but Greece is 'EL' (not the ISO 'GR')
    EEA                 country names, sometimes 'Czech Republic' / 'Slovakia' variants
"""

import pandas as pd

from src import config


def eu27() -> pd.DataFrame:
    return pd.read_csv(config.EU27_FILE, dtype={"aliases": "string"})


def name_lookup() -> dict:
    """Lower-case name or alias -> canonical country name."""
    table = eu27()
    out = {}
    for _, row in table.iterrows():
        out[row["country"].lower()] = row["country"]
        aliases = "" if pd.isna(row["aliases"]) else str(row["aliases"])
        for alias in aliases.split(";"):
            if alias.strip():
                out[alias.strip().lower()] = row["country"]
    return out


def to_country(names: pd.Series) -> pd.Series:
    """Map any name variant to the canonical EU name; non-EU names become <NA>."""
    lookup = name_lookup()
    return names.astype("string").str.strip().str.lower().map(lookup)
