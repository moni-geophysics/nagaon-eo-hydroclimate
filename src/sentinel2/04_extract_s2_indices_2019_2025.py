"""
Sentinel-2 Full-Period Stratified Spectral Index Pipeline (2019-2025)
======================================================================
Production implementation adhering to Decisions 001-011 (docs/decisions.md).

Core Scientific Specification:
- Collections: COPERNICUS/S2_SR_HARMONIZED & GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED
- Physical Acquisition Grouping: (SPACECRAFT_NAME, id_part0)
- Cloud Masking: Explicit system:index membership -> cs_cdf >= 0.60 for matched granules;
  SCL fallback (excluding [0, 1, 3, 8, 9, 10]) only for genuinely unmatched granules
- Resampling & Shared Grid (Decision 007): Cloud mask applied BEFORE .resample('bilinear')
  on scaled optical bands (B2, B3, B4, B8, B11); categorical masks remain nearest-neighbour;
  evaluated on SHARED_CRS='EPSG:4326', SHARED_TRANSFORM=[0.0001796630568239043, 0, 0, 0, -0.0001796630568239043, 0]
- Overlap Combination: median() per physical acquisition
- Indices (computed per physical acquisition BEFORE temporal median compositing):
  NDVI=(B8-B4)/(B8+B4), NDWI=(B3-B8)/(B3+B8), MNDWI=(B3-B11)/(B3+B11), NDTI=(B4-B3)/(B4+B3)
- Temporal Windows:
  * 84 monthly composites (2019-01 .. 2025-12)
  * 28 seasonal composites (DJF, MAM, JJAS, ON for 2019..2025) built directly from
    physical acquisitions (DJF 2019 is partial Jan-Feb 2019; Dec 2025 is monthly only)
- Engineering Safeguards:
  * One-time static stratum & district pixel counts
  * Transient retry/backoff (immediately propagates memory-limit errors to spatial fallback)
  * Per-year atomic CSV checkpoints + versioned SHA-256 manifest
  * Cross-year lazy Dec(Y-1) reconstruction with zero repeated coverage queries
"""

import os
import sys
import time
import json
import hashlib
import argparse
from pathlib import Path
import ee
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

PIPELINE_VERSION = "s2_prod_v1.0"
SCHEMA_VERSION = "1.0"

SHARED_CRS = "EPSG:4326"
SHARED_TRANSFORM = [0.0001796630568239043, 0, 0, 0, -0.0001796630568239043, 0]

OPTICAL_BANDS = ["B2", "B3", "B4", "B8", "B11"]
INDEX_NAMES = ["NDVI", "NDWI", "MNDWI", "NDTI"]
STRATA_ORDER = ["cropland", "tree_cover", "water_wetland", "built_up", "other"]
EXPLORATORY_STRATA = {"built_up", "other"}
SEASONS_ORDER = ["DJF", "MAM", "JJAS", "ON"]
CS_THRESHOLD = 0.60

CHECKPOINT_DIR = PROJECT_ROOT / "data" / "processed" / "s2_checkpoints"


class RequestTracker:
    """Tracks nominal, memory-fallback, and transient-retry GEE requests."""

    def __init__(self):
        self.counts = {
            "startup": 0,
            "monthly_meta": 0,
            "monthly_cov": 0,
            "monthly_stats": 0,
            "seasonal_stats": 0,
            "memory_fallback_failed_attempts": 0,
            "memory_fallback_calls": 0,
            "transient_retries": 0,
        }

    def inc(self, key: str, n: int = 1):
        self.counts[key] = self.counts.get(key, 0) + n

    def total_structural(self) -> int:
        return (
            self.counts["startup"]
            + self.counts["monthly_meta"]
            + self.counts["monthly_cov"]
            + self.counts["monthly_stats"]
            + self.counts["seasonal_stats"]
            + self.counts["memory_fallback_failed_attempts"]
            + self.counts["memory_fallback_calls"]
        )


def is_memory_limit_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return "user memory limit exceeded" in msg or "memory limit" in msg


