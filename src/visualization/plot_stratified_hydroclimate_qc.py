"""
Sentinel-1 SAR Stratified Backscatter and Hydroclimatic QC Visualization
========================================================================
Generates publication-quality figure:
outputs/figures/sentinel1_stratified_hydroclimate_qc.png (300 DPI)

Panels:
1. Ascending Track 41 (theta ~ 42.9 deg): VV and VH sigma0 vs date across 4 strata
   (cropland, tree cover, water/wetland, built-up)
2. Descending Track 77 (theta ~ 37.2 deg): VV and VH sigma0 vs date across 4 strata
3. Ascending Track 143 (theta ~ 32.0 deg): VV and VH sigma0 vs date across 4 strata
4. CHIRPS daily precipitation (mm/day) aligned across the identical 2019-2025 period.

Strictly no temporal smoothing, moving averages, or correlation statements.
"""

from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def main():
    s1_csv = PROJECT_ROOT / "outputs" / "tables" / "sentinel1_stratified_timeseries.csv"
    chirps_csv = PROJECT_ROOT / "outputs" / "tables" / "chirps_daily_rainfall_2019_2025.csv"

    if not s1_csv.exists():
        raise FileNotFoundError(f"Stratified table not found: {s1_csv}")
    if not chirps_csv.exists():
        raise FileNotFoundError(f"CHIRPS table not found: {chirps_csv}")

    df_s1 = pd.read_csv(s1_csv)
    df_s1["date"] = pd.to_datetime(df_s1["date"])
    df_s1["datetime_utc"] = pd.to_datetime(df_s1["datetime_utc"])

    df_chirps = pd.read_csv(chirps_csv)
    df_chirps["date"] = pd.to_datetime(df_chirps["date"])
    # Filter CHIRPS to 2019-2025 matching the SAR observation period
    df_chirps = df_chirps[(df_chirps["date"] >= "2019-01-01") & (df_chirps["date"] <= "2025-12-31")].sort_values("date")

    # Define strata metadata (colors, markers, labels)
    strata_meta = {
        "cropland": {
            "label": "Cropland (Class 40)",
            "color": "#d95f02",  # Rust orange
            "marker": "o",
            "zorder": 4,
        },
        "tree_cover": {
            "label": "Tree Cover (Class 10)",
            "color": "#2ca02c",  # Forest green
            "marker": "s",
            "zorder": 3,
        },
        "built_up": {
            "label": "Built-up (Class 50)",
            "color": "#7570b3",  # Muted purple
            "marker": "^",
            "zorder": 2,
        },
        "water_wetland": {
            "label": "Water / Wetland (Classes 80 & 90)",
            "color": "#1f77b4",  # Steel blue
            "marker": "D",
            "zorder": 1,
        },
    }

    # Track metadata
    tracks_info = [
        ("ASCENDING_41", r"Ascending Track 41 ($\theta \approx 42.9^\circ$, Main Swath)", "(a)", "(b)"),
        ("DESCENDING_77", r"Descending Track 77 ($\theta \approx 37.2^\circ$, Main Swath)", "(c)", "(d)"),
        ("ASCENDING_143", r"Ascending Track 143 ($\theta \approx 32.0^\circ$, Partial East)", "(e)", "(f)"),
    ]

    # Set up matplotlib style
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
    fig = plt.figure(figsize=(16, 14), dpi=300)
    gs = fig.add_gridspec(4, 2, height_ratios=[1.0, 1.0, 1.0, 0.65], hspace=0.28, wspace=0.14)

    axes_sar = []
    # Plot rows 0..2 for SAR tracks
    for row_idx, (trk_name, trk_title, panel_vv, panel_vh) in enumerate(tracks_info):
        ax_vv = fig.add_subplot(gs[row_idx, 0])
        ax_vh = fig.add_subplot(gs[row_idx, 1], sharex=ax_vv)
        axes_sar.extend([ax_vv, ax_vh])

        trk_data = df_s1[df_s1["track_group"] == trk_name]

        for stratum_key, meta in strata_meta.items():
            sub = trk_data[trk_data["stratum"] == stratum_key].sort_values("date")
            if sub.empty:
                continue

            # Plot VV
            ax_vv.plot(
                sub["date"],
                sub["vv_db"],
                color=meta["color"],
                marker=meta["marker"],
                markersize=2.8,
                linewidth=0.85,
                alpha=0.85,
                label=meta["label"],
                zorder=meta["zorder"],
            )

            # Plot VH
            ax_vh.plot(
                sub["date"],
                sub["vh_db"],
                color=meta["color"],
                marker=meta["marker"],
                markersize=2.8,
                linewidth=0.85,
                alpha=0.85,
                label=meta["label"],
                zorder=meta["zorder"],
            )

        # Style VV panel
        ax_vv.set_ylabel(r"$\sigma^0_{\mathrm{VV}}$ (dB)", fontsize=10, fontweight="bold")
        ax_vv.set_title(f"{panel_vv} {trk_title} — " + r"$\sigma^0_{\mathrm{VV}}$", fontsize=10.5, fontweight="bold", loc="left")
        ax_vv.grid(True, linestyle="--", alpha=0.45)
        ax_vv.set_ylim(-18.5, -4.5)

        # Style VH panel
        ax_vh.set_ylabel(r"$\sigma^0_{\mathrm{VH}}$ (dB)", fontsize=10, fontweight="bold")
        ax_vh.set_title(f"{panel_vh} {trk_title} — " + r"$\sigma^0_{\mathrm{VH}}$", fontsize=10.5, fontweight="bold", loc="left")
        ax_vh.grid(True, linestyle="--", alpha=0.45)
        ax_vh.set_ylim(-26.0, -10.0)

        # Add legend only to top row to minimize clutter
        if row_idx == 0:
            ax_vv.legend(loc="lower left", fontsize=8, frameon=True, framealpha=0.9, ncol=2)
            ax_vh.legend(loc="lower left", fontsize=8, frameon=True, framealpha=0.9, ncol=2)

    # Row 3: Daily CHIRPS Rainfall spanning both columns
    ax_rain = fig.add_subplot(gs[3, :], sharex=axes_sar[0])
    ax_rain.bar(
        df_chirps["date"],
        df_chirps["rainfall_mm"],
        width=1.0,
        color="#1f78b4",
        edgecolor="none",
        alpha=0.8,
        label="Daily Precipitation (CHIRPS v2.0)",
    )
    ax_rain.set_ylabel("Rainfall (mm/day)", fontsize=10, fontweight="bold")
    ax_rain.set_title(
        "(g) CHIRPS v2.0 Daily District-Averaged Rainfall (2019–2025) — Nagaon District, Assam",
        fontsize=10.5,
        fontweight="bold",
        loc="left",
    )
    ax_rain.set_ylim(0, max(df_chirps["rainfall_mm"].max() * 1.08, 120))
    ax_rain.grid(True, linestyle="--", alpha=0.45)
    ax_rain.legend(loc="upper right", fontsize=8.5, frameon=True, framealpha=0.9)

    # Date formatting across all synchronized axes
    ax_rain.set_xlim(pd.Timestamp("2019-01-01"), pd.Timestamp("2025-12-31"))
    ax_rain.xaxis.set_major_locator(mdates.YearLocator())
    ax_rain.xaxis.set_minor_locator(mdates.MonthLocator(bymonth=[4, 7, 10]))
    ax_rain.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax_rain.set_xlabel("Observation Date (UTC)", fontsize=11, fontweight="bold")

    # Hide x tick labels on the upper SAR panels
    for ax in axes_sar:
        plt.setp(ax.get_xticklabels(), visible=False)

    out_fig = PROJECT_ROOT / "outputs" / "figures" / "sentinel1_stratified_hydroclimate_qc.png"
    out_fig.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_fig, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"[OK] Stratified QC figure saved successfully: {out_fig}")
    print(f"     Dimensions: 16x14 in, 300 DPI")


if __name__ == "__main__":
    main()
