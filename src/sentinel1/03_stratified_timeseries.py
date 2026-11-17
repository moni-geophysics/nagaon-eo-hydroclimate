"""
Sentinel-1 Multi-Temporal Backscatter Stratification by Landscape Class (2019-2025)
====================================================================================
Part of Phase 2 / Task 1.2: Landscape Zonal Backscatter Stratification.

Scientific Scope & Provenance:
------------------------------
- Landscape Zonation: ESA WorldCover 10 m (v100, 2020 Epoch).
- Strata Categories:
    1. cropland      : Agricultural cropland (paddy and non-paddy crops)
    2. tree_cover    : Natural forest and dense tree plantations
    3. built_up      : Settlements, infrastructure, and urban footprints
    4. water_wetland : Open water bodies (Brahmaputra, Kolong, beels) & wetlands
    5. other         : Shrubland, grassland, bare sandbars (chaporis)
- Spatial Purity Threshold:
    Only 20 m cells containing >= 80% pure 10 m pixels of a target stratum are retained.
    Mixed boundary pixels (< 80% purity) are excluded.
- Radiometric Rigor:
    Spatial aggregation is performed in the linear power domain (10^(dB/10)) using
    the exact same noise floor mask (> -35 dB and < +20 dB for both VV and VH) as 01.
    Regional stratum means are reconverted to physical decibels (10 * log10(mean_linear)).
- Sample Integrity:
    Operates strictly on the 615 validated scenes where use_for_analysis == True.
    If a stratum contains fewer than 1,000 valid pixels in a scene's footprint,
    it is documented as having insufficient spatial representation and set to NaN.

Output:
-------
outputs/tables/sentinel1_stratified_timeseries.csv
"""

import sys
import json
import math
from pathlib import Path
import ee
import pandas as pd
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def initialize_earth_engine(project_id: str = "satellite-earth-observation"):
    try:
        ee.Initialize(project=project_id)
        print(f"[OK] Earth Engine initialized successfully with project: '{project_id}'")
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


def build_pure_strata_masks(aoi: ee.Geometry):
    """
    Builds the 5 pure strata masks (>= 80% pure 10m pixels per 20m cell).
    """
    print("\nPreparing ESA WorldCover 2020 20m pure strata masks...")
    wc = ee.ImageCollection("ESA/WorldCover/v100").first().select("Map")
    
    strata_defs = {
        "cropland": wc.eq(40),
        "tree_cover": wc.eq(10),
        "built_up": wc.eq(50),
        "water_wetland": wc.eq(80).Or(wc.eq(90)),
        "other": wc.eq(20).Or(wc.eq(30)).Or(wc.eq(60))
    }
    
    masks = {}
    for name, img10m in strata_defs.items():
        frac = img10m.reduceResolution(
            reducer=ee.Reducer.mean(),
            maxPixels=16
        ).reproject(crs="EPSG:4326", scale=20)
        masks[name] = frac.gte(0.80)
        
    print("[OK] All 5 strata masks successfully constructed on 20 m grid.")
    return masks


def process_stratified_scene(image: ee.Image, aoi: ee.Geometry, strata_masks: dict, scale: int = 20) -> ee.Feature:
    """
    Calculates linear-domain mean, standard deviation, and pixel count for all 5 strata
    in a single server-side reduceRegion execution.
    """
    vv_db = image.select("VV")
    vh_db = image.select("VH")
    
    # Same joint noise floor mask as 01_process_sar_collection.py
    valid_mask = (
        vv_db.gt(-35.0)
        .And(vv_db.lt(20.0))
        .And(vh_db.gt(-35.0))
        .And(vh_db.lt(20.0))
    )
    
    vv_lin = ee.Image(10.0).pow(vv_db.divide(10.0)).updateMask(valid_mask)
    vh_lin = ee.Image(10.0).pow(vh_db.divide(10.0)).updateMask(valid_mask)
    
    # Assemble multi-stratum multi-band image
    bands = []
    for name, s_mask in strata_masks.items():
        bands.append(vv_lin.updateMask(s_mask).rename(f"{name}_vv_lin"))
        bands.append(vh_lin.updateMask(s_mask).rename(f"{name}_vh_lin"))
        
    combined = bands[0]
    for b in bands[1:]:
        combined = combined.addBands(b)
        
    reducers = (
        ee.Reducer.mean()
        .combine(ee.Reducer.stdDev(), "", True)
        .combine(ee.Reducer.count(), "", True)
    )
    
    stats = combined.reduceRegion(
        reducer=reducers,
        geometry=aoi,
        scale=scale,
        maxPixels=1e9,
        tileScale=4
    )
    
    return ee.Feature(None, stats).set({
        "scene_id": image.id(),
        "timestamp_ms": image.get("system:time_start")
    })


