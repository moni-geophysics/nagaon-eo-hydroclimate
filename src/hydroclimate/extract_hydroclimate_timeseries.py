"""
Hydroclimatic Time Series Extraction: CHIRPS Rainfall & ERA5-Land Soil Water
=============================================================================
Part of Phase 2 / Task 1.3: Hydroclimatic Data Integration.

Datasets & Provenance:
---------------------
1. Daily Precipitation:
   - Asset: 'UCSB-CHG/CHIRPS/DAILY' (Climate Hazards Center InfraRed Precipitation with Station data)
   - Spatial Resolution: 0.05° (~5.5 km)
   - Variable: 'precipitation' (mm/day)
   - Temporal Span: 2018-12-15 to 2025-12-31 (providing antecedent rainfall for 2019)

2. Volumetric Soil Water (Reanalysis):
   - Asset: 'ECMWF/ERA5_LAND/DAILY_AGGR'
   - Native Spatial Resolution: 0.1° (~9 km)
   - Variables:
     * 'volumetric_soil_water_layer_1' (0 - 7 cm depth, m3/m3)
     * 'volumetric_soil_water_layer_2' (7 - 28 cm depth, m3/m3)
   - IMPORTANT SCIENTIFIC SCOPE & RESOLUTION NOTICE:
     ERA5-Land is a numerical land-surface model simulation forced by atmospheric reanalysis.
     Given its ~9 km native grid spacing, the entire Nagaon District (2,591.55 km2) is covered
     by only approximately 30 to 35 reanalysis grid cells. It represents regional-scale
     modeled soil hydrology rather than fine-scale parcel-level soil moisture observations.

Outputs:
--------
- outputs/tables/chirps_daily_rainfall_2019_2025.csv
- outputs/tables/era5_land_daily_soil_water_2019_2025.csv
- outputs/tables/sentinel1_hydroclimate_matchup.csv (matched to S1 use_for_analysis acquisitions)
"""

import sys
import json
from pathlib import Path
import ee
import pandas as pd
import numpy as np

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


def extract_chirps_daily(aoi: ee.Geometry, start_date: str = "2018-12-15", end_date: str = "2026-01-01") -> pd.DataFrame:
    """
    Extracts daily spatial mean CHIRPS precipitation over Nagaon district.
    """
    print(f"\n--- Extracting CHIRPS Daily Rainfall ({start_date} to {end_date}) ---")
    chirps = (
        ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY")
        .filterBounds(aoi)
        .filterDate(start_date, end_date)
        .select("precipitation")
    )
    
    total_scenes = chirps.size().getInfo()
    print(f"Total CHIRPS daily scenes to process: {total_scenes}")
    
    def reduce_chirps(img):
        val = img.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=aoi,
            scale=5566,
            maxPixels=1e9
        ).get("precipitation")
        return ee.Feature(None, {
            "date": img.date().format("YYYY-MM-dd"),
            "precipitation_mm": val
        })

    # Process in annual chunks to ensure robust memory management
    years = list(range(2018, 2026))
    all_records = []
    
    for yr in years:
        y_start = f"{yr}-01-01" if yr > 2018 else "2018-12-15"
        y_end = f"{yr+1}-01-01"
        sub_col = chirps.filterDate(y_start, y_end)
        n_days = sub_col.size().getInfo()
        if n_days == 0:
            continue
        print(f"  [{yr}] Reducing {n_days:3d} daily rainfall fields...", end="", flush=True)
        fc = sub_col.map(reduce_chirps)
        feats = fc.getInfo()["features"]
        for f in feats:
            p = f["properties"]
            all_records.append({
                "date": p["date"],
                "rainfall_mm": p.get("precipitation_mm", 0.0)
            })
        print(f" Done ({len(feats)} days).")
        
    df_chirps = pd.DataFrame(all_records).drop_duplicates(subset=["date"]).sort_values("date").reset_index(drop=True)
    out_csv = PROJECT_ROOT / "outputs" / "tables" / "chirps_daily_rainfall_2019_2025.csv"
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    df_chirps.to_csv(out_csv, index=False)
    print(f"[OK] Saved daily CHIRPS table ({len(df_chirps)} days) to: {out_csv}")
    return df_chirps


def extract_era5_land_daily(aoi: ee.Geometry, start_date: str = "2019-01-01", end_date: str = "2026-01-01") -> pd.DataFrame:
    """
    Extracts daily district-mean ERA5-Land volumetric soil water layers 1 and 2.
    """
    print(f"\n--- Extracting ERA5-Land Daily Soil Water ({start_date} to {end_date}) ---")
    print("NOTE: ERA5-Land is a ~9 km reanalysis model product. Nagaon District contains ~30-35 model cells.")
    
    era5 = (
        ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR")
        .filterBounds(aoi)
        .filterDate(start_date, end_date)
        .select(["volumetric_soil_water_layer_1", "volumetric_soil_water_layer_2"])
    )
    
    total_scenes = era5.size().getInfo()
    print(f"Total ERA5-Land daily scenes to process: {total_scenes}")
    
    def reduce_era5(img):
        stats = img.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=aoi,
            scale=11132,
            maxPixels=1e9
        )
        return ee.Feature(None, {
            "date": img.date().format("YYYY-MM-dd"),
            "swvl1": stats.get("volumetric_soil_water_layer_1"),
            "swvl2": stats.get("volumetric_soil_water_layer_2")
        })

    years = list(range(2019, 2026))
    all_records = []
    
    for yr in years:
        y_start = f"{yr}-01-01"
        y_end = f"{yr+1}-01-01"
        sub_col = era5.filterDate(y_start, y_end)
        n_days = sub_col.size().getInfo()
        if n_days == 0:
            continue
        print(f"  [{yr}] Reducing {n_days:3d} daily soil water fields...", end="", flush=True)
        fc = sub_col.map(reduce_era5)
        feats = fc.getInfo()["features"]
        for f in feats:
            p = f["properties"]
            all_records.append({
                "date": p["date"],
                "soil_water_layer_1_m3m3": p.get("swvl1"),
                "soil_water_layer_2_m3m3": p.get("swvl2")
            })
        print(f" Done ({len(feats)} days).")
        
    df_era5 = pd.DataFrame(all_records).drop_duplicates(subset=["date"]).sort_values("date").reset_index(drop=True)
    out_csv = PROJECT_ROOT / "outputs" / "tables" / "era5_land_daily_soil_water_2019_2025.csv"
    df_era5.to_csv(out_csv, index=False)
    print(f"[OK] Saved daily ERA5-Land soil water table ({len(df_era5)} days) to: {out_csv}")
    return df_era5


