"""
Stage 5A: Exploratory Floodplain Dynamics Screening (2019-2025)
===============================================================
Pure local Python exploratory screening (zero GEE requests, no flood-event mapping)
across all 14 JJAS and ON seasons (2019-2025) using Stage 4A harmonized tables.

Objectives (Decision 018):
- Screen CHIRPS rainfall, ERA5-Land swvl1/swvl2, Sentinel-1 VV/VH (3 tracks separate),
  and Sentinel-2 MNDWI/NDVI anomalies across core strata ('cropland', 'tree_cover',
  'water_wetland').
- Identify periods of multi-sensor agreement and disagreement.
- Distinguish seasonal water-expansion signals from confirmed flood inundation.
- Produce a diverse shortlist of candidate periods (not just the wettest year).

Outputs:
- outputs/tables/floodplain_screening_matrix_2019_2025.csv
- outputs/tables/floodplain_candidate_periods_2019_2025.csv
- outputs/figures/floodplain_multisensor_screening_2019_2025.png
- docs/floodplain_stage5a_screening_report.md
"""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TRACKS_ORDER = ["ASCENDING_41", "DESCENDING_77", "ASCENDING_143"]
TRACK_COLORS = {"ASCENDING_41": "#1f77b4", "DESCENDING_77": "#2ca02c", "ASCENDING_143": "#d95f02"}


def build_screening_matrix(df_s: pd.DataFrame) -> pd.DataFrame:
    """Build 14-row JJAS/ON screening matrix combining hydroclimate, S2, and 3-track S1."""
    sub = df_s[df_s["season"].isin(["JJAS", "ON"])].copy()
    rows = []
    for (sy, seas), grp in sub.groupby(["season_year", "season"]):
        hc = grp.iloc[0]
        row = {
            "season_year": int(sy),
            "season": seas,
            "chirps_rainfall_mm": float(hc["chirps_rainfall_mm"]),
            "chirps_anom_2019_2025_mm": float(hc["chirps_anom_2019_2025_mm"]),
            "chirps_anom_vs_1991_2020_mm": float(hc["chirps_anom_vs_1991_2020_mm"]),
            "era5_swvl1_anom_m3m3": float(hc["era5_swvl1_anom_2019_2025_m3m3"]),
            "era5_swvl2_anom_m3m3": float(hc["era5_swvl2_anom_2019_2025_m3m3"]),
        }
        for st in ["cropland", "tree_cover", "water_wetland"]:
            st_sub = grp[grp["stratum"] == st]
            s2r = st_sub.iloc[0]
            row[f"s2_{st}_MNDWI_anom"] = float(s2r["s2_MNDWI_anom_2019_2025"])
            row[f"s2_{st}_NDVI_anom"] = float(s2r["s2_NDVI_anom_2019_2025"])
            row[f"s2_{st}_acq_mean"] = float(s2r["s2_ndvi_valid_acq_count_mean"])
            row[f"s2_{st}_valid_frac"] = float(s2r["s2_NDVI_valid_fraction"])
            for trk in TRACKS_ORDER:
                tr_row = st_sub[st_sub["track_group"] == trk].iloc[0]
                tshort = {"ASCENDING_41": "T41", "DESCENDING_77": "T77", "ASCENDING_143": "T143"}[trk]
                row[f"s1_{st}_{tshort}_vv_anom"] = float(tr_row["s1_vv_anom_2019_2025_db"])
                row[f"s1_{st}_{tshort}_vh_anom"] = float(tr_row["s1_vh_anom_2019_2025_db"])
                row[f"s1_{st}_{tshort}_n_scenes"] = int(tr_row["s1_n_scenes"])
        rows.append(row)

    df_mat = pd.DataFrame(rows).sort_values(["season", "season_year"]).reset_index(drop=True)
    return df_mat