def main():
    print("=" * 80)
    print("SENTINEL-1 STRATIFIED SAR BACKSCATTER TIME SERIES PROCESSING (2019-2025)")
    print("Study Area: Nagaon District, Assam (2019-2025)")
    print("Stratification: ESA WorldCover 2020 Pure Strata (>= 80% Purity at 20 m)")
    print("=" * 80)
    
    initialize_earth_engine("satellite-earth-observation")
    aoi = load_nagaon_boundary("data/boundaries/nagaon_district.geojson")
    strata_masks = build_pure_strata_masks(aoi)
    
    # Load validated Sentinel-1 time series to get the exact use_for_analysis scenes
    s1_table_path = PROJECT_ROOT / "outputs" / "tables" / "sentinel1_backscatter_timeseries.csv"
    if not s1_table_path.exists():
        raise FileNotFoundError(f"Input table not found: {s1_table_path}")
        
    df_s1 = pd.read_csv(s1_table_path)
    # Strictly filter to use_for_analysis == True
    df_usable = df_s1[df_s1["use_for_analysis"] == True].copy()
    print(f"\n[OK] Loaded {len(df_usable)} usable scenes (use_for_analysis == True).")
    
    # Group usable scenes by track
    track_configs = [
        {"name": "ASCENDING_41",  "pass": "ASCENDING",  "orbit": 41,  "expected": 213},
        {"name": "ASCENDING_143", "pass": "ASCENDING",  "orbit": 143, "expected": 211},
        {"name": "DESCENDING_77", "pass": "DESCENDING", "orbit": 77,  "expected": 191},
    ]
    
    strata_names = ["cropland", "tree_cover", "built_up", "water_wetland", "other"]
    min_pixels_threshold = 1000  # Minimum pixels required for statistical validity
    
    all_stratified_records = []
    
    for cfg in track_configs:
        trk_name = cfg["name"]
        sub_df = df_usable[df_usable["track_group"] == trk_name].sort_values("datetime_utc")
        print(f"\n=======================================================")
        print(f"PROCESSING TRACK: {trk_name} ({len(sub_df)} usable scenes)")
        print(f"=======================================================")
        
        years = sorted(sub_df["year"].unique())
        for yr in years:
            yr_scenes = sub_df[sub_df["year"] == yr]
            scene_ids = yr_scenes["scene_id"].tolist()
            if not scene_ids:
                continue
                
            print(f"  [{yr}] Reducing {len(scene_ids):2d} scenes across 5 strata...", end="", flush=True)
            
            # Load images directly using an ImageCollection filter
            col = (
                ee.ImageCollection("COPERNICUS/S1_GRD")
                .filter(ee.Filter.inList("system:index", [s.split("/")[-1] for s in scene_ids]))
            )
            
            # Map reduction
            reduced_fc = col.map(lambda img: process_stratified_scene(img, aoi, strata_masks, scale=20))
            features = reduced_fc.getInfo()["features"]
            print(f" Done ({len(features)} records).")
            
            # Parse features
            feat_dict = {f["properties"]["scene_id"]: f["properties"] for f in features}
            
            for _, s_row in yr_scenes.iterrows():
                sid = s_row["scene_id"]
                props = feat_dict.get(sid, {})
                
                for s_name in strata_names:
                    v_lin = props.get(f"{s_name}_vv_lin_mean")
                    h_lin = props.get(f"{s_name}_vh_lin_mean")
                    v_std_lin = props.get(f"{s_name}_vv_lin_stdDev")
                    h_std_lin = props.get(f"{s_name}_vh_lin_stdDev")
                    valid_px = props.get(f"{s_name}_vv_lin_count", 0)
                    valid_px_int = int(valid_px) if valid_px is not None else 0
                    
                    # Statistical sufficiency check:
                    # If valid pixels < 1000, mark as insufficient and set to NaN
                    if valid_px_int < min_pixels_threshold or v_lin is None or v_lin <= 0:
                        vv_db = np.nan
                        vh_db = np.nan
                        vh_vv_db = np.nan
                    else:
                        vv_db = 10.0 * math.log10(v_lin)
                        if h_lin is not None and h_lin > 0:
                            vh_db = 10.0 * math.log10(h_lin)
                            vh_vv_db = vh_db - vv_db
                        else:
                            vh_db = np.nan
                            vh_vv_db = np.nan
                            
                    all_stratified_records.append({
                        "scene_id": sid,
                        "date": s_row["date"],
                        "datetime_utc": s_row["datetime_utc"],
                        "year": int(s_row["year"]),
                        "pass": s_row["pass"],
                        "relative_orbit": int(s_row["relative_orbit"]),
                        "track_group": s_row["track_group"],
                        "track_footprint": s_row["track_footprint"],
                        "stratum": s_name,
                        "is_exploratory": bool(s_name in ["built_up", "other"]),
                        "vv_db": vv_db,
                        "vh_db": vh_db,
                        "vh_vv_db": vh_vv_db,
                        "vv_lin": v_lin if v_lin is not None and valid_px_int >= min_pixels_threshold else np.nan,
                        "vh_lin": h_lin if h_lin is not None and valid_px_int >= min_pixels_threshold else np.nan,
                        "vv_std_lin": v_std_lin if valid_px_int >= min_pixels_threshold else np.nan,
                        "vh_std_lin": h_std_lin if valid_px_int >= min_pixels_threshold else np.nan,
                        "valid_pixels": valid_px_int
                    })

    df_strat = pd.DataFrame(all_stratified_records)
    df_strat.sort_values(by=["track_group", "stratum", "datetime_utc"], inplace=True)
    df_strat.reset_index(drop=True, inplace=True)
    
    # Save output table
    out_csv = PROJECT_ROOT / "outputs" / "tables" / "sentinel1_stratified_timeseries.csv"
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    df_strat.to_csv(out_csv, index=False)
    print(f"\n[OK] Saved stratified backscatter time series ({len(df_strat)} rows) to: {out_csv}")
    
    # Summary of stratified metrics
    print("\n" + "=" * 80)
    print("STRATIFIED BACKSCATTER TIME SERIES SUMMARY:")
    print("=" * 80)
    summary = df_strat.groupby(["track_group", "stratum"]).agg(
        n_scenes=("scene_id", "count"),
        mean_pixels=("valid_pixels", "mean"),
        vv_mean=("vv_db", "mean"),
        vh_mean=("vh_db", "mean"),
        vh_vv_mean=("vh_vv_db", "mean")
    )
    print(summary.to_string())
    print("\n[OK] Stratified extraction complete.")


if __name__ == "__main__":
    main()
