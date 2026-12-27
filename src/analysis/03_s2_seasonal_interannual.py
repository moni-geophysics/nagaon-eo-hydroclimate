"""
Stage 2: Sentinel-2 Seasonal and Interannual Climatology & Anomaly Analysis (2019-2025)
=======================================================================================
Pure local Python analysis (zero GEE requests) using the validated 2019-2025
Sentinel-2 production tables.

Scientific Scope & Conventions (Decision 014):
- Core strata only: 'cropland', 'tree_cover', 'water_wetland'
  ('built_up' and 'other' are exploratory and excluded from primary analysis).
- All four indices: NDVI, NDWI, MNDWI, NDTI (turbidity-related proxy).
- Input values (`{IDX}_median`) are spatial medians of pixel-wise temporal medians.
- Climatologies are unweighted arithmetic means across years (n=7 for monthly, MAM,
  JJAS, ON; n=6 complete DJF 2020-2025 for DJF). These are 7-year study-period
  references, NOT 30-year climate normals.
- Partial DJF 2019 (Jan-Feb 2019 only, is_complete_season=False) is excluded from
  the DJF baseline and its seasonal anomaly fields are set to NaN.
- Observation-availability diagnostics (`ndvi_valid_acq_count_mean`,
  `NDVI_valid_fraction`, `ndvi_obs_0_pct`, `ndvi_obs_ge8_pct`) are retained
  alongside all index values.

Outputs:
- outputs/tables/sentinel2_monthly_climatology_2019_2025.csv
- outputs/tables/sentinel2_monthly_anomalies_2019_2025.csv
- outputs/tables/sentinel2_seasonal_climatology_2019_2025.csv
- outputs/tables/sentinel2_seasonal_anomalies_2019_2025.csv
- outputs/figures/sentinel2_monthly_seasonal_cycles_2019_2025.png
- outputs/figures/sentinel2_seasonal_interannual_anomalies_2019_2025.png
- outputs/figures/sentinel2_sampling_coverage_qc_2019_2025.png
- docs/sentinel2_stage2_qc_report.md
"""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CORE_STRATA = ["cropland", "tree_cover", "water_wetland"]
INDICES = ["NDVI", "NDWI", "MNDWI", "NDTI"]
SEASONS_ORDER = ["DJF", "MAM", "JJAS", "ON"]
MONTH_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

STRATA_STYLE = {
    "cropland": {"label": "Cropland (Class 40)", "color": "#d95f02", "marker": "o"},
    "tree_cover": {"label": "Tree Cover (Class 10)", "color": "#2ca02c", "marker": "s"},
    "water_wetland": {"label": "Water / Wetland (Classes 80 & 90)", "color": "#1f77b4", "marker": "D"},
}


