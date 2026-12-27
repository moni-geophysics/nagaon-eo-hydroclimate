"""
Stage 3: Sentinel-1 Temporal and Seasonal Backscatter Analysis (2019-2025)
==========================================================================
Pure local Python analysis (zero GEE requests) using the validated Sentinel-1
stratified time series (`sentinel1_stratified_timeseries.csv`) and scene-level
metadata (`sentinel1_backscatter_timeseries.csv`).

Methodology (Decision 015):
- Tracks kept strictly separate: ASCENDING_41 (~42.9 deg, MAIN_SWATH),
  DESCENDING_77 (~37.2 deg, MAIN_SWATH), ASCENDING_143 (~32.0 deg, PARTIAL_EAST).
- All 5 strata analyzed: core ('cropland', 'tree_cover', 'water_wetland') and
  exploratory ('built_up', 'other'), explicitly flagged via `is_exploratory`.
- Temporal aggregation: arithmetic mean of scene-level `vv_lin` and `vh_lin`,
  converted to dB via `10 * log10(mean_lin)`. `vh_vv_db` computed from the ratio
  of aggregated linear means (`10 * log10(mean_vh_lin / mean_vv_lin)`).
- Missing track-months (DESCENDING_77: 2019-06, 2020-06, 2024-07) are retained
  explicitly with `n_scenes=0`, `is_missing_window=True`, and NaN backscatter.
- DJF YYYY spans Dec(YYYY-1) + Jan(YYYY) + Feb(YYYY). Partial DJF 2019
  (Jan-Feb 2019 only, `is_complete_season=False`) is excluded from the DJF
  baseline and its seasonal anomalies are set to NaN.

Outputs:
- outputs/tables/sentinel1_monthly_aggregates_2019_2025.csv
- outputs/tables/sentinel1_monthly_climatology_2019_2025.csv
- outputs/tables/sentinel1_monthly_anomalies_2019_2025.csv
- outputs/tables/sentinel1_seasonal_aggregates_2019_2025.csv
- outputs/tables/sentinel1_seasonal_climatology_2019_2025.csv
- outputs/tables/sentinel1_seasonal_anomalies_2019_2025.csv
- outputs/tables/sentinel1_coverage_diagnostics_2019_2025.csv
- outputs/figures/sentinel1_monthly_seasonal_cycles_2019_2025.png
- outputs/figures/sentinel1_seasonal_anomalies_vv_2019_2025.png
- outputs/figures/sentinel1_seasonal_anomalies_vh_2019_2025.png
- outputs/figures/sentinel1_seasonal_anomalies_vhvv_2019_2025.png
- outputs/figures/sentinel1_coverage_diagnostics_2019_2025.png
- docs/sentinel1_stage3_qc_report.md
"""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TRACKS_ORDER = ["ASCENDING_41", "DESCENDING_77", "ASCENDING_143"]
TRACK_LABELS = {
    "ASCENDING_41": r"ASCENDING_41 ($\theta \approx 42.9^\circ$, Main Swath)",
    "DESCENDING_77": r"DESCENDING_77 ($\theta \approx 37.2^\circ$, Main Swath)",
    "ASCENDING_143": r"ASCENDING_143 ($\theta \approx 32.0^\circ$, Partial East)",
}
STRATA_ORDER = ["cropland", "tree_cover", "water_wetland", "built_up", "other"]
CORE_STRATA = ["cropland", "tree_cover", "water_wetland"]
SEASONS_ORDER = ["DJF", "MAM", "JJAS", "ON"]
MONTH_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

STRATA_STYLE = {
    "cropland": {"label": "Cropland (Core)", "color": "#d95f02", "ls": "-", "lw": 1.8, "marker": "o"},
    "tree_cover": {"label": "Tree Cover (Core)", "color": "#2ca02c", "ls": "-", "lw": 1.8, "marker": "s"},
    "water_wetland": {"label": "Water / Wetland (Core)", "color": "#1f77b4", "ls": "-", "lw": 1.8, "marker": "D"},
    "built_up": {"label": "Built-up (Exploratory)", "color": "#7570b3", "ls": "--", "lw": 1.1, "marker": "^"},
    "other": {"label": "Other (Exploratory)", "color": "#666666", "ls": ":", "lw": 1.1, "marker": "v"},
}


