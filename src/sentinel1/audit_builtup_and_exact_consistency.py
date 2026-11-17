"""
Verification Pass: Built-up Stratum & Exact Pure-Pixel Linear Consistency
=========================================================================
1. Item 2: Audit Track 143 Built-up Stratum:
   - Compare T143 built-up against T41 and T77 in the identical overlapping area.
2. Item 3: Exact Linear Consistency Check:
   - Perform a single reduction over all 5 pure strata combined (Omega_pure).
   - Compare directly against the pixel-weighted combination of the 5 separate strata
     from outputs/tables/sentinel1_stratified_timeseries.csv.
   - Run across 10 representative scenes spanning different years and tracks.
"""

from pathlib import Path
import json
import math
import ee
import pandas as pd
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def get_pure_strata(aoi: ee.Geometry):
    """Reconstructs the 5 pure strata masks on the 20 m S1 grid."""
    wc = ee.Image("ESA/WorldCover/v100/2020").select("Map").clip(aoi)

    classes = {
        "cropland": wc.eq(40),
        "tree_cover": wc.eq(10),
        "built_up": wc.eq(50),
        "water_wetland": wc.eq(80).Or(wc.eq(90)),
        "other": wc.eq(20).Or(wc.eq(30)).Or(wc.eq(60)),
    }

    strata_masks = {}
    combined_pure_mask = ee.Image.constant(0)

    for name, mask_10m in classes.items():
        purity_20m = (
            mask_10m.reproject(crs="EPSG:4326", scale=10)
            .reduceResolution(reducer=ee.Reducer.mean(), maxPixels=64)
            .reproject(crs="EPSG:4326", scale=20)
        )
        pure_mask = purity_20m.gte(0.80)
        strata_masks[name] = pure_mask
        combined_pure_mask = combined_pure_mask.Or(pure_mask)

    return strata_masks, combined_pure_mask


