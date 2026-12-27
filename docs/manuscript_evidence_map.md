# Manuscript Evidence Map — Nagaon Floodplain Dynamics (2019–2025)

Every numerical claim in the planned Results subsections is traced directly to its validated source CSV and figure.

---

## Section 4.1: Hydroclimatic Variability and Seasonal Rainfall Contrasts (2019–2025)
- **Main Question:** How did district-scale rainfall (CHIRPS, `~5.5 km`) and modeled soil water (ERA5-Land `swvl1` 0–7 cm, `swvl2` 7–28 cm, `~9 km`) vary across 2019–2025 relative to the `2019–2025` short-period mean and the `1991–2020` CHIRPS climatology?
- **Exact Numerical Results:**
  - `2019–2025` CHIRPS mean: `1,840.21 mm/yr` vs. `1991–2020` climatology `2,010.31 mm/yr` (`-170.10 mm/yr`).
  - Driest year: `2021` (`1,530.24 mm`, `-309.97 mm` vs. `2019–2025`, `-480.07 mm` vs. `1991–2020`; lowest `swvl1 = 0.3849`, `swvl2 = 0.3933` $\text{m}^3/\text{m}^3$).
  - Wettest year: `2025` (`2,343.43 mm`, `+503.22 mm` vs. `2019–2025`, `+333.12 mm` vs. `1991–2020`; `JJAS 2025 = 1,504.24 mm`, `+352.74 mm` vs. `2019–2025` `JJAS` mean).
  - `2019–2024` `JJAS` CHIRPS departures vs. `1991–2020`: all six years negative (`-140.49` to `-283.31 mm`).
  - Partial `DJF 2019` (`Jan–Feb 2019`, `59` d): `28.29 mm` vs. `Jan+Feb 1991–2020` `28.52 mm`.
