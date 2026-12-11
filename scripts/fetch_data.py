"""Download the real data into data/raw/.

Run from the project root:   python scripts/fetch_data.py

Automatic:  ERA5 temperature by country (Our World in Data), NOAA CO2, NOAA ENSO index,
            Eurostat population and GDP.
Manual:     EEA economic losses workbook (see the message at the end, then scripts/convert_eea.py).
"""

import sys
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import config, reference  # noqa: E402

UA = {"User-Agent": "Our World In Data data fetch/1.0"}   # the header OWID's own docs use for scripts


def get(url: str, target: Path, headers=None) -> bool:
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        req = urllib.request.Request(url, headers=headers or {"User-Agent": "student-dataviz-project"})
        with urllib.request.urlopen(req, timeout=120) as r:
            target.write_bytes(r.read())
        print(f"   OK  {target.relative_to(config.ROOT)}  ({target.stat().st_size / 1e6:.2f} MB)")
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"   --  {url}\n       {exc}")
        return False


def main() -> None:
    raw = config.RAW_DIR
    print(f"Downloading on {date.today().isoformat()} - write this date in README.md\n")

    print("1) ERA5 monthly temperature anomalies by country (Copernicus via Our World in Data)")
    get(config.OWID_TEMP_URL, raw / config.TEMP_FILE, UA)

    print("2) NOAA Mauna Loa monthly CO2")
    get(config.CO2_URL, raw / config.CO2_FILE)

    print("3) NOAA El Nino index")
    for name, url in config.ENSO_URLS:
        if get(url, raw / config.ENSO_FILE):
            text = (raw / config.ENSO_FILE).read_text()
            (raw / config.ENSO_FILE).write_text(f"# {name} downloaded from {url}\n{text}")
            break

    print("4) Eurostat population and GDP (EU-27)")
    geos = "+".join(reference.eu27()["iso2_eurostat"])
    base = config.EUROSTAT_API
    get(f"{base}/{config.EUROSTAT_POP}{geos}?format=SDMX-CSV&startPeriod=1980", raw / config.POP_FILE)
    get(f"{base}/{config.EUROSTAT_GDP}{geos}?format=SDMX-CSV&startPeriod=1980", raw / config.GDP_FILE)

    print("\n5) EEA economic losses from climate-related extremes  ** MANUAL **")
    print(f"   Open {config.EEA_LOSSES_PAGE}")
    print("   download the data workbook (Excel) into data/raw/eea/, then run scripts/convert_eea.py.")
    print("\nThen run:  python -m src.prepare")


if __name__ == "__main__":
    main()
