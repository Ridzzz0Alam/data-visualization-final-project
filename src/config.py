"""Shared settings: paths, source URLs, analysis choices and colours.

Change things here, not inside the pipeline or the app.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# ---------------------------------------------------------------- paths
RAW_DIR = ROOT / "data" / "raw"
SAMPLE_RAW_DIR = ROOT / "data" / "sample_raw"     # synthetic test data only
PROCESSED_DIR = ROOT / "data" / "processed"
REFERENCE_DIR = ROOT / "data" / "reference"
SAMPLE_MARKER = "SAMPLE_DATA.txt"                 # exists only in synthetic raw folders

EU27_FILE = REFERENCE_DIR / "eu27.csv"

# raw file names (relative to the raw folder)
TEMP_FILE = "owid/monthly_temperature_anomalies.csv"
CO2_FILE = "noaa/co2_mm_mlo.csv"
ENSO_FILE = "noaa/enso_index.txt"
POP_FILE = "eurostat/population.csv"
GDP_FILE = "eurostat/gdp.csv"
LOSSES_COUNTRY_FILE = "eea/losses_country.csv"
LOSSES_YEAR_FILE = "eea/losses_year_hazard.csv"
LOSSES_HAZARD_FILE = "eea/losses_hazard_totals.csv"   # optional: deaths per hazard (period totals)
EEA_EXCEL_GLOB = "eea/*.xls*"

# ---------------------------------------------------------------- sources
OWID_TEMP_URL = ("https://ourworldindata.org/grapher/monthly-temperature-anomalies.csv"
                 "?v=1&csvType=full&useColumnShortNames=true")
OWID_TEMP_PAGE = "https://ourworldindata.org/grapher/monthly-temperature-anomalies"
CO2_URL = "https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_mm_mlo.csv"
CO2_PAGE = "https://gml.noaa.gov/ccgg/trends/"
# NOAA's primary El Nino index since 2026 is the Relative ONI (RONI); the classic ONI is the fallback.
ENSO_URLS = [
    ("RONI", "https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt"),
    ("ONI", "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt"),
]
ENSO_PAGE = "https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/ensostuff/ONI_v5.php"
EUROSTAT_API = "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data"
EUROSTAT_POP = "demo_gind/A.JAN."              # population on 1 January
EUROSTAT_GDP = "nama_10_gdp/A.CP_MEUR.B1GQ."   # GDP, current prices, million EUR
EEA_LOSSES_PAGE = "https://www.eea.europa.eu/en/analysis/indicators/economic-losses-from-climate-related"

# ---------------------------------------------------------------- analysis choices
BASELINE = (1991, 2020)          # baseline used by the source (Copernicus / OWID)
DEFAULT_TREND_START = 1980       # start of the "recent warming" trend window
SEASONS = {12: "DJF", 1: "DJF", 2: "DJF", 3: "MAM", 4: "MAM", 5: "MAM",
           6: "JJA", 7: "JJA", 8: "JJA", 9: "SON", 10: "SON", 11: "SON"}
SEASON_NAMES = {"Annual": "Whole year", "DJF": "Winter (Dec-Feb)", "MAM": "Spring (Mar-May)",
                "JJA": "Summer (Jun-Aug)", "SON": "Autumn (Sep-Nov)"}
ENSO_THRESHOLD = 0.5             # NOAA convention: >= +0.5 El Nino, <= -0.5 La Nina
MAX_LAG_MONTHS = 12
LOSSES_PERIOD = (1980, 2025)

# ---------------------------------------------------------------- colours (one meaning each)
WARM = "#ec4647"
COOL = "#257de0"
NEUTRAL = "#9c9c9c"
HIGHLIGHT = "#191919"
MUTED = "#d0d0d0"
TEXT_SECONDARY = "#666666"
PHASE_COLORS = {"El Niño": "#f47230", "La Niña": "#257de0", "Neutral": "#b5b5b5"}
# diverging blue - grey - red for temperature anomalies (stripes, heatmaps)
DIVERGING = ["#0e3d7e", "#2370cd", "#6aabf1", "#cce3fd", "#efefef",
             "#fcd2d2", "#f28b8b", "#ec4647", "#a51d1e"]
# sequential reds for warming rates / losses
SEQ_REDS = ["#fdeeee", "#fcd2d2", "#f6a5a5", "#f07474", "#ec4647", "#c92a2b", "#a51d1e", "#7a1314"]
