"""
Stage 7: Autocorrelation-Adjusted Statistical Robustness Assessment (2019-2025)
=============================================================================
Pure local Python validation (zero GEE requests) testing whether the principal
Stage 4B monthly anomaly relationships remain statistically credible after
accounting for temporal autocorrelation via two complementary methods:
  A. Effective sample size (N_eff) using Bretherton et al. (1999) AR(1)
     approximation on rank-transformed anomaly series, with BH-FDR within
     the original Stage 4B analysis families.
  B. Paired circular-block bootstrap (B = 5,000 replicates, SEED = 20261213)
     across block lengths L in {3, 6, 12} months on the 84-month calendar grid.

Also evaluates monthly-aggregated antecedent rainfall anomalies and documents
why irregular scene-level spacing (6 to 78 days) precludes blind AR(1) use.

Outputs:
- outputs/tables/autocorrelation_robustness_results.csv
- outputs/tables/block_bootstrap_confidence_intervals.csv
- outputs/figures/autocorrelation_robustness_comparison.png
- docs/stage7_autocorrelation_robustness_report.md
"""

from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SEED = 20261213
N_BOOT = 5000
BLOCK_LENGTHS = [3, 6, 12]
TRACKS_ORDER = ["ASCENDING_41", "DESCENDING_77", "ASCENDING_143"]


def lag1_autocorr_pairwise(arr: np.ndarray) -> float:
    """Compute lag-1 autocorrelation strictly on contiguous non-missing pairs."""
    a0 = arr[:-1]
    a1 = arr[1:]
    valid = (~np.isnan(a0)) & (~np.isnan(a1))
    if valid.sum() < 5:
        return 0.0
    x = a0[valid]
    y = a1[valid]
    if np.std(x) == 0 or np.std(y) == 0:
        return 0.0
    return float(np.corrcoef(x, y)[0, 1])


def compute_neff_and_p(x_grid: np.ndarray, y_grid: np.ndarray) -> dict:
    """
    Compute Spearman rho on valid pairs, rank-domain lag-1 autocorrelations,
    Bretherton et al. (1999) effective sample size N_eff, and adjusted two-sided p-value.
    """
    valid = (~np.isnan(x_grid)) & (~np.isnan(y_grid))
    n = int(valid.sum())
    xv = x_grid[valid]
    yv = y_grid[valid]

    rho, p_nom = stats.spearmanr(xv, yv)

    # Rank-transform on valid entries, keeping missing positions as NaN on 84-month grid
    rx_grid = np.full_like(x_grid, np.nan, dtype=float)
    ry_grid = np.full_like(y_grid, np.nan, dtype=float)
    rx_grid[valid] = stats.rankdata(xv)
    ry_grid[valid] = stats.rankdata(yv)

    r1_x = lag1_autocorr_pairwise(rx_grid)
    r1_y = lag1_autocorr_pairwise(ry_grid)
    prod = r1_x * r1_y

    if prod > 0:
        n_eff = n * (1.0 - prod) / (1.0 + prod)
    else:
        n_eff = float(n)
    n_eff = float(np.clip(n_eff, 3.0, float(n)))

    # Adjusted two-sided t-test with df = n_eff - 2
    denom = max(1.0 - rho * rho, 1e-12)
    t_adj = abs(rho) * np.sqrt((n_eff - 2.0) / denom)
    p_adj = float(2.0 * stats.t.sf(t_adj, df=n_eff - 2.0))

    return {
        "n_nominal": n,
        "spearman_rho": float(rho),
        "p_nominal": float(p_nom),
        "r1_x_rank": r1_x,
        "r1_y_rank": r1_y,
        "n_eff": n_eff,
        "neff_ratio": n_eff / n,
        "p_neff_adj": p_adj,
    }


