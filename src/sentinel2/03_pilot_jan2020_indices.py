"""
Sentinel-2 Full-Period Pipeline Pilot (v2): January 2020 Stratified Spectral Indices
====================================================================================
Revised January 2020 pilot implementing Decisions 001-008 (docs/decisions.md)
prior to scaling to the full 2019-2025 archive.

Key Revisions from v1 Audit:
1. Mask-Before-Bilinear-Resampling: Applies cloud-validity mask BEFORE
   .resample('bilinear') on continuous optical bands so masked cloud pixels
   cannot bleed into adjacent valid pixels. Categorical masks remain nearest-neighbour.
2. Batched Multi-Band Reductions (15 requests/month -> 2 requests/month):
   - Static total_stratum_pixels computed once across all 5 strata (1 call).
   - Monthly index stats (5 strata x 4 indices = 20 bands) reduced in 1 call.
   - Monthly valid physical-acquisition counts (5 strata = 5 bands) reduced in 1 call.
3. Per-Index Valid Pixel Tracking: Tracks valid_pixels and valid_fraction
   independently for NDVI, NDWI, MNDWI, and NDTI.
4. Negative Harmonized Reflectance Audit: Quantifies < 0.0 reflectance occurrences
   across B2, B3, B4, B8, B11 per stratum (since GEE normalizedDifference()
   masks pixels where either input band is negative).

Outputs (preserving v1 pilot CSVs intact for comparison):
- outputs/tables/sentinel2_pilot_jan2020_acquisitions_v2.csv
- outputs/tables/sentinel2_pilot_jan2020_stratified_indices_v2.csv
- outputs/tables/sentinel2_pilot_jan2020_neg_reflectance_audit.csv
"""

import sys
import json
import argparse
import calendar
from pathlib import Path
import ee
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Exact verified shared grid from Decision 007 (WorldCover / Sentinel-1 20 m)
SHARED_CRS = "EPSG:4326"
SHARED_TRANSFORM = [0.0001796630568239043, 0, 0, 0, -0.0001796630568239043, 0]

OPTICAL_BANDS = ["B2", "B3", "B4", "B8", "B11"]
INDEX_NAMES = ["NDVI", "NDWI", "MNDWI", "NDTI"]
STRATA_ORDER = ["cropland", "tree_cover", "water_wetland", "built_up", "other"]
EXPLORATORY_STRATA = {"built_up", "other"}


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


def build_pure_strata_masks(aoi: ee.Geometry) -> dict:
    """
    Constructs the 5 mutually exclusive ESA WorldCover 2020 pure-strata masks
    on the verified shared EPSG:4326 nominal 20 m grid (Decision 007).
    """
    wc = ee.ImageCollection("ESA/WorldCover/v100").first().select("Map")
    strata_defs = {
        "cropland": wc.eq(40),
        "tree_cover": wc.eq(10),
        "water_wetland": wc.eq(80).Or(wc.eq(90)),
        "built_up": wc.eq(50),
        "other": wc.eq(20).Or(wc.eq(30)).Or(wc.eq(60)),
    }
    masks = {}
    for name in STRATA_ORDER:
        frac = strata_defs[name].reduceResolution(
            reducer=ee.Reducer.mean(),
            maxPixels=16
        ).reproject(crs=SHARED_CRS, crsTransform=SHARED_TRANSFORM)
        masks[name] = frac.gte(0.80)
    print("[OK] Built 5 WorldCover 2020 pure-strata masks on shared EPSG:4326 20 m grid.")
    return masks


def compute_static_stratum_totals(aoi: ee.Geometry, strata_masks: dict) -> dict:
    """
    Computes total pure 20 m pixels for all 5 strata in a single GEE request.
    """
    bands = [ee.Image.constant(1).updateMask(strata_masks[s]).rename(s) for s in STRATA_ORDER]
    combined = ee.Image.cat(bands)
    counts = combined.reduceRegion(
        reducer=ee.Reducer.count().unweighted(),
        geometry=aoi,
        crs=SHARED_CRS,
        crsTransform=SHARED_TRANSFORM,
        maxPixels=1e9,
        tileScale=4,
    ).getInfo()
    return {s: int(counts.get(s) or 0) for s in STRATA_ORDER}


