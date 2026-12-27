"""
Stage 1: Hydroclimatic Baseline and Anomaly Characterization (2019-2025)
========================================================================
Aggregates daily CHIRPS precipitation (~5.5 km) and daily ERA5-Land modeled
volumetric soil water (~9 km, Layers 1 & 2) to monthly, seasonal (DJF, MAM,
JJAS, ON), and annual timescales over Nagaon District, Assam.

Key Conventions & Scientific Safeguards:
- CHIRPS rainfall (satellite-gauge product) and ERA5-Land volumetric soil water
  (reanalysis land-surface model, ~30-35 cells over Nagaon) are kept strictly
  separate in naming, units, and interpretation.
- Anomalies labeled `*_anom_2019_2025_*` are departures from the short 7-year
  (2019-2025) reference period, NOT 30-year climate normals.
- Historical comparison for CHIRPS (`*_vs_1991_2020*`) uses `CHIRPS_Clim_1991_2020_mm`
  from `outputs/tables/precipitation_annual_cycle.csv`. No 1991-2020 climatology
  is fabricated for ERA5-Land soil water.
- DJF YYYY spans Dec (YYYY-1) + Jan YYYY + Feb YYYY. DJF 2019 uses Jan-Feb 2019
  only (`is_complete_season=False`); Dec 2025 is in monthly/annual outputs only.

Outputs:
- outputs/tables/hydroclimate_monthly_2019_2025.csv
- outputs/tables/hydroclimate_seasonal_2019_2025.csv
- outputs/tables/hydroclimate_annual_2019_2025.csv
- outputs/figures/hydroclimate_annual_variability_2019_2025.png
- outputs/figures/hydroclimate_monthly_climatology_anomalies_2019_2025.png
- outputs/figures/hydroclimate_seasonal_anomalies_2019_2025.png
"""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MONTH_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
SEASONS_ORDER = ["DJF", "MAM", "JJAS", "ON"]