def build_candidate_shortlist(df_mat: pd.DataFrame, df_m: pd.DataFrame) -> pd.DataFrame:
    """Create transparent shortlist of 6 contrasting candidate periods with monthly context."""
    candidates_meta = [
        (
            2020, "JJAS", "multi_sensor_wetland_expansion_under_rainfall_deficit",
            "Strongest JJAS water_wetland MNDWI (+0.159), negative NDVI (-0.061), and negative S1 VH across all 3 tracks (-1.39 to -2.24 dB) with positive ERA5 swvl1 (+0.0037).",
            "CHIRPS JJAS rainfall was below average (-50.1 mm vs 2019-25; -183.7 mm vs 1991-2020); 2020-07 had low S2 valid fraction (0.338 in water_wetland); upstream river inflow vs local rain cannot be separated without gauge data.",
        ),
        (
            2020, "ON", "prolonged_post_monsoon_water_expansion_agreement",
            "All sensors agree on post-monsoon wetness: CHIRPS +42.3 mm (+72.2 mm vs 1991-2020), ERA5 swvl1 +0.0174, water_wetland MNDWI +0.500, NDVI -0.128, and S1 VH -1.11 to -1.93 dB across all 3 tracks.",
            "Static WorldCover 2021 mask may capture seasonal channel/beel persistence; requires pixel-scale water mapping and gauge stages to distinguish standing floodwater from normal slow drainage.",
        ),
        (
            2021, "JJAS", "driest_monsoon_contrast",
            "Driest JJAS in 2019-2025 (-149.7 mm vs 2019-25; -283.3 mm vs 1991-2020); highest cropland NDVI (+0.068), negative cropland MNDWI (-0.038), and positive cropland S1 VH on MAIN_SWATH tracks (+0.27 to +0.39 dB).",
            "Despite dry rainfall, water_wetland MNDWI remained slightly positive (+0.096) and T143 VH was negative (-0.53 dB), showing east-vs-district footprint contrast.",
        ),
        (
            2022, "JJAS", "cropland_surface_water_peak_anomaly",
            "Strongest cropland MNDWI (+0.064) and most negative cropland NDVI (-0.065), with negative S1 VH on MAIN_SWATH tracks (-0.16 to -0.18 dB), despite near-average JJAS rainfall (-14.4 mm).",
            "Sub-seasonal May-June heavy rain events may drive early-monsoon cropland inundation masked in 4-month JJAS totals; T143 cropland VH (+0.16 dB) disagrees with MAIN_SWATH tracks.",
        ),
        (
            2023, "JJAS", "negative_wetland_water_index_contrast",
            "Strongest negative water_wetland MNDWI (-0.162), negative cropland MNDWI (-0.061), lowest ERA5 swvl1 (-0.0039), and positive S1 VH across all 3 tracks (+0.05 to +0.77 dB).",
            "Reflects reduced open-water fraction or increased emergent vegetation/exposed bars relative to 2019-2020, not necessarily drought without river-stage verification.",
        ),
        (
            2025, "JJAS", "wettest_monsoon_forcing_sensor_disagreement",
            "Wettest JJAS (+352.7 mm vs 2019-25; +219.2 mm vs 1991-2020), yet water_wetland MNDWI is negative (-0.115), ERA5 swvl1 is negative (-0.0030), and S1 VH is strongly positive (+0.94 to +1.28 dB across all 3 tracks).",
            "Strong sensor disagreement: heavy 2025 rainfall did not produce higher district-median MNDWI or lower S1 backscatter in WorldCover 2021 water_wetland; could reflect emergent vegetation, channel migration since 2021, or timing of clear S2 overpasses.",
        ),
    ]

    cand_rows = []
    for sy, seas, regime, rationale, gaps in candidates_meta:
        r = df_mat[(df_mat["season_year"] == sy) & (df_mat["season"] == seas)].iloc[0].to_dict()
        # Add peak/min monthly CHIRPS context within the season
        months = [6, 7, 8, 9] if seas == "JJAS" else [10, 11]
        m_sub = df_m[(df_m["year"] == sy) & (df_m["month"].isin(months)) & (df_m["stratum"] == "cropland") & (df_m["track_group"] == "ASCENDING_41")]
        peak_m = m_sub.loc[m_sub["chirps_anom_2019_2025_mm"].idxmax()]
        r["regime_class"] = regime
        r["peak_rain_month_in_season"] = f"{int(peak_m['year'])}-{int(peak_m['month']):02d} ({peak_m['chirps_anom_2019_2025_mm']:+.1f} mm)"
        r["why_investigate"] = rationale
        r["evidence_gaps_alternatives"] = gaps
        cand_rows.append(r)

    return pd.DataFrame(cand_rows)


