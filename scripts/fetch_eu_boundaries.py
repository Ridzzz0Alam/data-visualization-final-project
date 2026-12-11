"""Download official Eurostat GISCO simplified EU-27 boundaries (EPSG:3035 LAEA Europe).

Run from the project root:
    python scripts/fetch_eu_boundaries.py

Writes a small, clean GeoJSON into data/reference/eu27_geo.geojson containing only the
27 EU member states (continental Europe + Mediterranean islands; overseas territories
outside the European map frame are excluded so the map stays zoomed on Europe).
"""

import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import config, reference  # noqa: E402

URLS = [
    "https://gisco-services.ec.europa.eu/distribution/v2/countries/geojson/CNTR_RG_20M_2024_3035.geojson",
    "https://gisco-services.ec.europa.eu/distribution/v2/countries/geojson/CNTR_RG_20M_2020_3035.geojson",
]
OUT = config.REFERENCE_DIR / "eu27_geo.geojson"

# European map frame in EPSG:3035 (meters): covers Ireland/Portugal -> Cyprus/Finland,
# excluding overseas territories (French Guiana, Reunion, Canary Islands, Azores).
X_MIN, X_MAX = 2_400_000, 6_700_000
Y_MIN, Y_MAX = 1_300_000, 5_550_000


def _in_europe(ring: list) -> bool:
    xs = [pt[0] for pt in ring]
    ys = [pt[1] for pt in ring]
    cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
    return X_MIN <= cx <= X_MAX and Y_MIN <= cy <= Y_MAX


def _round_ring(ring: list) -> list:
    # Round to nearest 100 m to keep the GeoJSON compact without visible loss at EU scale.
    return [[round(pt[0], -2), round(pt[1], -2)] for pt in ring]


def main() -> None:
    raw = None
    used_url = None
    for url in URLS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "student-dataviz-project"})
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = json.loads(r.read().decode("utf-8"))
            used_url = url
            break
        except Exception as exc:  # noqa: BLE001
            print(f"   -- {url}: {exc}")
    if raw is None:
        raise SystemExit("Could not download Eurostat GISCO country boundaries.")

    eu = reference.eu27().set_index("iso2_eurostat")
    features = []
    for feat in raw["features"]:
        code = feat["properties"].get("CNTR_ID")
        if code not in eu.index:
            continue
        geom = feat["geometry"]
        polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        kept = [[_round_ring(r) for r in poly] for poly in polys if poly and _in_europe(poly[0])]
        if not kept:
            continue
        row = eu.loc[code]
        features.append({
            "type": "Feature",
            "properties": {
                "country": str(row["country"]),
                "iso2_eurostat": str(code),
                "region": str(row["region"]),
            },
            "geometry": {"type": "MultiPolygon", "coordinates": kept},
        })

    features.sort(key=lambda f: f["properties"]["country"])
    out_obj = {
        "type": "FeatureCollection",
        "crs_note": "EPSG:3035 (ETRS89-extended / LAEA Europe) — Eurostat GISCO 1:20M",
        "source": used_url,
        "features": features,
    }
    OUT.write_text(json.dumps(out_obj, separators=(",", ":")), encoding="utf-8")
    print(f"OK {OUT.relative_to(config.ROOT)} ({OUT.stat().st_size / 1e3:.1f} KB, {len(features)}/27 EU countries)")
    missing = set(eu["country"]) - {f["properties"]["country"] for f in features}
    if missing:
        print(f"WARNING missing: {sorted(missing)}")


if __name__ == "__main__":
    main()