def load_and_qc_inputs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load daily CHIRPS, daily ERA5-Land, and historical annual cycle with strict QC."""
    p_chirps = PROJECT_ROOT / "outputs" / "tables" / "chirps_daily_rainfall_2019_2025.csv"
    p_era5 = PROJECT_ROOT / "outputs" / "tables" / "era5_land_daily_soil_water_2019_2025.csv"
    p_clim = PROJECT_ROOT / "outputs" / "tables" / "precipitation_annual_cycle.csv"

    for p in (p_chirps, p_era5, p_clim):
        if not p.exists():
            raise FileNotFoundError(f"Required input missing: {p}")

    df_c = pd.read_csv(p_chirps)
    df_e = pd.read_csv(p_era5)
    df_h = pd.read_csv(p_clim)

    # Parse dates & verify continuity / uniqueness / NaNs
    df_c["date"] = pd.to_datetime(df_c["date"])
    df_e["date"] = pd.to_datetime(df_e["date"])

    assert not df_c["date"].duplicated().any(), "Duplicate dates in CHIRPS"
    assert not df_e["date"].duplicated().any(), "Duplicate dates in ERA5-Land"
    assert df_c.isna().sum().sum() == 0, "NaNs found in CHIRPS daily table"
    assert df_e.isna().sum().sum() == 0, "NaNs found in ERA5-Land daily table"

    df_c = df_c.sort_values("date").reset_index(drop=True)
    df_e = df_e.sort_values("date").reset_index(drop=True)

    assert df_c["date"].min() == pd.Timestamp("2018-12-15")
    assert df_c["date"].max() == pd.Timestamp("2025-12-31")
    assert (df_c["date"].diff().dropna().dt.days == 1).all(), "Non-contiguous dates in CHIRPS"
    assert len(df_c) == 2574, f"Expected 2574 CHIRPS rows, got {len(df_c)}"

    assert df_e["date"].min() == pd.Timestamp("2019-01-01")
    assert df_e["date"].max() == pd.Timestamp("2025-12-31")
    assert (df_e["date"].diff().dropna().dt.days == 1).all(), "Non-contiguous dates in ERA5-Land"
    assert len(df_e) == 2557, f"Expected 2557 ERA5-Land rows, got {len(df_e)}"

    assert (df_c["rainfall_mm"] >= 0).all(), "Negative CHIRPS rainfall found"
    assert ((df_e["soil_water_layer_1_m3m3"] >= 0) & (df_e["soil_water_layer_1_m3m3"] <= 1)).all()
    assert ((df_e["soil_water_layer_2_m3m3"] >= 0) & (df_e["soil_water_layer_2_m3m3"] <= 1)).all()

    assert list(df_h["Month"]) == MONTH_ABBR, "Historical climatology months mismatch"
    assert df_h["CHIRPS_Clim_1991_2020_mm"].isna().sum() == 0

    df_h["month"] = range(1, 13)
    print(
        f"[QC PASS] CHIRPS: {len(df_c)} continuous days ({df_c['date'].min().date()} to {df_c['date'].max().date()}); "
        f"ERA5-Land: {len(df_e)} continuous days ({df_e['date'].min().date()} to {df_e['date'].max().date()}); "
        f"Historical 1991-2020 CHIRPS annual mean={df_h['CHIRPS_Clim_1991_2020_mm'].sum():.2f} mm."
    )
    return df_c, df_e, df_h


def build_monthly_table(df_c: pd.DataFrame, df_e: pd.DataFrame, df_h: pd.DataFrame) -> pd.DataFrame:
    """Aggregate 2019-2025 daily CHIRPS and ERA5-Land to 84 monthly records."""
    c_19_25 = df_c[df_c["date"] >= "2019-01-01"].copy()
    c_19_25["year"] = c_19_25["date"].dt.year
    c_19_25["month"] = c_19_25["date"].dt.month

    e_19_25 = df_e.copy()
    e_19_25["year"] = e_19_25["date"].dt.year
    e_19_25["month"] = e_19_25["date"].dt.month

    m_c = (
        c_19_25.groupby(["year", "month"], as_index=False)
        .agg(
            n_days=("date", "count"),
            chirps_rainfall_mm=("rainfall_mm", "sum"),
            chirps_rainy_days_ge1mm=("rainfall_mm", lambda s: int((s >= 1.0).sum())),
            chirps_max_daily_mm=("rainfall_mm", "max"),
        )
    )
    m_e = (
        e_19_25.groupby(["year", "month"], as_index=False)
        .agg(
            era5_swvl1_mean_m3m3=("soil_water_layer_1_m3m3", "mean"),
            era5_swvl2_mean_m3m3=("soil_water_layer_2_m3m3", "mean"),
        )
    )

    df_m = pd.merge(m_c, m_e, on=["year", "month"], how="inner")
    assert len(df_m) == 84, f"Expected 84 monthly rows, got {len(df_m)}"

    # Short 2019-2025 calendar-month reference means
    ref_m = (
        df_m.groupby("month", as_index=False)
        .agg(
            chirps_ref_2019_2025_mm=("chirps_rainfall_mm", "mean"),
            era5_swvl1_ref_2019_2025_m3m3=("era5_swvl1_mean_m3m3", "mean"),
            era5_swvl2_ref_2019_2025_m3m3=("era5_swvl2_mean_m3m3", "mean"),
        )
    )
    df_m = pd.merge(df_m, ref_m, on="month", how="left")
    df_m = pd.merge(
        df_m,
        df_h[["month", "CHIRPS_Clim_1991_2020_mm"]].rename(columns={"CHIRPS_Clim_1991_2020_mm": "chirps_clim_1991_2020_mm"}),
        on="month",
        how="left",
    )

    # Anomalies
    df_m["chirps_anom_2019_2025_mm"] = df_m["chirps_rainfall_mm"] - df_m["chirps_ref_2019_2025_mm"]
    df_m["chirps_pct_anom_2019_2025"] = 100.0 * df_m["chirps_anom_2019_2025_mm"] / df_m["chirps_ref_2019_2025_mm"]
    df_m["chirps_anom_vs_1991_2020_mm"] = df_m["chirps_rainfall_mm"] - df_m["chirps_clim_1991_2020_mm"]
    df_m["chirps_pct_anom_vs_1991_2020"] = 100.0 * df_m["chirps_anom_vs_1991_2020_mm"] / df_m["chirps_clim_1991_2020_mm"]
    df_m["era5_swvl1_anom_2019_2025_m3m3"] = df_m["era5_swvl1_mean_m3m3"] - df_m["era5_swvl1_ref_2019_2025_m3m3"]
    df_m["era5_swvl2_anom_2019_2025_m3m3"] = df_m["era5_swvl2_mean_m3m3"] - df_m["era5_swvl2_ref_2019_2025_m3m3"]
    df_m["reference_period_note"] = "short_2019_2025_mean_plus_1991_2020_chirps_clim"

    df_m = df_m.sort_values(["year", "month"]).reset_index(drop=True)
    return df_m


def assign_season(dt: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Map dates to (season_year, season) with Dec(Y-1) assigned to DJF(Y)."""
    m = dt.dt.month
    y = dt.dt.year
    season = np.select(
        [m.isin([12, 1, 2]), m.isin([3, 4, 5]), m.isin([6, 7, 8, 9]), m.isin([10, 11])],
        ["DJF", "MAM", "JJAS", "ON"],
        default="",
    )
    season_year = np.where(m == 12, y + 1, y)
    return pd.Series(season_year, index=dt.index), pd.Series(season, index=dt.index)


