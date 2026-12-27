"""
Stage 5C: Independent Flood Evidence Temporal Alignment (2019-2025)
===================================================================
Pure local Python script (zero GEE requests) matching independent documentary
flood evidence windows against actual Sentinel-1 (3 tracks separate) and
Sentinel-2 physical acquisition dates.

Outputs:
- outputs/tables/flood_event_satellite_temporal_alignment.csv
"""

from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

EVENTS = [
    ("EV_2022_W1", "2022-05-18", "2022-05-18", "2022-05-06", "2022-05-30", "Kopili at Kampur 62.17 m (DL 60.50 m)"),
    ("EV_2022_W2", "2022-06-18", "2022-06-18", "2022-06-04", "2022-07-05", "Kopili Kampur 62.20 m; Kolong Raha 61.24 m"),
    ("EV_2020_JUL", "2020-07-10", "2020-07-30", "2020-07-01", "2020-08-05", "ASDMA 2020 archive dates (unverified Nagaon specificity)"),
    ("EV_2020_SEP", "2020-09-28", "2020-09-28", "2020-09-18", "2020-10-19", "Sentinel Assam 28 Sep 2020 Raha/Nagaon flood report"),
    ("EV_2025_W1", "2025-05-31", "2025-07-22", "2025-05-26", "2025-07-25", "Assam Economic Survey 2025-26 Wave 1 (Nagaon affected)"),
]


def main():
    tdir = PROJECT_ROOT / "outputs" / "tables"
    df_tl = pd.read_csv(tdir / "floodplain_acquisition_timeline_2019_2025.csv")
    # Also load full S1 anomalies + S2 acquisitions for May 2022 (outside JJAS/ON)
    s1_anom = pd.read_csv(tdir / "sentinel1_seasonal_anomalies.csv")
    s1_meta = pd.read_csv(tdir / "sentinel1_backscatter_timeseries.csv")
    s1 = pd.merge(
        s1_anom[s1_anom["stratum"].isin(["cropland", "water_wetland"])],
        s1_meta[["scene_id", "valid_fraction_true"]],
        on="scene_id",
        how="left",
    )
    s1["date"] = pd.to_datetime(s1["date"])

    s2 = pd.read_csv(tdir / "sentinel2_physical_acquisitions_2019_2025.csv")
    s2["date"] = pd.to_datetime(s2["utc_date"])

    rows = []
    for ev_id, ev_start, ev_end, w_start, w_end, desc in EVENTS:
        ev_s = pd.Timestamp(ev_start)
        ev_e = pd.Timestamp(ev_end)

        s1_sub = s1[(s1["date"] >= w_start) & (s1["date"] <= w_end)].sort_values(["date", "track_group", "stratum"])
        for _, r in s1_sub.iterrows():
            d = r["date"]
            if d < ev_s:
                rel = "before"
                offset = int((d - ev_s).days)
            elif d > ev_e:
                rel = "after"
                offset = int((d - ev_e).days)
            else:
                rel = "during"
                offset = 0
            rows.append({
                "event_id": ev_id,
                "event_start": ev_start,
                "event_end": ev_end,
                "event_summary": desc,
                "sensor": "Sentinel-1",
                "acq_date": d.strftime("%Y-%m-%d"),
                "timing_vs_event": rel,
                "days_from_event_window": offset,
                "track_or_spacecraft": r["track_group"],
                "stratum": r["stratum"],
                "scene_or_acq_id": r["scene_id"],
                "valid_fraction_true": float(r["valid_fraction_true"]),
                "s1_vv_harmonic_anom_db": float(r["vv_harmonic_anomaly_db"]),
                "s1_vh_harmonic_anom_db": float(r["vh_harmonic_anomaly_db"]),
                "antecedent_rainfall_12d_mm": float(r["antecedent_rainfall_12d_mm"]),
            })

        s2_sub = s2[(s2["date"] >= w_start) & (s2["date"] <= w_end)].sort_values("date")
        for _, r in s2_sub.iterrows():
            d = r["date"]
            if d < ev_s:
                rel = "before"
                offset = int((d - ev_s).days)
            elif d > ev_e:
                rel = "after"
                offset = int((d - ev_e).days)
            else:
                rel = "during"
                offset = 0
            rows.append({
                "event_id": ev_id,
                "event_start": ev_start,
                "event_end": ev_end,
                "event_summary": desc,
                "sensor": "Sentinel-2",
                "acq_date": d.strftime("%Y-%m-%d"),
                "timing_vs_event": rel,
                "days_from_event_window": offset,
                "track_or_spacecraft": r["spacecraft"],
                "stratum": "district_footprint",
                "scene_or_acq_id": r["acq_key"],
                "valid_fraction_true": float(r["district_valid_fraction"]),
                "s1_vv_harmonic_anom_db": None,
                "s1_vh_harmonic_anom_db": None,
                "antecedent_rainfall_12d_mm": None,
            })

    out = pd.DataFrame(rows)
    out_path = tdir / "flood_event_satellite_temporal_alignment.csv"
    out.to_csv(out_path, index=False)
    print(f"[OK] Saved {len(out)} temporal alignment rows to {out_path}.")


if __name__ == "__main__":
    main()