def compute_sentinel1_hydroclimate_matchup(df_chirps: pd.DataFrame, df_era5: pd.DataFrame) -> pd.DataFrame:
    """
    Computes antecedent precipitation totals (3, 7, and 12 days before) and
    matches soil moisture for each Sentinel-1 acquisition in use_for_analysis.
    """
    print("\n--- Generating Sentinel-1 Hydroclimatic Matchup Table ---")
    s1_csv = PROJECT_ROOT / "outputs" / "tables" / "sentinel1_backscatter_timeseries.csv"
    if not s1_csv.exists():
        raise FileNotFoundError(f"Sentinel-1 time series table not found: {s1_csv}")
        
    df_s1 = pd.read_csv(s1_csv)
    # Strictly filter to usable analysis subset
    df_s1_use = df_s1[df_s1["use_for_analysis"] == True].copy()
    print(f"Total usable Sentinel-1 acquisitions to match: {len(df_s1_use)}")
    
    # Prepare date lookup index for CHIRPS
    df_chirps_idx = df_chirps.set_index("date")["rainfall_mm"].to_dict()
    df_era5_idx = df_era5.set_index("date")[["soil_water_layer_1_m3m3", "soil_water_layer_2_m3m3"]].to_dict("index")
    
    matchup_records = []
    for _, row in df_s1_use.iterrows():
        acq_date = row["date"]
        acq_dt = pd.to_datetime(acq_date)
        
        # Antecedent windows (days before acquisition: [t-k, t-1])
        # 3 days: t-3, t-2, t-1
        dates_3d = [(acq_dt - pd.Timedelta(days=d)).strftime("%Y-%m-%d") for d in range(1, 4)]
        rain_3d = sum(df_chirps_idx.get(d, 0.0) for d in dates_3d)
        
        # 7 days: t-7 to t-1
        dates_7d = [(acq_dt - pd.Timedelta(days=d)).strftime("%Y-%m-%d") for d in range(1, 8)]
        rain_7d = sum(df_chirps_idx.get(d, 0.0) for d in dates_7d)
        
        # 12 days: t-12 to t-1 (matching Sentinel-1 orbital cycle)
        dates_12d = [(acq_dt - pd.Timedelta(days=d)).strftime("%Y-%m-%d") for d in range(1, 13)]
        rain_12d = sum(df_chirps_idx.get(d, 0.0) for d in dates_12d)
        
        # Same-day rainfall
        rain_same_day = df_chirps_idx.get(acq_date, np.nan)
        
        # Soil water on acquisition date
        era_vals = df_era5_idx.get(acq_date, {})
        swvl1 = era_vals.get("soil_water_layer_1_m3m3", np.nan)
        swvl2 = era_vals.get("soil_water_layer_2_m3m3", np.nan)
        
        matchup_records.append({
            "scene_id": row["scene_id"],
            "date": acq_date,
            "datetime_utc": row["datetime_utc"],
            "track_group": row["track_group"],
            "pass": row["pass"],
            "relative_orbit": row["relative_orbit"],
            "track_footprint": row["track_footprint"],
            "vv_db": row["vv_db"],
            "vh_db": row["vh_db"],
            "vh_vv_db": row["vh_vv_db"],
            "mean_incidence_deg": row["mean_incidence_deg"],
            "same_day_rainfall_mm": rain_same_day,
            "antecedent_rainfall_3d_mm": rain_3d,
            "antecedent_rainfall_7d_mm": rain_7d,
            "antecedent_rainfall_12d_mm": rain_12d,
            "soil_water_layer_1_m3m3": swvl1,
            "soil_water_layer_2_m3m3": swvl2
        })
        
    df_match = pd.DataFrame(matchup_records)
    out_match = PROJECT_ROOT / "outputs" / "tables" / "sentinel1_hydroclimate_matchup.csv"
    df_match.to_csv(out_match, index=False)
    print(f"[OK] Saved Sentinel-1 hydroclimate matchup table ({len(df_match)} rows) to: {out_match}")
    return df_match


def main():
    print("=" * 80)
    print("HYDROCLIMATIC TIME SERIES EXTRACTION (CHIRPS & ERA5-LAND)")
    print("Study Area: Nagaon District, Assam (2019-2025)")
    print("=" * 80)
    initialize_earth_engine("satellite-earth-observation")
    aoi = load_nagaon_boundary("data/boundaries/nagaon_district.geojson")
    
    df_chirps = extract_chirps_daily(aoi)
    df_era5 = extract_era5_land_daily(aoi)
    compute_sentinel1_hydroclimate_matchup(df_chirps, df_era5)
    print("\n[OK] Hydroclimatic extraction complete.")


if __name__ == "__main__":
    main()
