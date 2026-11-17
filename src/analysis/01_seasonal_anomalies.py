"""
Seasonal Climatology and Anomaly Analysis of Sentinel-1 Backscatter and Rainfall
================================================================================
Calculates per-track, per-stratum monthly climatologies and anomalies for:
1. Cropland (Class 40)
2. Tree Cover (Class 10)
3. Water / Wetland (Classes 80 & 90)

Excludes exploratory strata (built_up and other).
Calculates 12-day antecedent rainfall monthly climatology and anomalies.

Outputs:
- outputs/tables/sentinel1_seasonal_anomalies.csv
- outputs/figures/sentinel1_seasonal_anomalies.png (300 DPI)

Strictly no temporal smoothing, filtering, or cross-correlation modeling.
"""

from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def main():
    strat_csv = PROJECT_ROOT / "outputs" / "tables" / "sentinel1_stratified_timeseries.csv"
    matchup_csv = PROJECT_ROOT / "outputs" / "tables" / "sentinel1_hydroclimate_matchup.csv"

    if not strat_csv.exists():
        raise FileNotFoundError(f"Stratified table not found: {strat_csv}")
    if not matchup_csv.exists():
        raise FileNotFoundError(f"Matchup table not found: {matchup_csv}")

    df_strat = pd.read_csv(strat_csv)
    df_match = pd.read_csv(matchup_csv)

    # 1. Filter to core analysis strata (Cropland, Tree Cover, Water/Wetland)
    core_strata = ["cropland", "tree_cover", "water_wetland"]
    df_core = df_strat[df_strat["stratum"].isin(core_strata)].copy()

    # 2. Merge 12-day antecedent rainfall from matchup table
    df_match_sub = df_match[["scene_id", "antecedent_rainfall_12d_mm"]].drop_duplicates("scene_id")
    df_merged = pd.merge(df_core, df_match_sub, on="scene_id", how="left")

    df_merged["date"] = pd.to_datetime(df_merged["date"])
    df_merged["datetime_utc"] = pd.to_datetime(df_merged["datetime_utc"])
    df_merged["month"] = df_merged["datetime_utc"].dt.month

    # 3. Compute per-track, per-stratum monthly climatology
    # Anomaly = value minus the mean for that calendar month and track
    # First: SAR backscatter climatologies
    clim_sar = (
        df_merged.groupby(["track_group", "stratum", "month"])[["vv_db", "vh_db"]]
        .mean()
        .reset_index()
        .rename(columns={"vv_db": "vv_climatology_db", "vh_db": "vh_climatology_db"})
    )

    df_merged = pd.merge(df_merged, clim_sar, on=["track_group", "stratum", "month"], how="left")
    df_merged["vv_anomaly_db"] = df_merged["vv_db"] - df_merged["vv_climatology_db"]
    df_merged["vh_anomaly_db"] = df_merged["vh_db"] - df_merged["vh_climatology_db"]

    # Second: 12-day Antecedent Rainfall Climatology per track group
    # (Since each track samples specific dates in each month)
    clim_rain = (
        df_merged.groupby(["track_group", "month"])["antecedent_rainfall_12d_mm"]
        .mean()
        .reset_index()
        .rename(columns={"antecedent_rainfall_12d_mm": "rainfall_12d_climatology_mm"})
    )

    df_merged = pd.merge(df_merged, clim_rain, on=["track_group", "month"], how="left")
    df_merged["rainfall_12d_anomaly_mm"] = (
        df_merged["antecedent_rainfall_12d_mm"] - df_merged["rainfall_12d_climatology_mm"]
    )

    # Sort and reorder columns
    cols_order = [
        "scene_id",
        "date",
        "datetime_utc",
        "year",
        "month",
        "track_group",
        "track_footprint",
        "stratum",
        "vv_db",
        "vh_db",
        "vh_vv_db",
        "vv_climatology_db",
        "vh_climatology_db",
        "vv_anomaly_db",
        "vh_anomaly_db",
        "antecedent_rainfall_12d_mm",
        "rainfall_12d_climatology_mm",
        "rainfall_12d_anomaly_mm",
        "valid_pixels",
    ]
    df_out = df_merged[cols_order].sort_values(by=["track_group", "stratum", "datetime_utc"]).reset_index(drop=True)

    # 4. Save anomaly table
    out_csv = PROJECT_ROOT / "outputs" / "tables" / "sentinel1_seasonal_anomalies.csv"
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    df_out.to_csv(out_csv, index=False)
    print("=" * 80)
    print("SENTINEL-1 & HYDROCLIMATE SEASONAL ANOMALY ANALYSIS")
    print("=" * 80)
    print(f"[OK] Saved seasonal anomaly table ({len(df_out)} rows) to: {out_csv}")

    # 5. Report number of points per series
    print("\nNumber of Points per Series (Track x Stratum):")
    counts = df_out.groupby(["track_group", "stratum"]).size().reset_index(name="n_points")
    for _, r in counts.iterrows():
        print(f"  {r['track_group']:<15} | {r['stratum']:<15} : {r['n_points']} observations")
    print(f"  Total Anomaly Observations: {len(df_out)}")

    # Summary of anomaly distributions
    print("\nAnomaly Distribution Statistics (Mean, Min, Max, Std):")
    stats = df_out.groupby(["track_group", "stratum"])[["vv_anomaly_db", "vh_anomaly_db"]].agg(["mean", "min", "max", "std"])
    print(stats.round(3).to_string())

    # 6. Generate Publication Figure
    print("\nGenerating 300 DPI Publication Diagnostic Figure...")
    strata_meta = {
        "cropland": {"label": "Cropland (Class 40)", "color": "#d95f02", "marker": "o", "zorder": 3},
        "tree_cover": {"label": "Tree Cover (Class 10)", "color": "#2ca02c", "marker": "s", "zorder": 2},
        "water_wetland": {"label": "Water / Wetland (Classes 80 & 90)", "color": "#1f77b4", "marker": "D", "zorder": 1},
    }

    tracks_info = [
        ("ASCENDING_41", r"Ascending Track 41 ($\theta \approx 42.9^\circ$, Main Swath)", "(a)", "(b)"),
        ("DESCENDING_77", r"Descending Track 77 ($\theta \approx 37.2^\circ$, Main Swath)", "(c)", "(d)"),
        ("ASCENDING_143", r"Ascending Track 143 ($\theta \approx 32.0^\circ$, Partial East)", "(e)", "(f)"),
    ]

    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
    fig = plt.figure(figsize=(16, 14), dpi=300)
    gs = fig.add_gridspec(4, 2, height_ratios=[1.0, 1.0, 1.0, 0.65], hspace=0.28, wspace=0.14)

    axes_sar = []

    for row_idx, (trk_name, trk_title, pan_vv, pan_vh) in enumerate(tracks_info):
        ax_vv = fig.add_subplot(gs[row_idx, 0])
        ax_vh = fig.add_subplot(gs[row_idx, 1], sharex=ax_vv)
        axes_sar.extend([ax_vv, ax_vh])

        trk_data = df_out[df_out["track_group"] == trk_name]

        # Horizontal zero baseline
        ax_vv.axhline(0, color="black", linestyle="--", linewidth=0.9, alpha=0.7, zorder=0)
        ax_vh.axhline(0, color="black", linestyle="--", linewidth=0.9, alpha=0.7, zorder=0)

        for s_key, s_meta in strata_meta.items():
            sub = trk_data[trk_data["stratum"] == s_key].sort_values("date")
            if sub.empty:
                continue

            # Plot VV anomaly
            ax_vv.plot(
                sub["date"],
                sub["vv_anomaly_db"],
                color=s_meta["color"],
                marker=s_meta["marker"],
                markersize=2.8,
                linewidth=0.85,
                alpha=0.85,
                label=s_meta["label"],
                zorder=s_meta["zorder"],
            )

            # Plot VH anomaly
            ax_vh.plot(
                sub["date"],
                sub["vh_anomaly_db"],
                color=s_meta["color"],
                marker=s_meta["marker"],
                markersize=2.8,
                linewidth=0.85,
                alpha=0.85,
                label=s_meta["label"],
                zorder=s_meta["zorder"],
            )

        ax_vv.set_ylabel(r"$\Delta\sigma^0_{\mathrm{VV}}$ Anomaly (dB)", fontsize=9.5, fontweight="bold")
        ax_vv.set_title(f"{pan_vv} {trk_title} — " + r"$\Delta\sigma^0_{\mathrm{VV}}$", fontsize=10.5, fontweight="bold", loc="left")
        ax_vv.set_ylim(-4.0, 4.0)
        ax_vv.grid(True, linestyle="--", alpha=0.45)

        ax_vh.set_ylabel(r"$\Delta\sigma^0_{\mathrm{VH}}$ Anomaly (dB)", fontsize=9.5, fontweight="bold")
        ax_vh.set_title(f"{pan_vh} {trk_title} — " + r"$\Delta\sigma^0_{\mathrm{VH}}$", fontsize=10.5, fontweight="bold", loc="left")
        ax_vh.set_ylim(-4.0, 4.0)
        ax_vh.grid(True, linestyle="--", alpha=0.45)

        if row_idx == 0:
            ax_vv.legend(loc="lower left", fontsize=8.5, frameon=True, framealpha=0.9, ncol=3)
            ax_vh.legend(loc="lower left", fontsize=8.5, frameon=True, framealpha=0.9, ncol=3)

    # Row 3: 12-day Antecedent Rainfall Anomaly spanning both columns
    ax_rain = fig.add_subplot(gs[3, :], sharex=axes_sar[0])
    ax_rain.axhline(0, color="black", linestyle="--", linewidth=0.9, alpha=0.7, zorder=0)

    # Plot rainfall anomalies per acquisition date from Track 41 (representative main swath)
    # or all acquisition dates uniquely
    df_rain_unique = df_out[["date", "rainfall_12d_anomaly_mm"]].drop_duplicates("date").sort_values("date")
    
    # Positive anomalies (blue) and negative anomalies (brown/red)
    pos = df_rain_unique["rainfall_12d_anomaly_mm"] >= 0
    ax_rain.bar(
        df_rain_unique.loc[pos, "date"],
        df_rain_unique.loc[pos, "rainfall_12d_anomaly_mm"],
        width=2.5,
        color="#2b83ba",
        edgecolor="none",
        alpha=0.85,
        label=r"Positive Rainfall Anomaly ($\Delta R_{12\mathrm{d}} \geq 0$)",
    )
    ax_rain.bar(
        df_rain_unique.loc[~pos, "date"],
        df_rain_unique.loc[~pos, "rainfall_12d_anomaly_mm"],
        width=2.5,
        color="#d7191c",
        edgecolor="none",
        alpha=0.85,
        label=r"Deficit Rainfall Anomaly ($\Delta R_{12\mathrm{d}} < 0$)",
    )

    ax_rain.set_ylabel(r"$\Delta R_{12\mathrm{d}}$ (mm)", fontsize=10, fontweight="bold")
    ax_rain.set_title(
        r"(g) CHIRPS 12-Day Antecedent Rainfall Anomaly ($\Delta R_{12\mathrm{d}}$) at SAR Acquisition Dates (2019–2025)",
        fontsize=10.5,
        fontweight="bold",
        loc="left",
    )
    ax_rain.grid(True, linestyle="--", alpha=0.45)
    ax_rain.legend(loc="upper right", fontsize=8.5, frameon=True, framealpha=0.9, ncol=2)

    # Date formatting across all synchronized axes
    ax_rain.set_xlim(pd.Timestamp("2019-01-01"), pd.Timestamp("2025-12-31"))
    ax_rain.xaxis.set_major_locator(mdates.YearLocator())
    ax_rain.xaxis.set_minor_locator(mdates.MonthLocator(bymonth=[4, 7, 10]))
    ax_rain.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax_rain.set_xlabel("Observation Date (UTC)", fontsize=11, fontweight="bold")

    for ax in axes_sar:
        plt.setp(ax.get_xticklabels(), visible=False)

    out_fig = PROJECT_ROOT / "outputs" / "figures" / "sentinel1_seasonal_anomalies.png"
    out_fig.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_fig, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"[OK] Saved seasonal anomalies QC figure (300 DPI) to: {out_fig}")


if __name__ == "__main__":
    main()