def build_seasonal_table(df_c: pd.DataFrame, df_e: pd.DataFrame, df_h: pd.DataFrame) -> pd.DataFrame:
    """Aggregate 2019-2025 daily CHIRPS and ERA5-Land to 28 seasonal records."""
    daily = pd.merge(
        df_c[df_c["date"] >= "2019-01-01"],
        df_e,
        on="date",
        how="inner",
    )
    assert len(daily) == 2557, f"Expected 2557 merged daily rows, got {len(daily)}"

    sy, sname = assign_season(daily["date"])
    daily["season_year"] = sy
    daily["season"] = sname

    # Exclude Dec 2025 (DJF 2026 is outside 2019-2025 seasonal scope)
    daily_s = daily[daily["season_year"].between(2019, 2025)].copy()

    df_s = (
        daily_s.groupby(["season_year", "season"], as_index=False)
        .agg(
            n_days=("date", "count"),
            start_date=("date", "min"),
            end_date=("date", "max"),
            chirps_rainfall_mm=("rainfall_mm", "sum"),
            chirps_rainy_days_ge1mm=("rainfall_mm", lambda s: int((s >= 1.0).sum())),
            era5_swvl1_mean_m3m3=("soil_water_layer_1_m3m3", "mean"),
            era5_swvl2_mean_m3m3=("soil_water_layer_2_m3m3", "mean"),
        )
    )
    df_s["start_date"] = df_s["start_date"].dt.strftime("%Y-%m-%d")
    df_s["end_date"] = df_s["end_date"].dt.strftime("%Y-%m-%d")
    df_s["is_complete_season"] = ~((df_s["season_year"] == 2019) & (df_s["season"] == "DJF"))

    assert len(df_s) == 28, f"Expected 28 seasonal rows, got {len(df_s)}"

    # Short 2019-2025 seasonal means (using complete seasons only so partial DJF 2019 does not bias DJF mean)
    complete_s = df_s[df_s["is_complete_season"]]
    ref_s = (
        complete_s.groupby("season", as_index=False)
        .agg(
            chirps_ref_2019_2025_mm=("chirps_rainfall_mm", "mean"),
            era5_swvl1_ref_2019_2025_m3m3=("era5_swvl1_mean_m3m3", "mean"),
            era5_swvl2_ref_2019_2025_m3m3=("era5_swvl2_mean_m3m3", "mean"),
        )
    )
    df_s = pd.merge(df_s, ref_s, on="season", how="left")

    # 1991-2020 CHIRPS seasonal climatology
    h_map = dict(zip(df_h["month"], df_h["CHIRPS_Clim_1991_2020_mm"]))
    clim_s_map = {
        "DJF": h_map[12] + h_map[1] + h_map[2],
        "MAM": h_map[3] + h_map[4] + h_map[5],
        "JJAS": h_map[6] + h_map[7] + h_map[8] + h_map[9],
        "ON": h_map[10] + h_map[11],
    }
    df_s["chirps_clim_1991_2020_mm"] = np.where(
        (df_s["season_year"] == 2019) & (df_s["season"] == "DJF"),
        h_map[1] + h_map[2],  # Partial Jan-Feb 2019 climatology
        df_s["season"].map(clim_s_map),
    )

    # Anomalies: for partial DJF 2019, 3-month CHIRPS anomaly vs complete DJF is NaN (incommensurable totals)
    df_s["chirps_anom_2019_2025_mm"] = np.where(
        df_s["is_complete_season"],
        df_s["chirps_rainfall_mm"] - df_s["chirps_ref_2019_2025_mm"],
        np.nan,
    )
    df_s["chirps_pct_anom_2019_2025"] = 100.0 * df_s["chirps_anom_2019_2025_mm"] / df_s["chirps_ref_2019_2025_mm"]
    df_s["chirps_anom_vs_1991_2020_mm"] = df_s["chirps_rainfall_mm"] - df_s["chirps_clim_1991_2020_mm"]
    df_s["chirps_pct_anom_vs_1991_2020"] = 100.0 * df_s["chirps_anom_vs_1991_2020_mm"] / df_s["chirps_clim_1991_2020_mm"]
    df_s["era5_swvl1_anom_2019_2025_m3m3"] = df_s["era5_swvl1_mean_m3m3"] - df_s["era5_swvl1_ref_2019_2025_m3m3"]
    df_s["era5_swvl2_anom_2019_2025_m3m3"] = df_s["era5_swvl2_mean_m3m3"] - df_s["era5_swvl2_ref_2019_2025_m3m3"]
    df_s["reference_period_note"] = np.where(
        df_s["is_complete_season"],
        "short_2019_2025_complete_seasons_mean_plus_1991_2020_chirps_clim",
        "partial_DJF_2019_JanFeb_only_compared_to_JanFeb_1991_2020_clim",
    )

    season_rank = {s: i for i, s in enumerate(SEASONS_ORDER)}
    df_s["_rank"] = df_s["season"].map(season_rank)
    df_s = df_s.sort_values(["season_year", "_rank"]).drop(columns=["_rank"]).reset_index(drop=True)
    return df_s


