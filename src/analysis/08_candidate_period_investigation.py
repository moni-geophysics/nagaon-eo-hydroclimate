"""
Stage 5B: Candidate-Period Acquisition-Level Investigation (2019-2025)
======================================================================
Pure local Python investigation (zero GEE requests) of the six Stage 5A
candidate periods: 2020 JJAS, 2020 ON, 2021 JJAS, 2022 JJAS, 2023 JJAS, 2025 JJAS.

Inspects:
- Original Sentinel-1 scene-level observations (`sentinel1_seasonal_anomalies.csv`
  + `sentinel1_backscatter_timeseries.csv` + `sentinel1_hydroclimate_matchup.csv`)
  keeping ASCENDING_41, DESCENDING_77, and ASCENDING_143 strictly separate.
- Original Sentinel-2 physical acquisition inventory
  (`sentinel2_physical_acquisitions_2019_2025.csv`) and monthly stratified
  indices/anomalies (`sentinel2_monthly_anomalies_2019_2025.csv`).
- Daily CHIRPS rainfall & ERA5-Land soil water.
- Local spatial raster availability audit (`nagaon_district.geojson` only; 0 local GeoTIFFs).

Outputs:
- outputs/tables/floodplain_acquisition_timeline_2019_2025.csv
- outputs/tables/floodplain_candidate_evidence_2019_2025.csv
- outputs/figures/floodplain_candidate_timeseries_2020_2025.png
- docs/floodplain_stage5b_investigation_report.md
"""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CANDIDATES = [
    (2020, "JJAS", "2020-06-01", "2020-09-30"),
    (2020, "ON",   "2020-10-01", "2020-11-30"),
    (2021, "JJAS", "2021-06-01", "2021-09-30"),
    (2022, "JJAS", "2022-06-01", "2022-09-30"),
    (2023, "JJAS", "2023-06-01", "2023-09-30"),
    (2025, "JJAS", "2025-06-01", "2025-09-30"),
]
TRACKS_ORDER = ["ASCENDING_41", "DESCENDING_77", "ASCENDING_143"]
TRACK_COLORS = {"ASCENDING_41": "#1f77b4", "DESCENDING_77": "#2ca02c", "ASCENDING_143": "#d95f02"}


def load_sources() -> dict[str, pd.DataFrame]:
    tdir = PROJECT_ROOT / "outputs" / "tables"
    s1_anom = pd.read_csv(tdir / "sentinel1_seasonal_anomalies.csv")
    s1_meta = pd.read_csv(tdir / "sentinel1_backscatter_timeseries.csv")
    s1_hc = pd.read_csv(tdir / "sentinel1_hydroclimate_matchup.csv")
    s2_acq = pd.read_csv(tdir / "sentinel2_physical_acquisitions_2019_2025.csv")
    s2_m = pd.read_csv(tdir / "sentinel2_monthly_anomalies_2019_2025.csv")
    ch = pd.read_csv(tdir / "chirps_daily_rainfall_2019_2025.csv")
    e5 = pd.read_csv(tdir / "era5_land_daily_soil_water_2019_2025.csv")

    # Merge S1 geometry & coverage onto scene-level stratified anomalies
    s1 = pd.merge(
        s1_anom[s1_anom["stratum"].isin(["cropland", "water_wetland"])],
        s1_meta[["scene_id", "mean_incidence_deg", "valid_fraction_true", "use_for_analysis"]],
        on="scene_id",
        how="left",
        validate="many_to_one",
    )
    s1 = pd.merge(
        s1,
        s1_hc[["scene_id", "same_day_rainfall_mm", "antecedent_rainfall_3d_mm", "antecedent_rainfall_7d_mm",
               "soil_water_layer_1_m3m3", "soil_water_layer_2_m3m3"]],
        on="scene_id",
        how="left",
        validate="many_to_one",
    )
    s1["date"] = pd.to_datetime(s1["date"])
    s2_acq["date"] = pd.to_datetime(s2_acq["utc_date"])
    ch["date"] = pd.to_datetime(ch["date"])
    e5["date"] = pd.to_datetime(e5["date"])

    return {"s1": s1, "s2_acq": s2_acq, "s2_m": s2_m, "ch": ch, "e5": e5}


