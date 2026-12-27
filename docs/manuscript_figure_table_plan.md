# Manuscript Figure and Table Plan — Nagaon Floodplain Dynamics (2019–2025)

Compact publication set: **7 Main Figures**, **5 Main Tables**, and **Supplementary Material** — all mapped directly to existing validated files (no new figures generated here).

---

## 1. Main Figures (7 Figures)

| Fig # | Planned Role in Manuscript | Existing Source File (`outputs/figures/`) | Scientific Purpose |
|---|---|---|---|
| **Fig. 1** | Study Area & Strata Overview | [study_area_nagaon.png](file:///e:/satellite-earth-observation/outputs/figures/study_area_nagaon.png) | Orients reader to post-bifurcation Nagaon District (`2,591.55 km²`), Brahmaputra/Kolong/Kopili setting, and spatial context. |
| **Fig. 2** | Hydroclimatic Variability | [hydroclimate_annual_variability_2019_2025.png](file:///e:/satellite-earth-observation/outputs/figures/hydroclimate_annual_variability_2019_2025.png) | Shows 2019–2025 annual CHIRPS rainfall vs. `1991–2020` climatology (`2021` dry vs. `2025` wet) and ERA5-Land `swvl1`/`swvl2`. |
| **Fig. 3** | Sentinel-2 Seasonal Cycles | [sentinel2_monthly_seasonal_cycles_2019_2025.png](file:///e:/satellite-earth-observation/outputs/figures/sentinel2_monthly_seasonal_cycles_2019_2025.png) | Contrasts 7-year monthly climatologies of `NDVI`, `NDWI`, `MNDWI`, and `NDTI` across `cropland`, `tree_cover`, and `water_wetland`. |
| **Fig. 4** | Sentinel-1 Seasonal Cycles | [sentinel1_monthly_seasonal_cycles_2019_2025.png](file:///e:/satellite-earth-observation/outputs/figures/sentinel1_monthly_seasonal_cycles_2019_2025.png) | Shows linear-power-averaged $\sigma^0_{\text{VV}}$, $\sigma^0_{\text{VH}}$, and $\text{VH}/\text{VV}$ monthly cycles across all 3 separate tracks and 5 strata. |
| **Fig. 5** | Multisensor Correlation Structure | [multisensor_correlation_heatmaps_2019_2025.png](file:///e:/satellite-earth-observation/outputs/figures/multisensor_correlation_heatmaps_2019_2025.png) | Separates de-seasonalized anomaly correlations (Panel a) from raw seasonal co-cycles (Panel b) across tracks and core strata. |
| **Fig. 6** | Autocorrelation Robustness | [autocorrelation_robustness_comparison.png](file:///e:/satellite-earth-observation/outputs/figures/autocorrelation_robustness_comparison.png) | Forest plot of circular-block bootstrap 95% CIs (`L = 3, 6, 12` mo) and $N_{\text{eff}}$ for principal `water_wetland`, `cropland`, and `tree_cover` links. |
| **Fig. 7** | Candidate Acquisition Timelines | [floodplain_candidate_timeseries_2020_2025.png](file:///e:/satellite-earth-observation/outputs/figures/floodplain_candidate_timeseries_2020_2025.png) | Contrasts scene-level S1 `VH` anomalies, S2 $\ge 25\%$ valid dates, and daily CHIRPS across `2020 JJAS/ON`, `2021`, `2022`, `2023`, and `2025 JJAS`. |

---

## 2. Main Tables (5 Tables)

| Table # | Planned Role in Manuscript | Existing Source File (`outputs/tables/` or `docs/`) | Scientific Purpose |
|---|---|---|---|
| **Table 1** | Landscape Strata & Sensor Summary | [landscape_strata_summary.csv](file:///e:/satellite-earth-observation/outputs/tables/landscape_strata_summary.csv) | Reports exact pixel counts, `pixelArea`-based $\text{km}^2$, and district percentages for `ESA WorldCover v100 (2020)` strata (`cropland`, `tree_cover`, `water_wetland` core vs. exploratory). |
| **Table 2** | Annual Hydroclimatic Summary | [hydroclimate_annual_2019_2025.csv](file:///e:/satellite-earth-observation/outputs/tables/hydroclimate_annual_2019_2025.csv) | Summarizes 2019–2025 CHIRPS totals, anomalies vs. `2019–2025` & `1991–2020`, and ERA5-Land `swvl1`/`swvl2` means. |
| **Table 3** | Key Findings & Evidence Synthesis | [final_key_findings.csv](file:///e:/satellite-earth-observation/outputs/tables/final_key_findings.csv) | Concisely presents the 5 principal findings, exact numerical evidence, confidence levels, and limitations. |
| **Table 4** | Autocorrelation Robustness Results | [autocorrelation_robustness_results.csv](file:///e:/satellite-earth-observation/outputs/tables/autocorrelation_robustness_results.csv) | Summarizes $N_{\text{nom}}$, $N_{\text{eff}}$, $\rho$, $q_{\text{FDR,adj}}$, block-bootstrap 95% CIs (`L=3,6,12`), and robustness class per track/stratum. |
| **Table 5** | Documentary Flood Evidence Register | [flood_event_evidence_register.md](file:///e:/satellite-earth-observation/docs/flood_event_evidence_register.md) & [flood_event_satellite_temporal_alignment.csv](file:///e:/satellite-earth-observation/outputs/tables/flood_event_satellite_temporal_alignment.csv) | Documents 2020, 2022, and 2025 independent flood records, evidence-strength tiers, and nearest S1/S2 acquisition alignments. |

---

## 3. Supplementary Material (QC & Extended Diagnostics)
- **Supplementary Figures:**
  - `sentinel2_mask_verification_diagnostics.png` (Jan 2020 MGRS overlap double-counting fix & CS+ vs. SCL benchmark; regenerate title spacing before submission).
  - `sentinel2_sampling_coverage_qc_2019_2025.png` (2019–2025 monthly S2 acquisition counts & `2020-07` coverage bottleneck).
  - `sentinel1_coverage_diagnostics_2019_2025.png` (track-specific S1 scene counts & missing `DESCENDING_77` months).
  - `hydroclimate_monthly_climatology_anomalies_2019_2025.png` & `hydroclimate_seasonal_anomalies_2019_2025.png`.
  - `sentinel2_seasonal_interannual_anomalies_2019_2025.png` & `sentinel1_seasonal_anomalies_vh_2019_2025.png`.
  - `floodplain_multisensor_screening_2019_2025.png` & `multisensor_key_relationships_2019_2025.png`.
- **Supplementary Tables:** `multisensor_monthly_correlations.csv`, `multisensor_seasonal_correlations.csv`, `multisensor_antecedent_rainfall_correlations.csv`, `floodplain_screening_matrix_2019_2025.csv`, `publication_gap_register.csv`.