def build_annual_table(df_c: pd.DataFrame, df_e: pd.DataFrame, df_h: pd.DataFrame) -> pd.DataFrame:
    """Aggregate 2019-2025 daily CHIRPS and ERA5-Land to 7 annual records."""
    c_19_25 = df_c[df_c["date"] >= "2019-01-01"].copy()
    c_19_25["year"] = c_19_25["date"].dt.year
    e_19_25 = df_e.copy()
    e_19_25["year"] = e_19_25["date"].dt.year

    a_c = (
        c_19_25.groupby("year", as_index=False)
        .agg(
            n_days=("date", "count"),
            chirps_rainfall_mm=("rainfall_mm", "sum"),
            chirps_rainy_days_ge1mm=("rainfall_mm", lambda s: int((s >= 1.0).sum())),
            chirps_max_daily_mm=("rainfall_mm", "max"),
        )
    )
    a_e = (
        e_19_25.groupby("year", as_index=False)
        .agg(
            era5_swvl1_mean_m3m3=("soil_water_layer_1_m3m3", "mean"),
            era5_swvl2_mean_m3m3=("soil_water_layer_2_m3m3", "mean"),
        )
    )
    df_a = pd.merge(a_c, a_e, on="year", how="inner")
    assert len(df_a) == 7, f"Expected 7 annual rows, got {len(df_a)}"

    c_ref = float(df_a["chirps_rainfall_mm"].mean())
    e1_ref = float(df_a["era5_swvl1_mean_m3m3"].mean())
    e2_ref = float(df_a["era5_swvl2_mean_m3m3"].mean())
    c_1991_2020 = float(df_h["CHIRPS_Clim_1991_2020_mm"].sum())

    df_a["chirps_ref_2019_2025_mm"] = c_ref
    df_a["chirps_clim_1991_2020_mm"] = c_1991_2020
    df_a["chirps_anom_2019_2025_mm"] = df_a["chirps_rainfall_mm"] - c_ref
    df_a["chirps_pct_anom_2019_2025"] = 100.0 * df_a["chirps_anom_2019_2025_mm"] / c_ref
    df_a["chirps_anom_vs_1991_2020_mm"] = df_a["chirps_rainfall_mm"] - c_1991_2020
    df_a["chirps_pct_anom_vs_1991_2020"] = 100.0 * df_a["chirps_anom_vs_1991_2020_mm"] / c_1991_2020
    df_a["era5_swvl1_ref_2019_2025_m3m3"] = e1_ref
    df_a["era5_swvl2_ref_2019_2025_m3m3"] = e2_ref
    df_a["era5_swvl1_anom_2019_2025_m3m3"] = df_a["era5_swvl1_mean_m3m3"] - e1_ref
    df_a["era5_swvl2_anom_2019_2025_m3m3"] = df_a["era5_swvl2_mean_m3m3"] - e2_ref
    df_a["reference_period_note"] = "short_2019_2025_mean_plus_1991_2020_chirps_clim"
    return df_a