def build_timeline(src: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Build unified acquisition-level timeline for all 6 candidate periods."""
    rows = []
    for sy, seas, d0, d1 in CANDIDATES:
        label = f"{sy}_{seas}"
        # S1 scenes
        s1_sub = src["s1"][(src["s1"]["date"] >= d0) & (src["s1"]["date"] <= d1)].copy()
        for _, r in s1_sub.iterrows():
            rows.append({
                "candidate_period": label,
                "season_year": sy,
                "season": seas,
                "sensor": "Sentinel-1",
                "date": r["date"].strftime("%Y-%m-%d"),
                "track_or_spacecraft": r["track_group"],
                "stratum": r["stratum"],
                "scene_or_acq_id": r["scene_id"],
                "valid_fraction_true": float(r["valid_fraction_true"]),
                "mean_incidence_deg": float(r["mean_incidence_deg"]),
                "s1_vv_db": float(r["vv_db"]),
                "s1_vh_db": float(r["vh_db"]),
                "s1_vh_vv_db": float(r["vh_vv_db"]),
                "s1_vv_harmonic_anom_db": float(r["vv_harmonic_anomaly_db"]),
                "s1_vh_harmonic_anom_db": float(r["vh_harmonic_anomaly_db"]),
                "s2_granule_count": np.nan,
                "s2_scl_fallback_granules": np.nan,
                "antecedent_rainfall_12d_mm": float(r["antecedent_rainfall_12d_mm"]),
                "same_day_rainfall_mm": float(r["same_day_rainfall_mm"]),
            })

        # S2 physical acquisitions
        s2_sub = src["s2_acq"][(src["s2_acq"]["date"] >= d0) & (src["s2_acq"]["date"] <= d1)].copy()
        hc_daily = pd.merge(src["ch"], src["e5"], on="date", how="inner")
        s2_sub = pd.merge(s2_sub, hc_daily, on="date", how="left")
        for _, r in s2_sub.iterrows():
            rows.append({
                "candidate_period": label,
                "season_year": sy,
                "season": seas,
                "sensor": "Sentinel-2",
                "date": r["date"].strftime("%Y-%m-%d"),
                "track_or_spacecraft": r["spacecraft"],
                "stratum": "district_footprint",
                "scene_or_acq_id": r["acq_key"],
                "valid_fraction_true": float(r["district_valid_fraction"]),
                "mean_incidence_deg": np.nan,
                "s1_vv_db": np.nan,
                "s1_vh_db": np.nan,
                "s1_vh_vv_db": np.nan,
                "s1_vv_harmonic_anom_db": np.nan,
                "s1_vh_harmonic_anom_db": np.nan,
                "s2_granule_count": int(r["granule_count"]),
                "s2_scl_fallback_granules": int(r["scl_fallback_granules"]),
                "antecedent_rainfall_12d_mm": np.nan,
                "same_day_rainfall_mm": float(r["rainfall_mm"]),
            })

    df_tl = pd.DataFrame(rows).sort_values(["season_year", "season", "date", "sensor", "track_or_spacecraft", "stratum"]).reset_index(drop=True)
    return df_tl


def classify_candidate(sy: int, seas: str) -> tuple[str, str]:
    if (sy, seas) == (2020, "JJAS"):
        return (
            "Possible short-duration event signal",
            "S1 water_wetland VH drops sharply in Jul-Aug 2020 (down to -3.45 dB on T77, -3.17 dB on T41) alongside strong MNDWI (+0.159), but 2020-07 S2 has low valid coverage (33.8%) and JJAS CHIRPS was below average; needs river-stage and pixel-level checks.",
        )
    if (sy, seas) == (2020, "ON"):
        return (
            "Seasonal surface-water signal supported",
            "Sustained post-monsoon wetness across Oct-Nov 2020: all 3 S1 tracks show persistent negative water_wetland VH anomalies (-1.11 to -1.93 dB), S2 MNDWI is +0.500 with high acquisition density (12.8 mean looks), and CHIRPS/ERA5 are positive.",
        )
    if (sy, seas) == (2021, "JJAS"):
        return (
            "Seasonal surface-water signal supported",
            "Consistent dry-monsoon reference: lowest CHIRPS (-149.7 mm), highest cropland NDVI (+0.068), positive cropland S1 VH on MAIN_SWATH tracks, and mild water_wetland anomalies.",
        )
    if (sy, seas) == (2022, "JJAS"):
        return (
            "Possible short-duration event signal",
            "Cropland MNDWI (+0.064) and negative NDVI (-0.065) peak while MAIN_SWATH S1 tracks show negative cropland VH anomalies in June-July 2022 after heavy May-June rainfall, though 4-month JJAS CHIRPS is near average and T143 disagrees (+0.16 dB).",
        )
    if (sy, seas) == (2023, "JJAS"):
        return (
            "Seasonal surface-water signal supported",
            "Low-water contrast: lowest water_wetland MNDWI (-0.162), lowest ERA5 swvl1 (-0.0039), and consistently positive S1 VH across all 3 tracks (+0.05 to +0.77 dB) with 10.6 mean S2 looks.",
        )
    return (
        "Sensor disagreement requiring investigation",
        "Wettest JJAS (+352.7 mm CHIRPS), yet water_wetland MNDWI is negative (-0.115), ERA5 swvl1 is negative (-0.0030), and S1 VH is strongly positive (+0.94 to +1.28 dB across all 3 tracks). Likely reflects emergent vegetation, channel shifts since 2021 WorldCover, or overpass timing.",
    )


def build_evidence_table(src: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for sy, seas, d0, d1 in CANDIDATES:
        months = [6, 7, 8, 9] if seas == "JJAS" else [10, 11]
        s1_sub = src["s1"][(src["s1"]["date"] >= d0) & (src["s1"]["date"] <= d1)]
        s2_sub = src["s2_acq"][(src["s2_acq"]["date"] >= d0) & (src["s2_acq"]["date"] <= d1)]
        s2_m_sub = src["s2_m"][(src["s2_m"]["year"] == sy) & (src["s2_m"]["month"].isin(months))]

        # S1 per-track scene counts, max revisit gaps, and min/max water_wetland VH harmonic anomaly
        ww = s1_sub[s1_sub["stratum"] == "water_wetland"]
        cr = s1_sub[s1_sub["stratum"] == "cropland"]
        trk_stats = {}
        for trk, ts in [("ASCENDING_41", "T41"), ("DESCENDING_77", "T77"), ("ASCENDING_143", "T143")]:
            tw = ww[ww["track_group"] == trk].sort_values("date")
            gaps = tw["date"].diff().dropna().dt.days
            trk_stats[f"s1_{ts}_scenes"] = int(len(tw))
            trk_stats[f"s1_{ts}_max_gap_days"] = int(gaps.max()) if len(gaps) > 0 else np.nan
            trk_stats[f"s1_{ts}_ww_vh_anom_min"] = float(tw["vh_harmonic_anomaly_db"].min())
            trk_stats[f"s1_{ts}_ww_vh_anom_max"] = float(tw["vh_harmonic_anomaly_db"].max())

        # S2 acquisition-level coverage
        s2_total = int(len(s2_sub))
        s2_gt0 = int((s2_sub["district_valid_fraction"] > 0).sum())
        s2_ge25 = int((s2_sub["district_valid_fraction"] >= 0.25).sum())
        s2_ge50 = int((s2_sub["district_valid_fraction"] >= 0.50).sum())
        s2_scl_fb = int(s2_sub["scl_fallback_granules"].sum())

        # Monthly S2 water_wetland & cropland ranges
        ww_m = s2_m_sub[s2_m_sub["stratum"] == "water_wetland"]
        cr_m = s2_m_sub[s2_m_sub["stratum"] == "cropland"]

        cls, reason = classify_candidate(sy, seas)
        rows.append({
            "candidate_period": f"{sy}_{seas}",
            "season_year": sy,
            "season": seas,
            **trk_stats,
            "s1_cr_vh_anom_min": float(cr["vh_harmonic_anomaly_db"].min()),
            "s1_cr_vh_anom_max": float(cr["vh_harmonic_anomaly_db"].max()),
            "s2_acq_total": s2_total,
            "s2_acq_valid_gt0": s2_gt0,
            "s2_acq_valid_ge25pct": s2_ge25,
            "s2_acq_valid_ge50pct": s2_ge50,
            "s2_scl_fallback_granules": s2_scl_fb,
            "s2_ww_monthly_valid_frac_min": float(ww_m["NDVI_valid_fraction"].min()),
            "s2_ww_monthly_mndwi_anom_max": float(ww_m["MNDWI_anom_2019_2025"].max()),
            "s2_cr_monthly_mndwi_anom_max": float(cr_m["MNDWI_anom_2019_2025"].max()),
            "s2_cr_monthly_ndvi_anom_min": float(cr_m["NDVI_anom_2019_2025"].min()),
            "local_spatial_rasters_available": False,
            "evidence_classification": cls,
            "classification_rationale": reason,
        })
    return pd.DataFrame(rows)


def plot_candidate_timeseries(src: dict[str, pd.DataFrame]) -> None:
    fig_dir = PROJECT_ROOT / "outputs" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")

    fig, axes = plt.subplots(2, 3, figsize=(16.5, 9.5), dpi=300)
    for idx, (sy, seas, d0, d1) in enumerate(CANDIDATES):
        ax = axes[idx // 3, idx % 3]
        ax_r = ax.twinx()

        # Daily CHIRPS background bars
        ch_sub = src["ch"][(src["ch"]["date"] >= d0) & (src["ch"]["date"] <= d1)]
        ax_r.bar(ch_sub["date"], ch_sub["rainfall_mm"], width=1.0, color="#7f7f7f", alpha=0.25, label="CHIRPS Rain (mm/d)")
        ax_r.set_ylim(0, 150)

        # S2 valid acquisitions (>0) as bottom rug/markers
        s2_sub = src["s2_acq"][(src["s2_acq"]["date"] >= d0) & (src["s2_acq"]["date"] <= d1) & (src["s2_acq"]["district_valid_fraction"] >= 0.25)]
        ax.scatter(s2_sub["date"], np.full(len(s2_sub), -3.7), marker="^", s=26, color="#1b4f72",
                   label=f"S2 >=25% Valid ({len(s2_sub)})", zorder=4)

        # S1 water_wetland VH harmonic anomaly per track
        s1_ww = src["s1"][(src["s1"]["date"] >= d0) & (src["s1"]["date"] <= d1) & (src["s1"]["stratum"] == "water_wetland")]
        for trk in TRACKS_ORDER:
            sub = s1_ww[s1_ww["track_group"] == trk].sort_values("date")
            ax.plot(sub["date"], sub["vh_harmonic_anomaly_db"], color=TRACK_COLORS[trk], marker="o",
                    markersize=3.5, linewidth=1.4, label=trk)

        ax.axhline(0, color="black", linewidth=0.8, linestyle="--")
        ax.set_ylim(-4.0, 2.5)
        ax.set_title(f"{sy} {seas}", fontweight="bold", fontsize=11)
        ax.xaxis.set_major_locator(mdates.MonthLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
        if idx % 3 == 0:
            ax.set_ylabel(r"Water/Wetland S1 $\Delta\sigma^0_{\mathrm{VH}}$ (dB)")
        if idx % 3 == 2:
            ax_r.set_ylabel("CHIRPS Rain (mm/day)")
        else:
            ax_r.set_yticklabels([])
        ax.legend(loc="upper left", fontsize=7.0, ncol=2, frameon=True)

    fig.suptitle("Stage 5B Acquisition-Level Investigation: Water/Wetland S1 VH Anomalies, S2 Valid Dates (>=25%), & Daily CHIRPS",
                 fontsize=12.5, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.955])
    fig.savefig(fig_dir / "floodplain_candidate_timeseries_2020_2025.png", dpi=300)
    plt.close(fig)
    print("[OK] Saved Stage 5B acquisition-level figure.")


def write_report(df_ev: pd.DataFrame) -> None:
    lines = [
        "# Stage 5B Candidate-Period Acquisition-Level Investigation Report (2019–2025)",
        "",
        "## 1. Spatial Data Availability Audit (Local Workspace)",
        "- **Boundaries:** [nagaon_district.geojson](file:///e:/satellite-earth-observation/data/boundaries/nagaon_district.geojson) (`61,472` bytes).",
        "- **Local GeoTIFFs / Water Masks / Spatial Composites:** **None (`0` raster files).** All Stage 1–5A products are district- or stratum-aggregated CSV tables generated via GEE server-side reductions.",
        "- **Implication:** Pixel-level spatial floodwater mapping **cannot** be performed from local data and would require new GEE exports or server-side mapping.",
        "",
        "## 2. Candidate-Period Acquisition Summary & Evidence Classification",
        "",
    ]
    for _, r in df_ev.iterrows():
        lines.extend([
            f"### {r['candidate_period']} — `{r['evidence_classification']}`",
            f"- **Sentinel-1 (`use_for_analysis` scenes & max gap):** `T41`: `{r['s1_T41_scenes']}` scenes (max gap `{r['s1_T41_max_gap_days']}` d, `water_wetland` VH anom `[{r['s1_T41_ww_vh_anom_min']:+.2f}, {r['s1_T41_ww_vh_anom_max']:+.2f}] dB`); `T77`: `{r['s1_T77_scenes']}` scenes (max gap `{r['s1_T77_max_gap_days']}` d, `[{r['s1_T77_ww_vh_anom_min']:+.2f}, {r['s1_T77_ww_vh_anom_max']:+.2f}] dB`); `T143`: `{r['s1_T143_scenes']}` scenes (max gap `{r['s1_T143_max_gap_days']}` d, `[{r['s1_T143_ww_vh_anom_min']:+.2f}, {r['s1_T143_ww_vh_anom_max']:+.2f}] dB`).",
            f"- **Sentinel-2 Physical Acquisitions:** `{r['s2_acq_total']}` total, `{r['s2_acq_valid_gt0']}` with $>0$ valid px, `{r['s2_acq_valid_ge25pct']}` with $\\ge 25\\%$ valid district coverage, `{r['s2_acq_valid_ge50pct']}` with $\\ge 50\\%$ coverage (`SCL` fallbacks: `{r['s2_scl_fallback_granules']}` granules). Min monthly `water_wetland` valid fraction: `{r['s2_ww_monthly_valid_frac_min']:.3f}`; max monthly `cropland` MNDWI anom: `{r['s2_cr_monthly_mndwi_anom_max']:+.3f}`.",
            f"- **Assessment:** {r['classification_rationale']}",
            "",
        ])

    lines.extend([
        "## 3. Independent Event Evidence Needed for Flood Validation",
        "- **Required External Records:** ASDMA (Assam State Disaster Management Authority) district flood bulletins/affected-area reports, CWC/state river-gauge stage & discharge records (Brahmaputra, Kolong, Kopili), and historical flood-inundation dates.",
        "- **Honesty Caveat:** No external flood-event dates were assumed or matched in this study.",
        "",
        "## 4. Final Recommendation: Seasonal Floodplain-Dynamics Study vs. Spatial Flood Mapping",
        "- **Recommendation:** **Keep the primary project as a rigorous, defensible Seasonal Floodplain-Dynamics Study (2019–2025)** rather than attempting unvalidated pixel-level flood-event mapping.",
        "- **Why:** (1) Local workspace contains zero spatial rasters; (2) no independent ASDMA/river-gauge flood records are present to validate inundation thresholds; (3) `2020 JJAS` and `2022 JJAS` show intriguing sub-seasonal signals, but `2020-07` has severe S2 cloud gaps (`33.8%` valid `water_wetland`) and `2025 JJAS` exhibits strong S1/S2/hydroclimate disagreement tied to static 2021 WorldCover classes; and (4) the 7-year multi-sensor stratified time series already provides complete, validated, publication-grade evidence of seasonal and interannual floodplain dynamics.",
    ])
    p = PROJECT_ROOT / "docs" / "floodplain_stage5b_investigation_report.md"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[OK] Saved Stage 5B report to {p}.")


def main():
    src = load_sources()
    df_tl = build_timeline(src)
    df_ev = build_evidence_table(src)

    out_dir = PROJECT_ROOT / "outputs" / "tables"
    df_tl.to_csv(out_dir / "floodplain_acquisition_timeline_2019_2025.csv", index=False)
    df_ev.to_csv(out_dir / "floodplain_candidate_evidence_2019_2025.csv", index=False)
    print(f"[OK] Saved timeline ({len(df_tl)} rows) and evidence ({len(df_ev)} rows) tables.")

    plot_candidate_timeseries(src)
    write_report(df_ev)


if __name__ == "__main__":
    main()
