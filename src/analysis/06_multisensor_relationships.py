"""
Stage 4B: Multisensor Statistical Relationships (2019-2025)
===========================================================
Pure local Python statistical analysis (zero GEE requests, zero ML) using:
- outputs/tables/multisensor_monthly_integrated_2019_2025.csv (756 rows)
- outputs/tables/multisensor_seasonal_integrated_2019_2025.csv (252 rows)
- outputs/tables/sentinel1_hydroclimate_matchup.csv (615 scenes)
- outputs/tables/sentinel1_seasonal_anomalies.csv (1,845 rows)

Scientific Controls (Decision 017):
- Core strata only: 'cropland', 'tree_cover', 'water_wetland'.
- Sentinel-1 tracks ('ASCENDING_41', 'DESCENDING_77', 'ASCENDING_143') kept separate.
- Partial DJF 2019 excluded from complete-season analyses.
- Spearman rank correlation (primary) + Pearson correlation (secondary).
- Benjamini-Hochberg FDR correction applied within each analysis family.
- Raw-level vs. anomaly-level relationships kept strictly distinct.
- Sensitivity checks for missing S1 months and S2 monsoon observation coverage.

Outputs:
- outputs/tables/multisensor_monthly_correlations.csv
- outputs/tables/multisensor_seasonal_correlations.csv
- outputs/tables/multisensor_antecedent_rainfall_correlations.csv
- outputs/tables/multisensor_relationships_summary.csv
- outputs/figures/multisensor_correlation_heatmaps_2019_2025.png
- outputs/figures/multisensor_key_relationships_2019_2025.png
- docs/multisensor_relationships_qc_report.md
"""

from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TRACKS_ORDER = ["ASCENDING_41", "DESCENDING_77", "ASCENDING_143"]
CORE_STRATA = ["cropland", "tree_cover", "water_wetland"]
TRACK_COLORS = {"ASCENDING_41": "#1f77b4", "DESCENDING_77": "#2ca02c", "ASCENDING_143": "#d95f02"}


def corr_pair(x: pd.Series, y: pd.Series) -> dict:
    """Compute Spearman (primary) and Pearson (secondary) correlations on pairwise-complete data."""
    valid = x.notna() & y.notna()
    xv = x[valid].astype(float).values
    yv = y[valid].astype(float).values
    n = int(len(xv))
    if n < 3 or np.std(xv) == 0 or np.std(yv) == 0:
        return {
            "n": n,
            "spearman_rho": np.nan,
            "spearman_p_raw": np.nan,
            "pearson_r": np.nan,
            "pearson_p_raw": np.nan,
        }
    rho, sp_p = stats.spearmanr(xv, yv)
    r, pr_p = stats.pearsonr(xv, yv)
    return {
        "n": n,
        "spearman_rho": float(rho),
        "spearman_p_raw": float(sp_p),
        "pearson_r": float(r),
        "pearson_p_raw": float(pr_p),
    }


def apply_bh_fdr(df: pd.DataFrame, family_col: str = "family") -> pd.DataFrame:
    """Apply Benjamini-Hochberg FDR within each analysis family."""
    df = df.copy()
    df["spearman_p_fdr_bh"] = np.nan
    df["pearson_p_fdr_bh"] = np.nan

    for fam, idx in df.groupby(family_col).groups.items():
        sub = df.loc[idx]
        for pcol, adj_col in [("spearman_p_raw", "spearman_p_fdr_bh"), ("pearson_p_raw", "pearson_p_fdr_bh")]:
            valid_mask = sub[pcol].notna()
            if valid_mask.any():
                adj = stats.false_discovery_control(sub.loc[valid_mask, pcol].values, method="bh")
                df.loc[sub.index[valid_mask], adj_col] = adj

    df["spearman_sig_fdr_05"] = df["spearman_p_fdr_bh"] < 0.05
    df["pearson_sig_fdr_05"] = df["pearson_p_fdr_bh"] < 0.05
    return df