def load_inputs() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load stratified S1 time series and merge scene-level geometry/coverage metadata."""
    tdir = PROJECT_ROOT / "outputs" / "tables"
    df_st = pd.read_csv(tdir / "sentinel1_stratified_timeseries.csv")
    df_meta = pd.read_csv(tdir / "sentinel1_backscatter_timeseries.csv")

    df_meta_use = df_meta[df_meta["use_for_analysis"]].copy()
    assert len(df_meta_use) == 615, f"Expected 615 use_for_analysis scenes, got {len(df_meta_use)}"
    assert len(df_st) == 3075, f"Expected 3075 stratified rows (615 x 5), got {len(df_st)}"

    meta_cols = ["scene_id", "mean_incidence_deg", "valid_fraction_true", "valid_fraction_grid"]
    df = pd.merge(df_st, df_meta_use[meta_cols], on="scene_id", how="left")
    assert df["mean_incidence_deg"].isna().sum() == 0

    df["date"] = pd.to_datetime(df["date"])
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month

    assert (df["vv_lin"] > 0).all() and (df["vh_lin"] > 0).all(), "Non-positive linear power in input"
    return df, df_meta_use


def aggregate_linear_group(grp: pd.DataFrame) -> dict:
    """Aggregate scene-level linear power to mean linear power and dB."""
    vv_lin_mean = float(grp["vv_lin"].mean())
    vh_lin_mean = float(grp["vh_lin"].mean())
    assert vv_lin_mean > 0 and vh_lin_mean > 0
    vv_db = float(10.0 * np.log10(vv_lin_mean))
    vh_db = float(10.0 * np.log10(vh_lin_mean))
    vh_vv_db = float(10.0 * np.log10(vh_lin_mean / vv_lin_mean))
    return {
        "n_scenes": int(len(grp)),
        "is_missing_window": False,
        "vv_lin_mean": vv_lin_mean,
        "vh_lin_mean": vh_lin_mean,
        "vv_db": vv_db,
        "vh_db": vh_db,
        "vh_vv_db": vh_vv_db,
        "mean_incidence_deg": float(grp["mean_incidence_deg"].mean()),
        "valid_pixels_mean": float(grp["valid_pixels"].mean()),
        "valid_pixels_min": int(grp["valid_pixels"].min()),
        "valid_pixels_max": int(grp["valid_pixels"].max()),
        "valid_fraction_true_mean": float(grp["valid_fraction_true"].mean()),
        "valid_fraction_true_min": float(grp["valid_fraction_true"].min()),
        "valid_fraction_true_max": float(grp["valid_fraction_true"].max()),
    }


def empty_window_metrics() -> dict:
    return {
        "n_scenes": 0,
        "is_missing_window": True,
        "vv_lin_mean": np.nan,
        "vh_lin_mean": np.nan,
        "vv_db": np.nan,
        "vh_db": np.nan,
        "vh_vv_db": np.nan,
        "mean_incidence_deg": np.nan,
        "valid_pixels_mean": np.nan,
        "valid_pixels_min": np.nan,
        "valid_pixels_max": np.nan,
        "valid_fraction_true_mean": np.nan,
        "valid_fraction_true_min": np.nan,
        "valid_fraction_true_max": np.nan,
    }


def build_monthly_tables(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Build monthly aggregates (1,260), monthly climatology (180), and monthly anomalies (1,260)."""
    track_fp = df.groupby("track_group")["track_footprint"].first().to_dict()
    grouped = {k: g for k, g in df.groupby(["track_group", "stratum", "year", "month"])}

    rows = []
    for track in TRACKS_ORDER:
        for stratum in STRATA_ORDER:
            is_exp = stratum not in CORE_STRATA
            for year in range(2019, 2026):
                for month in range(1, 13):
                    key = (track, stratum, year, month)
                    metrics = aggregate_linear_group(grouped[key]) if key in grouped else empty_window_metrics()
                    rows.append({
                        "year": year,
                        "month": month,
                        "track_group": track,
                        "track_footprint": track_fp[track],
                        "stratum": stratum,
                        "is_exploratory": is_exp,
                        **metrics,
                    })
    df_m_agg = pd.DataFrame(rows)

    # Monthly climatology (unweighted mean of linear-power-derived dB across non-missing years)
    clim_rows = []
    for (track, stratum, month), grp in df_m_agg.groupby(["track_group", "stratum", "month"]):
        valid = grp[~grp["is_missing_window"]]
        clim_rows.append({
            "month": int(month),
            "month_name": MONTH_ABBR[int(month) - 1],
            "track_group": track,
            "track_footprint": track_fp[track],
            "stratum": stratum,
            "is_exploratory": stratum not in CORE_STRATA,
            "n_years_present": int(len(valid)),
            "n_years_missing": int(grp["is_missing_window"].sum()),
            "total_scenes": int(valid["n_scenes"].sum()),
            "vv_clim_2019_2025_db": float(valid["vv_db"].mean()),
            "vv_clim_2019_2025_std_db": float(valid["vv_db"].std(ddof=1)),
            "vh_clim_2019_2025_db": float(valid["vh_db"].mean()),
            "vh_clim_2019_2025_std_db": float(valid["vh_db"].std(ddof=1)),
            "vh_vv_clim_2019_2025_db": float(valid["vh_vv_db"].mean()),
            "vh_vv_clim_2019_2025_std_db": float(valid["vh_vv_db"].std(ddof=1)),
            "reference_period_note": "short_2019_2025_mean_of_monthly_linear_power_dB",
        })
    df_m_clim = pd.DataFrame(clim_rows).sort_values(["track_group", "stratum", "month"]).reset_index(drop=True)

    clim_cols = ["month", "track_group", "stratum", "vv_clim_2019_2025_db", "vh_clim_2019_2025_db", "vh_vv_clim_2019_2025_db"]
    df_m_anom = pd.merge(df_m_agg, df_m_clim[clim_cols], on=["month", "track_group", "stratum"], how="left")
    df_m_anom["vv_anom_2019_2025_db"] = df_m_anom["vv_db"] - df_m_anom["vv_clim_2019_2025_db"]
    df_m_anom["vh_anom_2019_2025_db"] = df_m_anom["vh_db"] - df_m_anom["vh_clim_2019_2025_db"]
    df_m_anom["vh_vv_anom_2019_2025_db"] = df_m_anom["vh_vv_db"] - df_m_anom["vh_vv_clim_2019_2025_db"]
    df_m_anom["reference_period_note"] = np.where(
        df_m_anom["is_missing_window"],
        "missing_track_month_no_scenes",
        "departure_from_2019_2025_calendar_month_mean",
    )
    return df_m_agg, df_m_clim, df_m_anom


