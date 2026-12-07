"""Turn the Census county boundary shapefile into one GeoJSON file the map can read offline.

Input  (never changed): data_raw/boundaries/cb_2024_us_county_20m.zip
                        (Census Bureau cartographic boundary file, 2024, 1:20,000,000 scale)
Output: data/counties.geojson   one feature per county, feature id = GEOID (5-character text)

Run from the project root:  .venv/Scripts/python -I scripts/make_geojson.py

Coordinates are rounded to 3 decimals (about 100 m), which is far finer than the 1:20m
file itself, and keeps the file small enough to load fast on the website.
"""
import json
import sys
from pathlib import Path

import pandas as pd
import shapefile  # the pyshp package

sys.path.insert(0, str(Path(__file__).resolve().parent))
from log_util import ROOT

SRC = ROOT / "data_raw" / "boundaries" / "cb_2024_us_county_20m.zip"
OUT = ROOT / "data" / "counties.geojson"


def rounded(coords):
    """Round every number inside a nested coordinate list to 3 decimals."""
    if isinstance(coords[0], (int, float)):
        return [round(coords[0], 3), round(coords[1], 3)]
    return [rounded(c) for c in coords]


reader = shapefile.Reader(str(SRC))
features = []
for rec in reader.iterShapeRecords():
    geom = rec.shape.__geo_interface__                    # {'type': 'Polygon' or 'MultiPolygon', ...}
    features.append({"type": "Feature",
                     "id": rec.record["GEOID"],
                     "properties": {"name": rec.record["NAMELSAD"], "state": rec.record["STUSPS"]},
                     "geometry": {"type": geom["type"], "coordinates": rounded(geom["coordinates"])}})

OUT.parent.mkdir(exist_ok=True)
OUT.write_text(json.dumps({"type": "FeatureCollection", "features": features}, separators=(",", ":")),
               encoding="utf-8")

# Check the boundary file against the county table: every county should have a shape.
ids = pd.Series([f["id"] for f in features])
t = pd.read_csv(ROOT / "data" / "counties.csv", dtype={"GEOID": str})
print(f"saved {OUT.relative_to(ROOT)}: {len(features)} shapes, {OUT.stat().st_size / 1e6:.1f} MB | "
      f"id unique {ids.is_unique}, lengths {sorted(ids.str.len().unique())}")
print(f"county table rows {len(t)}: with a shape {int(t.GEOID.isin(ids).sum())}, "
      f"without {int((~t.GEOID.isin(ids)).sum())} {t[~t.GEOID.isin(ids)].GEOID.head(3).tolist()} | "
      f"shapes with no table row {int((~ids.isin(t.GEOID)).sum())} {ids[~ids.isin(t.GEOID)].head(3).tolist()}")
print("Benton County, AR shape present:", "05007" in set(ids))
