# Final Manuscript Outline — Nagaon Floodplain Dynamics (2019–2025)

## 1. Final Working Title
*Seasonal and Interannual Floodplain Dynamics in the Central Brahmaputra Valley: Autocorrelation-Adjusted Multi-Sensor Evidence from Nagaon District, Assam (2019–2025)*

## 2. Research Question & Objectives
- **Central Research Question:** How do seasonal and interannual surface-water and vegetation conditions across Nagaon's core floodplain strata (`cropland`, `tree_cover`, `water_wetland`) vary during 2019–2025, and how robustly do these satellite responses co-vary with district rainfall, antecedent wetting, and modeled soil-water anomalies after accounting for temporal autocorrelation and cloud-sampling bias?
- **Objectives:**
  1. Quantify 2019–2025 monthly, seasonal (`DJF`, `MAM`, `JJAS`, `ON`), and annual hydroclimatic variability (CHIRPS, ERA5-Land `swvl1`/`swvl2`) relative to `2019–2025` and `1991–2020` CHIRPS baselines.
  2. Characterize multi-year seasonal cycles and interannual anomalies of Sentinel-2 (`NDVI`, `NDWI`, `MNDWI`, `NDTI`) and track-separated Sentinel-1 ($\sigma^0_{\text{VV}}$, $\sigma^0_{\text{VH}}$, $\text{VH}/\text{VV}$) across `ESA WorldCover v100 (2020)` core strata.
  3. Evaluate de-seasonalized multi-sensor anomaly relationships using Spearman $\rho$, BH-FDR, $N_{\text{eff}}$-adjusted significance, circular-block bootstrap CIs (`B = 5,000`), and S2 monsoon coverage sensitivity.
  4. Contextualize anomalous monsoon/post-monsoon periods (`2020`, `2022`, `2025`) against independent documentary flood records without overclaiming pixel-level inundation validation.

## 3. Abstract Structure (~250 words)
1. **Background & Gap:** Tributary floodplains of the Brahmaputra face severe monsoon cloud gaps and viewing-geometry artifacts that confound routine optical/SAR monitoring.
2. **Data & Methods:** 7-year (`2019–2025`) district CHIRPS & ERA5-Land paired with `1,044` physical Sentinel-2 acquisitions (Cloud Score+ `cs_cdf >= 0.60` + SCL fallback) and `615` track-separated Sentinel-1 scenes (`T41`, `T77`, `T143`, linear-power averaging) on a shared `20 m` `ESA WorldCover v100 (2020)` grid, tested with $N_{\text{eff}}$ and block-bootstrap controls.
3. **Key Results:** `F1` (`water_wetland` S1–S2 coupling robust in `11/12` tests despite $N_{\text{eff}} \approx 37\text{–}47$), `F2` (`tree_cover` `12/12` & `MAIN_SWATH` `cropland` S1–`swvl1` robust; `T143` `cropland` `VH`–`swvl2` & monthly `cropland` 12d rainfall weak), `F3` (`2021` dry vs. `2025` wet contrast), and `F4`/`F5` (`2020`/`2022` documentary alignment vs. `2025 JJAS` divergence).
4. **Conclusion:** Demonstrates why track separation, autocorrelation control, and static-mask awareness are essential for interpreting floodplain dynamics.

## 4. Introduction Argument & Genuine Research Gap
- **Established Context:** Monsoon floodplains exhibit coupled vegetation–water cycles, and C-band SAR + optical indices are widely used to monitor them.
- **Genuine Research Gap (Not Mere Sensor Stacking):** Most regional EO studies either (i) pool ascending/descending SAR tracks despite incidence-angle offsets, (ii) count overlapping Sentinel-2 MGRS granules as independent looks, (iii) conflate shared seasonal cycles with de-seasonalized coupling, or (iv) rely on nominal $p$-values that ignore strong multi-month persistence in wetland time series. In data-sparse tributary districts like Nagaon (Central Brahmaputra Valley), it remains unclear which multi-sensor anomaly relationships survive rigorous sampling, geometry, and autocorrelation controls, and when coarse rainfall totals diverge from surface-water signals.

## 5. Section Structure (Mapped to `docs/manuscript_evidence_map.md` & `docs/manuscript_figure_table_plan.md`)
- **2. Study Area & Data:** Post-bifurcation Nagaon (`2,591.55 km²`); `ESA WorldCover v100 (2020)` (`cropland`, `tree_cover`, `water_wetland` core vs. exploratory); S1 (`615` scenes, 3 tracks), S2 (`1,044` acquisitions / `3,188` granules), CHIRPS (`~5.5 km`), ERA5-Land (`~9 km`, `swvl1`/`swvl2`), and documentary flood register (`Table 1`, `Fig. 1`).
- **3. Methods:** Shared `EPSG:4326` `20 m` grid; S2 physical-acquisition grouping & CS+/SCL masking; S1 linear-power temporal averaging; `DJF 2019` partial-season exclusion; Spearman/Pearson anomaly testing with BH-FDR, Bretherton $N_{\text{eff}}$, circular-block bootstrap (`B = 5,000`, `L = 3, 6, 12`), and S2 coverage sensitivity.
- **4. Results:**
  - *4.1 Hydroclimatic Variability (2019–2025)* (`Table 2`, `Fig. 2`)
  - *4.2 Seasonal Cycles Across Core Strata* (`Fig. 3`, `Fig. 4`)
  - *4.3 Multisensor Anomaly Relationships & Autocorrelation Robustness* (`Table 3`, `Table 4`, `Fig. 5`, `Fig. 6`)
  - *4.4 Documentary Flood Context (`2020`, `2022`) & `2025 JJAS` Disagreement* (`Table 5`, `Fig. 7`)
- **5. Discussion:** Specular vs. volume/double-bounce scattering; antecedent wetting vs. monthly rainfall; `2025 JJAS` divergence hypotheses; methodological lessons (MGRS grouping, track separation, $N_{\text{eff}}$ vs. $N$); limitations.
- **6. Limitations & Conclusions:** Static `WorldCover v100 (2020)` mask, 7-year baseline, proxy/non-causal boundaries, and synthesis of seasonal floodplain dynamics.
