"""
Landscape Strata Mask Extraction & Pure Pixel Auditing
=====================================================
Part of Phase 2 / Task 1.2: Landscape Zonal Stratification.

Dataset & Provenance:
---------------------
- Dataset: ESA WorldCover 10 m v100 (Epoch: 2020)
  Asset ID: 'ESA/WorldCover/v100/2020'
  Spatial Resolution: 10 meters
  Producer: European Space Agency (ESA) & Consortium

Scientific Scope & Limitations:
-------------------------------
1. Crop Type Heterogeneity:
   ESA WorldCover Class 40 represents generalized 'Cropland'. It aggregates both
   flooded paddy rice (Ahu, Sali, Boro rice seasons) and non-paddy agricultural crops
   (jute, mustard, pulses, winter vegetables) without discrimination.
2. Single-Epoch Snapshot:
   The map is a static single-epoch snapshot representing the 2020 baseline. It does
   not account for interannual crop rotations, seasonal flood deposition, or riverine
   sandbar (chapori) morphological evolution across the dynamic Brahmaputra floodplain (2019-2025).
3. Purity Criterion on Sentinel-1 20 m Grid:
   Sentinel-1 IW mode has a native spatial resolution / grid spacing of ~20 m.
   Each 20 m cell encompasses a 2x2 window of 10 m WorldCover pixels.
   To eliminate mixed-pixel spectral contamination along field boundaries, roads,
   and riverbanks, each 20 m cell must contain >= 80% pure 10 m pixels of a target stratum
   (i.e., at least 4 of 4 or >= 80% coverage) to be retained in that stratum.
   Cells with < 80% purity are classified as mixed boundary pixels and excluded.
"""

import sys
import json
from pathlib import Path
import ee
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def initialize_earth_engine(project_id: str = "satellite-earth-observation"):
    try:
        ee.Initialize(project=project_id)
        print(f"[OK] Earth Engine initialized with project: '{project_id}'")
    except Exception as e:
        print(f"[ERROR] Earth Engine initialization failed: {e}")
        sys.exit(1)


def load_nagaon_boundary(geojson_path: str = "data/boundaries/nagaon_district.geojson") -> ee.Geometry:
    path = Path(geojson_path)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    if not path.exists():
        raise FileNotFoundError(f"Boundary file not found at: {path.resolve()}")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    geom = ee.Geometry(data["features"][0]["geometry"])
    print(f"[OK] Loaded Nagaon boundary ({len(data['features'][0]['geometry']['coordinates'][0])} vertices)")
    return geom