def plot_screening_figure(df_mat: pd.DataFrame) -> None:
    fig_dir = PROJECT_ROOT / "outputs" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")

    fig, axes = plt.subplots(4, 2, figsize=(15.5, 13.0), dpi=300, sharex=True)
    years = np.arange(2019, 2026)

    for c, seas in enumerate(["JJAS", "ON"]):
        sub = df_mat[df_mat["season"] == seas].sort_values("season_year")
        sy = sub["season_year"].values

        # Row 0: CHIRPS & ERA5-Land
        ax0 = axes[0, c]
        ax0_r = ax0.twinx()
        cols = ["#1f77b4" if v >= 0 else "#d95f02" for v in sub["chirps_anom_2019_2025_mm"]]
        ax0.bar(sy, sub["chirps_anom_2019_2025_mm"], width=0.52, color=cols, alpha=0.55, label="CHIRPS Anom (mm)")
        ax0_r.plot(sy, sub["era5_swvl1_anom_m3m3"], color="#1b4f72", marker="o", lw=1.6, label="ERA5 SWVL1 Anom")
        ax0.axhline(0, color="gray", lw=0.8)
        ax0.set_title(f"Season: {seas} (2019–2025)", fontweight="bold", fontsize=11.5)
        if c == 0:
            ax0.set_ylabel("CHIRPS Anom (mm)")
        else:
            ax0_r.set_ylabel("ERA5 SWVL1 ($\\mathrm{m^3/m^3}$)")
        if c == 0:
            h1, l1 = ax0.get_legend_handles_labels()
            h2, l2 = ax0_r.get_legend_handles_labels()
            ax0.legend(h1 + h2, l1 + l2, loc="upper center", fontsize=8)

        # Row 1: S2 Cropland MNDWI & NDVI anomalies
        ax1 = axes[1, c]
        ax1.plot(sy, sub["s2_cropland_MNDWI_anom"], color="#1f77b4", marker="D", lw=1.7, label="S2 MNDWI Anom")
        ax1.plot(sy, sub["s2_cropland_NDVI_anom"], color="#2ca02c", marker="o", lw=1.7, label="S2 NDVI Anom")
        ax1.axhline(0, color="gray", lw=0.8)
        if c == 0:
            ax1.set_ylabel("Cropland S2 Anom")
            ax1.legend(loc="upper right", fontsize=8)

        # Row 2: S2 Water/Wetland MNDWI & NDVI anomalies
        ax2 = axes[2, c]
        ax2.plot(sy, sub["s2_water_wetland_MNDWI_anom"], color="#1f77b4", marker="D", lw=1.7, label="S2 MNDWI Anom")
        ax2.plot(sy, sub["s2_water_wetland_NDVI_anom"], color="#2ca02c", marker="o", lw=1.7, label="S2 NDVI Anom")
        ax2.axhline(0, color="gray", lw=0.8)
        if c == 0:
            ax2.set_ylabel("Water/Wetland S2 Anom")
            ax2.legend(loc="upper right", fontsize=8)

        # Row 3: S1 Water/Wetland VH anomalies by track
        ax3 = axes[3, c]
        for trk, tshort in [("ASCENDING_41", "T41"), ("DESCENDING_77", "T77"), ("ASCENDING_143", "T143")]:
            ax3.plot(sy, sub[f"s1_water_wetland_{tshort}_vh_anom"], color=TRACK_COLORS[trk], marker="s", lw=1.5, label=trk)
        ax3.axhline(0, color="gray", lw=0.8)
        ax3.set_xticks(years)
        ax3.set_xticklabels([str(y) for y in years])
        ax3.set_xlabel("Year")
        if c == 0:
            ax3.set_ylabel("Water/Wetland S1 $\\Delta\\sigma^0_{\\mathrm{VH}}$ (dB)")
            ax3.legend(loc="lower right", fontsize=8)

    fig.suptitle("Stage 5A Multisensor Floodplain Dynamics Screening: JJAS & ON (2019–2025)",
                 fontsize=13, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(fig_dir / "floodplain_multisensor_screening_2019_2025.png", dpi=300)
    plt.close(fig)
    print("[OK] Saved Stage 5A screening figure.")


def write_report(df_cand: pd.DataFrame) -> None:
    lines = [
        "# Stage 5A Exploratory Floodplain Dynamics Screening Report (2019–2025)",
        "",
        "> **Scope Note:** This is an exploratory multisensor anomaly screening across district hydroclimate and 20 m WorldCover strata (`cropland`, `tree_cover`, `water_wetland`). It does **not** map pixel-level flood extent, validate flood events, or establish causal attribution.",
        "",
        "## 1. Key Cross-Sensor Patterns (Agreement vs. Disagreement)",
        "- **Multi-Sensor Agreement (`2020 JJAS` and `2020 ON`):** Consistent with the Stage 4B `water_wetland` correlations (`MNDWI` vs `S1 VH` $\\rho = -0.35\\text{ to }-0.53$; `NDVI` vs `S1 VH` $\\rho = +0.53\\text{ to }+0.67$), `2020 JJAS` and `2020 ON` exhibit the strongest combined open-water expansion signal: strongly positive `water_wetland` `MNDWI` (`+0.159` / `+0.500`), negative `NDVI` (`-0.061` / `-0.128`), strongly negative `S1 VH` across all 3 tracks (`-1.39` to `-2.24 dB`), and positive ERA5-Land `swvl1` (`+0.0037` / `+0.0174`).",
        "- **Cropland Early/Mid-Monsoon Signal (`2022 JJAS`):** `cropland` shows its peak positive `MNDWI` anomaly (`+0.064`) and deepest `NDVI` drop (`-0.065`), with negative `S1 VH` on both `MAIN_SWATH` tracks (`-0.16` to `-0.18 dB`), under near-normal 4-month CHIRPS rainfall (`-14.4 mm`).",
        "- **Wettest Monsoon Disagreement (`2025 JJAS`):** Despite the wettest `JJAS` rainfall (`+352.7 mm` vs 2019–2025; `+219.2 mm` vs 1991–2020), `water_wetland` shows **negative** `MNDWI` (`-0.115`), **positive** `NDVI` (`+0.032`), **negative** ERA5-Land `swvl1` (`-0.0030`), and **strongly positive** `S1 VH` across all 3 tracks (`+0.94` to `+1.28 dB`).",
        "- **Dry Contrast (`2021 JJAS`) & Low-Water Contrast (`2023 JJAS`):** `2021 JJAS` is the driest monsoon (`-149.7 mm`) with highest `cropland` `NDVI` (`+0.068`); `2023 JJAS` shows the lowest `water_wetland` `MNDWI` (`-0.162`) and lowest `era5_swvl1` (`-0.0039`).",
        "",
        "## 2. Shortlisted Candidate Periods",
        "",
    ]
    for _, r in df_cand.iterrows():
        lines.extend([
            f"### {int(r['season_year'])} {r['season']} — `{r['regime_class']}`",
            f"- **Hydroclimate:** CHIRPS `{r['chirps_anom_2019_2025_mm']:+.1f} mm` (vs 2019–25) / `{r['chirps_anom_vs_1991_2020_mm']:+.1f} mm` (vs 1991–2020); peak rain month `{r['peak_rain_month_in_season']}`; ERA5-Land `swvl1` `{r['era5_swvl1_anom_m3m3']:+.4f}`, `swvl2` `{r['era5_swvl2_anom_m3m3']:+.4f}` $\\text{{m}}^3/\\text{{m}}^3$.",
            f"- **Sentinel-1 `VH` Anomalies (dB):** `water_wetland` T41 `{r['s1_water_wetland_T41_vh_anom']:+.2f}`, T77 `{r['s1_water_wetland_T77_vh_anom']:+.2f}`, T143 `{r['s1_water_wetland_T143_vh_anom']:+.2f}`; `cropland` T41 `{r['s1_cropland_T41_vh_anom']:+.2f}`, T77 `{r['s1_cropland_T77_vh_anom']:+.2f}`, T143 `{r['s1_cropland_T143_vh_anom']:+.2f}`.",
            f"- **Sentinel-2 Anomalies & Coverage:** `water_wetland` `MNDWI {r['s2_water_wetland_MNDWI_anom']:+.3f}`, `NDVI {r['s2_water_wetland_NDVI_anom']:+.3f}` (`{r['s2_water_wetland_acq_mean']:.1f}` mean looks, valid frac `{r['s2_water_wetland_valid_frac']:.3f}`); `cropland` `MNDWI {r['s2_cropland_MNDWI_anom']:+.3f}`, `NDVI {r['s2_cropland_NDVI_anom']:+.3f}` (`{r['s2_cropland_acq_mean']:.1f}` mean looks, valid frac `{r['s2_cropland_valid_frac']:.3f}`).",
            f"- **Why Investigate:** {r['why_investigate']}",
            f"- **Evidence Gaps & Alternative Explanations:** {r['evidence_gaps_alternatives']}",
            "",
        ])

    lines.extend([
        "## 3. Seasonal Water Expansion vs. Flood Inundation & Data Needs",
        "- **Distinction:** Elevated `MNDWI` paired with reduced `S1` backscatter in `water_wetland` or `cropland` reflects **seasonal surface-water expansion / wet-surface smoothing**, not necessarily damaging flood inundation.",
        "- **Required Additional Data for Stronger Conclusions:** (1) Daily river-gauge water levels/discharge (Brahmaputra/Kolong/Kopili stations in Nagaon), (2) independent district flood-event inventories (e.g., ASDMA flood bulletins), and (3) targeted pixel-level SAR/optical water-extent mapping for the shortlisted windows (`2020 JJAS/ON`, `2022 JJAS`, `2025 JJAS`).",
    ])
    p = PROJECT_ROOT / "docs" / "floodplain_stage5a_screening_report.md"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[OK] Saved Stage 5A report to {p}.")


def main():
    tdir = PROJECT_ROOT / "outputs" / "tables"
    df_s = pd.read_csv(tdir / "multisensor_seasonal_integrated_2019_2025.csv")
    df_m = pd.read_csv(tdir / "multisensor_monthly_integrated_2019_2025.csv")

    df_mat = build_screening_matrix(df_s)
    df_cand = build_candidate_shortlist(df_mat, df_m)

    assert len(df_mat) == 14
    assert len(df_cand) == 6
    df_mat.to_csv(tdir / "floodplain_screening_matrix_2019_2025.csv", index=False)
    df_cand.to_csv(tdir / "floodplain_candidate_periods_2019_2025.csv", index=False)
    print(f"[OK] Saved screening matrix ({len(df_mat)} rows) and candidate shortlist ({len(df_cand)} rows).")

    plot_screening_figure(df_mat)
    write_report(df_cand)


if __name__ == "__main__":
    main()
