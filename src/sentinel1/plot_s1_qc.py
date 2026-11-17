"""
Sentinel-1 SAR Backscatter Quality Control & Climatology Visualization
======================================================================
Generates high-resolution publication-quality figure:
outputs/figures/sentinel1_backscatter_qc.png (300 DPI)

Panels:
1. VV sigma0 (dB) Time Series (2019-2025) per Track Group (No smoothing)
2. VH sigma0 (dB) Time Series (2019-2025) per Track Group (No smoothing)
3. VH/VV Cross-Polarization Ratio (dB) Time Series per Track Group
4. Monthly Climatological Backscatter Cycle (Months 1-12) showing seasonal dynamics.
"""

from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def main():
    csv_path = PROJECT_ROOT / "outputs" / "tables" / "sentinel1_backscatter_timeseries.csv"
    if not csv_path.exists():
        raise FileNotFoundError(f"Input table not found: {csv_path}")

    df = pd.read_csv(csv_path)
    df["datetime_utc"] = pd.to_datetime(df["datetime_utc"])
    df["date"] = pd.to_datetime(df["date"])
    df["month"] = df["datetime_utc"].dt.month

    # Filter out anomalous short slices for clean climatology (e.g. late 2025 border clips < 10% coverage)
    # But for the raw time series, plot all points and mark partial scenes distinctly
    tracks = ["ASCENDING_41", "ASCENDING_143", "DESCENDING_77"]
    track_meta = {
        "ASCENDING_41": {
            "label": r"Ascending Track 41 ($\theta \approx 42.9^\circ$, Full Swath)",
            "color": "#1f77b4",  # Steel Blue
            "marker": "o",
        },
        "ASCENDING_143": {
            "label": r"Ascending Track 143 ($\theta \approx 32.0^\circ$, East Half)",
            "color": "#ff7f0e",  # Orange
            "marker": "s",
        },
        "DESCENDING_77": {
            "label": r"Descending Track 77 ($\theta \approx 37.2^\circ$, Full Swath)",
            "color": "#2ca02c",  # Forest Green
            "marker": "^",
        },
    }

    # Set up matplotlib figure style
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
    fig, axes = plt.subplots(4, 1, figsize=(14, 16), sharex=False)
    fig.subplots_adjust(hspace=0.28)

    # -------------------------------------------------------------
    # Panel 1: VV Backscatter Time Series
    # -------------------------------------------------------------
    ax1 = axes[0]
    for trk in tracks:
        sub = df[df["track_group"] == trk].sort_values("date")
        meta = track_meta[trk]
        normal = sub[sub["use_for_analysis"] == True]
        ax1.plot(
            normal["date"],
            normal["vv_db"],
            color=meta["color"],
            marker=meta["marker"],
            markersize=3.5,
            linewidth=1.0,
            alpha=0.85,
            label=meta["label"],
        )
        excluded = sub[sub["use_for_analysis"] == False]
        if len(excluded) > 0:
            ax1.scatter(
                excluded["date"],
                excluded["vv_db"],
                facecolors="none",
                edgecolors=meta["color"],
                marker=meta["marker"],
                s=30,
                linewidths=1.2,
                label=f"{trk} Excluded Takes ({len(excluded)} scenes)" if trk == "DESCENDING_77" else None,
            )

    ax1.set_ylabel(r"$\sigma^0_{\mathrm{VV}}$ (dB)", fontsize=11, fontweight="bold")
    ax1.set_title(
        r"(a) Sentinel-1 C-Band $\sigma^0_{\mathrm{VV}}$ Copolarized Backscatter Time Series (2019–2025) - Nagaon District",
        fontsize=12,
        fontweight="bold",
        loc="left",
    )
    ax1.grid(True, linestyle="--", alpha=0.5)
    ax1.legend(loc="upper right", frameon=True, fontsize=9, ncol=2)
    ax1.xaxis.set_major_locator(mdates.YearLocator())
    ax1.xaxis.set_minor_locator(mdates.MonthLocator(bymonth=[4, 7, 10]))
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    # -------------------------------------------------------------
    # Panel 2: VH Backscatter Time Series
    # -------------------------------------------------------------
    ax2 = axes[1]
    for trk in tracks:
        sub = df[df["track_group"] == trk].sort_values("date")
        meta = track_meta[trk]
        normal = sub[sub["use_for_analysis"] == True]
        ax2.plot(
            normal["date"],
            normal["vh_db"],
            color=meta["color"],
            marker=meta["marker"],
            markersize=3.5,
            linewidth=1.0,
            alpha=0.85,
            label=meta["label"],
        )
        excluded = sub[sub["use_for_analysis"] == False]
        if len(excluded) > 0:
            ax2.scatter(
                excluded["date"],
                excluded["vh_db"],
                facecolors="none",
                edgecolors=meta["color"],
                marker=meta["marker"],
                s=30,
                linewidths=1.2,
            )

    ax2.set_ylabel(r"$\sigma^0_{\mathrm{VH}}$ (dB)", fontsize=11, fontweight="bold")
    ax2.set_title(
        r"(b) Sentinel-1 C-Band $\sigma^0_{\mathrm{VH}}$ Crosspolarized Backscatter Time Series (2019–2025)",
        fontsize=12,
        fontweight="bold",
        loc="left",
    )
    ax2.grid(True, linestyle="--", alpha=0.5)
    ax2.legend(loc="upper right", frameon=True, fontsize=9, ncol=2)
    ax2.xaxis.set_major_locator(mdates.YearLocator())
    ax2.xaxis.set_minor_locator(mdates.MonthLocator(bymonth=[4, 7, 10]))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    # -------------------------------------------------------------
    # Panel 3: VH/VV Cross-Polarization Ratio Time Series
    # -------------------------------------------------------------
    ax3 = axes[2]
    for trk in tracks:
        sub = df[df["track_group"] == trk].sort_values("date")
        meta = track_meta[trk]
        normal = sub[sub["use_for_analysis"] == True]
        ax3.plot(
            normal["date"],
            normal["vh_vv_db"],
            color=meta["color"],
            marker=meta["marker"],
            markersize=3.5,
            linewidth=1.0,
            alpha=0.85,
            label=meta["label"],
        )
        excluded = sub[sub["use_for_analysis"] == False]
        if len(excluded) > 0:
            ax3.scatter(
                excluded["date"],
                excluded["vh_vv_db"],
                facecolors="none",
                edgecolors=meta["color"],
                marker=meta["marker"],
                s=30,
                linewidths=1.2,
            )

    ax3.set_ylabel(r"$\sigma^0_{\mathrm{VH}} - \sigma^0_{\mathrm{VV}}$ (dB)", fontsize=11, fontweight="bold")
    ax3.set_title(
        r"(c) Cross-Polarization Ratio $\sigma^0_{\mathrm{VH}} / \sigma^0_{\mathrm{VV}}$ (Volume Scattering / Depolarization Proxy)",
        fontsize=12,
        fontweight="bold",
        loc="left",
    )
    ax3.grid(True, linestyle="--", alpha=0.5)
    ax3.legend(loc="upper right", frameon=True, fontsize=9, ncol=2)
    ax3.xaxis.set_major_locator(mdates.YearLocator())
    ax3.xaxis.set_minor_locator(mdates.MonthLocator(bymonth=[4, 7, 10]))
    ax3.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    # -------------------------------------------------------------
    # Panel 4: Monthly Climatological Backscatter Cycle
    # -------------------------------------------------------------
    ax4 = axes[3]
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    x = np.arange(1, 13)
    offsets = [-0.2, 0.0, 0.2]

    # Strictly use clean analysis subset for climatology
    df_clim = df[df["use_for_analysis"] == True]

    for i, trk in enumerate(tracks):
        sub = df_clim[df_clim["track_group"] == trk]
        meta = track_meta[trk]
        m_stats = sub.groupby("month").agg(
            vv_mean=("vv_db", "mean"),
            vv_std=("vv_db", "std"),
            vh_mean=("vh_db", "mean"),
            vh_std=("vh_db", "std"),
            cr_mean=("vh_vv_db", "mean"),
            cr_std=("vh_vv_db", "std"),
        )

        ax4.errorbar(
            x + offsets[i],
            m_stats["vv_mean"],
            yerr=m_stats["vv_std"],
            fmt=meta["marker"] + "-",
            color=meta["color"],
            capsize=3,
            capthick=1.0,
            linewidth=1.2,
            markersize=5,
            label=f"{trk} (" + r"$\sigma^0_{\mathrm{VV}}\pm 1\sigma$" + ")",
        )
        # Also plot VH on a dashed line
        ax4.errorbar(
            x + offsets[i],
            m_stats["vh_mean"],
            yerr=m_stats["vh_std"],
            fmt=meta["marker"] + "--",
            color=meta["color"],
            alpha=0.65,
            capsize=2,
            capthick=0.8,
            linewidth=1.0,
            markersize=4,
            label=f"{trk} (" + r"$\sigma^0_{\mathrm{VH}}\pm 1\sigma$" + ")",
        )

    ax4.set_xticks(x)
    ax4.set_xticklabels(month_names, fontsize=10, fontweight="bold")
    ax4.set_xlabel("Month of Year", fontsize=11, fontweight="bold")
    ax4.set_ylabel(r"$\sigma^0$ Mean $\pm$ 1 SD (dB)", fontsize=11, fontweight="bold")
    ax4.set_title(
        "(d) Monthly Climatological Backscatter Cycle (2019–2025 Multi-Year Average)",
        fontsize=12,
        fontweight="bold",
        loc="left",
    )
    ax4.grid(True, linestyle="--", alpha=0.5)
    ax4.legend(loc="lower right", frameon=True, fontsize=8, ncol=3)

    # Save figure
    out_fig = PROJECT_ROOT / "outputs" / "figures" / "sentinel1_backscatter_qc.png"
    out_fig.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_fig, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"[OK] Saved 300 DPI QC figure to: {out_fig}")


if __name__ == "__main__":
    main()