def analyze_monthly(df_m: pd.DataFrame) -> pd.DataFrame:
    """Compute monthly correlations across all 3 families, raw vs. anomaly, and S2 coverage sensitivity."""
    specs = [
        # Family 1: Radar-Rainfall
        ("monthly_radar_rainfall", "anomaly_vs_anomaly", "s1_vv_anom_2019_2025_db", "chirps_anom_2019_2025_mm"),
        ("monthly_radar_rainfall", "anomaly_vs_anomaly", "s1_vh_anom_2019_2025_db", "chirps_anom_2019_2025_mm"),
        ("monthly_radar_rainfall", "anomaly_vs_raw_climate", "s1_vv_anom_2019_2025_db", "chirps_rainfall_mm"),
        ("monthly_radar_rainfall", "anomaly_vs_raw_climate", "s1_vh_anom_2019_2025_db", "chirps_rainfall_mm"),
        ("monthly_radar_rainfall", "raw_vs_raw", "s1_vv_db", "chirps_rainfall_mm"),
        ("monthly_radar_rainfall", "raw_vs_raw", "s1_vh_db", "chirps_rainfall_mm"),
        # Family 2: Radar-Soil Water
        ("monthly_radar_soil_water", "anomaly_vs_anomaly", "s1_vv_anom_2019_2025_db", "era5_swvl1_anom_2019_2025_m3m3"),
        ("monthly_radar_soil_water", "anomaly_vs_anomaly", "s1_vh_anom_2019_2025_db", "era5_swvl1_anom_2019_2025_m3m3"),
        ("monthly_radar_soil_water", "anomaly_vs_anomaly", "s1_vv_anom_2019_2025_db", "era5_swvl2_anom_2019_2025_m3m3"),
        ("monthly_radar_soil_water", "anomaly_vs_anomaly", "s1_vh_anom_2019_2025_db", "era5_swvl2_anom_2019_2025_m3m3"),
        ("monthly_radar_soil_water", "anomaly_vs_raw_climate", "s1_vv_anom_2019_2025_db", "era5_swvl1_mean_m3m3"),
        ("monthly_radar_soil_water", "anomaly_vs_raw_climate", "s1_vh_anom_2019_2025_db", "era5_swvl1_mean_m3m3"),
        ("monthly_radar_soil_water", "raw_vs_raw", "s1_vv_db", "era5_swvl1_mean_m3m3"),
        ("monthly_radar_soil_water", "raw_vs_raw", "s1_vh_db", "era5_swvl1_mean_m3m3"),
        # Family 3: Radar-Optical (Primary: NDVI & MNDWI)
        ("monthly_radar_optical", "anomaly_vs_anomaly", "s1_vv_anom_2019_2025_db", "s2_NDVI_anom_2019_2025"),
        ("monthly_radar_optical", "anomaly_vs_anomaly", "s1_vh_anom_2019_2025_db", "s2_NDVI_anom_2019_2025"),
        ("monthly_radar_optical", "anomaly_vs_anomaly", "s1_vh_vv_anom_2019_2025_db", "s2_NDVI_anom_2019_2025"),
        ("monthly_radar_optical", "anomaly_vs_anomaly", "s1_vv_anom_2019_2025_db", "s2_MNDWI_anom_2019_2025"),
        ("monthly_radar_optical", "anomaly_vs_anomaly", "s1_vh_anom_2019_2025_db", "s2_MNDWI_anom_2019_2025"),
        ("monthly_radar_optical", "anomaly_vs_anomaly", "s1_vh_vv_anom_2019_2025_db", "s2_MNDWI_anom_2019_2025"),
        ("monthly_radar_optical", "raw_vs_raw", "s1_vv_db", "s2_NDVI_median"),
        ("monthly_radar_optical", "raw_vs_raw", "s1_vh_db", "s2_NDVI_median"),
        ("monthly_radar_optical", "raw_vs_raw", "s1_vh_vv_db", "s2_NDVI_median"),
        ("monthly_radar_optical", "raw_vs_raw", "s1_vv_db", "s2_MNDWI_median"),
        ("monthly_radar_optical", "raw_vs_raw", "s1_vh_db", "s2_MNDWI_median"),
        ("monthly_radar_optical", "raw_vs_raw", "s1_vh_vv_db", "s2_MNDWI_median"),
    ]

    rows = []
    for subset_label, mask_fn in [
        ("all_valid_months", lambda d: pd.Series(True, index=d.index)),
        ("s2_high_coverage_subset", lambda d: (d["s2_NDVI_valid_fraction"] >= 0.80) & (d["s2_ndvi_valid_acq_count_mean"] >= 2.0)),
    ]:
        sub_all = df_m[mask_fn(df_m)].copy()
        for track in TRACKS_ORDER:
            for stratum in CORE_STRATA:
                grp = sub_all[(sub_all["track_group"] == track) & (sub_all["stratum"] == stratum)]
                for fam, mode, xcol, ycol in specs:
                    if subset_label == "s2_high_coverage_subset" and fam != "monthly_radar_optical":
                        continue
                    res = corr_pair(grp[xcol], grp[ycol])
                    rows.append({
                        "subset": subset_label,
                        "family": fam if subset_label == "all_valid_months" else "monthly_radar_optical_s2_qc",
                        "comparison_mode": mode,
                        "track_group": track,
                        "stratum": stratum,
                        "s1_var": xcol,
                        "target_var": ycol,
                        **res,
                    })
    return apply_bh_fdr(pd.DataFrame(rows), family_col="family")