def mask_and_prepare_granule(img: ee.Image, cs_threshold: float = 0.60) -> ee.Image:
    """
    Applies cloud mask BEFORE bilinear resampling on continuous optical bands:
    - Matched in Cloud Score+ (has_cs_match == 1): cs_cdf >= cs_threshold
    - Unmatched (has_cs_match == 0): SCL fallback excluding [0, 1, 3, 8, 9, 10]
    Categorical masks remain on nearest-neighbour resampling; cloud-masked pixels
    are excluded prior to bilinear interpolation.
    """
    has_cs = ee.Number(img.get("has_cs_match")).eq(1)

    cs_mask = img.select("cs_cdf").gte(cs_threshold)
    scl = img.select("SCL")
    scl_mask = (
        scl.neq(0).And(scl.neq(1)).And(scl.neq(3))
        .And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10))
    )
    valid_mask = ee.Image(ee.Algorithms.If(has_cs, cs_mask, scl_mask))

    # Mask BEFORE setting bilinear resampling to prevent cloud-edge bleed
    optical = (
        img.select(OPTICAL_BANDS)
        .divide(10000.0)
        .updateMask(valid_mask)
        .resample("bilinear")
    )
    return optical.copyProperties(img, ["acq_key"])


def compute_acquisition_indices(img: ee.Image) -> ee.Image:
    """
    Computes NDVI, NDWI, MNDWI, and NDTI (turbidity proxy) on a single
    median-combined physical acquisition image.
    Note: GEE normalizedDifference() masks pixels where either input band is negative
    or where the sum equals zero.
    """
    ndvi = img.normalizedDifference(["B8", "B4"]).rename("NDVI")
    ndwi = img.normalizedDifference(["B3", "B8"]).rename("NDWI")
    mndwi = img.normalizedDifference(["B3", "B11"]).rename("MNDWI")
    ndti = img.normalizedDifference(["B4", "B3"]).rename("NDTI")
    return ee.Image.cat([ndvi, ndwi, mndwi, ndti])


def audit_negative_reflectance(
    acq_reflectance_col: ee.ImageCollection,
    aoi: ee.Geometry,
    strata_masks: dict,
    tot_px_map: dict,
) -> pd.DataFrame:
    """
    Quantifies negative (< 0.0) surface reflectance occurrences across B2, B3, B4, B8, B11
    in January 2020 (both any-acquisition occurrence and monthly-median occurrence).
    """
    any_neg_img = acq_reflectance_col.map(lambda img: img.lt(0.0)).max()
    med_neg_img = acq_reflectance_col.median().lt(0.0)

    # Pack stratum x band indicators for both any_neg and med_neg
    any_bands = []
    med_bands = []
    for s in STRATA_ORDER:
        sm = strata_masks[s]
        for b in OPTICAL_BANDS:
            any_bands.append(any_neg_img.select(b).updateMask(sm).rename(f"{s}__{b}__any"))
            med_bands.append(med_neg_img.select(b).updateMask(sm).rename(f"{s}__{b}__med"))

    neg_img = ee.Image.cat(any_bands + med_bands)
    sums = neg_img.reduceRegion(
        reducer=ee.Reducer.sum().unweighted(),
        geometry=aoi,
        crs=SHARED_CRS,
        crsTransform=SHARED_TRANSFORM,
        maxPixels=1e9,
        tileScale=4,
    ).getInfo()

    rows = []
    for s in STRATA_ORDER:
        tot = tot_px_map[s]
        for b in OPTICAL_BANDS:
            any_cnt = int(round(sums.get(f"{s}__{b}__any") or 0))
            med_cnt = int(round(sums.get(f"{s}__{b}__med") or 0))
            rows.append({
                "stratum": s,
                "band": b,
                "total_stratum_pixels": tot,
                "any_acq_neg_pixels": any_cnt,
                "any_acq_neg_pct": (any_cnt / tot * 100.0) if tot > 0 else 0.0,
                "monthly_med_neg_pixels": med_cnt,
                "monthly_med_neg_pct": (med_cnt / tot * 100.0) if tot > 0 else 0.0,
            })
    return pd.DataFrame(rows)