- **Source Tables & Figures:** [hydroclimate_annual_2019_2025.csv](file:///e:/satellite-earth-observation/outputs/tables/hydroclimate_annual_2019_2025.csv), [hydroclimate_seasonal_2019_2025.csv](file:///e:/satellite-earth-observation/outputs/tables/hydroclimate_seasonal_2019_2025.csv), [precipitation_annual_cycle.csv](file:///e:/satellite-earth-observation/outputs/tables/precipitation_annual_cycle.csv); [hydroclimate_annual_variability_2019_2025.png](file:///e:/satellite-earth-observation/outputs/figures/hydroclimate_annual_variability_2019_2025.png), [hydroclimate_seasonal_anomalies_2019_2025.png](file:///e:/satellite-earth-observation/outputs/figures/hydroclimate_seasonal_anomalies_2019_2025.png).
- **Statistical Treatment:** Exact daily-to-monthly/seasonal/annual aggregation (`2,557` days `2019–2025`); unweighted 7-year calendar/seasonal baselines (`DJF` baseline from complete `2020–2025`).
- **Limitations:** 7-year record is too short for trend detection; ERA5-Land (~30–35 cells) is modeled regional hydrology without a `1991–2020` baseline in this repo.

---

## Section 4.2: Contrasting Vegetation and Surface-Water Cycles Across Core Strata
- **Main Question:** How do seasonal cycles of Sentinel-2 indices (`NDVI`, `NDWI`, `MNDWI`, `NDTI`) and track-separated Sentinel-1 backscatter ($\sigma^0_{\text{VV}}$, $\sigma^0_{\text{VH}}$, $\text{VH}/\text{VV}$) differ across `cropland` (`1,317.85 km²`), `tree_cover` (`754.22 km²`), and `water_wetland` (`66.13 km²`)?
- **Exact Numerical Results:**
  - `cropland` S2 seasonal climatology: `NDVI` `0.299` (`DJF`) $\to$ `0.386` (`MAM`) $\to$ `0.514` (`JJAS`) $\to$ `0.589` (`ON`); `MNDWI` rises in `JJAS` (`-0.247` vs. `-0.392` in `DJF`).
  - `cropland` S1 `VH/VV` peaks in `ON` across all tracks (`-6.35 dB` `ASCENDING_41`, `-6.11 dB` `DESCENDING_77`, `-6.50 dB` `ASCENDING_143`), dipping in `JJAS` (`-7.61 dB` `T41`).
  - `water_wetland` S2 seasonal climatology: `MNDWI` rises from `-0.216` (`DJF`) / `-0.242` (`MAM`) to `+0.353` (`JJAS`), while `NDVI` drops to `-0.115` and `NDWI` rises to `+0.106`.
  - `tree_cover`: high S2 `NDVI` (`0.519–0.777`), highest S1 `VV` (`-8.18` to `-7.36 dB` `T41`), lowest anomaly variance.
  - S2 monsoon sampling: monthly median looks drop to `2.34–2.46` in `Jun–Aug` (`2020-07` `water_wetland` minimum `0.338` valid fraction, `0.37` looks), vs. `6.5–8.2` in `Nov–Mar`.
- **Source Tables & Figures:** [landscape_strata_summary.csv](file:///e:/satellite-earth-observation/outputs/tables/landscape_strata_summary.csv), [sentinel2_seasonal_climatology_2019_2025.csv](file:///e:/satellite-earth-observation/outputs/tables/sentinel2_seasonal_climatology_2019_2025.csv), [sentinel1_seasonal_climatology_2019_2025.csv](file:///e:/satellite-earth-observation/outputs/tables/sentinel1_seasonal_climatology_2019_2025.csv), [sentinel2_temporal_sampling_summary.csv](file:///e:/satellite-earth-observation/outputs/tables/sentinel2_temporal_sampling_summary.csv); [sentinel2_monthly_seasonal_cycles_2019_2025.png](file:///e:/satellite-earth-observation/outputs/figures/sentinel2_monthly_seasonal_cycles_2019_2025.png), [sentinel1_monthly_seasonal_cycles_2019_2025.png](file:///e:/satellite-earth-observation/outputs/figures/sentinel1_monthly_seasonal_cycles_2019_2025.png), [sentinel2_sampling_coverage_qc_2019_2025.png](file:///e:/satellite-earth-observation/outputs/figures/sentinel2_sampling_coverage_qc_2019_2025.png).
- **Limitations:** Static `ESA WorldCover v100 (2020)` mask; Class 40 mixes paddy and non-paddy crops; `NDTI` is a relative turbidity proxy only.

---

## Section 4.3: Multisensor Anomaly Relationships & Autocorrelation Robustness
- **Main Question:** Which de-seasonalized monthly relationships (`n = 84` T41/T143, `n = 81` T77) remain credible after accounting for temporal autocorrelation (`N_eff` + BH-FDR and circular-block bootstrap `B = 5,000`, `L = 3, 6, 12`)?
- **Exact Numerical Results:**
  - `water_wetland` Radar–Optical (`11/12` `Robust`, `1/12` `Partially robust`): $N_{\text{eff}} = 36.5\text{–}46.6$ (vs. `81–84` nominal), yet all 12 retain $q_{\text{FDR,adj}} \le 0.0210$; `VV`/`VH` vs. `NDVI` ($\rho = +0.450\text{ to }+0.696$, `11/11` CIs exclude `0` across `L=3,6,12`), `VV`/`VH` vs. `MNDWI` ($\rho = -0.350\text{ to }-0.631$, `ASCENDING_41` `VH vs MNDWI` `Partially robust` as `L=6` touches `0`). Persists in high-S2-coverage subset (`n = 71–74`).
  - `tree_cover` Radar–Soil Water (`12/12` `Robust`): $N_{\text{eff}} = 69.3\text{–}80.1$; all 12 `VV`/`VH` vs. `swvl1`/`swvl2` retain $q_{\text{FDR,adj}} \le 0.0037$ and exclude `0` across all `L`.
  - `cropland` Radar–Soil Water (`9/12` `Robust`, `2/12` `Partially robust`, `1/12` `Weak`): $N_{\text{eff}} = 58.5\text{–}79.2$; `T41` & `T77` survive (`T41 VV vs swvl2` `Partially robust`), while `ASCENDING_143` `VH` weakens (`swvl1` `Partially robust` $q = 0.0472$; `swvl2` `Weak` $q = 0.0708$).
  - Antecedent 12d Rainfall: Monthly-aggregated `cropland` `VV` is `Weak` (`3/3` tracks $q = 0.098\text{–}0.610$); `tree_cover` is `Robust` on `MAIN_SWATH` (`T41` $q = 0.0109$, `T77` $q = 0.0001$) but `Weak` on `T143` ($q = 0.619$). Scene-level correlations (`n = 191–213`, `VV` vs. 12d rain anom $\rho = +0.208\text{ to }+0.320$) remain exploratory due to irregular spacing (`6–78` d).
- **Source Tables & Figures:** [multisensor_monthly_correlations.csv](file:///e:/satellite-earth-observation/outputs/tables/multisensor_monthly_correlations.csv), [autocorrelation_robustness_results.csv](file:///e:/satellite-earth-observation/outputs/tables/autocorrelation_robustness_results.csv), [block_bootstrap_confidence_intervals.csv](file:///e:/satellite-earth-observation/outputs/tables/block_bootstrap_confidence_intervals.csv); [multisensor_correlation_heatmaps_2019_2025.png](file:///e:/satellite-earth-observation/outputs/figures/multisensor_correlation_heatmaps_2019_2025.png), [autocorrelation_robustness_comparison.png](file:///e:/satellite-earth-observation/outputs/figures/autocorrelation_robustness_comparison.png).

---

## Section 4.4: Documentary Flood Context (`2020`, `2022`) vs. `2025 JJAS` Sensor Disagreement
- **Main Question:** How do anomalous monsoon/post-monsoon periods align with independent documentary flood records, and why does `2025 JJAS` diverge?
- **Exact Numerical Results:**
  - `2022` May–June (Nagaon DDMP): Wave 1 (`2022-05-18` Kampur `62.17 m` vs. DL `60.50 m`) aligns with `T143` `2022-05-18` (`-1.40/-0.59 dB`) and `T41` `2022-05-23` (`-2.92/-3.17 dB`); Wave 2 (`2022-06-18` Kampur `62.20 m`, Raha `61.24 m` vs. DL `59.10 m`) aligns with `T77` `2022-06-18` (`-2.08/-2.90 dB`) and `T41` `2022-06-28` (`-2.86/-3.44 dB`), plus `JJAS` `cropland` `MNDWI +0.064`.
  - `2020` Sep–Nov (*Sentinel Assam* `2020-09-28` Raha): `T41` `2020-09-30` (`-3.08/-4.09 dB`), `T77` `2020-10-02` (`-2.35/-2.97 dB`), and `2020 ON` `water_wetland` `MNDWI +0.500` (`21/23` S2 acq $\ge 25\%$ valid).
  - `2025 JJAS` (Assam Economic Survey Wave 1, `31 May–22 Jul`): `T77` `2025-06-02` (`-1.66/-2.05 dB`), then all 3 tracks turn positive (`+0.94` to `+1.28 dB` seasonal `VH`) with negative `water_wetland` `MNDWI` (`-0.115`) and negative `swvl1` (`-0.0030` $\text{m}^3/\text{m}^3$).
- **Source Tables & Figures:** [flood_event_evidence_register.md](file:///e:/satellite-earth-observation/docs/flood_event_evidence_register.md), [flood_event_satellite_temporal_alignment.csv](file:///e:/satellite-earth-observation/outputs/tables/flood_event_satellite_temporal_alignment.csv), [floodplain_candidate_evidence_2019_2025.csv](file:///e:/satellite-earth-observation/outputs/tables/floodplain_candidate_evidence_2019_2025.csv); [floodplain_multisensor_screening_2019_2025.png](file:///e:/satellite-earth-observation/outputs/figures/floodplain_multisensor_screening_2019_2025.png), [floodplain_candidate_timeseries_2020_2025.png](file:///e:/satellite-earth-observation/outputs/figures/floodplain_candidate_timeseries_2020_2025.png).
- **Limitations:** Station gauges do not measure spatial inundation; 2020 July ASDMA alerts are unverified for Nagaon; 2025 Wave 1 is a coarse 53-day statewide window.