def build_seasonal_tables(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Build seasonal aggregates (420), seasonal climatology (60), and seasonal anomalies (420)."""
    df_s = df.copy()
    m = df_s["month"]
    y = df_s["year"]
    df_s["season"] = np.select(
        [m.isin([12, 1, 2]), m.isin([3, 4, 5]), m.isin([6, 7, 8, 9]), m.isin([10, 11])],
        ["DJF", "MAM", "JJAS", "ON"],
        default="",
    )
    df_s["season_year"] = np.where(m == 12, y + 1, y)
    df_s = df_s[df_s["season_year"].between(2019, 2025)].copy()

    track_fp = df.groupby("track_group")["track_footprint"].first().to_dict()
    grouped = {k: g for k, g in df_s.groupby(["track_group", "stratum", "season_year", "season"])}

    rows = []
    for track in TRACKS_ORDER:
        for stratum in STRATA_ORDER:
            is_exp = stratum not in CORE_STRATA
            for sy in range(2019, 2026):
                for seas in SEASONS_ORDER:
                    key = (track, stratum, sy, seas)
                    metrics = aggregate_linear_group(grouped[key]) if key in grouped else empty_window_metrics()
                    is_comp = not (sy == 2019 and seas == "DJF")
                    rows.append({
                        "season_year": sy,
                        "season": seas,
                        "is_complete_season": is_comp,
                        "track_group": track,
                        "track_footprint": track_fp[track],
                        "stratum": stratum,
                        "is_exploratory": is_exp,
                        **metrics,
                    })
    df_s_agg = pd.DataFrame(rows)

    # Seasonal climatology (complete seasons only: n=6 for DJF, n=7 for MAM/JJAS/ON)
    complete = df_s_agg[df_s_agg["is_complete_season"] & (~df_s_agg["is_missing_window"])]
    clim_rows = []
    for (track, stratum, seas), grp in complete.groupby(["track_group", "stratum", "season"]):
        clim_rows.append({
            "season": seas,
            "track_group": track,
            "track_footprint": track_fp[track],
            "stratum": stratum,
            "is_exploratory": stratum not in CORE_STRATA,
            "n_complete_seasons": int(len(grp)),
            "total_scenes": int(grp["n_scenes"].sum()),
            "vv_clim_2019_2025_db": float(grp["vv_db"].mean()),
            "vv_clim_2019_2025_std_db": float(grp["vv_db"].std(ddof=1)),
            "vh_clim_2019_2025_db": float(grp["vh_db"].mean()),
            "vh_clim_2019_2025_std_db": float(grp["vh_db"].std(ddof=1)),
            "vh_vv_clim_2019_2025_db": float(grp["vh_vv_db"].mean()),
            "vh_vv_clim_2019_2025_std_db": float(grp["vh_vv_db"].std(ddof=1)),
            "reference_period_note": (
                "short_2020_2025_complete_DJF_mean"
                if seas == "DJF"
                else "short_2019_2025_complete_season_mean"
            ),
        })
    s_rank = {s: i for i, s in enumerate(SEASONS_ORDER)}
    df_s_clim = pd.DataFrame(clim_rows)
    df_s_clim["_r"] = df_s_clim["season"].map(s_rank)
    df_s_clim = df_s_clim.sort_values(["track_group", "stratum", "_r"]).drop(columns=["_r"]).reset_index(drop=True)

    clim_cols = ["season", "track_group", "stratum", "vv_clim_2019_2025_db", "vh_clim_2019_2025_db", "vh_vv_clim_2019_2025_db"]
    df_s_anom = pd.merge(df_s_agg, df_s_clim[clim_cols], on=["season", "track_group", "stratum"], how="left")
    for col_base in ["vv", "vh", "vh_vv"]:
        df_s_anom[f"{col_base}_anom_2019_2025_db"] = np.where(
            df_s_anom["is_complete_season"] & (~df_s_anom["is_missing_window"]),
            df_s_anom[f"{col_base}_db"] - df_s_anom[f"{col_base}_clim_2019_2025_db"],
            np.nan,
        )
    df_s_anom["reference_period_note"] = np.where(
        df_s_anom["is_complete_season"],
        "departure_from_complete_season_mean",
        "partial_DJF_2019_JanFeb_only_anomaly_unavailable",
    )
    return df_s_agg, df_s_clim, df_s_anom


def build_coverage_diagnostics(df_m_agg: pd.DataFrame, df_s_agg: pd.DataFrame) -> pd.DataFrame:
    """Combine monthly and seasonal coverage/sampling diagnostics (1,680 rows)."""
    cols = [
        "track_group", "track_footprint", "stratum", "is_exploratory",
        "n_scenes", "is_missing_window", "mean_incidence_deg",
        "valid_pixels_mean", "valid_pixels_min", "valid_pixels_max",
        "valid_fraction_true_mean", "valid_fraction_true_min", "valid_fraction_true_max",
    ]
    m_sub = df_m_agg[["year", "month"] + cols].copy()
    m_sub["window_type"] = "monthly"
    m_sub["season_year"] = np.nan
    m_sub["season"] = ""
    m_sub["is_complete_season"] = np.nan

    s_sub = df_s_agg[["season_year", "season", "is_complete_season"] + cols].copy()
    s_sub["window_type"] = "seasonal"
    s_sub["year"] = s_sub["season_year"]
    s_sub["month"] = np.nan

    df_cov = pd.concat([m_sub, s_sub], ignore_index=True)
    return df_cov


def run_qc(
    df_raw: pd.DataFrame,
    df_m_agg: pd.DataFrame,
    df_m_clim: pd.DataFrame,
    df_m_anom: pd.DataFrame,
    df_s_agg: pd.DataFrame,
    df_s_clim: pd.DataFrame,
    df_s_anom: pd.DataFrame,
    df_cov: pd.DataFrame,
) -> list[str]:
    """Run strict QC checks across all Stage 3 tables."""
    assert len(df_m_agg) == 1260 and len(df_m_anom) == 1260
    assert len(df_m_clim) == 180
    assert len(df_s_agg) == 420 and len(df_s_anom) == 420
    assert len(df_s_clim) == 60
    assert len(df_cov) == 1680

    assert not df_m_agg.duplicated(["track_group", "stratum", "year", "month"]).any()
    assert not df_m_clim.duplicated(["track_group", "stratum", "month"]).any()
    assert not df_s_agg.duplicated(["track_group", "stratum", "season_year", "season"]).any()
    assert not df_s_clim.duplicated(["track_group", "stratum", "season"]).any()

    # Check missing months: exactly 15 rows (DESCENDING_77 in 2019-06, 2020-06, 2024-07 x 5 strata)
    miss = df_m_agg[df_m_agg["is_missing_window"]]
    assert len(miss) == 15
    assert (miss["track_group"] == "DESCENDING_77").all()
    assert (miss["n_scenes"] == 0).all()
    assert miss["vv_db"].isna().all() and miss["vh_db"].isna().all() and miss["vh_vv_db"].isna().all()
    assert set(zip(miss["year"], miss["month"])) == {(2019, 6), (2020, 6), (2024, 7)}

    # Check scene count conservation per track & stratum in monthly aggregates
    for track in TRACKS_ORDER:
        exp_n = int((df_raw["track_group"] == track).sum() / 5)
        for stratum in STRATA_ORDER:
            got_n = int(df_m_agg[(df_m_agg["track_group"] == track) & (df_m_agg["stratum"] == stratum)]["n_scenes"].sum())
            assert got_n == exp_n, f"Scene count mismatch {track}/{stratum}: {got_n} vs {exp_n}"

    # Check linear-to-dB recomputation and VH/VV linear ratio
    valid_m = df_m_agg[~df_m_agg["is_missing_window"]]
    assert (valid_m["vv_lin_mean"] > 0).all() and (valid_m["vh_lin_mean"] > 0).all()
    assert np.allclose(valid_m["vv_db"], 10.0 * np.log10(valid_m["vv_lin_mean"]), atol=1e-12)
    assert np.allclose(valid_m["vh_db"], 10.0 * np.log10(valid_m["vh_lin_mean"]), atol=1e-12)
    assert np.allclose(valid_m["vh_vv_db"], 10.0 * np.log10(valid_m["vh_lin_mean"] / valid_m["vv_lin_mean"]), atol=1e-12)
    assert ((valid_m["valid_fraction_true_mean"] > 0) & (valid_m["valid_fraction_true_mean"] <= 1.0)).all()

    # Check DJF 2019 exclusion from baseline & NaN anomaly
    assert (df_s_clim[df_s_clim["season"] == "DJF"]["n_complete_seasons"] == 6).all()
    assert (df_s_clim[df_s_clim["season"] != "DJF"]["n_complete_seasons"] == 7).all()
    djf19 = df_s_anom[(df_s_anom["season_year"] == 2019) & (df_s_anom["season"] == "DJF")]
    other_s = df_s_anom[~((df_s_anom["season_year"] == 2019) & (df_s_anom["season"] == "DJF"))]
    assert (~djf19["is_complete_season"]).all()
    assert djf19["vv_anom_2019_2025_db"].isna().all() and djf19["vh_anom_2019_2025_db"].isna().all()
    assert not other_s["vv_anom_2019_2025_db"].isna().any()

    # Zero-mean anomaly invariant
    for col in ["vv_anom_2019_2025_db", "vh_anom_2019_2025_db", "vh_vv_anom_2019_2025_db"]:
        m_err = df_m_anom[~df_m_anom["is_missing_window"]].groupby(["track_group", "stratum", "month"])[col].mean().abs().max()
        s_err = other_s.groupby(["track_group", "stratum", "season"])[col].mean().abs().max()
        assert m_err < 1e-12 and s_err < 1e-12

    lines = [
        "# Stage 3 Sentinel-1 Quality Control Report (2019–2025)",
        "",
        "- **Row & Key Completeness:** Monthly aggregates `1,260` rows, monthly climatology `180` rows, monthly anomalies `1,260` rows, seasonal aggregates `420` rows, seasonal climatology `60` rows, seasonal anomalies `420` rows, coverage diagnostics `1,680` rows; `0` duplicate keys.",
        "- **Scene Conservation:** Monthly scene sums equal source `use_for_analysis` counts per track and stratum (`ASCENDING_41`: `213`, `ASCENDING_143`: `211`, `DESCENDING_77`: `191`; total `615` scenes).",
        "- **Missing Track-Months:** Exactly `15` missing rows (`DESCENDING_77` in `2019-06`, `2020-06`, `2024-07` × `5` strata) retained with `n_scenes = 0`, `is_missing_window = True`, and `NaN` backscatter.",
        "- **Linear-Power & dB Invariants:** All linear means positive; recomputed `10*log10(vv_lin_mean)`, `10*log10(vh_lin_mean)`, and `10*log10(vh_lin_mean / vv_lin_mean)` match outputs within `1e-12 dB`.",
        "- **DJF 2019 Boundary:** Excluded from `DJF` baseline (`n_complete_seasons = 6` for `DJF`, `7` for `MAM`/`JJAS`/`ON`); `DJF 2019` anomaly columns are `NaN` (`15` rows); zero-mean anomaly invariant holds (`< 1e-12 dB`).",
    ]
    print("[QC PASS] All Stage 3 Sentinel-1 checks passed.")
    return lines


def plot_figures(df_m_clim: pd.DataFrame, df_s_anom: pd.DataFrame, df_m_agg: pd.DataFrame) -> None:
    """Generate publication-quality 300 DPI Stage 3 figures."""
    fig_dir = PROJECT_ROOT / "outputs" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")

    # 1. Monthly seasonal cycles (3 tracks x 3 vars)
    fig, axes = plt.subplots(3, 3, figsize=(15.5, 11.5), dpi=300, sharex=True)
    x = np.arange(1, 13)
    vars_info = [
        ("vv_clim_2019_2025_db", r"$\sigma^0_{\mathrm{VV}}$ (dB)"),
        ("vh_clim_2019_2025_db", r"$\sigma^0_{\mathrm{VH}}$ (dB)"),
        ("vh_vv_clim_2019_2025_db", r"$\sigma^0_{\mathrm{VH}}/\sigma^0_{\mathrm{VV}}$ (dB)"),
    ]
    for r, track in enumerate(TRACKS_ORDER):
        for c, (col, ylabel) in enumerate(vars_info):
            ax = axes[r, c]
            for stratum in STRATA_ORDER:
                sub = df_m_clim[(df_m_clim["track_group"] == track) & (df_m_clim["stratum"] == stratum)].sort_values("month")
                st = STRATA_STYLE[stratum]
                ax.plot(x, sub[col], color=st["color"], linestyle=st["ls"], linewidth=st["lw"],
                        marker=st["marker"], markersize=3.5, label=st["label"])
            if r == 0:
                ax.set_title(ylabel, fontweight="bold", fontsize=11)
            if c == 0:
                ax.set_ylabel(f"{TRACK_LABELS[track]}\nBackscatter (dB)", fontsize=8.5, fontweight="bold")
            if r == 2:
                ax.set_xticks(x)
                ax.set_xticklabels(MONTH_ABBR, fontsize=8.5)
            if r == 0 and c == 2:
                ax.legend(loc="lower right", fontsize=7.5, frameon=True)
    fig.suptitle("Sentinel-1 Monthly Seasonal Cycles by Orbit Track & Stratum (2019–2025 Linear-Power Mean -> dB)",
                 fontsize=12.5, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(fig_dir / "sentinel1_monthly_seasonal_cycles_2019_2025.png", dpi=300)
    plt.close(fig)

    # 2. Seasonal interannual anomalies (one 3x4 figure each for VV, VH, VH/VV)
    years = np.arange(2019, 2026)
    for var_col, var_title, fname in [
        ("vv_anom_2019_2025_db", r"$\Delta\sigma^0_{\mathrm{VV}}$ (dB)", "sentinel1_seasonal_anomalies_vv_2019_2025.png"),
        ("vh_anom_2019_2025_db", r"$\Delta\sigma^0_{\mathrm{VH}}$ (dB)", "sentinel1_seasonal_anomalies_vh_2019_2025.png"),
        ("vh_vv_anom_2019_2025_db", r"$\Delta(\sigma^0_{\mathrm{VH}}/\sigma^0_{\mathrm{VV}})$ (dB)", "sentinel1_seasonal_anomalies_vhvv_2019_2025.png"),
    ]:
        fig, axes = plt.subplots(3, 4, figsize=(15.5, 10.0), dpi=300, sharex=True)
        for r, track in enumerate(TRACKS_ORDER):
            for c, seas in enumerate(SEASONS_ORDER):
                ax = axes[r, c]
                for stratum in CORE_STRATA:
                    sub = df_s_anom[
                        (df_s_anom["track_group"] == track)
                        & (df_s_anom["season"] == seas)
                        & (df_s_anom["stratum"] == stratum)
                    ].sort_values("season_year")
                    st = STRATA_STYLE[stratum]
                    ax.plot(sub["season_year"], sub[var_col], color=st["color"], marker=st["marker"],
                            linewidth=1.5, markersize=4, label=st["label"])
                ax.axhline(0, color="black", linewidth=0.8)
                if seas == "DJF":
                    ax.axvline(2019, color="gray", linestyle=":", linewidth=1.0)
                if r == 0:
                    ax.set_title(f"Season: {seas}", fontweight="bold", fontsize=10.5)
                if c == 0:
                    ax.set_ylabel(f"{track}\n{var_title}", fontweight="bold", fontsize=8.5)
                if r == 2:
                    ax.set_xticks(years)
                    ax.set_xticklabels([str(y) for y in years], rotation=35, fontsize=8.5)
                if r == 0 and c == 3:
                    ax.legend(loc="upper right", fontsize=7.5, frameon=True)
        fig.suptitle(f"Sentinel-1 Seasonal Interannual Anomalies — {var_title} (Core Strata; Partial DJF 2019 Excluded)",
                     fontsize=12.5, fontweight="bold", y=0.985)
        fig.tight_layout(rect=[0, 0, 1, 0.96])
        fig.savefig(fig_dir / fname, dpi=300)
        plt.close(fig)

    # 3. Track-specific observation counts & valid spatial coverage (cropland reference)
    fig, axes = plt.subplots(2, 1, figsize=(13.5, 7.8), dpi=300, sharex=True)
    trk_colors = {"ASCENDING_41": "#1f77b4", "DESCENDING_77": "#2ca02c", "ASCENDING_143": "#d95f02"}
    for track in TRACKS_ORDER:
        sub = df_m_agg[(df_m_agg["track_group"] == track) & (df_m_agg["stratum"] == "cropland")].sort_values(["year", "month"])
        dates = pd.to_datetime(sub["year"].astype(str) + "-" + sub["month"].astype(str).str.zfill(2) + "-15")
        axes[0].plot(dates, sub["n_scenes"], color=trk_colors[track], marker="o", markersize=2.8, linewidth=1.2, label=TRACK_LABELS[track])
        axes[1].plot(dates, sub["valid_fraction_true_mean"] * 100.0, color=trk_colors[track], marker="s", markersize=2.8, linewidth=1.2, label=TRACK_LABELS[track])

    axes[0].set_ylabel("Monthly Scenes (`n_scenes`)")
    axes[0].set_yticks([0, 1, 2, 3])
    axes[0].set_title("(a) Monthly `use_for_analysis` Scene Counts per Track (0 = Missing DESCENDING_77 Month)", fontweight="bold")
    axes[0].legend(loc="lower left", fontsize=8.5, frameon=True)

    axes[1].set_ylabel("Mean District Valid Coverage (%)")
    axes[1].set_xlabel("Date")
    axes[1].set_ylim(45, 105)
    axes[1].set_title("(b) Mean District Valid-Footprint Coverage (%) per Track (`valid_fraction_true`)", fontweight="bold")
    axes[1].xaxis.set_major_locator(mdates.YearLocator())
    axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    fig.suptitle("Sentinel-1 Track-Specific Observation Counts and Spatial Footprint Coverage (2019–2025)",
                 fontsize=12, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(fig_dir / "sentinel1_coverage_diagnostics_2019_2025.png", dpi=300)
    plt.close(fig)
    print("[OK] Saved 5 Stage 3 Sentinel-1 figures to outputs/figures/.")


def main():
    df, _ = load_inputs()
    df_m_agg, df_m_clim, df_m_anom = build_monthly_tables(df)
    df_s_agg, df_s_clim, df_s_anom = build_seasonal_tables(df)
    df_cov = build_coverage_diagnostics(df_m_agg, df_s_agg)

    qc_lines = run_qc(df, df_m_agg, df_m_clim, df_m_anom, df_s_agg, df_s_clim, df_s_anom, df_cov)

    out_dir = PROJECT_ROOT / "outputs" / "tables"
    df_m_agg.to_csv(out_dir / "sentinel1_monthly_aggregates_2019_2025.csv", index=False)
    df_m_clim.to_csv(out_dir / "sentinel1_monthly_climatology_2019_2025.csv", index=False)
    df_m_anom.to_csv(out_dir / "sentinel1_monthly_anomalies_2019_2025.csv", index=False)
    df_s_agg.to_csv(out_dir / "sentinel1_seasonal_aggregates_2019_2025.csv", index=False)
    df_s_clim.to_csv(out_dir / "sentinel1_seasonal_climatology_2019_2025.csv", index=False)
    df_s_anom.to_csv(out_dir / "sentinel1_seasonal_anomalies_2019_2025.csv", index=False)
    df_cov.to_csv(out_dir / "sentinel1_coverage_diagnostics_2019_2025.csv", index=False)
    print("[OK] Saved 7 Stage 3 Sentinel-1 CSV tables to outputs/tables/.")

    qc_path = PROJECT_ROOT / "docs" / "sentinel1_stage3_qc_report.md"
    qc_path.write_text("\n".join(qc_lines) + "\n", encoding="utf-8")
    print(f"[OK] Saved QC report to {qc_path}.")

    plot_figures(df_m_clim, df_s_anom, df_m_agg)


if __name__ == "__main__":
    main()
