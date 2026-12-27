# Final Scientific Synthesis: Nagaon Floodplain Dynamics (2019–2025)

**Project:** Multisensor Satellite and Hydroclimatic Analysis of Floodplain Dynamics in Nagaon District, Assam, India (2019–2025)  
**Study Area:** Post-bifurcation Nagaon District (`2,591.55 km²`), Central Brahmaputra Valley, Assam  
**Land-Cover Stratification (`ESA WorldCover v100`, 2020 epoch, 20 m $\ge 80\%$ purity):** Core strata `cropland` (`1,317.85 km²`, `50.85%`), `tree_cover` (`754.22 km²`, `29.10%`), `water_wetland` (`66.13 km²`, `2.55%`). Exploratory strata (`built_up` `0.61%`, `other` `3.91%`) are excluded from primary conclusions.

---

## 1. Central Scientific Narrative

Across 2019–2025, Nagaon's subtropical floodplain exhibits a strongly coupled **monsoon–post-monsoon seasonal cycle** in which agricultural greening (`cropland` `NDVI` peaking in `ON` at `0.589`, Sentinel-1 `VH/VV` peaking at `-6.11` to `-6.50 dB`) and wetland surface-water expansion (`water_wetland` `MNDWI` rising from `-0.216` in `DJF` to `+0.353` in `JJAS`) are modulated by interannual hydroclimatic variability. However, **satellite surface-water responses do not map 1:1 onto calendar-month or seasonal district rainfall**:
1. Six of seven years (`2019–2024`) recorded below-normal `JJAS` CHIRPS rainfall relative to `1991–2020` (`-140.49` to `-283.31 mm`), contrasting dry `2021` (`1,530.24 mm`) with wet `2025` (`2,343.43 mm`, `+333.12 mm` vs. `1991–2020`).
2. After removing seasonality and accounting for temporal autocorrelation (**Stage 7:** Bretherton et al. 1999 $N_{\text{eff}}$ + BH-FDR and circular-block bootstrap $B = 5{,}000$, $L = 3, 6, 12$ mo), **Sentinel-1 and Sentinel-2 show robust cross-track coupling in `water_wetland`** ($N_{\text{eff}} = 36.5\text{–}46.6$ vs. `81–84` nominal; `11/12` relationships `Robust`, `1/12` `Partially robust`).
3. In `tree_cover` (`12/12` `Robust`, $N_{\text{eff}} = 69.3\text{–}80.1$) and `MAIN_SWATH` `cropland` (`T41`, `T77`), S1 backscatter anomalies track **ERA5-Land modeled soil-water (`swvl1` 0–7 cm, `swvl2` 7–28 cm)** anomalies, whereas `ASCENDING_143` (`PARTIAL_EAST`) `cropland` `VH`–`swvl2` is **`Weak`** ($q_{\text{FDR,adj}} = 0.0708$) and monthly-aggregated 12-day antecedent rainfall in `cropland` is **`Weak`** (`3/3` tracks $q = 0.098\text{–}0.610$; scene-level antecedent correlations remain exploratory due to irregular `6–78` d spacing).
4. Independent documentary records from **Nagaon DDMP 2022** (`18 May`, `18 June` Kopili/Kolong gauge peaks) and ***Sentinel Assam* (`28 Sep 2020`, Raha)** align within 0–10 days of abrupt `MAIN_SWATH` S1 negative backscatter pulses, whereas **`2025 JJAS`** reveals a major **sensor disagreement** (wettest rainfall `+352.74 mm`, yet positive S1 `VH` `+0.94` to `+1.28 dB` and negative `water_wetland` `MNDWI` `-0.115`), demonstrating why static land-cover masks and coarse rainfall totals cannot be equated with flood extent.

---

## 2. Five Principal Findings (Reconciled with Stage 7)