def analyze_seasonal(df_s: pd.DataFrame) -> pd.DataFrame:
    """Compute complete-season (excluding DJF 2019, n=27) seasonal correlations."""
    complete = df_s[df_s["is_complete_season"]].copy()
    specs = [
        ("seasonal_radar_rainfall", "anomaly_vs_anomaly", "s1_vv_anom_2019_2025_db", "chirps_anom_2019_2025_mm"),
        ("seasonal_radar_rainfall", "anomaly_vs_anomaly", "s1_vh_anom_2019_2025_db", "chirps_anom_2019_2025_mm"),
        ("seasonal_radar_rainfall", "raw_vs_raw", "s1_vv_db", "chirps_rainfall_mm"),
        ("seasonal_radar_rainfall", "raw_vs_raw", "s1_vh_db", "chirps_rainfall_mm"),
        ("seasonal_radar_soil_water", "anomaly_vs_anomaly", "s1_vv_anom_2019_2025_db", "era5_swvl1_anom_2019_2025_m3m3"),
        ("seasonal_radar_soil_water", "anomaly_vs_anomaly", "s1_vh_anom_2019_2025_db", "era5_swvl1_anom_2019_2025_m3m3"),
        ("seasonal_radar_soil_water", "anomaly_vs_anomaly", "s1_vv_anom_2019_2025_db", "era5_swvl2_anom_2019_2025_m3m3"),
        ("seasonal_radar_soil_water", "anomaly_vs_anomaly", "s1_vh_anom_2019_2025_db", "era5_swvl2_anom_2019_2025_m3m3"),
        ("seasonal_radar_optical", "anomaly_vs_anomaly", "s1_vv_anom_2019_2025_db", "s2_NDVI_anom_2019_2025"),
        ("seasonal_radar_optical", "anomaly_vs_anomaly", "s1_vh_anom_2019_2025_db", "s2_NDVI_anom_2019_2025"),
        ("seasonal_radar_optical", "anomaly_vs_anomaly", "s1_vh_vv_anom_2019_2025_db", "s2_NDVI_anom_2019_2025"),
        ("seasonal_radar_optical", "anomaly_vs_anomaly", "s1_vv_anom_2019_2025_db", "s2_MNDWI_anom_2019_2025"),
        ("seasonal_radar_optical", "anomaly_vs_anomaly", "s1_vh_anom_2019_2025_db", "s2_MNDWI_anom_2019_2025"),
        ("seasonal_radar_optical", "anomaly_vs_anomaly", "s1_vh_vv_anom_2019_2025_db", "s2_MNDWI_anom_2019_2025"),
        ("seasonal_radar_optical", "raw_vs_raw", "s1_vv_db", "s2_NDVI_median"),
        ("seasonal_radar_optical", "raw_vs_raw", "s1_vh_db", "s2_NDVI_median"),
        ("seasonal_radar_optical", "raw_vs_raw", "s1_vv_db", "s2_MNDWI_median"),
        ("seasonal_radar_optical", "raw_vs_raw", "s1_vh_db", "s2_MNDWI_median"),
    ]
    rows = []
    for track in TRACKS_ORDER:
        for stratum in CORE_STRATA:
            grp = complete[(complete["track_group"] == track) & (complete["stratum"] == stratum)]
            for fam, mode, xcol, ycol in specs:
                res = corr_pair(grp[xcol], grp[ycol])
                rows.append({
                    "season_scope": "complete_seasons_2019_2025_excl_DJF2019",
                    "family": fam,
                    "comparison_mode": mode,
                    "track_group": track,
                    "stratum": stratum,
                    "s1_var": xcol,
                    "target_var": ycol,
                    **res,
                })
    return apply_bh_fdr(pd.DataFrame(rows), family_col="family")