def gee_with_retry(fn, tracker: RequestTracker = None, max_retries: int = 4, base_delay: float = 10.0):
    """
    Executes a GEE callable with exponential backoff for transient failures.
    Immediately propagates memory-limit errors without retrying so callers can
    trigger spatial-splitting fallback.
    """
    for attempt in range(max_retries + 1):
        try:
            return fn()
        except Exception as exc:
            if is_memory_limit_error(exc):
                raise
            if attempt >= max_retries:
                raise
            delay = base_delay * (2 ** attempt)
            if tracker is not None:
                tracker.inc("transient_retries")
            print(f"  [WARN] Transient GEE error ({exc}); retrying in {delay:.0f}s (attempt {attempt + 1}/{max_retries})...")
            time.sleep(delay)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_config_fingerprint(boundary_path: Path) -> str:
    payload = {
        "pipeline_version": PIPELINE_VERSION,
        "schema_version": SCHEMA_VERSION,
        "shared_crs": SHARED_CRS,
        "shared_transform": SHARED_TRANSFORM,
        "cs_threshold": CS_THRESHOLD,
        "optical_bands": OPTICAL_BANDS,
        "index_names": INDEX_NAMES,
        "strata_order": STRATA_ORDER,
        "boundary_sha256": sha256_file(boundary_path) if boundary_path.exists() else "missing",
    }
    raw = json.dumps(payload, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def atomic_write_csv(df: pd.DataFrame, out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_suffix(out_path.suffix + ".tmp")
    df.to_csv(tmp_path, index=False)
    os.replace(tmp_path, out_path)


def atomic_write_json(data: dict, out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_suffix(out_path.suffix + ".tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, sort_keys=True)
    os.replace(tmp_path, out_path)


def month_date_bounds(year: int, month: int) -> tuple:
    start_date = f"{year:04d}-{month:02d}-01"
    if month == 12:
        end_date = f"{year + 1:04d}-01-01"
    else:
        end_date = f"{year:04d}-{month + 1:02d}-01"
    return start_date, end_date


def initialize_earth_engine(project_id: str = "satellite-earth-observation"):
    try:
        ee.Initialize(project=project_id)
        print(f"[OK] Earth Engine initialized with project: '{project_id}'")
    except Exception as e:
        print(f"[ERROR] Earth Engine initialization failed: {e}")
        sys.exit(1)


def load_nagaon_boundary(geojson_path: str = "data/boundaries/nagaon_district.geojson") -> tuple:
    path = Path(geojson_path)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    if not path.exists():
        raise FileNotFoundError(f"Boundary file not found at: {path.resolve()}")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    geom = ee.Geometry(data["features"][0]["geometry"])
    return geom, path


def build_pure_strata_masks(aoi: ee.Geometry) -> dict:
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
            maxPixels=16,
        ).reproject(crs=SHARED_CRS, crsTransform=SHARED_TRANSFORM)
        masks[name] = frac.gte(0.80)
    return masks


def compute_all_static_totals(
    aoi: ee.Geometry,
    strata_masks: dict,
    tracker: RequestTracker,
    tile_scale: int = 4,
    include_district: bool = True,
) -> tuple:
    """Computes static pixel counts for all 5 strata (and optionally district) at a given tileScale."""
    bands = [ee.Image.constant(1).updateMask(strata_masks[s]).rename(s) for s in STRATA_ORDER]
    if include_district:
        bands.append(ee.Image.constant(1).rename("district_total"))
    combined = ee.Image.cat(bands)
    counts = gee_with_retry(
        lambda: combined.reduceRegion(
            reducer=ee.Reducer.count().unweighted(),
            geometry=aoi,
            crs=SHARED_CRS,
            crsTransform=SHARED_TRANSFORM,
            maxPixels=1e9,
            tileScale=tile_scale,
        ).getInfo(),
        tracker=tracker,
    )
    tracker.inc("startup")
    tot_px_map = {s: int(counts.get(s) or 0) for s in STRATA_ORDER}
    tot_district_px = int(counts.get("district_total") or 0) if include_district else 0
    return tot_px_map, tot_district_px


def mask_and_prepare_granule(img: ee.Image, cs_threshold: float = CS_THRESHOLD) -> ee.Image:
    has_cs = ee.Number(img.get("has_cs_match")).eq(1)
    cs_mask = img.select("cs_cdf").gte(cs_threshold)
    scl = img.select("SCL")
    scl_mask = (
        scl.neq(0).And(scl.neq(1)).And(scl.neq(3))
        .And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10))
    )
    valid_mask = ee.Image(ee.Algorithms.If(has_cs, cs_mask, scl_mask))
    optical = (
        img.select(OPTICAL_BANDS)
        .divide(10000.0)
        .updateMask(valid_mask)
        .resample("bilinear")
    )
    return optical.copyProperties(img, ["acq_key"])


def compute_acquisition_indices(img: ee.Image) -> ee.Image:
    ndvi = img.normalizedDifference(["B8", "B4"]).rename("NDVI")
    ndwi = img.normalizedDifference(["B3", "B8"]).rename("NDWI")
    mndwi = img.normalizedDifference(["B3", "B11"]).rename("MNDWI")
    ndti = img.normalizedDifference(["B4", "B3"]).rename("NDTI")
    return ee.Image.cat([ndvi, ndwi, mndwi, ndti])


def build_lazy_acq_collection(year: int, month: int, aoi: ee.Geometry, cs_threshold: float = CS_THRESHOLD) -> dict:
    """
    Pure server-side EE graph builder (0 .getInfo() calls).
    Returns lazy s2_linked, acq_reflectance_col, and acq_indices_col for one month.
    """
    start_date, end_date = month_date_bounds(year, month)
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
    masked_granules = s2_linked.map(lambda img: mask_and_prepare_granule(img, cs_threshold=cs_threshold))
    acq_keys = s2_linked.aggregate_array("acq_key").distinct()

    def build_acq_reflectance(key):
        sub = masked_granules.filter(ee.Filter.eq("acq_key", key))
        return sub.median().set("acq_key", key)

    acq_reflectance_col = ee.ImageCollection.fromImages(acq_keys.map(build_acq_reflectance))
    acq_indices_col = acq_reflectance_col.map(compute_acquisition_indices)

    return {
        "s2_linked": s2_linked,
        "acq_reflectance_col": acq_reflectance_col,
        "acq_indices_col": acq_indices_col,
    }


def extract_monthly_acq_inventory(
    lazy_bundle: dict,
    aoi: ee.Geometry,
    tot_district_px: int,
    tracker: RequestTracker,
) -> pd.DataFrame:
    """Extracts granule metadata and per-acquisition district valid coverage (2 GEE calls)."""
    s2_linked = lazy_bundle["s2_linked"]
    acq_reflectance_col = lazy_bundle["acq_reflectance_col"]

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

    gran_feats = gee_with_retry(
        lambda: s2_linked.map(extract_granule_meta).getInfo()["features"],
        tracker=tracker,
    )
    tracker.inc("monthly_meta")

    if len(gran_feats) == 0:
        return pd.DataFrame(columns=[
            "acq_key", "utc_date", "spacecraft", "id_part0", "granule_count",
            "mgrs_tiles", "cs_matched_granules", "scl_fallback_granules",
            "mean_granule_cloud_pct", "district_valid_pixels", "district_valid_fraction",
        ])

    df_gran = pd.DataFrame([f["properties"] for f in gran_feats])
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

    cov_feats = gee_with_retry(
        lambda: acq_reflectance_col.map(acq_cov_feat).getInfo()["features"],
        tracker=tracker,
    )
    tracker.inc("monthly_cov")

    df_cov = pd.DataFrame([f["properties"] for f in cov_feats])
    df_cov["district_valid_pixels"] = df_cov["district_valid_pixels"].fillna(0).astype(int)
    df_cov["district_valid_fraction"] = (
        df_cov["district_valid_pixels"] / float(tot_district_px) if tot_district_px > 0 else 0.0
    )
    return pd.merge(df_acq, df_cov, on="acq_key", how="left")


def build_empty_window_rows(
    base_meta: dict,
    tot_px_map: dict,
    df_acq: pd.DataFrame,
) -> tuple:
    """Builds cleanly structured zero-observation rows when a month/season has 0 valid acquisitions."""
    n_phys_total = int(len(df_acq))
    n_phys_valid = int((df_acq["district_valid_pixels"] > 0).sum()) if len(df_acq) > 0 else 0
    n_utc_total = int(df_acq["utc_date"].nunique()) if len(df_acq) > 0 else 0
    n_utc_valid = int(df_acq.loc[df_acq["district_valid_pixels"] > 0, "utc_date"].nunique()) if len(df_acq) > 0 else 0

    stat_rows = []
    samp_rows = []
    for s in STRATA_ORDER:
        tot_px = tot_px_map[s]
        samp_rows.append({
            **base_meta,
            "stratum": s,
            "is_exploratory": s in EXPLORATORY_STRATA,
            "physical_acquisitions_total": n_phys_total,
            "physical_acquisitions_valid": n_phys_valid,
            "distinct_utc_dates_total": n_utc_total,
            "distinct_utc_dates_valid": n_utc_valid,
            "total_stratum_pixels": tot_px,
            "ndvi_hist_sum_pixels": tot_px,
            "ndvi_obs_0_px": tot_px,
            "ndvi_obs_0_pct": 100.0 if tot_px > 0 else 0.0,
            "ndvi_obs_1_px": 0,
            "ndvi_obs_1_pct": 0.0,
            "ndvi_obs_2_3_px": 0,
            "ndvi_obs_2_3_pct": 0.0,
            "ndvi_obs_4_7_px": 0,
            "ndvi_obs_4_7_pct": 0.0,
            "ndvi_obs_ge8_px": 0,
            "ndvi_obs_ge8_pct": 0.0,
            "ndvi_valid_acq_count_mean": 0.0,
            "ndvi_valid_acq_count_median": 0.0,
            "ndvi_valid_acq_count_min": 0,
            "ndvi_valid_acq_count_max": 0,
        })

        row = {
            **base_meta,
            "stratum": s,
            "is_exploratory": s in EXPLORATORY_STRATA,
            "physical_acquisitions_total": n_phys_total,
            "physical_acquisitions_valid": n_phys_valid,
            "distinct_utc_dates_total": n_utc_total,
            "distinct_utc_dates_valid": n_utc_valid,
            "flag_sparse_dates": True,
            "total_stratum_pixels": tot_px,
            "ndvi_valid_acq_count_mean": 0.0,
            "ndvi_valid_acq_count_median": 0.0,
            "ndvi_valid_acq_count_min": 0,
            "ndvi_valid_acq_count_max": 0,
        }
        for idx_name in INDEX_NAMES:
            row[f"{idx_name}_valid_pixels"] = 0
            row[f"{idx_name}_zero_obs_pixels"] = tot_px
            row[f"{idx_name}_valid_fraction"] = 0.0
            row[f"{idx_name}_flag_low_spatial_coverage"] = True
            row[f"{idx_name}_median"] = np.nan
            row[f"{idx_name}_mean"] = np.nan
            row[f"{idx_name}_std"] = np.nan
            row[f"{idx_name}_min"] = np.nan
            row[f"{idx_name}_max"] = np.nan
        stat_rows.append(row)

    return stat_rows, samp_rows


def reduce_window_stats(
    acq_indices_col: ee.ImageCollection,
    df_acq: pd.DataFrame,
    base_meta: dict,
    aoi: ee.Geometry,
    strata_masks: dict,
    tot_px_by_scale: dict,
    tracker: RequestTracker,
    stat_kind: str = "monthly_stats",
    initial_tile_scale: int = 4,
) -> tuple:
    """
    Computes stratified index statistics (Request A) and NDVI-based temporal sampling
    histograms (Request B) for a monthly or seasonal acquisition collection.
    Matches denominator tileScale to reduction tileScale so boundary rasterization
    is strictly consistent across tileScale=4, 8, and 16.
    """
    if initial_tile_scale not in tot_px_by_scale:
        tot_px_by_scale[initial_tile_scale], _ = compute_all_static_totals(
            aoi, strata_masks, tracker, tile_scale=initial_tile_scale, include_district=False
        )
    tot_px_map_init = tot_px_by_scale[initial_tile_scale]

    n_phys_total = int(len(df_acq))
    n_phys_valid = int((df_acq["district_valid_pixels"] > 0).sum()) if len(df_acq) > 0 else 0
    n_utc_total = int(df_acq["utc_date"].nunique()) if len(df_acq) > 0 else 0
    n_utc_valid = int(df_acq.loc[df_acq["district_valid_pixels"] > 0, "utc_date"].nunique()) if len(df_acq) > 0 else 0

    if n_phys_total == 0 or n_phys_valid == 0:
        return build_empty_window_rows(base_meta, tot_px_map_init, df_acq)

    composite_img = acq_indices_col.median()
    ndvi_cnt_img = acq_indices_col.select("NDVI").count().unmask(0).toInt().rename("valid_acq_count")

    stat_reducer = (
        ee.Reducer.mean()
        .combine(ee.Reducer.stdDev(), "", True)
        .combine(ee.Reducer.median(), "", True)
        .combine(ee.Reducer.minMax(), "", True)
        .combine(ee.Reducer.count(), "", True)
        .unweighted()
    )
    cnt_reducer = stat_reducer.combine(ee.Reducer.frequencyHistogram(), "", True).unweighted()

    # Request A: 5 strata x 4 indices (with per-stratum memory fallback)
    idx_bands = [
        composite_img.select(idx_name).updateMask(strata_masks[s]).rename(f"{s}__{idx_name}")
        for s in STRATA_ORDER
        for idx_name in INDEX_NAMES
    ]
    req_a_scale = initial_tile_scale
    try:
        idx_stats_all = gee_with_retry(
            lambda: ee.Image.cat(idx_bands).reduceRegion(
                reducer=stat_reducer,
                geometry=aoi,
                crs=SHARED_CRS,
                crsTransform=SHARED_TRANSFORM,
                maxPixels=1e9,
                tileScale=initial_tile_scale,
            ).getInfo(),
            tracker=tracker,
        )
        tracker.inc(stat_kind)
    except Exception as exc:
        if not is_memory_limit_error(exc):
            raise
        tracker.inc("memory_fallback_failed_attempts")
        req_a_scale = 16
        print(f"  [FALLBACK] Request A hit memory limit; splitting into 5 per-stratum calls at tileScale=16...")
        idx_stats_all = {}
        for s in STRATA_ORDER:
            s_bands = [
                composite_img.select(idx_name).updateMask(strata_masks[s]).rename(f"{s}__{idx_name}")
                for idx_name in INDEX_NAMES
            ]
            part = gee_with_retry(
                lambda sb=s_bands: ee.Image.cat(sb).reduceRegion(
                    reducer=stat_reducer,
                    geometry=aoi,
                    crs=SHARED_CRS,
                    crsTransform=SHARED_TRANSFORM,
                    maxPixels=1e9,
                    tileScale=16,
                ).getInfo(),
                tracker=tracker,
            )
            tracker.inc("memory_fallback_calls")
            idx_stats_all.update(part)

    # Request B: 5 strata NDVI valid_acq_count + frequencyHistogram (with per-stratum fallback)
    cnt_bands = [
        ndvi_cnt_img.updateMask(strata_masks[s]).rename(f"{s}__valid_acq_count")
        for s in STRATA_ORDER
    ]
    req_b_scale = initial_tile_scale
    try:
        cnt_stats_all = gee_with_retry(
            lambda: ee.Image.cat(cnt_bands).reduceRegion(
                reducer=cnt_reducer,
                geometry=aoi,
                crs=SHARED_CRS,
                crsTransform=SHARED_TRANSFORM,
                maxPixels=1e9,
                tileScale=initial_tile_scale,
            ).getInfo(),
            tracker=tracker,
        )
        tracker.inc(stat_kind)
    except Exception as exc:
        if not is_memory_limit_error(exc):
            raise
        tracker.inc("memory_fallback_failed_attempts")
        req_b_scale = 16
        print(f"  [FALLBACK] Request B hit memory limit; splitting into 5 per-stratum calls at tileScale=16...")
        cnt_stats_all = {}
        for s in STRATA_ORDER:
            s_band = ndvi_cnt_img.updateMask(strata_masks[s]).rename(f"{s}__valid_acq_count")
            part = gee_with_retry(
                lambda sb=s_band: sb.reduceRegion(
                    reducer=cnt_reducer,
                    geometry=aoi,
                    crs=SHARED_CRS,
                    crsTransform=SHARED_TRANSFORM,
                    maxPixels=1e9,
                    tileScale=16,
                ).getInfo(),
                tracker=tracker,
            )
            tracker.inc("memory_fallback_calls")
            cnt_stats_all.update(part)

    for sc_needed in {req_a_scale, req_b_scale}:
        if sc_needed not in tot_px_by_scale:
            tot_px_by_scale[sc_needed], _ = compute_all_static_totals(
                aoi, strata_masks, tracker, tile_scale=sc_needed, include_district=False
            )
    tot_px_map_a = tot_px_by_scale[req_a_scale]
    tot_px_map_b = tot_px_by_scale[req_b_scale]

    stat_rows = []
    samp_rows = []
    for s in STRATA_ORDER:
        tot_px_a = tot_px_map_a[s]
        tot_px_b = tot_px_map_b[s]
        hist_raw = cnt_stats_all.get(f"{s}__valid_acq_count_histogram") or {}
        hist = {int(float(k)): int(round(v)) for k, v in hist_raw.items() if k not in (None, "null")}
        obs_0 = hist.get(0, 0)
        obs_1 = hist.get(1, 0)
        obs_2_3 = sum(cnt for k, cnt in hist.items() if 2 <= k <= 3)
        obs_4_7 = sum(cnt for k, cnt in hist.items() if 4 <= k <= 7)
        obs_ge8 = sum(cnt for k, cnt in hist.items() if k >= 8)
        hist_total = sum(hist.values())

        samp_rows.append({
            **base_meta,
            "stratum": s,
            "is_exploratory": s in EXPLORATORY_STRATA,
            "physical_acquisitions_total": n_phys_total,
            "physical_acquisitions_valid": n_phys_valid,
            "distinct_utc_dates_total": n_utc_total,
            "distinct_utc_dates_valid": n_utc_valid,
            "total_stratum_pixels": tot_px_b,
            "ndvi_hist_sum_pixels": hist_total,
            "ndvi_obs_0_px": obs_0,
            "ndvi_obs_0_pct": (obs_0 / tot_px_b * 100.0) if tot_px_b > 0 else 0.0,
            "ndvi_obs_1_px": obs_1,
            "ndvi_obs_1_pct": (obs_1 / tot_px_b * 100.0) if tot_px_b > 0 else 0.0,
            "ndvi_obs_2_3_px": obs_2_3,
            "ndvi_obs_2_3_pct": (obs_2_3 / tot_px_b * 100.0) if tot_px_b > 0 else 0.0,
            "ndvi_obs_4_7_px": obs_4_7,
            "ndvi_obs_4_7_pct": (obs_4_7 / tot_px_b * 100.0) if tot_px_b > 0 else 0.0,
            "ndvi_obs_ge8_px": obs_ge8,
            "ndvi_obs_ge8_pct": (obs_ge8 / tot_px_b * 100.0) if tot_px_b > 0 else 0.0,
            "ndvi_valid_acq_count_mean": cnt_stats_all.get(f"{s}__valid_acq_count_mean"),
            "ndvi_valid_acq_count_median": cnt_stats_all.get(f"{s}__valid_acq_count_median"),
            "ndvi_valid_acq_count_min": cnt_stats_all.get(f"{s}__valid_acq_count_min"),
            "ndvi_valid_acq_count_max": cnt_stats_all.get(f"{s}__valid_acq_count_max"),
        })

        row = {
            **base_meta,
            "stratum": s,
            "is_exploratory": s in EXPLORATORY_STRATA,
            "physical_acquisitions_total": n_phys_total,
            "physical_acquisitions_valid": n_phys_valid,
            "distinct_utc_dates_total": n_utc_total,
            "distinct_utc_dates_valid": n_utc_valid,
            "flag_sparse_dates": bool(n_utc_valid < 2),
            "total_stratum_pixels": tot_px_a,
            "ndvi_valid_acq_count_mean": cnt_stats_all.get(f"{s}__valid_acq_count_mean"),
            "ndvi_valid_acq_count_median": cnt_stats_all.get(f"{s}__valid_acq_count_median"),
            "ndvi_valid_acq_count_min": cnt_stats_all.get(f"{s}__valid_acq_count_min"),
            "ndvi_valid_acq_count_max": cnt_stats_all.get(f"{s}__valid_acq_count_max"),
        }
        for idx_name in INDEX_NAMES:
            prefix = f"{s}__{idx_name}"
            idx_vpx = int(idx_stats_all.get(f"{prefix}_count") or 0)
            idx_zpx = max(0, tot_px_a - idx_vpx)
            idx_vf = float(idx_vpx) / float(tot_px_a) if tot_px_a > 0 else 0.0
            row[f"{idx_name}_valid_pixels"] = idx_vpx
            row[f"{idx_name}_zero_obs_pixels"] = idx_zpx
            row[f"{idx_name}_valid_fraction"] = idx_vf
            row[f"{idx_name}_flag_low_spatial_coverage"] = bool(idx_vf < 0.50)
            row[f"{idx_name}_median"] = idx_stats_all.get(f"{prefix}_median")
            row[f"{idx_name}_mean"] = idx_stats_all.get(f"{prefix}_mean")
            row[f"{idx_name}_std"] = idx_stats_all.get(f"{prefix}_stdDev")
            row[f"{idx_name}_min"] = idx_stats_all.get(f"{prefix}_min")
            row[f"{idx_name}_max"] = idx_stats_all.get(f"{prefix}_max")
        stat_rows.append(row)

    return stat_rows, samp_rows


def validate_year_checkpoint_data(
    year: int,
    df_m: pd.DataFrame,
    df_s: pd.DataFrame,
    df_samp: pd.DataFrame,
    df_acq: pd.DataFrame,
) -> None:
    """Raises ValueError if any yearly checkpoint invariant fails."""
    expected_strata = set(STRATA_ORDER)
    if len(df_m) != 60 or set(df_m["month"].unique()) != set(range(1, 13)):
        raise ValueError(f"Year {year} monthly checkpoint incomplete: {len(df_m)} rows")
    if df_m.duplicated(["year", "month", "stratum"]).any():
        raise ValueError(f"Year {year} monthly checkpoint has duplicate keys")
    if set(df_m["stratum"].unique()) != expected_strata:
        raise ValueError(f"Year {year} monthly checkpoint missing strata")

    if len(df_s) != 20 or set(df_s["season"].unique()) != set(SEASONS_ORDER):
        raise ValueError(f"Year {year} seasonal checkpoint incomplete: {len(df_s)} rows")
    if df_s.duplicated(["season_year", "season", "stratum"]).any():
        raise ValueError(f"Year {year} seasonal checkpoint has duplicate keys")
    if set(df_s["stratum"].unique()) != expected_strata:
        raise ValueError(f"Year {year} seasonal checkpoint missing strata")

    if len(df_samp) != 80:
        raise ValueError(f"Year {year} sampling checkpoint incomplete: {len(df_samp)} rows")
    if df_acq["acq_key"].duplicated().any():
        raise ValueError(f"Year {year} acquisition checkpoint has duplicate acq_key")

    if (df_samp["ndvi_hist_sum_pixels"] != df_samp["total_stratum_pixels"]).any():
        raise ValueError(f"Year {year} histogram sum != total_stratum_pixels")

    # Cross-table consistency between sampling obs_0 and NDVI_zero_obs_pixels
    m_samp = df_samp[df_samp["window_type"] == "monthly"].sort_values(["year", "month", "stratum"]).reset_index(drop=True)
    m_srt = df_m.sort_values(["year", "month", "stratum"]).reset_index(drop=True)
    if (m_samp["ndvi_obs_0_px"] != m_srt["NDVI_zero_obs_pixels"]).any():
        raise ValueError(f"Year {year} monthly ndvi_obs_0_px != NDVI_zero_obs_pixels")

    s_samp = df_samp[df_samp["window_type"] == "seasonal"].sort_values(["season_year", "season", "stratum"]).reset_index(drop=True)
    s_srt = df_s.sort_values(["season_year", "season", "stratum"]).reset_index(drop=True)
    if (s_samp["ndvi_obs_0_px"] != s_srt["NDVI_zero_obs_pixels"]).any():
        raise ValueError(f"Year {year} seasonal ndvi_obs_0_px != NDVI_zero_obs_pixels")


def year_checkpoint_paths(year: int, checkpoint_dir: Path = CHECKPOINT_DIR) -> dict:
    return {
        "monthly": checkpoint_dir / f"s2_monthly_{year}.csv",
        "seasonal": checkpoint_dir / f"s2_seasonal_{year}.csv",
        "sampling": checkpoint_dir / f"s2_sampling_{year}.csv",
        "acquisitions": checkpoint_dir / f"s2_acquisitions_{year}.csv",
        "manifest": checkpoint_dir / f"manifest_{year}.json",
    }


def is_year_checkpoint_complete(year: int, config_fp: str, checkpoint_dir: Path = CHECKPOINT_DIR) -> bool:
    """
    Verifies manifest, config_fingerprint, SHA-256 checksums, and CSV invariants.
    Raises RuntimeError if an existing manifest has an incompatible config_fingerprint.
    """
    paths = year_checkpoint_paths(year, checkpoint_dir)
    if not paths["manifest"].exists():
        return False

    with open(paths["manifest"], "r", encoding="utf-8") as f:
        manifest = json.load(f)

    if manifest.get("config_fingerprint") != config_fp:
        raise RuntimeError(
            f"Incompatible checkpoint config_fingerprint for year {year} "
            f"(found {manifest.get('config_fingerprint')}, expected {config_fp}). "
            f"Do not silently overwrite; clear or archive {checkpoint_dir} before re-running."
        )

    for key in ["monthly", "seasonal", "sampling", "acquisitions"]:
        p = paths[key]
        if not p.exists():
            return False
        if sha256_file(p) != manifest.get("csv_sha256", {}).get(key):
            return False

    df_m = pd.read_csv(paths["monthly"])
    df_s = pd.read_csv(paths["seasonal"])
    df_samp = pd.read_csv(paths["sampling"])
    df_acq = pd.read_csv(paths["acquisitions"])
    validate_year_checkpoint_data(year, df_m, df_s, df_samp, df_acq)
    return True


def write_year_checkpoint_and_manifest(
    year: int,
    config_fp: str,
    df_m: pd.DataFrame,
    df_s: pd.DataFrame,
    df_samp: pd.DataFrame,
    df_acq: pd.DataFrame,
    checkpoint_dir: Path = CHECKPOINT_DIR,
):
    validate_year_checkpoint_data(year, df_m, df_s, df_samp, df_acq)
    paths = year_checkpoint_paths(year, checkpoint_dir)
    atomic_write_csv(df_m, paths["monthly"])
    atomic_write_csv(df_s, paths["seasonal"])
    atomic_write_csv(df_samp, paths["sampling"])
    atomic_write_csv(df_acq, paths["acquisitions"])

    manifest = {
        "pipeline_version": PIPELINE_VERSION,
        "schema_version": SCHEMA_VERSION,
        "config_fingerprint": config_fp,
        "year": year,
        "expected_monthly_keys": [f"{year:04d}-{m:02d}" for m in range(1, 13)],
        "expected_seasonal_keys": [f"{year:04d}-{s}" for s in SEASONS_ORDER],
        "strata_count": len(STRATA_ORDER),
        "acquisition_count": int(len(df_acq)),
        "granule_sum": int(df_acq["granule_count"].sum()) if len(df_acq) > 0 else 0,
        "row_counts": {
            "monthly": int(len(df_m)),
            "seasonal": int(len(df_s)),
            "sampling": int(len(df_samp)),
            "acquisitions": int(len(df_acq)),
        },
        "csv_sha256": {
            "monthly": sha256_file(paths["monthly"]),
            "seasonal": sha256_file(paths["seasonal"]),
            "sampling": sha256_file(paths["sampling"]),
            "acquisitions": sha256_file(paths["acquisitions"]),
        },
    }
    atomic_write_json(manifest, paths["manifest"])


def run_production(years: list, pace_sec: float = 1.0):
    print("=" * 80)
    print(f"SENTINEL-2 FULL-PERIOD PRODUCTION PIPELINE ({min(years)}-{max(years)})")
    print("=" * 80)

    initialize_earth_engine("satellite-earth-observation")
    aoi, boundary_path = load_nagaon_boundary("data/boundaries/nagaon_district.geojson")
    config_fp = compute_config_fingerprint(boundary_path)
    strata_masks = build_pure_strata_masks(aoi)

    tracker = RequestTracker()
    tot_px_4, tot_district_px = compute_all_static_totals(aoi, strata_masks, tracker, tile_scale=4, include_district=True)
    tot_px_8, _ = compute_all_static_totals(aoi, strata_masks, tracker, tile_scale=8, include_district=False)
    tot_px_by_scale = {4: tot_px_4, 8: tot_px_8}
    print(f"[OK] Static totals (2 GEE requests, tileScale 4 & 8): {tot_px_4} | district={tot_district_px:,}")

    dec_prev_col = None
    dec_prev_acq_df = None

    for year in years:
        if is_year_checkpoint_complete(year, config_fp):
            print(f"[SKIP] Year {year} checkpoint verified (manifest + SHA-256).")
            # Keep Dec(year) acquisition metadata locally for next year's DJF
            prev_acq_all = pd.read_csv(year_checkpoint_paths(year)["acquisitions"])
            dec_prev_acq_df = prev_acq_all[prev_acq_all["utc_date"].str.startswith(f"{year:04d}-12-")].copy()
            dec_prev_col = None  # Will be lazily rebuilt only if next year actually runs
            continue

        print(f"\n--- Processing Year {year} ---")
        # Cross-year lazy December reconstruction without repeating cached coverage measurements
        if year > 2019 and dec_prev_col is None:
            dec_prev_col = build_lazy_acq_collection(year - 1, 12, aoi)["acq_indices_col"]
            if dec_prev_acq_df is None:
                prev_p = year_checkpoint_paths(year - 1)["acquisitions"]
                if prev_p.exists():
                    prev_acq_all = pd.read_csv(prev_p)
                    dec_prev_acq_df = prev_acq_all[prev_acq_all["utc_date"].str.startswith(f"{year - 1:04d}-12-")].copy()

        monthly_cols = {}
        monthly_acq_dfs = {}
        monthly_stat_rows = []
        sampling_rows = []

        for m in range(1, 13):
            bundle = build_lazy_acq_collection(year, m, aoi)
            df_acq_m = extract_monthly_acq_inventory(bundle, aoi, tot_district_px, tracker)
            monthly_cols[m] = bundle["acq_indices_col"]
            monthly_acq_dfs[m] = df_acq_m

            base_m = {"year": year, "month": m}
            st_rows, sp_rows = reduce_window_stats(
                bundle["acq_indices_col"], df_acq_m, base_m, aoi, strata_masks, tot_px_by_scale, tracker,
                stat_kind="monthly_stats", initial_tile_scale=4,
            )
            monthly_stat_rows.extend(st_rows)
            for r in sp_rows:
                r["window_type"] = "monthly"
                r["season_year"] = np.nan
                r["season"] = ""
            sampling_rows.extend(sp_rows)
            print(f"  [{year}-{m:02d}] acq={len(df_acq_m)}, valid_acq={(df_acq_m['district_valid_pixels']>0).sum()}")
            if pace_sec > 0:
                time.sleep(pace_sec)

        # Seasonal composites directly from physical acquisitions
        season_defs = [
            ("DJF", [1, 2], year > 2019, 4),
            ("MAM", [3, 4, 5], True, 4),
            ("JJAS", [6, 7, 8, 9], True, 8),
            ("ON", [10, 11], True, 4),
        ]
        seasonal_stat_rows = []
        for s_name, months_list, is_complete, t_scale in season_defs:
            cols_to_merge = [monthly_cols[m] for m in months_list]
            acq_dfs_to_concat = [monthly_acq_dfs[m] for m in months_list]
            if s_name == "DJF" and year > 2019:
                cols_to_merge = [dec_prev_col] + cols_to_merge
                if dec_prev_acq_df is not None and len(dec_prev_acq_df) > 0:
                    acq_dfs_to_concat = [dec_prev_acq_df] + acq_dfs_to_concat

            s_col = cols_to_merge[0]
            for c in cols_to_merge[1:]:
                s_col = s_col.merge(c)

            df_acq_s = pd.concat(acq_dfs_to_concat, ignore_index=True) if acq_dfs_to_concat else pd.DataFrame()
            base_s = {"season_year": year, "season": s_name, "is_complete_season": is_complete}
            st_rows, sp_rows = reduce_window_stats(
                s_col, df_acq_s, base_s, aoi, strata_masks, tot_px_by_scale, tracker,
                stat_kind="seasonal_stats", initial_tile_scale=t_scale,
            )
            seasonal_stat_rows.extend(st_rows)
            for r in sp_rows:
                r["window_type"] = "seasonal"
                r["year"] = year
                r["month"] = np.nan
            sampling_rows.extend(sp_rows)
            print(f"  [{year}-{s_name}] complete={is_complete}, acq={len(df_acq_s)}")

        df_m = pd.DataFrame(monthly_stat_rows)
        df_s = pd.DataFrame(seasonal_stat_rows)
        df_samp = pd.DataFrame(sampling_rows)
        df_acq_yr = pd.concat([monthly_acq_dfs[m] for m in range(1, 13)], ignore_index=True)

        write_year_checkpoint_and_manifest(year, config_fp, df_m, df_s, df_samp, df_acq_yr)
        print(f"[OK] Year {year} validated and checkpointed.")

        dec_prev_col = monthly_cols[12]
        dec_prev_acq_df = monthly_acq_dfs[12]

    # Merge all 7 years into final output tables if complete
    if years == list(range(2019, 2026)):
        m_all = pd.concat([pd.read_csv(year_checkpoint_paths(y)["monthly"]) for y in years], ignore_index=True)
        s_all = pd.concat([pd.read_csv(year_checkpoint_paths(y)["seasonal"]) for y in years], ignore_index=True)
        sp_all = pd.concat([pd.read_csv(year_checkpoint_paths(y)["sampling"]) for y in years], ignore_index=True)
        aq_all = pd.concat([pd.read_csv(year_checkpoint_paths(y)["acquisitions"]) for y in years], ignore_index=True)

        out_dir = PROJECT_ROOT / "outputs" / "tables"
        atomic_write_csv(m_all, out_dir / "sentinel2_stratified_indices_monthly.csv")
        atomic_write_csv(s_all, out_dir / "sentinel2_stratified_indices_seasonal.csv")
        atomic_write_csv(sp_all, out_dir / "sentinel2_temporal_sampling_summary.csv")
        atomic_write_csv(aq_all, out_dir / "sentinel2_physical_acquisitions_2019_2025.csv")
        print("\n[SUCCESS] Merged 2019-2025 production tables written to outputs/tables/.")

    print("\n=== GEE REQUEST ACCOUNTING ===")
    for k, v in tracker.counts.items():
        print(f"  {k:32s}: {v}")
    print(f"  {'total_structural_requests':32s}: {tracker.total_structural()}")


def main():
    parser = argparse.ArgumentParser(description="Sentinel-2 2019-2025 Stratified Index Production Pipeline")
    parser.add_argument("--years", type=int, nargs="+", default=list(range(2019, 2026)))
    parser.add_argument("--pace-sec", type=float, default=1.0)
    args = parser.parse_args()
    run_production(years=sorted(args.years), pace_sec=args.pace_sec)


if __name__ == "__main__":
    main()