def load_inputs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load validated Sentinel-2 tables and filter to the three core strata."""
    tdir = PROJECT_ROOT / "outputs" / "tables"
    df_m = pd.read_csv(tdir / "sentinel2_stratified_indices_monthly.csv")
    df_s = pd.read_csv(tdir / "sentinel2_stratified_indices_seasonal.csv")
    df_sp = pd.read_csv(tdir / "sentinel2_temporal_sampling_summary.csv")
    df_acq = pd.read_csv(tdir / "sentinel2_physical_acquisitions_2019_2025.csv")

    df_m = df_m[df_m["stratum"].isin(CORE_STRATA)].copy()
    df_s = df_s[df_s["stratum"].isin(CORE_STRATA)].copy()
    df_sp = df_sp[df_sp["stratum"].isin(CORE_STRATA)].copy()

    # Merge sampling percentages onto monthly & seasonal tables
    sp_m = df_sp[df_sp["window_type"] == "monthly"][
        ["year", "month", "stratum", "ndvi_obs_0_pct", "ndvi_obs_ge8_pct"]
    ]
    sp_s = df_sp[df_sp["window_type"] == "seasonal"][
        ["season_year", "season", "stratum", "ndvi_obs_0_pct", "ndvi_obs_ge8_pct"]
    ]

    df_m = pd.merge(df_m, sp_m, on=["year", "month", "stratum"], how="left")
    df_s = pd.merge(df_s, sp_s, on=["season_year", "season", "stratum"], how="left")

    assert len(df_m) == 252, f"Expected 252 monthly core rows, got {len(df_m)}"
    assert len(df_s) == 84, f"Expected 84 seasonal core rows, got {len(df_s)}"
    assert not df_m.duplicated(["year", "month", "stratum"]).any()
    assert not df_s.duplicated(["season_year", "season", "stratum"]).any()
    return df_m, df_s, df_sp, df_acq


def compute_monthly_outputs(df_m: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute 2019-2025 monthly climatologies (36 rows) and anomalies (252 rows)."""
    clim_rows = []
    for (month, stratum), grp in df_m.groupby(["month", "stratum"]):
        row = {
            "month": int(month),
            "month_name": MONTH_ABBR[int(month) - 1],
            "stratum": stratum,
            "n_years": len(grp),
            "ndvi_valid_acq_count_mean_avg": float(grp["ndvi_valid_acq_count_mean"].mean()),
            "NDVI_valid_fraction_avg": float(grp["NDVI_valid_fraction"].mean()),
            "NDVI_valid_fraction_min": float(grp["NDVI_valid_fraction"].min()),
            "reference_period_note": "unweighted_2019_2025_mean_of_monthly_pixel_medians",
        }
        for idx in INDICES:
            vals = grp[f"{idx}_median"]
            row[f"{idx}_clim_2019_2025_mean"] = float(vals.mean())
            row[f"{idx}_clim_2019_2025_std"] = float(vals.std(ddof=1))
            row[f"{idx}_clim_2019_2025_median"] = float(vals.median())
            row[f"{idx}_clim_2019_2025_min"] = float(vals.min())
            row[f"{idx}_clim_2019_2025_max"] = float(vals.max())
        clim_rows.append(row)

    df_m_clim = pd.DataFrame(clim_rows).sort_values(["month", "stratum"]).reset_index(drop=True)

    # Monthly anomalies
    clim_cols = ["month", "stratum"] + [f"{idx}_clim_2019_2025_mean" for idx in INDICES]
    keep_cols = [
        "year", "month", "stratum",
        "physical_acquisitions_total", "physical_acquisitions_valid",
        "distinct_utc_dates_total", "distinct_utc_dates_valid",
        "flag_sparse_dates", "total_stratum_pixels",
        "ndvi_valid_acq_count_mean", "ndvi_valid_acq_count_median",
        "ndvi_valid_acq_count_min", "ndvi_valid_acq_count_max",
        "ndvi_obs_0_pct", "ndvi_obs_ge8_pct",
    ]
    for idx in INDICES:
        keep_cols.extend([
            f"{idx}_valid_pixels", f"{idx}_zero_obs_pixels",
            f"{idx}_valid_fraction", f"{idx}_flag_low_spatial_coverage",
            f"{idx}_median",
        ])

    df_m_anom = pd.merge(df_m[keep_cols], df_m_clim[clim_cols], on=["month", "stratum"], how="left")
    for idx in INDICES:
        df_m_anom[f"{idx}_anom_2019_2025"] = df_m_anom[f"{idx}_median"] - df_m_anom[f"{idx}_clim_2019_2025_mean"]
    df_m_anom["reference_period_note"] = "departure_from_2019_2025_calendar_month_mean"
    df_m_anom = df_m_anom.sort_values(["year", "month", "stratum"]).reset_index(drop=True)
    return df_m_clim, df_m_anom