def analyze_antecedent_rainfall(df_m: pd.DataFrame) -> pd.DataFrame:
    """Scene-level and monthly track-mean antecedent 3d/7d/12d rainfall vs. S1 backscatter & anomalies."""
    tdir = PROJECT_ROOT / "outputs" / "tables"
    df_match = pd.read_csv(tdir / "sentinel1_hydroclimate_matchup.csv")
    df_anom = pd.read_csv(tdir / "sentinel1_seasonal_anomalies.csv")

    assert len(df_match) == 615 and not df_match["scene_id"].duplicated().any()
    assert len(df_anom) == 1845 and not df_anom.duplicated(["scene_id", "stratum"]).any()

    # Join 3d, 7d, 12d antecedent rainfall onto scene-level stratified anomalies
    m_cols = ["scene_id", "antecedent_rainfall_3d_mm", "antecedent_rainfall_7d_mm"]
    df_scene = pd.merge(df_anom, df_match[m_cols], on="scene_id", how="left", validate="many_to_one")
    assert df_scene["antecedent_rainfall_3d_mm"].isna().sum() == 0

    rows = []
    # 1. Scene-level correlations
    scene_specs = [
        ("antecedent_scene_level", "harmonic_anom_vs_raw_rain", "vv_harmonic_anomaly_db", "antecedent_rainfall_3d_mm"),
        ("antecedent_scene_level", "harmonic_anom_vs_raw_rain", "vh_harmonic_anomaly_db", "antecedent_rainfall_3d_mm"),
        ("antecedent_scene_level", "harmonic_anom_vs_raw_rain", "vv_harmonic_anomaly_db", "antecedent_rainfall_7d_mm"),
        ("antecedent_scene_level", "harmonic_anom_vs_raw_rain", "vh_harmonic_anomaly_db", "antecedent_rainfall_7d_mm"),
        ("antecedent_scene_level", "harmonic_anom_vs_raw_rain", "vv_harmonic_anomaly_db", "antecedent_rainfall_12d_mm"),
        ("antecedent_scene_level", "harmonic_anom_vs_raw_rain", "vh_harmonic_anomaly_db", "antecedent_rainfall_12d_mm"),
        ("antecedent_scene_level", "harmonic_anom_vs_harmonic_rain_anom", "vv_harmonic_anomaly_db", "rainfall_12d_harmonic_anomaly_mm"),
        ("antecedent_scene_level", "harmonic_anom_vs_harmonic_rain_anom", "vh_harmonic_anomaly_db", "rainfall_12d_harmonic_anomaly_mm"),
        ("antecedent_scene_level", "raw_vs_raw", "vv_db", "antecedent_rainfall_12d_mm"),
        ("antecedent_scene_level", "raw_vs_raw", "vh_db", "antecedent_rainfall_12d_mm"),
    ]
    for track in TRACKS_ORDER:
        for stratum in CORE_STRATA:
            grp = df_scene[(df_scene["track_group"] == track) & (df_scene["stratum"] == stratum)]
            for fam, mode, xcol, ycol in scene_specs:
                res = corr_pair(grp[xcol], grp[ycol])
                rows.append({
                    "temporal_level": "scene",
                    "family": fam,
                    "comparison_mode": mode,
                    "track_group": track,
                    "stratum": stratum,
                    "s1_var": xcol,
                    "rainfall_var": ycol,
                    "contributing_scenes": int(len(grp)),
                    **res,
                })

    # 2. Monthly track-aggregated antecedent rainfall (mean across scenes in track-month)
    df_match["date"] = pd.to_datetime(df_match["date"])
    df_match["year"] = df_match["date"].dt.year
    df_match["month"] = df_match["date"].dt.month
    ant_m = (
        df_match.groupby(["track_group", "year", "month"], as_index=False)
        .agg(
            ant_rain_3d_mean_mm=("antecedent_rainfall_3d_mm", "mean"),
            ant_rain_7d_mean_mm=("antecedent_rainfall_7d_mm", "mean"),
            ant_rain_12d_mean_mm=("antecedent_rainfall_12d_mm", "mean"),
            ant_n_scenes=("scene_id", "count"),
        )
    )
    df_m_ant = pd.merge(df_m, ant_m, on=["track_group", "year", "month"], how="left", validate="many_to_one")

    monthly_specs = [
        ("antecedent_monthly_agg", "monthly_anom_vs_track_mean_ant_rain", "s1_vv_anom_2019_2025_db", "ant_rain_3d_mean_mm"),
        ("antecedent_monthly_agg", "monthly_anom_vs_track_mean_ant_rain", "s1_vh_anom_2019_2025_db", "ant_rain_3d_mean_mm"),
        ("antecedent_monthly_agg", "monthly_anom_vs_track_mean_ant_rain", "s1_vv_anom_2019_2025_db", "ant_rain_7d_mean_mm"),
        ("antecedent_monthly_agg", "monthly_anom_vs_track_mean_ant_rain", "s1_vh_anom_2019_2025_db", "ant_rain_7d_mean_mm"),
        ("antecedent_monthly_agg", "monthly_anom_vs_track_mean_ant_rain", "s1_vv_anom_2019_2025_db", "ant_rain_12d_mean_mm"),
        ("antecedent_monthly_agg", "monthly_anom_vs_track_mean_ant_rain", "s1_vh_anom_2019_2025_db", "ant_rain_12d_mean_mm"),
        ("antecedent_monthly_agg", "raw_vs_raw", "s1_vv_db", "ant_rain_12d_mean_mm"),
        ("antecedent_monthly_agg", "raw_vs_raw", "s1_vh_db", "ant_rain_12d_mean_mm"),
    ]
    for track in TRACKS_ORDER:
        for stratum in CORE_STRATA:
            grp = df_m_ant[(df_m_ant["track_group"] == track) & (df_m_ant["stratum"] == stratum)]
            n_scenes_total = int(grp["ant_n_scenes"].dropna().sum())
            for fam, mode, xcol, ycol in monthly_specs:
                res = corr_pair(grp[xcol], grp[ycol])
                rows.append({
                    "temporal_level": "monthly_track_mean",
                    "family": fam,
                    "comparison_mode": mode,
                    "track_group": track,
                    "stratum": stratum,
                    "s1_var": xcol,
                    "rainfall_var": ycol,
                    "contributing_scenes": n_scenes_total,
                    **res,
                })

    return apply_bh_fdr(pd.DataFrame(rows), family_col="family")