Full numerical traceability is recorded in [final_key_findings.csv](file:///e:/satellite-earth-observation/outputs/tables/final_key_findings.csv) and [autocorrelation_robustness_results.csv](file:///e:/satellite-earth-observation/outputs/tables/autocorrelation_robustness_results.csv):

1. **`F1` (`High` confidence) — Autocorrelation-Robust S1–S2 `water_wetland` Coupling:** Across all 3 tracks (`n_nom = 81–84`, $N_{\text{eff}} = 36.5\text{–}46.6$), all 12 `water_wetland` S1–S2 anomaly pairs retain $q_{\text{FDR,adj}} \le 0.0210$ (`VV`/`VH` vs. `NDVI` $\rho = +0.450\text{ to }+0.696$; `VV`/`VH` vs. `MNDWI` $\rho = -0.350\text{ to }-0.631$), with `11/12` excluding `0` across all block lengths $L = 3, 6, 12$ (`ASCENDING_41` `VH vs MNDWI` is `Partially robust` as $L=6$ touches `0`), and persisting under S2 high-coverage filtering (`n = 71–74`).
2. **`F2` (`Moderate` confidence, Stage 7 nuanced) — Track- and Stratum-Dependent Coupling with Modeled Soil Water & Exploratory Antecedent Rainfall:** `tree_cover` (`12/12` `Robust`, $N_{\text{eff}} = 69.3\text{–}80.1$, $q_{\text{FDR,adj}} \le 0.0037$) and `MAIN_SWATH` `cropland` (`T41`, `T77`) S1 anomalies correlate positively with ERA5-Land `swvl1`/`swvl2` anomalies, while `ASCENDING_143` `cropland` `VH`–`swvl1` is `Partially robust` ($q = 0.0472$) and `VH`–`swvl2` is **`Weak`** ($q = 0.0708$). Monthly-aggregated 12-day antecedent rainfall is `Robust` in `MAIN_SWATH` `tree_cover` (`T41` $q = 0.0109$, `T77` $q = 0.0001$) but **`Weak`** in `cropland` (`3/3` tracks) and `T143` `tree_cover`; scene-level `VV` vs. 12-day antecedent rainfall ($\rho = +0.208\text{ to }+0.320$) remains exploratory.
3. **`F3` (`High` confidence) — Multi-Year Hydroclimatic Contrast & Stratum-Specific Seasonal Cycles:** `2019–2025` averaged `1,840.21 mm/yr` (`-170.10 mm/yr` vs. `1991–2020`), contrasting dry `2021` (`1,530.24 mm`) with wet `2025` (`2,343.43 mm`), driving distinct `cropland` (`ON` `NDVI 0.589`, `VH/VV -6.11 to -6.50 dB`) and `water_wetland` (`JJAS` `MNDWI +0.353`) seasonal cycles.
4. **`F4` (`Moderate` confidence) — Temporal Alignment with Documented 2020 & 2022 Floods:** Nagaon DDMP 2022 Kopili/Kolong gauge peaks (`18 May`, `18 June`) and *Sentinel Assam* `28 Sep 2020` Raha flooding align within 0–10 days of sharp `MAIN_SWATH` S1 negative backscatter pulses (`-2.08` to `-4.09 dB`) and `2020 ON` `MNDWI` expansion (`+0.500`).
5. **`F5` (`Moderate` confidence) — `2025 JJAS` Rainfall–Surface-Signal Disagreement:** Wettest `JJAS` (`+352.74 mm` vs. `2019–2025`) produced positive S1 `VH` (`+0.94` to `+1.28 dB`), negative `water_wetland` `MNDWI` (`-0.115`), and negative ERA5-Land `swvl1` (`-0.0030` $\text{m}^3/\text{m}^3$), with only `2025-06-02` (`DESCENDING_77`: `-2.05 dB`) showing a brief negative dip.

---

## 3. Physical Interpretation & Key Limitations
- **Physical Mechanisms:** Specular reflection on smooth open water lowers C-band `VV`/`VH` while raising `MNDWI` (`F1`); emergent vegetation, wind-roughened water, or post-2020 channel/sandbar shifts inside the static **`ESA WorldCover v100 (2020)`** mask can raise `VV`/`VH` and `NDVI` while lowering `MNDWI` (`F5` hypothesis).
- **Autocorrelation & Track Independence:** Because `water_wetland` anomalies exhibit strong persistence ($N_{\text{eff}} \approx 0.43\text{–}0.57 N$), reporting both $N_{\text{eff}}$-adjusted $q$-values and circular-block bootstrap 95% CIs (`B = 5,000`) is essential. The three S1 tracks (`T41` $42.93^\circ$, `T77` $37.22^\circ$, `T143` $32.00^\circ$ `PARTIAL_EAST`) are never treated as independent replicates.
- **Non-Causal & Proxy Boundaries:** No direct soil-moisture retrieval, flood-extent mapping, or calibrated turbidity retrieval is claimed.