def compute_seasonal_outputs(df_s: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute 2019-2025 seasonal climatologies (12 rows, excluding DJF 2019) and anomalies (84 rows)."""
    complete = df_s[df_s["is_complete_season"]].copy()
    season_rank = {s: i for i, s in enumerate(SEASONS_ORDER)}

    clim_rows = []
    for (season, stratum), grp in complete.groupby(["season", "stratum"]):
        row = {
            "season": season,
            "stratum": stratum,
            "n_complete_seasons": len(grp),
            "ndvi_valid_acq_count_mean_avg": float(grp["ndvi_valid_acq_count_mean"].mean()),
            "NDVI_valid_fraction_avg": float(grp["NDVI_valid_fraction"].mean()),
            "NDVI_valid_fraction_min": float(grp["NDVI_valid_fraction"].min()),
            "reference_period_note": (
                "unweighted_2020_2025_complete_DJF_mean"
                if season == "DJF"
                else "unweighted_2019_2025_complete_season_mean"
            ),
        }
        for idx in INDICES:
            vals = grp[f"{idx}_median"]
            row[f"{idx}_clim_2019_2025_mean"] = float(vals.mean())
            row[f"{idx}_clim_2019_2025_std"] = float(vals.std(ddof=1))
            row[f"{idx}_clim_2019_2025_median"] = float(vals.median())
            row[f"{idx}_clim_2019_2025_min"] = float(vals.min())
            row[f"{idx}_clim_2019_2025_max"] = float(vals.max())
        clim_rows.append(row)

    df_s_clim = pd.DataFrame(clim_rows)
    df_s_clim["_rank"] = df_s_clim["season"].map(season_rank)
    df_s_clim = df_s_clim.sort_values(["_rank", "stratum"]).drop(columns=["_rank"]).reset_index(drop=True)

    clim_cols = ["season", "stratum"] + [f"{idx}_clim_2019_2025_mean" for idx in INDICES]
    keep_cols = [
        "season_year", "season", "is_complete_season", "stratum",
        "physical_acquisitions_total", "physical_acquisitions_valid",
        "distinct_utc_dates_total", "distinct_utc_dates_valid",
        "flag_sparse_dates", "total_stratum_pixels",
        "ndvi_valid_acq_count_mean", "ndvi_valid_acq_count_median",
        "ndvi_valid_acq_count_min", "ndvi_valid_acq_count_max",
        "ndvi_obs_0_pct", "ndvi_obs_ge8_pct",
    ]
    for idx in INDICES:
        keep_cols.extend([
            f"{idx}_valid_pixels", f"{idx}_zero_obs_pixels",
            f"{idx}_valid_fraction", f"{idx}_flag_low_spatial_coverage",
            f"{idx}_median",
        ])

    df_s_anom = pd.merge(df_s[keep_cols], df_s_clim[clim_cols], on=["season", "stratum"], how="left")
    for idx in INDICES:
        df_s_anom[f"{idx}_anom_2019_2025"] = np.where(
            df_s_anom["is_complete_season"],
            df_s_anom[f"{idx}_median"] - df_s_anom[f"{idx}_clim_2019_2025_mean"],
            np.nan,
        )
    df_s_anom["reference_period_note"] = np.where(
        df_s_anom["is_complete_season"],
        "departure_from_complete_season_mean",
        "partial_DJF_2019_JanFeb_only_anomaly_unavailable",
    )
    df_s_anom["_rank"] = df_s_anom["season"].map(season_rank)
    df_s_anom = df_s_anom.sort_values(["season_year", "_rank", "stratum"]).drop(columns=["_rank"]).reset_index(drop=True)
    return df_s_clim, df_s_anom


def run_qc(
    df_m_clim: pd.DataFrame,
    df_m_anom: pd.DataFrame,
    df_s_clim: pd.DataFrame,
    df_s_anom: pd.DataFrame,
) -> list[str]:
    """Run strict QC checks and return lines for the QC report."""
    assert len(df_m_clim) == 36
    assert len(df_m_anom) == 252
    assert len(df_s_clim) == 12
    assert len(df_s_anom) == 84

    assert not df_m_clim.duplicated(["month", "stratum"]).any()
    assert not df_m_anom.duplicated(["year", "month", "stratum"]).any()
    assert not df_s_clim.duplicated(["season", "stratum"]).any()
    assert not df_s_anom.duplicated(["season_year", "season", "stratum"]).any()

    # Check DJF 2019 exclusion & n_complete_seasons
    djf_clim = df_s_clim[df_s_clim["season"] == "DJF"]
    assert (djf_clim["n_complete_seasons"] == 6).all()
    other_clim = df_s_clim[df_s_clim["season"] != "DJF"]
    assert (other_clim["n_complete_seasons"] == 7).all()

    djf19 = df_s_anom[(df_s_anom["season_year"] == 2019) & (df_s_anom["season"] == "DJF")]
    other_s = df_s_anom[~((df_s_anom["season_year"] == 2019) & (df_s_anom["season"] == "DJF"))]
    assert (~djf19["is_complete_season"]).all()
    assert other_s["is_complete_season"].all()

    # Check NaNs & zero-mean anomaly invariant
    assert df_m_clim.isna().sum().sum() == 0
    assert df_m_anom.isna().sum().sum() == 0
    assert df_s_clim.isna().sum().sum() == 0

    for idx in INDICES:
        assert djf19[f"{idx}_anom_2019_2025"].isna().all(), f"DJF 2019 {idx} anom must be NaN"
        assert not other_s[f"{idx}_anom_2019_2025"].isna().any(), f"Unexpected NaN in complete {idx} anom"
        # Mean of anomalies over reference years == 0
        m_means = df_m_anom.groupby(["month", "stratum"])[f"{idx}_anom_2019_2025"].mean().abs().max()
        s_means = other_s.groupby(["season", "stratum"])[f"{idx}_anom_2019_2025"].mean().abs().max()
        assert m_means < 1e-12, f"Monthly {idx} anomaly mean != 0 ({m_means})"
        assert s_means < 1e-12, f"Seasonal {idx} anomaly mean != 0 ({s_means})"

        # Coverage & index bounds
        for df in (df_m_anom, df_s_anom):
            assert ((df[f"{idx}_valid_fraction"] >= 0.0) & (df[f"{idx}_valid_fraction"] <= 1.0)).all()
            assert ((df[f"{idx}_median"] >= -1.0) & (df[f"{idx}_median"] <= 1.0)).all()

    lines = [
        "# Stage 2 Sentinel-2 Quality Control Report (2019–2025)",
        "",
        "- **Row & Key Completeness:** Monthly climatology `36` rows (`12 × 3`), Monthly anomalies `252` rows (`84 × 3`), Seasonal climatology `12` rows (`4 × 3`), Seasonal anomalies `84` rows (`28 × 3`); `0` duplicate keys.",
        "- **DJF 2019 Boundary:** Excluded from `DJF` climatology (`n_complete_seasons = 6` for `DJF`, `7` for `MAM`/`JJAS`/`ON`); `DJF 2019` anomaly columns are `NaN` (`3` rows), `0` unexpected NaNs elsewhere.",
        "- **Anomaly Zero-Mean Invariant:** Maximum absolute mean anomaly across `(month, stratum)` and complete `(season, stratum)` groups is `< 1e-12` for all four indices.",
        "- **Bounds:** All `{IDX}_median` values lie within `[-1, 1]`; all `{IDX}_valid_fraction` values lie within `[0, 1]`.",
    ]
    print("[QC PASS] Stage 2 Sentinel-2 climatology and anomaly checks passed.")
    return lines


def plot_figures(df_m_clim: pd.DataFrame, df_m_anom: pd.DataFrame, df_s_anom: pd.DataFrame) -> None:
    """Generate 3 publication-quality 300 DPI figures."""
    fig_dir = PROJECT_ROOT / "outputs" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")

    # ------------------------------------------------------------------
    # Figure 1: Monthly Seasonal Cycles (2x2 panels, 4 indices)
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(2, 2, figsize=(13, 9), dpi=300, sharex=True)
    x = np.arange(1, 13)
    titles = {
        "NDVI": "(a) NDVI Monthly Climatology (Greenness)",
        "NDWI": "(b) NDWI Monthly Climatology (McFeeters)",
        "MNDWI": "(c) MNDWI Monthly Climatology (Surface Water)",
        "NDTI": "(d) NDTI Monthly Climatology (Turbidity Proxy)",
    }
    for i, idx in enumerate(INDICES):
        ax = axes[i // 2, i % 2]
        for stratum in CORE_STRATA:
            sub = df_m_clim[df_m_clim["stratum"] == stratum].sort_values("month")
            st = STRATA_STYLE[stratum]
            y = sub[f"{idx}_clim_2019_2025_mean"].values
            sd = sub[f"{idx}_clim_2019_2025_std"].values
            ax.plot(x, y, color=st["color"], marker=st["marker"], linewidth=2.0, markersize=5, label=st["label"])
            ax.fill_between(x, y - sd, y + sd, color=st["color"], alpha=0.14)
        ax.axhline(0, color="gray", linewidth=0.8, linestyle="--")
        ax.set_title(titles[idx], fontweight="bold", fontsize=10.5)
        ax.set_xticks(x)
        ax.set_xticklabels(MONTH_ABBR)
        if i % 2 == 0:
            ax.set_ylabel("Index Value (dimensionless)")
        if i == 0:
            ax.legend(loc="lower right", fontsize=8.5, frameon=True)

    fig.suptitle(
        "Sentinel-2 Monthly Seasonal Cycles by Core Stratum (2019–2025 Unweighted Mean ± 1 SD of Monthly Medians)",
        fontsize=12, fontweight="bold", y=0.98,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(fig_dir / "sentinel2_monthly_seasonal_cycles_2019_2025.png", dpi=300)
    plt.close(fig)

    # ------------------------------------------------------------------
    # Figure 2: Seasonal Interannual Anomalies (4 rows x 4 seasons)
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(4, 4, figsize=(15, 11.5), dpi=300, sharex=True)
    years = np.arange(2019, 2026)
    for r, idx in enumerate(INDICES):
        for c, seas in enumerate(SEASONS_ORDER):
            ax = axes[r, c]
            sub_s = df_s_anom[df_s_anom["season"] == seas]
            for stratum in CORE_STRATA:
                sub = sub_s[sub_s["stratum"] == stratum].sort_values("season_year")
                st = STRATA_STYLE[stratum]
                ax.plot(
                    sub["season_year"],
                    sub[f"{idx}_anom_2019_2025"],
                    color=st["color"],
                    marker=st["marker"],
                    linewidth=1.5,
                    markersize=4,
                    label=st["label"],
                )
            ax.axhline(0, color="black", linewidth=0.8)
            if seas == "DJF":
                ax.axvline(2019, color="gray", linestyle=":", linewidth=1.0)
                if r == 0:
                    ax.text(2019.15, ax.get_ylim()[1] * 0.80, "DJF 2019\nPartial (NaN)", fontsize=7, color="#555555")
            if r == 0:
                ax.set_title(f"Season: {seas}", fontweight="bold", fontsize=10.5)
            if c == 0:
                ax.set_ylabel(f"{idx} Anomaly", fontweight="bold", fontsize=9.5)
            if r == 3:
                ax.set_xticks(years)
                ax.set_xticklabels([str(y) for y in years], rotation=35, fontsize=8.5)
            if r == 0 and c == 3:
                ax.legend(loc="upper right", fontsize=7.5, frameon=True)

    fig.suptitle(
        "Sentinel-2 Seasonal Interannual Anomalies Relative to Complete-Season Study Mean (2019–2025; DJF 2020–2025)",
        fontsize=12.5, fontweight="bold", y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(fig_dir / "sentinel2_seasonal_interannual_anomalies_2019_2025.png", dpi=300)
    plt.close(fig)

    # ------------------------------------------------------------------
    # Figure 3: Observation Availability & Valid-Fraction Diagnostics
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(2, 1, figsize=(13.5, 8.0), dpi=300, sharex=True)
    for stratum in CORE_STRATA:
        sub = df_m_anom[df_m_anom["stratum"] == stratum].sort_values(["year", "month"])
        dates = pd.to_datetime(sub["year"].astype(str) + "-" + sub["month"].astype(str).str.zfill(2) + "-15")
        st = STRATA_STYLE[stratum]
        axes[0].plot(dates, sub["ndvi_valid_acq_count_mean"], color=st["color"], marker=st["marker"],
                     markersize=2.8, linewidth=1.3, label=st["label"])
        axes[1].plot(dates, sub["NDVI_valid_fraction"] * 100.0, color=st["color"], marker=st["marker"],
                     markersize=2.8, linewidth=1.3, label=st["label"])

    axes[0].set_ylabel("Mean Valid Acquisitions / Pixel")
    axes[0].set_title("(a) Monthly Mean Valid Physical Acquisitions per Pixel (NDVI-Derived Diagnostic)", fontweight="bold")
    axes[0].legend(loc="upper right", fontsize=8.5, frameon=True)

    axes[1].set_ylabel("Valid Stratum Area (%)")
    axes[1].set_xlabel("Date")
    axes[1].set_ylim(25, 105)
    axes[1].set_title("(b) Monthly Valid Spatial Coverage (% of Stratum Pixels with >= 1 Valid Observation)", fontweight="bold")
    axes[1].annotate("2020-07 Water/Wetland\n(33.8%, 0.37 looks)", xy=(pd.Timestamp("2020-07-15"), 33.84),
                     xytext=(pd.Timestamp("2021-01-15"), 42.0),
                     arrowprops=dict(arrowstyle="->", color="#1f77b4", lw=1.0), fontsize=8, color="#1f77b4")
    axes[1].xaxis.set_major_locator(mdates.YearLocator())
    axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    fig.suptitle("Sentinel-2 Monthly Observation Availability and Spatial Coverage Diagnostics (2019–2025)",
                 fontsize=12, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(fig_dir / "sentinel2_sampling_coverage_qc_2019_2025.png", dpi=300)
    plt.close(fig)
    print("[OK] Saved 3 Stage 2 Sentinel-2 figures to outputs/figures/.")


def main():
    df_m, df_s, _, _ = load_inputs()
    df_m_clim, df_m_anom = compute_monthly_outputs(df_m)
    df_s_clim, df_s_anom = compute_seasonal_outputs(df_s)

    qc_lines = run_qc(df_m_clim, df_m_anom, df_s_clim, df_s_anom)

    out_dir = PROJECT_ROOT / "outputs" / "tables"
    df_m_clim.to_csv(out_dir / "sentinel2_monthly_climatology_2019_2025.csv", index=False)
    df_m_anom.to_csv(out_dir / "sentinel2_monthly_anomalies_2019_2025.csv", index=False)
    df_s_clim.to_csv(out_dir / "sentinel2_seasonal_climatology_2019_2025.csv", index=False)
    df_s_anom.to_csv(out_dir / "sentinel2_seasonal_anomalies_2019_2025.csv", index=False)
    print("[OK] Saved 4 Stage 2 Sentinel-2 CSV tables to outputs/tables/.")

    qc_path = PROJECT_ROOT / "docs" / "sentinel2_stage2_qc_report.md"
    qc_path.write_text("\n".join(qc_lines) + "\n", encoding="utf-8")
    print(f"[OK] Saved QC report to {qc_path}.")

    plot_figures(df_m_clim, df_m_anom, df_s_anom)


if __name__ == "__main__":
    main()
