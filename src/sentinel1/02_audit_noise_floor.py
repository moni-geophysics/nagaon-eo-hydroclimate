"""
Audit pixel counts below -35 dB for VV and VH across all 629 scenes in Sentinel-1 GRD
over Nagaon District (2019-2025).
"""
import ee
import json
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

ee.Initialize(project="satellite-earth-observation")

boundary_path = PROJECT_ROOT / "data" / "boundaries" / "nagaon_district.geojson"
with open(boundary_path, "r", encoding="utf-8") as f:
    bdata = json.load(f)
aoi = ee.Geometry(bdata["features"][0]["geometry"])

# Load all 629 scenes
col = (
    ee.ImageCollection("COPERNICUS/S1_GRD")
    .filterBounds(aoi)
    .filter(ee.Filter.eq("instrumentMode", "IW"))
    .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
    .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
    .filterDate("2019-01-01", "2026-01-01")
)

def count_noise_pixels(img):
    vv = img.select("VV")
    vh = img.select("VH")
    
    # Pixel count where VV <= -35 dB
    vv_below = vv.lte(-35.0).rename("vv_below_35")
    # Pixel count where VH <= -35 dB
    vh_below = vh.lte(-35.0).rename("vh_below_35")
    # Pixel count where VV >= 20 dB (saturation)
    vv_above = vv.gte(20.0).rename("vv_above_20")
    # Pixel count where VH >= 20 dB (saturation)
    vh_above = vh.gte(20.0).rename("vh_above_20")
    
    combined = vv_below.addBands(vh_below).addBands(vv_above).addBands(vh_above)
    
    counts = combined.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=aoi,
        scale=20,
        maxPixels=1e9,
        tileScale=4
    )
    
    return ee.Feature(None, counts).set({
        "scene_id": img.id(),
        "date": img.date().format("YYYY-MM-dd"),
        "year": img.date().get("year"),
        "month": img.date().get("month"),
        "track": img.get("relativeOrbitNumber_start")
    })

# Process in yearly batches to prevent GEE memory limits
years = list(range(2019, 2026))
all_features = []

for yr in years:
    sub_col = col.filter(ee.Filter.calendarRange(yr, yr, "year"))
    print(f"Auditing year {yr} ({sub_col.size().getInfo()} scenes)...")
    reduced = sub_col.map(count_noise_pixels)
    feats = reduced.getInfo()["features"]
    all_features.extend(feats)

records = []
for f in all_features:
    p = f["properties"]
    records.append({
        "scene_id": p.get("scene_id"),
        "date": p.get("date"),
        "year": p.get("year"),
        "month": p.get("month"),
        "track": p.get("track"),
        "vv_below_35": p.get("vv_below_35", 0),
        "vh_below_35": p.get("vh_below_35", 0),
        "vv_above_20": p.get("vv_above_20", 0),
        "vh_above_20": p.get("vh_above_20", 0),
    })

df = pd.DataFrame(records)
out_csv = PROJECT_ROOT / "outputs" / "tables" / "sentinel1_noise_pixel_audit.csv"
df.to_csv(out_csv, index=False)
print(f"Saved audit table to {out_csv}")

# Summary by band
print("\n=== TOTAL PIXELS REMOVED BY NOISE THRESHOLDS (Scale 20m) ===")
print(f"Total VV pixels <= -35 dB: {df['vv_below_35'].sum():,}")
print(f"Total VH pixels <= -35 dB: {df['vh_below_35'].sum():,}")
print(f"Total VV pixels >= +20 dB: {df['vv_above_20'].sum():,}")
print(f"Total VH pixels >= +20 dB: {df['vh_above_20'].sum():,}")

# Monthly breakdown of VH pixels <= -35 dB
monthly_vh = df.groupby("month")["vh_below_35"].agg(["count", "sum", "mean", "max"])
monthly_vv = df.groupby("month")["vv_below_35"].agg(["sum", "max"])
print("\n=== MONTHLY BREAKDOWN OF PIXELS <= -35 dB ===")
print("Month | VV <= -35 dB Total | VH <= -35 dB Total | VH Mean/Scene | VH Max/Scene")
for m in range(1, 13):
    vv_tot = int(monthly_vv.loc[m, "sum"]) if m in monthly_vv.index else 0
    vh_tot = int(monthly_vh.loc[m, "sum"]) if m in monthly_vh.index else 0
    vh_mean = monthly_vh.loc[m, "mean"] if m in monthly_vh.index else 0
    vh_max = int(monthly_vh.loc[m, "max"]) if m in monthly_vh.index else 0
    print(f"  {m:2d}  | {vv_tot:18,d} | {vh_tot:18,d} | {vh_mean:13.1f} | {vh_max:12,d}")