def build_strata_masks(aoi: ee.Geometry):
    """
    Builds pure strata masks on the 20 m grid from ESA WorldCover 10 m (2020 epoch).
    """
    print("\nLoading ESA WorldCover 10m (v100, 2020 Epoch)...")
    wc = ee.ImageCollection("ESA/WorldCover/v100").first().select("Map")
    
    # Raw 10m Class Histogram
    print("Computing raw 10m WorldCover class distribution over Nagaon...")
    classes_10m = (
        wc.reduceRegion(
            reducer=ee.Reducer.frequencyHistogram(),
            geometry=aoi,
            scale=10,
            maxPixels=1e9,
            tileScale=4
        )
        .get("Map")
        .getInfo()
    )
    
    class_names = {
        10: "Tree cover",
        20: "Shrubland",
        30: "Grassland",
        40: "Cropland",
        50: "Built-up",
        60: "Bare / sparse vegetation",
        70: "Snow and ice",
        80: "Permanent water bodies",
        90: "Herbaceous wetland",
        95: "Mangroves",
        100: "Moss and lichen"
    }
    
    total_10m_pixels = sum(classes_10m.values())
    raw_class_records = []
    print("\nESA WorldCover 2020 Raw 10 m Class Census:")
    print(f"{'Class ID':<10} | {'Class Description':<25} | {'10m Pixels':<12} | {'Area (km2)':<12} | {'District %'}")
    print("-" * 75)
    for k, count in sorted(classes_10m.items(), key=lambda x: int(float(x[0]))):
        cid = int(float(k))
        cname = class_names.get(cid, "Unknown")
        km2 = (count * 100.0) / 1e6
        pct = (count / total_10m_pixels) * 100.0
        print(f"{cid:<10d} | {cname:<25} | {int(count):<12,d} | {km2:<12.2f} | {pct:5.2f}%")
        raw_class_records.append({
            "class_id": cid,
            "class_description": cname,
            "pixels_10m": int(count),
            "area_km2": km2,
            "pct_district": pct
        })
        
    df_raw = pd.DataFrame(raw_class_records)
    out_raw = PROJECT_ROOT / "outputs" / "tables" / "worldcover_raw_classes_10m.csv"
    out_raw.parent.mkdir(parents=True, exist_ok=True)
    df_raw.to_csv(out_raw, index=False)
    print(f"[OK] Saved raw 10m class census to: {out_raw}")
    
    # -------------------------------------------------------------
    # 20 m Pure Strata Mask Formulation (>= 80% Pure 10 m Pixels)
    # -------------------------------------------------------------
    # Target Strata Groupings:
    # 1. Cropland (Class 40): Paddy and non-paddy crops
    # 2. Tree cover (Class 10): Forest and dense orchards
    # 3. Built-up (Class 50): Urban, roads, villages
    # 4. Water / Wetland (Classes 80 & 90): River channels, beels, wetlands
    # 5. Other (Classes 20, 30, 60): Shrubland, grassland, bare sandbars (chaporis)
    strata_definitions = {
        "cropland": wc.eq(40),
        "tree_cover": wc.eq(10),
        "built_up": wc.eq(50),
        "water_wetland": wc.eq(80).Or(wc.eq(90)),
        "other": wc.eq(20).Or(wc.eq(30)).Or(wc.eq(60))
    }
    
    tot_20m_district = (
        ee.Image.constant(1)
        .reduceRegion(ee.Reducer.count(), aoi, scale=20, maxPixels=1e9)
        .get("constant")
        .getInfo()
    )
    
    print("\nComputing surviving pure 20 m grid cells (>= 80% purity)...")
    strata_summary_records = []
    
    for name, img10m in strata_definitions.items():
        frac_20m = img10m.reduceResolution(
            reducer=ee.Reducer.mean(),
            maxPixels=16
        ).reproject(crs="EPSG:4326", scale=20)
        
        pure_20m_mask = frac_20m.gte(0.80)
        surviving_count = (
            pure_20m_mask.reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=aoi,
                scale=20,
                maxPixels=1e9
            )
            .get("Map")
            .getInfo()
        )
        count_int = int(surviving_count) if surviving_count is not None else 0
        km2_20m = count_int * 400.0 / 1e6
        pct_20m = (count_int / tot_20m_district) * 100.0
        
        strata_summary_records.append({
            "stratum": name,
            "source_classes": "40" if name == "cropland" else ("10" if name == "tree_cover" else ("50" if name == "built_up" else ("80,90" if name == "water_wetland" else "20,30,60"))),
            "pure_pixels_20m": count_int,
            "area_km2": km2_20m,
            "pct_district": pct_20m,
            "purity_threshold": ">=80%"
        })
        
    df_strata = pd.DataFrame(strata_summary_records)
    total_pure = df_strata["pure_pixels_20m"].sum()
    mixed_count = tot_20m_district - total_pure
    mixed_km2 = mixed_count * 400.0 / 1e6
    mixed_pct = (mixed_count / tot_20m_district) * 100.0
    
    print("\n" + "=" * 80)
    print("SURVIVING 20 M PURE STRATA AUDIT (>= 80% PURE 10 M PIXELS):")
    print("=" * 80)
    print(f"{'Stratum':<15} | {'Classes':<10} | {'20m Pixels':<12} | {'Area (km2)':<12} | {'District %'}")
    print("-" * 80)
    for _, r in df_strata.iterrows():
        print(f"{r['stratum']:<15} | {r['source_classes']:<10} | {r['pure_pixels_20m']:<12,d} | {r['area_km2']:<12.2f} | {r['pct_district']:5.2f}%")
    print("-" * 80)
    print(f"{'Total Pure':<15} | {'-':<10} | {total_pure:<12,d} | {total_pure*400/1e6:<12.2f} | {total_pure/tot_20m_district*100:5.2f}%")
    print(f"{'Mixed Boundary':<15} | {'<80%':<10} | {mixed_count:<12,d} | {mixed_km2:<12.2f} | {mixed_pct:5.2f}%")
    print(f"{'Total District':<15} | {'-':<10} | {tot_20m_district:<12,d} | {tot_20m_district*400/1e6:<12.2f} | 100.00%")
    print("=" * 80)
    
    # Save strata summary table
    out_strata = PROJECT_ROOT / "outputs" / "tables" / "landscape_strata_summary.csv"
    df_strata.to_csv(out_strata, index=False)
    print(f"[OK] Saved landscape strata summary to: {out_strata}")
    return df_strata


def main():
    print("=" * 80)
    print("ESA WORLDCOVER LANDSCAPE ZONAL STRATA EXTRACTION (NAGAON DISTRICT)")
    print("=" * 80)
    initialize_earth_engine("satellite-earth-observation")
    aoi = load_nagaon_boundary("data/boundaries/nagaon_district.geojson")
    build_strata_masks(aoi)
    print("\n[OK] Strata mask extraction completed successfully.")


if __name__ == "__main__":
    main()