def run_pilot(year: int = 2020, month: int = 1, tag: str = "jan2020_v2"):
    start_date = f"{year:04d}-{month:02d}-01"
    if month == 12:
        end_date = f"{year + 1:04d}-01-01"
    else:
        end_date = f"{year:04d}-{month + 1:02d}-01"
    cs_threshold = 0.60

    print("=" * 80)
    print(f"SENTINEL-2 MONTHLY PILOT ({year:04d}-{month:02d}, tag={tag}): STRATIFIED INDICES")
    print("=" * 80)

    initialize_earth_engine("satellite-earth-observation")
    aoi = load_nagaon_boundary("data/boundaries/nagaon_district.geojson")
    strata_masks = build_pure_strata_masks(aoi)

    # Static stratum totals + district total pixels (1 GEE request total)
    tot_px_map = compute_static_stratum_totals(aoi, strata_masks)
    tot_district_px = (
        ee.Image.constant(1)
        .reduceRegion(
            reducer=ee.Reducer.count().unweighted(),
            geometry=aoi,
            crs=SHARED_CRS,
            crsTransform=SHARED_TRANSFORM,
            maxPixels=1e9,
            tileScale=4,
        )
        .get("constant")
        .getInfo()
    )
    tot_district_px = int(tot_district_px or 0)
    print(f"[OK] Static stratum totals: {tot_px_map} | District 20m px: {tot_district_px:,}")

    # 1. Query collections
    s2 = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate(start_date, end_date)
    )
    cs = (
        ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED")
        .filterBounds(aoi)
        .filterDate(start_date, end_date)
    )

    cs_ids = cs.aggregate_array("system:index")

    def tag_granule(img):
        idx = ee.String(img.get("system:index"))
        id_part0 = idx.split("_").get(0)
        sc = ee.String(img.get("SPACECRAFT_NAME"))
        acq_key = sc.cat("_").cat(id_part0)
        has_cs = ee.Algorithms.If(cs_ids.contains(idx), 1, 0)
        return img.set({
            "id_part0": id_part0,
            "acq_key": acq_key,
            "has_cs_match": has_cs,
            "utc_date": img.date().format("YYYY-MM-dd"),
        })

    s2_linked = s2.map(tag_granule).linkCollection(cs, ["cs", "cs_cdf"])

    def extract_granule_meta(img):
        return ee.Feature(None, {
            "system_index": img.get("system:index"),
            "utc_date": img.get("utc_date"),
            "spacecraft": img.get("SPACECRAFT_NAME"),
            "id_part0": img.get("id_part0"),
            "acq_key": img.get("acq_key"),
            "mgrs_tile": img.get("MGRS_TILE"),
            "sensing_orbit": img.get("SENSING_ORBIT_NUMBER"),
            "has_cs_match": img.get("has_cs_match"),
            "cloud_pct": img.get("CLOUDY_PIXEL_PERCENTAGE"),
        })

    gran_feats = s2_linked.map(extract_granule_meta).getInfo()["features"]
    df_gran = pd.DataFrame([f["properties"] for f in gran_feats])

    n_granules = len(df_gran)
    n_matched = int((df_gran["has_cs_match"] == 1).sum())
    n_unmatched = int((df_gran["has_cs_match"] == 0).sum())

    df_acq = (
        df_gran.groupby(["acq_key", "utc_date", "spacecraft", "id_part0"], as_index=False)
        .agg(
            granule_count=("system_index", "count"),
            mgrs_tiles=("mgrs_tile", lambda x: ",".join(sorted(set(x)))),
            cs_matched_granules=("has_cs_match", lambda x: int((x == 1).sum())),
            scl_fallback_granules=("has_cs_match", lambda x: int((x == 0).sum())),
            mean_granule_cloud_pct=("cloud_pct", "mean"),
        )
        .sort_values(["utc_date", "acq_key"])
        .reset_index(drop=True)
    )

    # 2. Granule-level masking -> Per-acquisition median reflectance -> Per-acquisition indices
    masked_granules = s2_linked.map(lambda img: mask_and_prepare_granule(img, cs_threshold=cs_threshold))
    acq_keys = s2_linked.aggregate_array("acq_key").distinct()

    def build_acq_reflectance(key):
        sub = masked_granules.filter(ee.Filter.eq("acq_key", key))
        return sub.median().set("acq_key", key)

    acq_reflectance_col = ee.ImageCollection.fromImages(acq_keys.map(build_acq_reflectance))
    acq_indices_col = acq_reflectance_col.map(compute_acquisition_indices)

    # Per-acquisition district valid pixel coverage (1 lightweight request)
    def acq_cov_feat(img):
        cnt = (
            img.select("B2")
            .reduceRegion(
                reducer=ee.Reducer.count().unweighted(),
                geometry=aoi,
                crs=SHARED_CRS,
                crsTransform=SHARED_TRANSFORM,
                maxPixels=1e9,
                tileScale=4,
            )
            .get("B2")
        )
        return ee.Feature(None, {"acq_key": img.get("acq_key"), "district_valid_pixels": cnt})

    cov_feats = acq_reflectance_col.map(acq_cov_feat).getInfo()["features"]
    df_cov = pd.DataFrame([f["properties"] for f in cov_feats])
    df_cov["district_valid_pixels"] = df_cov["district_valid_pixels"].fillna(0).astype(int)
    df_cov["district_valid_fraction"] = df_cov["district_valid_pixels"] / float(tot_district_px) if tot_district_px > 0 else 0.0
    df_acq = pd.merge(df_acq, df_cov, on="acq_key", how="left")

    acq_name = "sentinel2_pilot_jan2020_acquisitions_v2.csv" if tag == "jan2020_v2" else f"sentinel2_pilot_{tag}_acquisitions.csv"
    out_acq_csv = PROJECT_ROOT / "outputs" / "tables" / acq_name
    out_acq_csv.parent.mkdir(parents=True, exist_ok=True)
    df_acq.to_csv(out_acq_csv, index=False)
    print(f"[OK] Granules: {n_granules} | CS+ Matched: {n_matched} | Unmatched (SCL fallback): {n_unmatched}")
    print(f"[OK] Physical Acquisitions: {len(df_acq)} -> saved {out_acq_csv}")

    # 3. Negative reflectance audit (1 GEE request)
    df_neg = audit_negative_reflectance(acq_reflectance_col, aoi, strata_masks, tot_px_map)
    neg_name = "sentinel2_pilot_jan2020_neg_reflectance_audit.csv" if tag == "jan2020_v2" else f"sentinel2_pilot_{tag}_neg_reflectance_audit.csv"
    out_neg_csv = PROJECT_ROOT / "outputs" / "tables" / neg_name
    df_neg.to_csv(out_neg_csv, index=False)
    print(f"[OK] Negative reflectance audit saved -> {out_neg_csv}")

    # 4. Monthly median of acquisition-level indices & valid physical-acquisition count
    monthly_median_img = acq_indices_col.median()
    valid_acq_count_img = acq_indices_col.select("NDVI").count().unmask(0).toInt().rename("valid_acq_count")

    stat_reducer = (
        ee.Reducer.mean()
        .combine(ee.Reducer.stdDev(), "", True)
        .combine(ee.Reducer.median(), "", True)
        .combine(ee.Reducer.minMax(), "", True)
        .combine(ee.Reducer.count(), "", True)
        .unweighted()
    )
    cnt_reducer = (
        stat_reducer
        .combine(ee.Reducer.frequencyHistogram(), "", True)
        .unweighted()
    )

    # Batched Request A: 5 strata x 4 indices = 20 bands in 1 reduceRegion call
    idx_bands = []
    for s in STRATA_ORDER:
        sm = strata_masks[s]
        for idx_name in INDEX_NAMES:
            idx_bands.append(monthly_median_img.select(idx_name).updateMask(sm).rename(f"{s}__{idx_name}"))
    idx_stats_all = ee.Image.cat(idx_bands).reduceRegion(
        reducer=stat_reducer,
        geometry=aoi,
        crs=SHARED_CRS,
        crsTransform=SHARED_TRANSFORM,
        maxPixels=1e9,
        tileScale=4,
    ).getInfo()

    # Batched Request B: 5 strata valid_acq_count + frequencyHistogram in 1 reduceRegion call (0 extra requests)
    cnt_bands = [
        valid_acq_count_img.updateMask(strata_masks[s]).rename(f"{s}__valid_acq_count")
        for s in STRATA_ORDER
    ]
    cnt_stats_all = ee.Image.cat(cnt_bands).reduceRegion(
        reducer=cnt_reducer,
        geometry=aoi,
        crs=SHARED_CRS,
        crsTransform=SHARED_TRANSFORM,
        maxPixels=1e9,
        tileScale=4,
    ).getInfo()

    # Distinct UTC dates vs. physical acquisitions
    n_phys_acq_total = int(len(df_acq))
    n_phys_acq_valid = int((df_acq["district_valid_pixels"] > 0).sum())
    n_utc_dates_total = int(df_acq["utc_date"].nunique())
    n_utc_dates_valid = int(df_acq.loc[df_acq["district_valid_pixels"] > 0, "utc_date"].nunique())

    # Assemble output tables
    stratum_rows = []
    sampling_rows = []
    for s in STRATA_ORDER:
        tot_px = tot_px_map[s]
        ndvi_valid_px = int(idx_stats_all.get(f"{s}__NDVI_count") or 0)
        zero_obs_px = max(0, tot_px - ndvi_valid_px)
        valid_frac = float(ndvi_valid_px) / float(tot_px) if tot_px > 0 else 0.0

        # Parse frequency histogram for valid_acq_count
        hist_raw = cnt_stats_all.get(f"{s}__valid_acq_count_histogram") or {}
        hist = {int(float(k)): int(round(v)) for k, v in hist_raw.items() if k not in (None, "null")}
        obs_0 = hist.get(0, 0)
        obs_1 = hist.get(1, 0)
        obs_2_3 = sum(cnt for k, cnt in hist.items() if 2 <= k <= 3)
        obs_4_7 = sum(cnt for k, cnt in hist.items() if 4 <= k <= 7)
        obs_ge8 = sum(cnt for k, cnt in hist.items() if k >= 8)
        hist_total = sum(hist.values())

        sampling_rows.append({
            "year": year,
            "month": month,
            "stratum": s,
            "is_exploratory": s in EXPLORATORY_STRATA,
            "physical_acquisitions_total": n_phys_acq_total,
            "physical_acquisitions_valid": n_phys_acq_valid,
            "distinct_utc_dates_total": n_utc_dates_total,
            "distinct_utc_dates_valid": n_utc_dates_valid,
            "total_stratum_pixels": tot_px,
            "hist_sum_pixels": hist_total,
            "obs_0_px": obs_0,
            "obs_0_pct": (obs_0 / tot_px * 100.0) if tot_px > 0 else 0.0,
            "obs_1_px": obs_1,
            "obs_1_pct": (obs_1 / tot_px * 100.0) if tot_px > 0 else 0.0,
            "obs_2_3_px": obs_2_3,
            "obs_2_3_pct": (obs_2_3 / tot_px * 100.0) if tot_px > 0 else 0.0,
            "obs_4_7_px": obs_4_7,
            "obs_4_7_pct": (obs_4_7 / tot_px * 100.0) if tot_px > 0 else 0.0,
            "obs_ge8_px": obs_ge8,
            "obs_ge8_pct": (obs_ge8 / tot_px * 100.0) if tot_px > 0 else 0.0,
            "valid_acq_count_mean": cnt_stats_all.get(f"{s}__valid_acq_count_mean"),
            "valid_acq_count_median": cnt_stats_all.get(f"{s}__valid_acq_count_median"),
            "valid_acq_count_min": cnt_stats_all.get(f"{s}__valid_acq_count_min"),
            "valid_acq_count_max": cnt_stats_all.get(f"{s}__valid_acq_count_max"),
        })

        row = {
            "year": year,
            "month": month,
            "stratum": s,
            "is_exploratory": s in EXPLORATORY_STRATA,
            "physical_acquisitions_total": n_phys_acq_total,
            "physical_acquisitions_valid": n_phys_acq_valid,
            "distinct_utc_dates_total": n_utc_dates_total,
            "distinct_utc_dates_valid": n_utc_dates_valid,
            "total_stratum_pixels": tot_px,
            "valid_pixels": ndvi_valid_px,
            "zero_obs_pixels": zero_obs_px,
            "valid_fraction": valid_frac,
            "valid_acq_count_mean": cnt_stats_all.get(f"{s}__valid_acq_count_mean"),
            "valid_acq_count_median": cnt_stats_all.get(f"{s}__valid_acq_count_median"),
            "valid_acq_count_min": cnt_stats_all.get(f"{s}__valid_acq_count_min"),
            "valid_acq_count_max": cnt_stats_all.get(f"{s}__valid_acq_count_max"),
        }
        for idx_name in INDEX_NAMES:
            prefix = f"{s}__{idx_name}"
            idx_vpx = int(idx_stats_all.get(f"{prefix}_count") or 0)
            row[f"{idx_name}_valid_pixels"] = idx_vpx
            row[f"{idx_name}_valid_fraction"] = float(idx_vpx) / float(tot_px) if tot_px > 0 else 0.0
            row[f"{idx_name}_median"] = idx_stats_all.get(f"{prefix}_median")
            row[f"{idx_name}_mean"] = idx_stats_all.get(f"{prefix}_mean")
            row[f"{idx_name}_std"] = idx_stats_all.get(f"{prefix}_stdDev")
            row[f"{idx_name}_min"] = idx_stats_all.get(f"{prefix}_min")
            row[f"{idx_name}_max"] = idx_stats_all.get(f"{prefix}_max")

        stratum_rows.append(row)
        print(f"[OK] {s:<14} | valid_px={ndvi_valid_px:,}/{tot_px:,} ({valid_frac*100:.2f}%) | NDVI_med={row['NDVI_median']:.4f}")

    df_out = pd.DataFrame(stratum_rows)
    out_name = "sentinel2_pilot_jan2020_stratified_indices_v2.csv" if tag == "jan2020_v2" else f"sentinel2_pilot_{tag}_stratified_indices.csv"
    out_csv = PROJECT_ROOT / "outputs" / "tables" / out_name
    df_out.to_csv(out_csv, index=False)

    df_samp = pd.DataFrame(sampling_rows)
    samp_csv = PROJECT_ROOT / "outputs" / "tables" / f"sentinel2_pilot_{tag}_temporal_sampling.csv"
    df_samp.to_csv(samp_csv, index=False)
    print(f"\n[OK] Saved pilot table to: {out_csv}")
    print(f"[OK] Saved temporal sampling diagnostic to: {samp_csv}")


def main():
    parser = argparse.ArgumentParser(description="Sentinel-2 Monthly Stratified Spectral Indices Pilot")
    parser.add_argument("--year", type=int, default=2020)
    parser.add_argument("--month", type=int, default=1)
    parser.add_argument("--tag", type=str, default="jan2020_v2")
    args = parser.parse_args()
    run_pilot(year=args.year, month=args.month, tag=args.tag)


if __name__ == "__main__":
    main()
