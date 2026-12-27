"""
Validation Suite for Full-Period Sentinel-2 Stratified Index Outputs (2019-2025)
================================================================================
Verifies:
1. Row & key completeness: 420 monthly rows (84 x 5), 140 seasonal rows (28 x 5),
   560 sampling rows, and 1,044 physical acquisitions.
2. Exact 1:1 acquisition-inventory match against outputs/tables/sentinel2_raw_scenes.csv
   using (spacecraft, id_part0) -> 1,044 unique acquisitions, 3,188 granules, 8 SCL fallbacks.
3. DJF 2019 partial-season boundary (is_complete_season == False only for DJF 2019).
4. Per-index spatial coverage invariants (valid_pixels <= total_stratum_pixels,
   valid_fraction in [0, 1], index bounds [-1, 1], NaN only when valid_pixels == 0).
5. Cross-table consistency between temporal sampling histograms and NDVI_zero_obs_pixels,
   plus reporting whether the 4 indices differ in valid_pixels anywhere.
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]
INDEX_NAMES = ["NDVI", "NDWI", "MNDWI", "NDTI"]
STRATA_ORDER = ["cropland", "tree_cover", "water_wetland", "built_up", "other"]
SEASONS_ORDER = ["DJF", "MAM", "JJAS", "ON"]


def validate_all(tables_dir: Path = None) -> dict:
    if tables_dir is None:
        tables_dir = PROJECT_ROOT / "outputs" / "tables"

    p_m = tables_dir / "sentinel2_stratified_indices_monthly.csv"
    p_s = tables_dir / "sentinel2_stratified_indices_seasonal.csv"
    p_sp = tables_dir / "sentinel2_temporal_sampling_summary.csv"
    p_acq = tables_dir / "sentinel2_physical_acquisitions_2019_2025.csv"
    p_raw = PROJECT_ROOT / "outputs" / "tables" / "sentinel2_raw_scenes.csv"

    for p in [p_m, p_s, p_sp, p_acq, p_raw]:
        if not p.exists():
            raise FileNotFoundError(f"Required validation input missing: {p}")

    df_m = pd.read_csv(p_m)
    df_s = pd.read_csv(p_s)
    df_sp = pd.read_csv(p_sp)
    df_acq = pd.read_csv(p_acq)
    df_raw = pd.read_csv(p_raw)

    # 1. Row & key completeness
    assert len(df_m) == 420, f"Expected 420 monthly rows, got {len(df_m)}"
    assert len(df_s) == 140, f"Expected 140 seasonal rows, got {len(df_s)}"
    assert len(df_sp) == 560, f"Expected 560 sampling rows, got {len(df_sp)}"
    assert not df_m.duplicated(["year", "month", "stratum"]).any(), "Duplicate monthly keys"
    assert not df_s.duplicated(["season_year", "season", "stratum"]).any(), "Duplicate seasonal keys"
    assert set(df_m["stratum"].unique()) == set(STRATA_ORDER), "Monthly strata mismatch"
    assert set(df_s["stratum"].unique()) == set(STRATA_ORDER), "Seasonal strata mismatch"

    # 2. Acquisition inventory 1:1 check against sentinel2_raw_scenes.csv
    df_raw["id_part0"] = df_raw["id"].str.split("_").str[0]
    df_raw["acq_key"] = df_raw["spacecraft"] + "_" + df_raw["id_part0"]
    expected_keys = set(df_raw["acq_key"].unique())

    assert len(df_acq) == 1044, f"Expected 1,044 acquisitions, got {len(df_acq)}"
    assert df_acq["acq_key"].nunique() == 1044, "Duplicate acq_key found"
    assert set(df_acq["acq_key"]) == expected_keys, "1:1 acq_key mismatch with sentinel2_raw_scenes.csv"
    assert int(df_acq["granule_count"].sum()) == 3188, f"Expected 3,188 granules, got {df_acq['granule_count'].sum()}"
    assert int(df_acq["scl_fallback_granules"].sum()) == 8, f"Expected 8 SCL fallbacks, got {df_acq['scl_fallback_granules'].sum()}"

    # 3. DJF 2019 partial-season boundary check
    djf_19 = df_s[(df_s["season_year"] == 2019) & (df_s["season"] == "DJF")]
    other_s = df_s[~((df_s["season_year"] == 2019) & (df_s["season"] == "DJF"))]
    assert (~djf_19["is_complete_season"]).all(), "DJF 2019 must have is_complete_season=False"
    assert other_s["is_complete_season"].all(), "All seasons except DJF 2019 must have is_complete_season=True"

    # 4. Per-index spatial coverage & range checks
    index_vp_diffs = 0
    for name, df in [("monthly", df_m), ("seasonal", df_s)]:
        for idx in INDEX_NAMES:
            vp = df[f"{idx}_valid_pixels"]
            zp = df[f"{idx}_zero_obs_pixels"]
            vf = df[f"{idx}_valid_fraction"]
            tot = df["total_stratum_pixels"]
            assert (vp >= 0).all() and (vp <= tot).all(), f"{name} {idx}_valid_pixels out of bounds"
            assert (vp + zp == tot).all(), f"{name} {idx} valid+zero != total"
            assert (vf >= 0.0).all() and (vf <= 1.0).all(), f"{name} {idx}_valid_fraction out of [0,1]"

            has_obs = vp > 0
            for stat in ["median", "mean", "std", "min", "max"]:
                col = f"{idx}_{stat}"
                assert not df.loc[has_obs, col].isna().any(), f"{name} {col} has NaN where valid_pixels > 0"
                assert df.loc[~has_obs, col].isna().all(), f"{name} {col} non-NaN where valid_pixels == 0"
            if has_obs.any():
                assert (df.loc[has_obs, f"{idx}_min"] >= -1.0001).all(), f"{name} {idx}_min < -1"
                assert (df.loc[has_obs, f"{idx}_max"] <= 1.0001).all(), f"{name} {idx}_max > 1"

        # Check if any index differs from NDVI valid pixels
        for idx in ["NDWI", "MNDWI", "NDTI"]:
            index_vp_diffs += int((df[f"{idx}_valid_pixels"] != df["NDVI_valid_pixels"]).sum())

    # 5. Cross-table sampling consistency
    assert (df_sp["ndvi_hist_sum_pixels"] == df_sp["total_stratum_pixels"]).all(), "Histogram sum mismatch"
    m_sp = df_sp[df_sp["window_type"] == "monthly"].sort_values(["year", "month", "stratum"]).reset_index(drop=True)
    m_st = df_m.sort_values(["year", "month", "stratum"]).reset_index(drop=True)
    assert (m_sp["ndvi_obs_0_px"] == m_st["NDVI_zero_obs_pixels"]).all(), "Monthly obs_0 != NDVI_zero_obs_pixels"

    s_sp = df_sp[df_sp["window_type"] == "seasonal"].sort_values(["season_year", "season", "stratum"]).reset_index(drop=True)
    s_st = df_s.sort_values(["season_year", "season", "stratum"]).reset_index(drop=True)
    assert (s_sp["ndvi_obs_0_px"] == s_st["NDVI_zero_obs_pixels"]).all(), "Seasonal obs_0 != NDVI_zero_obs_pixels"

    summary = {
        "monthly_rows": len(df_m),
        "seasonal_rows": len(df_s),
        "sampling_rows": len(df_sp),
        "acquisitions": len(df_acq),
        "granules": int(df_acq["granule_count"].sum()),
        "scl_fallbacks": int(df_acq["scl_fallback_granules"].sum()),
        "index_valid_pixel_diff_rows": index_vp_diffs,
    }
    print("[SUCCESS] ALL SENTINEL-2 PRODUCTION VALIDATION CHECKS PASSED:")
    for k, v in summary.items():
        print(f"  {k:30s}: {v}")
    return summary


if __name__ == "__main__":
    validate_all()