def build_summary_table(df_mc: pd.DataFrame, df_ac: pd.DataFrame) -> pd.DataFrame:
    """Summarize primary anomaly-level relationships across the 3 tracks per stratum."""
    m_anom = df_mc[(df_mc["subset"] == "all_valid_months") & (df_mc["comparison_mode"] == "anomaly_vs_anomaly")].copy()
    s_anom = df_ac[(df_ac["temporal_level"] == "scene") & (df_ac["comparison_mode"] == "harmonic_anom_vs_harmonic_rain_anom")].copy()
    s_anom = s_anom.rename(columns={"rainfall_var": "target_var"})

    combined = pd.concat([
        m_anom[["family", "stratum", "track_group", "s1_var", "target_var", "n", "spearman_rho", "spearman_p_fdr_bh", "spearman_sig_fdr_05"]],
        s_anom[["family", "stratum", "track_group", "s1_var", "target_var", "n", "spearman_rho", "spearman_p_fdr_bh", "spearman_sig_fdr_05"]],
    ], ignore_index=True)

    summary = (
        combined.groupby(["family", "stratum", "s1_var", "target_var"], as_index=False)
        .agg(
            n_tracks=("track_group", "count"),
            rho_mean=("spearman_rho", "mean"),
            rho_min=("spearman_rho", "min"),
            rho_max=("spearman_rho", "max"),
            tracks_fdr_sig=("spearman_sig_fdr_05", "sum"),
            same_sign_all_tracks=("spearman_rho", lambda s: bool((s > 0).all() or (s < 0).all())),
        )
        .sort_values(["family", "stratum", "s1_var", "target_var"])
        .reset_index(drop=True)
    )
    return summary