def circular_block_bootstrap_spearman(
    x_grid: np.ndarray,
    y_grid: np.ndarray,
    block_len: int,
    n_boot: int = N_BOOT,
    rng: np.random.Generator = None,
) -> dict:
    """Paired circular-block bootstrap preserving (x_t, y_t) alignment and NaNs."""
    T = len(x_grid)
    n_blocks = int(np.ceil(T / block_len))
    # Precompute circular block indices
    starts = rng.integers(0, T, size=(n_boot, n_blocks))
    offsets = np.arange(block_len)
    idx_mat = (starts[:, :, None] + offsets[None, None, :]) % T
    idx_mat = idx_mat.reshape(n_boot, -1)[:, :T]

    boot_rhos = np.empty(n_boot, dtype=float)
    boot_rhos[:] = np.nan

    for b in range(n_boot):
        ii = idx_mat[b]
        xb = x_grid[ii]
        yb = y_grid[ii]
        v = (~np.isnan(xb)) & (~np.isnan(yb))
        if v.sum() >= 10:
            xbv = xb[v]
            ybv = yb[v]
            if np.std(xbv) > 0 and np.std(ybv) > 0:
                boot_rhos[b], _ = stats.spearmanr(xbv, ybv)

    valid_b = boot_rhos[~np.isnan(boot_rhos)]
    ci_low, ci_high = np.percentile(valid_b, [2.5, 97.5])
    # Convergence check: half-sample (first 2500) vs full 5000 CI width
    ci_half_l, ci_half_h = np.percentile(valid_b[: len(valid_b) // 2], [2.5, 97.5])
    width_diff = abs((ci_high - ci_low) - (ci_half_h - ci_half_l))
    excludes_zero = bool((ci_low > 0) or (ci_high < 0))

    return {
        "block_len": block_len,
        "n_boot_valid": int(len(valid_b)),
        "boot_mean_rho": float(np.mean(valid_b)),
        "boot_se_rho": float(np.std(valid_b, ddof=1)),
        "ci95_low": float(ci_low),
        "ci95_high": float(ci_high),
        "excludes_zero": excludes_zero,
        "convergence_width_diff_2500_vs_5000": float(width_diff),
    }


def classify_robustness(q_neff: float, rho: float, excl_map: dict[int, bool]) -> str:
    n_excl = sum(bool(excl_map[L]) for L in BLOCK_LENGTHS)
    if (q_neff < 0.05) and (n_excl == len(BLOCK_LENGTHS)):
        return "Robust"
    if (q_neff < 0.05) or (n_excl >= 2) or (abs(rho) >= 0.25 and n_excl >= 1):
        return "Partially robust"
    if abs(rho) < 0.25 and n_excl == 0 and q_neff >= 0.05:
        return "Weak"
    return "Weak"


def main():
    tdir = PROJECT_ROOT / "outputs" / "tables"
    df_m = pd.read_csv(tdir / "multisensor_monthly_integrated_2019_2025.csv")
    df_match = pd.read_csv(tdir / "sentinel1_hydroclimate_matchup.csv")

    # Add monthly track-mean 12-day antecedent rainfall & calendar-month anomaly
    df_match["date"] = pd.to_datetime(df_match["date"])
    df_match["year"] = df_match["date"].dt.year
    df_match["month"] = df_match["date"].dt.month
    ant_m = (
        df_match.groupby(["track_group", "year", "month"], as_index=False)
        .agg(ant_rain_12d_mean_mm=("antecedent_rainfall_12d_mm", "mean"))
    )
    ant_m["ant_rain_12d_anom_mm"] = ant_m["ant_rain_12d_mean_mm"] - ant_m.groupby(["track_group", "month"])["ant_rain_12d_mean_mm"].transform("mean")
    df_m = pd.merge(df_m, ant_m, on=["track_group", "year", "month"], how="left")

    # Define principal Stage 4B test suite (keeping original families)
    test_specs = [
        # Family 1: Water/wetland Radar-Optical (12 tests)
        ("monthly_radar_optical", "water_wetland", "s1_vv_anom_2019_2025_db", "s2_NDVI_anom_2019_2025"),
        ("monthly_radar_optical", "water_wetland", "s1_vh_anom_2019_2025_db", "s2_NDVI_anom_2019_2025"),
        ("monthly_radar_optical", "water_wetland", "s1_vv_anom_2019_2025_db", "s2_MNDWI_anom_2019_2025"),
        ("monthly_radar_optical", "water_wetland", "s1_vh_anom_2019_2025_db", "s2_MNDWI_anom_2019_2025"),
        # Family 2: Cropland & Tree cover Radar-Soil Water (24 tests)
        ("monthly_radar_soil_water", "cropland", "s1_vv_anom_2019_2025_db", "era5_swvl1_anom_2019_2025_m3m3"),
        ("monthly_radar_soil_water", "cropland", "s1_vh_anom_2019_2025_db", "era5_swvl1_anom_2019_2025_m3m3"),
        ("monthly_radar_soil_water", "cropland", "s1_vv_anom_2019_2025_db", "era5_swvl2_anom_2019_2025_m3m3"),
        ("monthly_radar_soil_water", "cropland", "s1_vh_anom_2019_2025_db", "era5_swvl2_anom_2019_2025_m3m3"),
        ("monthly_radar_soil_water", "tree_cover", "s1_vv_anom_2019_2025_db", "era5_swvl1_anom_2019_2025_m3m3"),
        ("monthly_radar_soil_water", "tree_cover", "s1_vh_anom_2019_2025_db", "era5_swvl1_anom_2019_2025_m3m3"),
        ("monthly_radar_soil_water", "tree_cover", "s1_vv_anom_2019_2025_db", "era5_swvl2_anom_2019_2025_m3m3"),
        ("monthly_radar_soil_water", "tree_cover", "s1_vh_anom_2019_2025_db", "era5_swvl2_anom_2019_2025_m3m3"),
        # Family 3: Monthly Antecedent 12d Rainfall Anomaly (6 tests)
        ("antecedent_monthly_agg", "cropland", "s1_vv_anom_2019_2025_db", "ant_rain_12d_anom_mm"),
        ("antecedent_monthly_agg", "tree_cover", "s1_vv_anom_2019_2025_db", "ant_rain_12d_anom_mm"),
    ]

    rng = np.random.default_rng(SEED)
    main_rows = []
    boot_rows = []

    for fam, stratum, xcol, ycol in test_specs:
        for track in TRACKS_ORDER:
            sub = df_m[(df_m["track_group"] == track) & (df_m["stratum"] == stratum)].sort_values(["year", "month"])
            assert len(sub) == 84
            x_grid = sub[xcol].values.astype(float)
            y_grid = sub[ycol].values.astype(float)

            neff_res = compute_neff_and_p(x_grid, y_grid)
            excl_map = {}
            ci_str = {}
            for L in BLOCK_LENGTHS:
                bres = circular_block_bootstrap_spearman(x_grid, y_grid, block_len=L, n_boot=N_BOOT, rng=rng)
                excl_map[L] = bres["excludes_zero"]
                ci_str[L] = f"[{bres['ci95_low']:+.3f}, {bres['ci95_high']:+.3f}]"
                boot_rows.append({
                    "family": fam,
                    "track_group": track,
                    "stratum": stratum,
                    "s1_var": xcol,
                    "target_var": ycol,
                    "spearman_rho": neff_res["spearman_rho"],
                    "seed": SEED,
                    **bres,
                })

            main_rows.append({
                "family": fam,
                "track_group": track,
                "stratum": stratum,
                "s1_var": xcol,
                "target_var": ycol,
                **neff_res,
                "ci95_L3": ci_str[3],
                "excl0_L3": excl_map[3],
                "ci95_L6": ci_str[6],
                "excl0_L6": excl_map[6],
                "ci95_L12": ci_str[12],
                "excl0_L12": excl_map[12],
            })

    df_res = pd.DataFrame(main_rows)
    df_boot = pd.DataFrame(boot_rows)

    # Apply BH-FDR within each family to both nominal and N_eff-adjusted p-values
    df_res["q_fdr_nominal"] = np.nan
    df_res["q_fdr_neff_adj"] = np.nan
    for fam, idx in df_res.groupby("family").groups.items():
        df_res.loc[idx, "q_fdr_nominal"] = stats.false_discovery_control(df_res.loc[idx, "p_nominal"].values, method="bh")
        df_res.loc[idx, "q_fdr_neff_adj"] = stats.false_discovery_control(df_res.loc[idx, "p_neff_adj"].values, method="bh")

    df_res["robustness_class"] = [
        classify_robustness(
            r["q_fdr_neff_adj"],
            r["spearman_rho"],
            {3: r["excl0_L3"], 6: r["excl0_L6"], 12: r["excl0_L12"]},
        )
        for _, r in df_res.iterrows()
    ]

    df_res.to_csv(tdir / "autocorrelation_robustness_results.csv", index=False)
    df_boot.to_csv(tdir / "block_bootstrap_confidence_intervals.csv", index=False)
    print(f"[OK] Saved {len(df_res)} robustness rows and {len(df_boot)} bootstrap rows (seed={SEED}, B={N_BOOT}).")

    # Plot robustness comparison figure
    plot_robustness(df_res, df_boot)
    write_report(df_res, df_boot)


def plot_robustness(df_res: pd.DataFrame, df_boot: pd.DataFrame) -> None:
    fig_dir = PROJECT_ROOT / "outputs" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")

    # Forest plot for primary pairs (SWVL1 + Water/Wetland NDVI/MNDWI) across 3 tracks, comparing L=3, 6, 12
    sub_specs = [
        ("water_wetland", "s1_vv_anom_2019_2025_db", "s2_NDVI_anom_2019_2025", "Water/Wetland: VV vs NDVI"),
        ("water_wetland", "s1_vh_anom_2019_2025_db", "s2_NDVI_anom_2019_2025", "Water/Wetland: VH vs NDVI"),
        ("water_wetland", "s1_vv_anom_2019_2025_db", "s2_MNDWI_anom_2019_2025", "Water/Wetland: VV vs MNDWI"),
        ("water_wetland", "s1_vh_anom_2019_2025_db", "s2_MNDWI_anom_2019_2025", "Water/Wetland: VH vs MNDWI"),
        ("cropland", "s1_vv_anom_2019_2025_db", "era5_swvl1_anom_2019_2025_m3m3", "Cropland: VV vs SWVL1"),
        ("cropland", "s1_vh_anom_2019_2025_db", "era5_swvl1_anom_2019_2025_m3m3", "Cropland: VH vs SWVL1"),
        ("tree_cover", "s1_vv_anom_2019_2025_db", "era5_swvl1_anom_2019_2025_m3m3", "Tree Cover: VV vs SWVL1"),
        ("tree_cover", "s1_vh_anom_2019_2025_db", "era5_swvl1_anom_2019_2025_m3m3", "Tree Cover: VH vs SWVL1"),
    ]
    fig, axes = plt.subplots(2, 4, figsize=(16.5, 8.8), dpi=300, sharex=True)
    trk_y = {"ASCENDING_41": 2, "DESCENDING_77": 1, "ASCENDING_143": 0}
    L_offsets = {3: 0.22, 6: 0.0, 12: -0.22}
    L_colors = {3: "#1f77b4", 6: "#2ca02c", 12: "#d95f02"}

    for idx, (st, xc, yc, title) in enumerate(sub_specs):
        ax = axes[idx // 4, idx % 4]
        ax.axvline(0, color="black", linestyle="--", linewidth=1.0)
        for trk in TRACKS_ORDER:
            y0 = trk_y[trk]
            r_row = df_res[(df_res["track_group"] == trk) & (df_res["stratum"] == st) & (df_res["s1_var"] == xc) & (df_res["target_var"] == yc)].iloc[0]
            for L in BLOCK_LENGTHS:
                brow = df_boot[(df_boot["track_group"] == trk) & (df_boot["stratum"] == st) & (df_boot["s1_var"] == xc) & (df_boot["target_var"] == yc) & (df_boot["block_len"] == L)].iloc[0]
                yy = y0 + L_offsets[L]
                ax.errorbar(
                    r_row["spearman_rho"], yy,
                    xerr=[[r_row["spearman_rho"] - brow["ci95_low"]], [brow["ci95_high"] - r_row["spearman_rho"]]],
                    fmt="o", markersize=4, color=L_colors[L], elinewidth=1.4, capsize=2.5,
                    label=f"L={L} mo" if (idx == 0 and trk == "ASCENDING_41") else None,
                )
            ax.text(-0.92, y0 + 0.30, f"N_eff={r_row['n_eff']:.0f}/{r_row['n_nominal']} ({r_row['robustness_class'][:4]})", fontsize=7.0, color="#333333")
        ax.set_yticks([0, 1, 2])
        ax.set_yticklabels(["ASC_143", "DESC_77", "ASC_41"] if idx % 4 == 0 else ["", "", ""], fontsize=8.5)
        ax.set_ylim(-0.5, 2.65)
        ax.set_xlim(-0.98, 0.98)
        ax.set_title(title, fontweight="bold", fontsize=9.5)
        if idx // 4 == 1:
            ax.set_xlabel("Spearman $\\rho$ (95% Block-Bootstrap CI)")
        if idx == 0:
            ax.legend(loc="lower left", fontsize=7.5, frameon=True)

    fig.suptitle(f"Stage 7 Autocorrelation Robustness: Circular-Block Bootstrap 95% CIs (B={N_BOOT}, L=3,6,12 mo) & N_eff",
                 fontsize=12.5, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(fig_dir / "autocorrelation_robustness_comparison.png", dpi=300)
    plt.close(fig)
    print("[OK] Saved Stage 7 robustness figure.")


def write_report(df_res: pd.DataFrame, df_boot: pd.DataFrame) -> None:
    max_conv = float(df_boot["convergence_width_diff_2500_vs_5000"].max())
    lines = [
        "# Stage 7 Autocorrelation-Adjusted Statistical Robustness Report",
        "",
        f"**Random Seed:** `{SEED}` | **Bootstrap Replicates:** `{N_BOOT}` | **Block Lengths:** `3, 6, 12` months | **Max CI-Width Drift (2,500 vs 5,000):** `{max_conv:.4f}`",
        "",
        "## 1. Summary of Robustness Classifications",
        "",
        df_res.groupby(["family", "stratum", "robustness_class"]).size().to_string(),
        "",
        "## 2. Antecedent Rainfall Spacing Note",
        "- Scene-level S1 acquisitions have irregular intervals (`6–24` days on `T41`/`T143`; `6–78` days on `DESCENDING_77`), so monthly AR(1) $N_{\\text{eff}}$ is not applied to scene-level pairs (which remain exploratory Stage 4B evidence). Monthly-aggregated 12-day antecedent rainfall anomalies are tested here under `antecedent_monthly_agg`.",
        "",
        "## 3. Detailed Results Table",
        "",
        df_res[["family", "track_group", "stratum", "s1_var", "target_var", "n_nominal", "n_eff", "spearman_rho", "q_fdr_nominal", "q_fdr_neff_adj", "excl0_L3", "excl0_L6", "excl0_L12", "robustness_class"]].round(4).to_string(index=False),
    ]
    p = PROJECT_ROOT / "docs" / "stage7_autocorrelation_robustness_report.md"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[OK] Saved Stage 7 report to {p}.")


if __name__ == "__main__":
    main()