def run_verification():
    ee.Initialize(project="satellite-earth-observation")

    boundary_path = PROJECT_ROOT / "data" / "boundaries" / "nagaon_district.geojson"
    with open(boundary_path, "r", encoding="utf-8") as f:
        gj = json.load(f)
    geom = gj["features"][0]["geometry"] if "features" in gj else gj["geometry"]
    aoi = ee.Geometry(geom)

    strata_masks, combined_pure_mask = get_pure_strata(aoi)

    # -------------------------------------------------------------------------
    # PART 1: ITEM 2 - BUILT-UP AUDIT IN OVERLAPPING REGION
    # -------------------------------------------------------------------------
    print("=" * 75)
    print("ITEM 2: AUDITING T143 BUILT-UP & OVERLAPPING FOOTPRINT COMPARISON")
    print("=" * 75)

    # Load S1 collection
    s1_col = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(aoi)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
    )

    s1_143_sample = s1_col.filter(ee.Filter.eq("relativeOrbitNumber_start", 143)).first()
    geom_143 = s1_143_sample.geometry()
    overlap_aoi = geom_143.intersection(aoi, ee.ErrorMargin(1))

    test_scenes = [
        ("ASCENDING_143", 143, "2020-01-05"),
        ("ASCENDING_143", 143, "2021-01-11"),
        ("ASCENDING_41", 41, "2020-01-10"),
        ("ASCENDING_41", 41, "2021-01-16"),
        ("DESCENDING_77", 77, "2020-01-12"),
        ("DESCENDING_77", 77, "2021-01-18"),
    ]

    built_up_mask = strata_masks["built_up"]
    records_builtup = []

    for trk_name, r_orbit, dt_str in test_scenes:
        img = (
            s1_col.filter(ee.Filter.eq("relativeOrbitNumber_start", r_orbit))
            .filterDate(dt_str, ee.Date(dt_str).advance(2, "day"))
            .first()
        )
        if img is None:
            continue

        scene_id = img.id().getInfo()
        vv_db = img.select("VV")
        vh_db = img.select("VH")
        angle = img.select("angle")
        valid_mask = (
            vv_db.gt(-35.0)
            .And(vv_db.lt(20.0))
            .And(vh_db.gt(-35.0))
            .And(vh_db.lt(20.0))
        )
        vv_lin = ee.Image(10.0).pow(vv_db.divide(10.0)).updateMask(valid_mask).rename("vv_lin")
        vh_lin = ee.Image(10.0).pow(vh_db.divide(10.0)).updateMask(valid_mask).rename("vh_lin")
        angle_masked = angle.updateMask(valid_mask).rename("angle")
        combined = vv_lin.addBands(vh_lin).addBands(angle_masked)

        # 1. Reduce in Overlap Region
        masked_overlap = combined.updateMask(built_up_mask)
        res_overlap = masked_overlap.reduceRegion(
            reducer=ee.Reducer.mean().combine(ee.Reducer.count(), "", True),
            geometry=overlap_aoi,
            scale=20,
            maxPixels=1e9,
        ).getInfo()

        # 2. Reduce in Full AOI (for T41 and T77)
        res_full = masked_overlap.reduceRegion(
            reducer=ee.Reducer.mean().combine(ee.Reducer.count(), "", True),
            geometry=aoi,
            scale=20,
            maxPixels=1e9,
        ).getInfo()

        vv_overlap_db = 10.0 * math.log10(res_overlap["vv_lin_mean"]) if res_overlap.get("vv_lin_mean") else np.nan
        vh_overlap_db = 10.0 * math.log10(res_overlap["vh_lin_mean"]) if res_overlap.get("vh_lin_mean") else np.nan
        angle_overlap = res_overlap.get("angle_mean", np.nan)
        count_overlap = res_overlap.get("vv_lin_count", 0)

        vv_full_db = 10.0 * math.log10(res_full["vv_lin_mean"]) if res_full.get("vv_lin_mean") else np.nan
        vh_full_db = 10.0 * math.log10(res_full["vh_lin_mean"]) if res_full.get("vh_lin_mean") else np.nan
        angle_full = res_full.get("angle_mean", np.nan)
        count_full = res_full.get("vv_lin_count", 0)

        records_builtup.append({
            "track_group": trk_name,
            "scene_id": scene_id,
            "date": dt_str,
            "angle_overlap_deg": angle_overlap,
            "vv_overlap_db": vv_overlap_db,
            "vh_overlap_db": vh_overlap_db,
            "count_overlap": count_overlap,
            "angle_full_deg": angle_full,
            "vv_full_db": vv_full_db,
            "vh_full_db": vh_full_db,
            "count_full": count_full,
        })

    df_b = pd.DataFrame(records_builtup)
    print("\nBuilt-up Comparison in Overlapping Footprint vs Whole District:")
    cols_b = ["track_group", "date", "count_overlap", "angle_overlap_deg", "vv_overlap_db", "vh_overlap_db", "count_full", "vv_full_db", "vh_full_db"]
    print(df_b[cols_b].to_string(index=False))

    out_b = PROJECT_ROOT / "outputs" / "tables" / "builtup_overlap_audit.csv"
    df_b.to_csv(out_b, index=False)
    print(f"\n[OK] Saved built-up overlap audit to: {out_b}")

    # -------------------------------------------------------------------------
    # PART 2: ITEM 3 - EXACT PURE-PIXEL LINEAR CONSISTENCY ON 10 SCENES
    # -------------------------------------------------------------------------
    print("\n" + "=" * 75)
    print("ITEM 3: EXACT PURE-PIXEL LINEAR CONSISTENCY CHECK (10 SCENES)")
    print("=" * 75)

    strat_csv = PROJECT_ROOT / "outputs" / "tables" / "sentinel1_stratified_timeseries.csv"
    df_strat = pd.read_csv(strat_csv)

    sample_scene_ids = [
        "S1A_IW_GRDH_1SDV_20200322T115654_20200322T115719_031788_03AAC8_2C7C",
        "S1A_IW_GRDH_1SDV_20240125T115716_20240125T115741_052263_065181_F13B",
        "S1A_IW_GRDH_1SDV_20190423T234657_20190423T234718_026924_030769_F450",
        "S1A_IW_GRDH_1SDV_20251105T234704_20251105T234729_061749_07B7B4_3092",
        "S1A_IW_GRDH_1SDV_20230525T114906_20230525T114931_048690_05DB19_0C66",
        "S1A_IW_GRDH_1SDV_20250801T234715_20250801T234740_060349_07803A_C48D",
        "S1A_IW_GRDH_1SDV_20250408T114902_20250408T114927_058665_07438A_0398",
        "S1A_IW_GRDH_1SDV_20190203T114840_20190203T114905_025765_02DD6B_5741",
        "S1A_IW_GRDH_1SDV_20201211T115702_20201211T115727_035638_042B31_975F",
        "S1A_IW_GRDH_1SDV_20210722T114859_20210722T114924_038890_0496C5_FC33",
    ]

    consistency_results = []

    for sid in sample_scene_ids:
        sub_strata = df_strat[df_strat["scene_id"] == sid]
        if len(sub_strata) != 5:
            print(f"Warning: Scene {sid} does not have 5 strata (found {len(sub_strata)})")
            continue

        trk_name = sub_strata["track_group"].iloc[0]
        date_str = sub_strata["date"].iloc[0]

        # Calculate weighted linear mean across all 5 strata
        weighted_vv_lin = (sub_strata["vv_lin"] * sub_strata["valid_pixels"]).sum() / sub_strata["valid_pixels"].sum()
        weighted_vh_lin = (sub_strata["vh_lin"] * sub_strata["valid_pixels"]).sum() / sub_strata["valid_pixels"].sum()
        weighted_px = int(sub_strata["valid_pixels"].sum())
        weighted_vv_db = 10.0 * math.log10(weighted_vv_lin)
        weighted_vh_db = 10.0 * math.log10(weighted_vh_lin)

        # Single reduction over all 5 strata combined in Earth Engine
        img = ee.Image(f"COPERNICUS/S1_GRD/{sid}")
        vv_db = img.select("VV")
        vh_db = img.select("VH")
        valid_mask = (
            vv_db.gt(-35.0)
            .And(vv_db.lt(20.0))
            .And(vh_db.gt(-35.0))
            .And(vh_db.lt(20.0))
        )
        vv_lin = ee.Image(10.0).pow(vv_db.divide(10.0)).updateMask(valid_mask).rename("vv_lin")
        vh_lin = ee.Image(10.0).pow(vh_db.divide(10.0)).updateMask(valid_mask).rename("vh_lin")
        combined_img = vv_lin.addBands(vh_lin).updateMask(combined_pure_mask)

        res_single = combined_img.reduceRegion(
            reducer=ee.Reducer.mean().combine(ee.Reducer.count(), "", True),
            geometry=aoi,
            scale=20,
            maxPixels=1e9,
            tileScale=4,
        ).getInfo()

        single_vv_lin = res_single["vv_lin_mean"]
        single_vh_lin = res_single["vh_lin_mean"]
        single_px = int(res_single["vv_lin_count"])
        single_vv_db = 10.0 * math.log10(single_vv_lin)
        single_vh_db = 10.0 * math.log10(single_vh_lin)

        diff_px = single_px - weighted_px
        diff_vv_lin = abs(single_vv_lin - weighted_vv_lin)
        diff_vh_lin = abs(single_vh_lin - weighted_vh_lin)
        diff_vv_db = abs(single_vv_db - weighted_vv_db)
        diff_vh_db = abs(single_vh_db - weighted_vh_db)

        consistency_results.append({
            "track_group": trk_name,
            "date": date_str,
            "scene_id": sid,
            "single_pure_px": single_px,
            "weighted_pure_px": weighted_px,
            "diff_px": diff_px,
            "single_vv_db": single_vv_db,
            "weighted_vv_db": weighted_vv_db,
            "diff_vv_db": diff_vv_db,
            "single_vh_db": single_vh_db,
            "weighted_vh_db": weighted_vh_db,
            "diff_vh_db": diff_vh_db,
        })

    df_c = pd.DataFrame(consistency_results)
    print("\nExact Pure-Pixel Linear Consistency Results (Single Combined vs Weighted Strata):")
    cols_c = ["track_group", "date", "single_pure_px", "weighted_pure_px", "diff_px", "diff_vv_db", "diff_vh_db"]
    print(df_c[cols_c].to_string(index=False))

    print("\nStatistical Summary of Differences across 10 Scenes:")
    print(f"  Pixel Count Difference: Max = {df_c['diff_px'].abs().max()}, Mean = {df_c['diff_px'].abs().mean():.2f}")
    print(f"  sigma0_VV Difference  : Max = {df_c['diff_vv_db'].max():.2e} dB, Mean = {df_c['diff_vv_db'].mean():.2e} dB")
    print(f"  sigma0_VH Difference  : Max = {df_c['diff_vh_db'].max():.2e} dB, Mean = {df_c['diff_vh_db'].mean():.2e} dB")

    out_c = PROJECT_ROOT / "outputs" / "tables" / "exact_linear_consistency_benchmark.csv"
    df_c.to_csv(out_c, index=False)
    print(f"\n[OK] Saved exact linear consistency benchmark to: {out_c}")


if __name__ == "__main__":
    run_verification()