def verify_conservation(df_c: pd.DataFrame, df_m: pd.DataFrame, df_s: pd.DataFrame, df_a: pd.DataFrame) -> None:
    """Verify exact numerical conservation between daily CHIRPS and aggregated tables."""
    c_19_25 = df_c[df_c["date"] >= "2019-01-01"]
    daily_total = float(c_19_25["rainfall_mm"].sum())
    dec_2025_total = float(c_19_25[c_19_25["date"] >= "2025-12-01"]["rainfall_mm"].sum())

    assert np.isclose(df_m["chirps_rainfall_mm"].sum(), daily_total, atol=1e-6)
    assert np.isclose(df_a["chirps_rainfall_mm"].sum(), daily_total, atol=1e-6)
    assert np.isclose(df_s["chirps_rainfall_mm"].sum() + dec_2025_total, daily_total, atol=1e-6)
    assert int(df_m["n_days"].sum()) == 2557
    assert int(df_a["n_days"].sum()) == 2557
    assert int(df_s["n_days"].sum()) + 31 == 2557
    print(f"[QC PASS] Exact conservation verified: daily 2019-2025 total={daily_total:.2f} mm (2557 days).")


def plot_figures(df_m: pd.DataFrame, df_s: pd.DataFrame, df_a: pd.DataFrame, df_h: pd.DataFrame) -> None:
    """Generate 3 publication-quality 300 DPI hydroclimate figures."""
    fig_dir = PROJECT_ROOT / "outputs" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")

    # ------------------------------------------------------------------
    # Figure 1: Annual rainfall & modeled soil-water variability
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(2, 1, figsize=(11, 8.5), dpi=300, sharex=True)
    years = df_a["year"].values

    ax = axes[0]
    colors = ["#1f77b4" if v >= 0 else "#d95f02" for v in df_a["chirps_anom_2019_2025_mm"]]
    bars = ax.bar(years, df_a["chirps_rainfall_mm"], color=colors, alpha=0.85, width=0.58, label="Annual CHIRPS Total")
    ax.axhline(df_a["chirps_ref_2019_2025_mm"].iloc[0], color="black", linestyle="--", linewidth=1.3,
               label=f"2019–2025 Mean ({df_a['chirps_ref_2019_2025_mm'].iloc[0]:.1f} mm/yr)")
    ax.axhline(df_a["chirps_clim_1991_2020_mm"].iloc[0], color="#4d4d4d", linestyle=":", linewidth=1.5,
               label=f"1991–2020 CHIRPS Clim ({df_a['chirps_clim_1991_2020_mm'].iloc[0]:.1f} mm/yr)")
    for b, val, anom in zip(bars, df_a["chirps_rainfall_mm"], df_a["chirps_anom_2019_2025_mm"]):
        ax.text(b.get_x() + b.get_width() / 2, val + 35, f"{val:.0f}\n({anom:+.0f})", ha="center", va="bottom", fontsize=8.5)
    ax.set_ylabel("Rainfall (mm/year)")
    ax.set_ylim(0, df_a["chirps_rainfall_mm"].max() * 1.25)
    ax.set_title("(a) Nagaon Annual CHIRPS Rainfall (2019–2025) vs. 2019–2025 Mean & 1991–2020 Climatology", fontweight="bold")
    ax.legend(loc="upper left", fontsize=8.5)

    ax2 = axes[1]
    ax2.plot(years, df_a["era5_swvl1_mean_m3m3"], marker="o", linewidth=2.0, color="#2ca02c", label="Layer 1 (0–7 cm)")
    ax2.plot(years, df_a["era5_swvl2_mean_m3m3"], marker="s", linewidth=2.0, color="#1b4f72", label="Layer 2 (7–28 cm)")
    ax2.axhline(df_a["era5_swvl1_ref_2019_2025_m3m3"].iloc[0], color="#2ca02c", linestyle="--", linewidth=1.0, alpha=0.7)
    ax2.axhline(df_a["era5_swvl2_ref_2019_2025_m3m3"].iloc[0], color="#1b4f72", linestyle="--", linewidth=1.0, alpha=0.7)
    ax2.set_ylabel("Volumetric Soil Water ($\\mathrm{m^3/m^3}$)")
    ax2.set_xlabel("Year")
    ax2.set_xticks(years)
    ax2.set_title("(b) Annual ERA5-Land Modeled Soil Water (~9 km District Mean; Dashed = 2019–2025 Mean)", fontweight="bold")
    ax2.legend(loc="upper right", fontsize=8.5)

    fig.tight_layout()
    fig.savefig(fig_dir / "hydroclimate_annual_variability_2019_2025.png", dpi=300)
    plt.close(fig)

    # ------------------------------------------------------------------
    # Figure 2: Monthly climatology & anomaly time series
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(3, 1, figsize=(13, 10.5), dpi=300)

    # Panel a: Monthly climatology comparison
    ax = axes[0]
    m_clim = df_m.groupby("month", as_index=False)["chirps_ref_2019_2025_mm"].first()
    x = np.arange(1, 13)
    w = 0.36
    ax.bar(x - w / 2, df_h["CHIRPS_Clim_1991_2020_mm"], width=w, color="#7f7f7f", alpha=0.85, label="CHIRPS 1991–2020 Climatology")
    ax.bar(x + w / 2, m_clim["chirps_ref_2019_2025_mm"], width=w, color="#1f77b4", alpha=0.85, label="CHIRPS 2019–2025 Mean")
    ax.set_xticks(x)
    ax.set_xticklabels(MONTH_ABBR)
    ax.set_ylabel("Rainfall (mm/month)")
    ax.set_title("(a) Monthly Mean CHIRPS Rainfall: 2019–2025 Period vs. 1991–2020 Climatology", fontweight="bold")
    ax.legend(loc="upper right", fontsize=8.5)

    # Panel b: Monthly CHIRPS anomalies (relative to 2019-2025 calendar-month mean)
    dates_m = pd.to_datetime(df_m["year"].astype(str) + "-" + df_m["month"].astype(str).str.zfill(2) + "-15")
    ax = axes[1]
    c_cols = ["#1f77b4" if v >= 0 else "#d95f02" for v in df_m["chirps_anom_2019_2025_mm"]]
    ax.bar(dates_m, df_m["chirps_anom_2019_2025_mm"], width=22, color=c_cols, alpha=0.85)
    ax.axhline(0, color="black", linewidth=0.9)
    ax.set_ylabel("Rainfall Anomaly (mm/mo)")
    ax.set_title("(b) Monthly CHIRPS Rainfall Anomaly (Relative to Short 2019–2025 Calendar-Month Mean)", fontweight="bold")
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    # Panel c: Monthly ERA5-Land soil water anomalies
    ax = axes[2]
    ax.plot(dates_m, df_m["era5_swvl1_anom_2019_2025_m3m3"], color="#2ca02c", linewidth=1.4, label="Layer 1 (0–7 cm)")
    ax.plot(dates_m, df_m["era5_swvl2_anom_2019_2025_m3m3"], color="#1b4f72", linewidth=1.4, label="Layer 2 (7–28 cm)")
    ax.axhline(0, color="black", linewidth=0.9)
    ax.set_ylabel("Soil Water Anomaly ($\\mathrm{m^3/m^3}$)")
    ax.set_xlabel("Date")
    ax.set_title("(c) Monthly ERA5-Land Modeled Soil-Water Anomaly (Relative to Short 2019–2025 Calendar-Month Mean)", fontweight="bold")
    ax.legend(loc="upper right", fontsize=8.5)
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    fig.tight_layout()
    fig.savefig(fig_dir / "hydroclimate_monthly_climatology_anomalies_2019_2025.png", dpi=300)
    plt.close(fig)

    # ------------------------------------------------------------------
    # Figure 3: Seasonal rainfall & soil-water anomaly comparison
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 8.5), dpi=300, sharex=True)
    for idx, seas in enumerate(SEASONS_ORDER):
        ax = axes[idx // 2, idx % 2]
        sub = df_s[df_s["season"] == seas].sort_values("season_year")
        sy = sub["season_year"].values

        ax_r = ax
        ax_s = ax.twinx()

        # Rainfall anomaly bars (vs 1991-2020 so partial DJF 2019 Jan-Feb vs Jan-Feb clim is also shown cleanly)
        r_vals = sub["chirps_anom_vs_1991_2020_mm"].values
        r_cols = ["#1f77b4" if v >= 0 else "#d95f02" for v in r_vals]
        bars = ax_r.bar(sy, r_vals, width=0.55, color=r_cols, alpha=0.55, label="CHIRPS Anom vs 1991–2020 (mm)")
        ax_r.axhline(0, color="gray", linewidth=0.8)

        if seas == "DJF":
            # Mark partial DJF 2019 inside the panel
            ax_r.annotate("Partial\n(Jan–Feb)", xy=(2019, r_vals[0]), xytext=(2019, 3.5),
                          ha="center", fontsize=7.5, color="#333333")

        ax_s.plot(sy, sub["era5_swvl1_anom_2019_2025_m3m3"], marker="o", color="#1b4f72", linewidth=1.6,
                  label="ERA5-Land L1 Anom (2019–2025 ref)")

        ax_r.set_title(f"Season: {seas}", fontweight="bold")
        ax_r.set_xticks(sy)
        if idx % 2 == 0:
            ax_r.set_ylabel("CHIRPS Anomaly vs 1991–2020 (mm)")
        if idx % 2 == 1:
            ax_s.set_ylabel("ERA5-Land L1 Anomaly ($\\mathrm{m^3/m^3}$)")
        if idx == 0:
            h1, l1 = ax_r.get_legend_handles_labels()
            h2, l2 = ax_s.get_legend_handles_labels()
            ax_r.legend(h1 + h2, l1 + l2, loc="lower left", fontsize=7.5)

    fig.suptitle("Seasonal CHIRPS Rainfall (vs. 1991–2020 Clim) & ERA5-Land Soil-Water Anomalies (vs. 2019–2025 Mean)",
                 fontsize=12, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(fig_dir / "hydroclimate_seasonal_anomalies_2019_2025.png", dpi=300)
    plt.close(fig)
    print("[OK] Saved 3 hydroclimate figures to outputs/figures/.")


def main():
    df_c, df_e, df_h = load_and_qc_inputs()
    df_m = build_monthly_table(df_c, df_e, df_h)
    df_s = build_seasonal_table(df_c, df_e, df_h)
    df_a = build_annual_table(df_c, df_e, df_h)

    verify_conservation(df_c, df_m, df_s, df_a)

    out_dir = PROJECT_ROOT / "outputs" / "tables"
    df_m.to_csv(out_dir / "hydroclimate_monthly_2019_2025.csv", index=False)
    df_s.to_csv(out_dir / "hydroclimate_seasonal_2019_2025.csv", index=False)
    df_a.to_csv(out_dir / "hydroclimate_annual_2019_2025.csv", index=False)
    print(f"[OK] Saved monthly ({len(df_m)} rows), seasonal ({len(df_s)} rows), and annual ({len(df_a)} rows) tables.")

    plot_figures(df_m, df_s, df_a, df_h)


if __name__ == "__main__":
    main()