def plot_figures(df_mc: pd.DataFrame, df_m: pd.DataFrame, df_ac: pd.DataFrame) -> None:
    fig_dir = PROJECT_ROOT / "outputs" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")

    # ------------------------------------------------------------------
    # Figure 1: Correlation Heatmaps (Monthly Anomaly-Anomaly vs Raw-Raw)
    # ------------------------------------------------------------------
    m_all = df_mc[df_mc["subset"] == "all_valid_months"].copy()
    m_all["row_label"] = m_all["track_group"] + " | " + m_all["stratum"] + " (n=" + m_all["n"].astype(str) + ")"

    anom_pairs = [
        ("s1_vv_anom_2019_2025_db", "chirps_anom_2019_2025_mm", "VV vs\nCHIRPS"),
        ("s1_vh_anom_2019_2025_db", "chirps_anom_2019_2025_mm", "VH vs\nCHIRPS"),
        ("s1_vv_anom_2019_2025_db", "era5_swvl1_anom_2019_2025_m3m3", "VV vs\nSWVL1"),
        ("s1_vh_anom_2019_2025_db", "era5_swvl1_anom_2019_2025_m3m3", "VH vs\nSWVL1"),
        ("s1_vv_anom_2019_2025_db", "s2_NDVI_anom_2019_2025", "VV vs\nNDVI"),
        ("s1_vh_anom_2019_2025_db", "s2_NDVI_anom_2019_2025", "VH vs\nNDVI"),
        ("s1_vh_vv_anom_2019_2025_db", "s2_NDVI_anom_2019_2025", "VH/VV vs\nNDVI"),
        ("s1_vv_anom_2019_2025_db", "s2_MNDWI_anom_2019_2025", "VV vs\nMNDWI"),
        ("s1_vh_anom_2019_2025_db", "s2_MNDWI_anom_2019_2025", "VH vs\nMNDWI"),
        ("s1_vh_vv_anom_2019_2025_db", "s2_MNDWI_anom_2019_2025", "VH/VV vs\nMNDWI"),
    ]
    raw_pairs = [
        ("s1_vv_db", "chirps_rainfall_mm", "VV vs\nCHIRPS"),
        ("s1_vh_db", "chirps_rainfall_mm", "VH vs\nCHIRPS"),
        ("s1_vv_db", "era5_swvl1_mean_m3m3", "VV vs\nSWVL1"),
        ("s1_vh_db", "era5_swvl1_mean_m3m3", "VH vs\nSWVL1"),
        ("s1_vv_db", "s2_NDVI_median", "VV vs\nNDVI"),
        ("s1_vh_db", "s2_NDVI_median", "VH vs\nNDVI"),
        ("s1_vh_vv_db", "s2_NDVI_median", "VH/VV vs\nNDVI"),
        ("s1_vv_db", "s2_MNDWI_median", "VV vs\nMNDWI"),
        ("s1_vh_db", "s2_MNDWI_median", "VH vs\nMNDWI"),
        ("s1_vh_vv_db", "s2_MNDWI_median", "VH/VV vs\nMNDWI"),
    ]

    row_keys = [(t, s) for t in TRACKS_ORDER for s in CORE_STRATA]
    fig, axes = plt.subplots(1, 2, figsize=(17.5, 6.8), dpi=300, sharey=True)

    for ax, pairs, title in [
        (axes[0], anom_pairs, "(a) Monthly De-Seasonalized Anomalies (Spearman $\\rho$; * FDR < 0.05)"),
        (axes[1], raw_pairs, "(b) Monthly Raw Values / Seasonal Co-Cycle (Spearman $\\rho$; * FDR < 0.05)"),
    ]:
        mat = np.zeros((len(row_keys), len(pairs)))
        sig = np.zeros((len(row_keys), len(pairs)), dtype=bool)
        ylabels = []
        for r_i, (t, s) in enumerate(row_keys):
            n_val = int(m_all[(m_all["track_group"] == t) & (m_all["stratum"] == s)]["n"].iloc[0])
            ylabels.append(f"{t} | {s} (n={n_val})")
            for c_i, (xcol, ycol, _) in enumerate(pairs):
                row = m_all[(m_all["track_group"] == t) & (m_all["stratum"] == s) & (m_all["s1_var"] == xcol) & (m_all["target_var"] == ycol)].iloc[0]
                mat[r_i, c_i] = row["spearman_rho"]
                sig[r_i, c_i] = bool(row["spearman_sig_fdr_05"])

        im = ax.imshow(mat, cmap="RdBu_r", vmin=-0.85, vmax=0.85, aspect="auto")
        ax.set_xticks(np.arange(len(pairs)))
        ax.set_xticklabels([p[2] for p in pairs], fontsize=8.5)
        ax.set_yticks(np.arange(len(row_keys)))
        ax.set_yticklabels(ylabels, fontsize=8.5)
        ax.set_title(title, fontweight="bold", fontsize=10.5)
        for r_i in range(len(row_keys)):
            for c_i in range(len(pairs)):
                val = mat[r_i, c_i]
                star = "*" if sig[r_i, c_i] else ""
                txt_col = "white" if abs(val) > 0.48 else "black"
                ax.text(c_i, r_i, f"{val:+.2f}{star}", ha="center", va="center", fontsize=8, color=txt_col, fontweight="bold" if star else "normal")

    fig.subplots_adjust(left=0.19, right=0.90, top=0.87, bottom=0.14, wspace=0.06)
    cax = fig.add_axes([0.915, 0.14, 0.016, 0.73])
    cbar = fig.colorbar(im, cax=cax)
    cbar.set_label("Spearman Rank Correlation ($\\rho$)", fontsize=9.5)
    fig.suptitle("Multisensor Monthly Correlation Structure: Anomalies vs. Raw Values (2019–2025; Tracks Separate)",
                 fontsize=12.5, fontweight="bold", y=0.98)
    fig.savefig(fig_dir / "multisensor_correlation_heatmaps_2019_2025.png", dpi=300)
    plt.close(fig)

    # ------------------------------------------------------------------
    # Figure 2: Key Anomaly Relationships by Stratum & Track (2x3)
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 9.0), dpi=300)
    row_specs = [
        ("s2_MNDWI_anom_2019_2025", "s1_vh_anom_2019_2025_db", "S2 MNDWI Anomaly", r"S1 $\Delta\sigma^0_{\mathrm{VH}}$ (dB)"),
        ("chirps_anom_2019_2025_mm", "s1_vh_anom_2019_2025_db", "CHIRPS Monthly Rainfall Anomaly (mm)", r"S1 $\Delta\sigma^0_{\mathrm{VH}}$ (dB)"),
    ]
    for r_i, (xcol, ycol, xlabel, ylabel) in enumerate(row_specs):
        for c_i, stratum in enumerate(CORE_STRATA):
            ax = axes[r_i, c_i]
            for track in TRACKS_ORDER:
                sub = df_m[(df_m["track_group"] == track) & (df_m["stratum"] == stratum)].dropna(subset=[xcol, ycol])
                res = corr_pair(sub[xcol], sub[ycol])
                ax.scatter(sub[xcol], sub[ycol], color=TRACK_COLORS[track], alpha=0.55, s=22,
                           label=f"{track} (n={res['n']}, $\\rho$={res['spearman_rho']:+.2f})")
            ax.axhline(0, color="gray", linewidth=0.8, linestyle="--")
            ax.axvline(0, color="gray", linewidth=0.8, linestyle="--")
            if r_i == 0:
                ax.set_title(f"Stratum: {stratum}", fontweight="bold", fontsize=11)
            ax.set_xlabel(xlabel, fontsize=9)
            if c_i == 0:
                ax.set_ylabel(ylabel, fontsize=9.5, fontweight="bold")
            ax.legend(loc="best", fontsize=7.5, frameon=True)

    fig.suptitle("Selected Monthly Anomaly Relationships by Core Stratum and Orbit Track (2019–2025)",
                 fontsize=12.5, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(fig_dir / "multisensor_key_relationships_2019_2025.png", dpi=300)
    plt.close(fig)
    print("[OK] Saved 2 Stage 4B figures to outputs/figures/.")


def run_qc(df_mc: pd.DataFrame, df_sc: pd.DataFrame, df_ac: pd.DataFrame, df_sum: pd.DataFrame) -> list[str]:
    assert len(df_mc) > 0 and len(df_sc) > 0 and len(df_ac) > 0 and len(df_sum) > 0
    assert not df_mc.duplicated(["subset", "family", "comparison_mode", "track_group", "stratum", "s1_var", "target_var"]).any()
    assert not df_sc.duplicated(["family", "comparison_mode", "track_group", "stratum", "s1_var", "target_var"]).any()
    assert not df_ac.duplicated(["temporal_level", "family", "comparison_mode", "track_group", "stratum", "s1_var", "rainfall_var"]).any()

    # Check sample sizes for all_valid_months: 84 for T41/T143, 81 for T77
    m_all = df_mc[df_mc["subset"] == "all_valid_months"]
    assert (m_all[m_all["track_group"] == "ASCENDING_41"]["n"] == 84).all()
    assert (m_all[m_all["track_group"] == "ASCENDING_143"]["n"] == 84).all()
    assert (m_all[m_all["track_group"] == "DESCENDING_77"]["n"] == 81).all()

    # Seasonal complete: 27 for all tracks (DJF 2019 excluded)
    assert (df_sc["n"] == 27).all()

    # Scene-level antecedent counts: 213 (T41), 211 (T143), 191 (T77)
    sc_ant = df_ac[df_ac["temporal_level"] == "scene"]
    assert (sc_ant[sc_ant["track_group"] == "ASCENDING_41"]["n"] == 213).all()
    assert (sc_ant[sc_ant["track_group"] == "ASCENDING_143"]["n"] == 211).all()
    assert (sc_ant[sc_ant["track_group"] == "DESCENDING_77"]["n"] == 191).all()

    # Check FDR >= raw p-values
    for df in (df_mc, df_sc, df_ac):
        assert (df["spearman_p_fdr_bh"] >= df["spearman_p_raw"] - 1e-12).all()
        assert (df["pearson_p_fdr_bh"] >= df["pearson_p_raw"] - 1e-12).all()

    lines = [
        "# Stage 4B Multisensor Relationships Quality Control Report (2019–2025)",
        "",
        f"- **Table Row Counts:** `multisensor_monthly_correlations.csv` (`{len(df_mc)}`), `multisensor_seasonal_correlations.csv` (`{len(df_sc)}`), `multisensor_antecedent_rainfall_correlations.csv` (`{len(df_ac)}`), `multisensor_relationships_summary.csv` (`{len(df_sum)}`).",
        "- **Key & Sample-Size Integrity:** `0` duplicate keys; monthly `n=84` (`ASCENDING_41`, `ASCENDING_143`) and `n=81` (`DESCENDING_77`, 3 missing months dropped pairwise); seasonal complete `n=27` (`DJF 2019` excluded); scene-level antecedent `n=213` / `211` / `191` (`615` total scenes).",
        "- **Multiple-Testing Correction:** Benjamini-Hochberg FDR applied within each family; `p_fdr_bh >= p_raw` verified everywhere.",
        "- **Non-Causal & Scale Caveats:** Nominal p-values do not adjust for temporal autocorrelation; repeated district climate series represent common regional forcing.",
    ]
    print("[QC PASS] All Stage 4B statistical relationship checks passed.")
    return lines


def main():
    tdir = PROJECT_ROOT / "outputs" / "tables"
    df_m = pd.read_csv(tdir / "multisensor_monthly_integrated_2019_2025.csv")
    df_s = pd.read_csv(tdir / "multisensor_seasonal_integrated_2019_2025.csv")

    df_mc = analyze_monthly(df_m)
    df_sc = analyze_seasonal(df_s)
    df_ac = analyze_antecedent_rainfall(df_m)
    df_sum = build_summary_table(df_mc, df_ac)

    qc_lines = run_qc(df_mc, df_sc, df_ac, df_sum)

    df_mc.to_csv(tdir / "multisensor_monthly_correlations.csv", index=False)
    df_sc.to_csv(tdir / "multisensor_seasonal_correlations.csv", index=False)
    df_ac.to_csv(tdir / "multisensor_antecedent_rainfall_correlations.csv", index=False)
    df_sum.to_csv(tdir / "multisensor_relationships_summary.csv", index=False)
    print("[OK] Saved 4 Stage 4B correlation tables to outputs/tables/.")

    qc_path = PROJECT_ROOT / "docs" / "multisensor_relationships_qc_report.md"
    qc_path.write_text("\n".join(qc_lines) + "\n", encoding="utf-8")
    print(f"[OK] Saved QC report to {qc_path}.")

    plot_figures(df_mc, df_m, df_ac)


if __name__ == "__main__":
    main()
