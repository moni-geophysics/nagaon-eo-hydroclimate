# Stage 5C Independent Flood Evidence Integration Report (2019–2025)

**Prepared:** `2026-12-13`  
**Supporting Files:** [flood_event_evidence_register.md](file:///e:/satellite-earth-observation/docs/flood_event_evidence_register.md), [flood_event_satellite_temporal_alignment.csv](file:///e:/satellite-earth-observation/outputs/tables/flood_event_satellite_temporal_alignment.csv)

---

## 1. Documentary vs. Satellite Temporal Alignment

### A. `2022` May–June Flood Waves (`EV_2022_W1`, `EV_2022_W2`) vs. Late-June Radar Anomaly
- **Documentary Evidence:** Nagaon DDMP 2022 documents two flood waves on the Kopili–Kolong system within Nagaon: **Wave 1** (`18 May 2022`, Kopili at Kampur `62.17 m` vs. DL `60.50 m`) and **Wave 2** (`18 June 2022`, Kampur `62.20 m`; Kolong at Raha `61.24 m` vs. DL `59.10 m`), with embankment damage.
- **Sentinel-1 Alignment (by track, `water_wetland`):**
  - *Wave 1 (`18 May 2022`):* `ASCENDING_143` acquired on the **exact peak date (`2022-05-18`)** (`VV -1.40 dB`, `VH -0.59 dB`), followed 5 days later by `ASCENDING_41` (`2022-05-23`: `VV -2.92 dB`, `VH -3.17 dB`) and `DESCENDING_77` (`2022-05-25`: `VV -0.51 dB`, `VH -1.12 dB`), recovering by `2022-05-30`.
  - *Wave 2 (`18 June 2022`):* `DESCENDING_77` acquired on the **exact peak date (`2022-06-18`)** (`VV -2.08 dB`, `VH -2.90 dB`), preceded 2 days earlier by `ASCENDING_41` (`2022-06-16`: `-1.19 / -1.38 dB`), and followed by `ASCENDING_41` (`2022-06-28`: `-2.86 / -3.44 dB`) and `DESCENDING_77` (`2022-06-30`: `-2.34 / -2.84 dB`), recovering by `2022-07-05`. (`ASCENDING_143` on `2022-06-23` showed `VV +0.29 dB`, `VH -0.46 dB`, reflecting its eastern partial footprint.)
- **Sentinel-2 Alignment:** `4` $\ge 25\%$ valid acquisitions in May (`May 06, 08, 26, 28`) and `2` in late June (`Jun 20` `0.31`, `Jun 22` `0.67`), consistent with `2022 JJAS` showing the highest `cropland` `MNDWI` anomaly (`+0.064`).
- **Interpretation:** **Strengthened.** Independent local gauge peaks on `18 May` and `18 June` align within 0–10 days of the two distinct `MAIN_SWATH` S1 negative backscatter pulses, though gauge stage does not prove pixel-level inundation across all strata.

### B. `2020` September Flooding (`EV_2020_SEP`) vs. `2020 ON` Observations
- **Documentary Evidence:** *Sentinel Assam* (`28 September 2020`) reports fresh flooding in Nagaon including Raha (Kolong–Kopili floodplain).
- **Sentinel-1 & Sentinel-2 Alignment:** Two days after the report, `ASCENDING_41` (`2020-09-30`) records its deepest `water_wetland` anomaly of 2020 (`VV -3.08 dB`, `VH -4.09 dB`), followed by `DESCENDING_77` (`2020-10-02`: `-2.35 / -2.97 dB`), `ASCENDING_143` (`2020-10-07`: `-2.02 / -1.44 dB`), and persistent negative `VH` through `2020-10-12` (`T41 -3.09 dB`) and `2020-10-14` (`T77 -2.52 dB`). Sentinel-2 provides `10` $\ge 25\%$ valid acquisitions during `2020-10` (`MNDWI +0.500` in `2020 ON`).
- **Interpretation:** **Strengthened.** The late-September Raha/Nagaon flood report aligns directly with the `2020-09-30` to `2020-10-14` S1 backscatter minimum and the sustained `2020 ON` `MNDWI` expansion.

### C. `2020` July Radar Anomaly (`2020 JJAS`) vs. ASDMA Alert Archive (`EV_2020_JUL`)
- **Documentary Evidence:** ASDMA 2020 alert archive lists alerts on `10, 11, 12, 30 July 2020` (statewide list; individual bulletins **not** verified for Nagaon).
- **Satellite Alignment:** S1 `water_wetland` anomalies are strongly negative from `2020-07-15` through `2020-08-01` (`-2.76` to `-3.45 dB` VH on `MAIN_SWATH`), but only **1** S2 acquisition (`2020-07-25`, `0.39` valid fraction) had $\ge 25\%$ coverage in that window.
- **Interpretation:** **Weakly contextualized only.** Because individual ASDMA bulletins were not verified for Nagaon and July S2 coverage is sparse (`33.8%` in `water_wetland`), `2020 JJAS` remains a **possible short-duration / cloud-limited signal**, not a confirmed Nagaon flood event.

### D. `2025` First Flood Wave (`EV_2025_W1`) vs. `2025 JJAS` Sensor Disagreement
- **Documentary Evidence:** Assam Economic Survey 2025–26 documents statewide Wave 1 (`31 May – 22 July 2025`), listing Nagaon among affected districts.
- **Satellite Alignment:** `DESCENDING_77` (`2025-06-02`, 2 days after Wave 1 onset) shows a brief negative `water_wetland` dip (`VV -1.66 dB`, `VH -2.05 dB`, `antecedent_12d = 332.5 mm`), **but** from `2025-06-19` through `2025-07-25` all 3 S1 tracks turn strongly positive (`+0.90` to `+1.58 dB`), and `7` S2 acquisitions (`Jun 06–Jul 11`) yield negative seasonal `MNDWI` (`-0.115`).
- **Interpretation:** **Temporal mismatch & persistent sensor disagreement.** The 53-day statewide Wave 1 window spans both the brief early-June S1 dip and the mid-June–July positive S1 / negative `MNDWI` regime; coarse statewide reporting cannot resolve whether Nagaon inundation was brief/localized in early June or masked by emergent vegetation/channel shifts relative to the static 2021 WorldCover mask.

---

## 2. Revised Candidate-Period Classifications

| Candidate | Stage 5B Classification | Stage 5C Revised Classification | Change Rationale |
|---|---|---|---|
| `2020_JJAS` | `Possible short-duration event signal` | **`Possible short-duration event signal (unverified external alerts)`** | July ASDMA archive dates overlap S1 dip, but Nagaon specificity of bulletins is unverified and July S2 coverage is sparse (`33.8%`). |
| `2020_ON` | `Seasonal surface-water signal supported` | **`Seasonal surface-water signal supported (aligned with Sep 28 report)`** | *Sentinel Assam* `28 Sep 2020` Raha/Nagaon report aligns within 2 days of `2020-09-30` S1 minimum and `2020-10` S2 `MNDWI` peak. |
| `2021_JJAS` | `Seasonal surface-water signal supported` | **`Seasonal surface-water signal supported (dry comparison)`** | Unchanged; dry-monsoon reference. |
| `2022_JJAS` | `Possible short-duration event signal` | **`Possible short-duration event signal (aligned with DDMP gauge peaks)`** | Nagaon DDMP `18 May` & `18 June` Kampur/Raha gauge peaks align within 0–10 days of both `MAIN_SWATH` S1 negative pulses. |
| `2023_JJAS` | `Seasonal surface-water signal supported` | **`Seasonal surface-water signal supported (low-water comparison)`** | Unchanged; low-water reference. |
| `2025_JJAS` | `Sensor disagreement requiring investigation` | **`Sensor disagreement requiring investigation (coarse Wave 1 mismatch)`** | Only `2025-06-02` aligns with negative S1; mid-June–July turns strongly positive despite Wave 1 (`31 May–22 Jul`). |

---

## 3. Conclusion: Should the Study Remain a Seasonal Floodplain-Dynamics Analysis?
- **Yes.** External documentary records meaningfully **strengthen** the physical interpretation of **`2022` May–June** (local DDMP gauge peaks) and **`2020` late-September–October** (*Sentinel Assam* Raha report), while highlighting why **`2020 JJAS`** (unverified bulletins + July S2 cloud gap) and **`2025 JJAS`** (coarse 53-day statewide wave vs. positive S1/negative MNDWI) cannot be used for unvalidated flood-extent mapping.
- Preserving the project as a **2019–2025 Seasonal Floodplain-Dynamics Analysis** — supported by Stage 5C's documentary evidence register as qualitative hydrological context — is the most scientifically defensible framing.
