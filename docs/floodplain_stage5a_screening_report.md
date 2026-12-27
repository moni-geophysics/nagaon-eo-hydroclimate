# Stage 5A Exploratory Floodplain Dynamics Screening Report (2019–2025)

> **Scope Note:** This is an exploratory multisensor anomaly screening across district hydroclimate and 20 m WorldCover strata (`cropland`, `tree_cover`, `water_wetland`). It does **not** map pixel-level flood extent, validate flood events, or establish causal attribution.

## 1. Key Cross-Sensor Patterns (Agreement vs. Disagreement)
- **Multi-Sensor Agreement (`2020 JJAS` and `2020 ON`):** Consistent with the Stage 4B `water_wetland` correlations (`MNDWI` vs `S1 VH` $\rho = -0.35\text{ to }-0.53$; `NDVI` vs `S1 VH` $\rho = +0.53\text{ to }+0.67$), `2020 JJAS` and `2020 ON` exhibit the strongest combined open-water expansion signal: strongly positive `water_wetland` `MNDWI` (`+0.159` / `+0.500`), negative `NDVI` (`-0.061` / `-0.128`), strongly negative `S1 VH` across all 3 tracks (`-1.39` to `-2.24 dB`), and positive ERA5-Land `swvl1` (`+0.0037` / `+0.0174`).
- **Cropland Early/Mid-Monsoon Signal (`2022 JJAS`):** `cropland` shows its peak positive `MNDWI` anomaly (`+0.064`) and deepest `NDVI` drop (`-0.065`), with negative `S1 VH` on both `MAIN_SWATH` tracks (`-0.16` to `-0.18 dB`), under near-normal 4-month CHIRPS rainfall (`-14.4 mm`).
- **Wettest Monsoon Disagreement (`2025 JJAS`):** Despite the wettest `JJAS` rainfall (`+352.7 mm` vs 2019–2025; `+219.2 mm` vs 1991–2020), `water_wetland` shows **negative** `MNDWI` (`-0.115`), **positive** `NDVI` (`+0.032`), **negative** ERA5-Land `swvl1` (`-0.0030`), and **strongly positive** `S1 VH` across all 3 tracks (`+0.94` to `+1.28 dB`).
- **Dry Contrast (`2021 JJAS`) & Low-Water Contrast (`2023 JJAS`):** `2021 JJAS` is the driest monsoon (`-149.7 mm`) with highest `cropland` `NDVI` (`+0.068`); `2023 JJAS` shows the lowest `water_wetland` `MNDWI` (`-0.162`) and lowest `era5_swvl1` (`-0.0039`).

## 2. Shortlisted Candidate Periods

### 2020 JJAS — `multi_sensor_wetland_expansion_under_rainfall_deficit`
- **Hydroclimate:** CHIRPS `-50.1 mm` (vs 2019–25) / `-183.7 mm` (vs 1991–2020); peak rain month `2020-09 (+46.9 mm)`; ERA5-Land `swvl1` `+0.0037`, `swvl2` `+0.0045` $\text{m}^3/\text{m}^3$.
- **Sentinel-1 `VH` Anomalies (dB):** `water_wetland` T41 `-1.91`, T77 `-2.23`, T143 `-1.39`; `cropland` T41 `-0.46`, T77 `-0.76`, T143 `-0.08`.
- **Sentinel-2 Anomalies & Coverage:** `water_wetland` `MNDWI +0.159`, `NDVI -0.061` (`8.0` mean looks, valid frac `1.000`); `cropland` `MNDWI +0.032`, `NDVI -0.002` (`10.4` mean looks, valid frac `1.000`).
- **Why Investigate:** Strongest JJAS water_wetland MNDWI (+0.159), negative NDVI (-0.061), and negative S1 VH across all 3 tracks (-1.39 to -2.24 dB) with positive ERA5 swvl1 (+0.0037).
- **Evidence Gaps & Alternative Explanations:** CHIRPS JJAS rainfall was below average (-50.1 mm vs 2019-25; -183.7 mm vs 1991-2020); 2020-07 had low S2 valid fraction (0.338 in water_wetland); upstream river inflow vs local rain cannot be separated without gauge data.

### 2020 ON — `prolonged_post_monsoon_water_expansion_agreement`
- **Hydroclimate:** CHIRPS `+42.3 mm` (vs 2019–25) / `+72.2 mm` (vs 1991–2020); peak rain month `2020-10 (+41.2 mm)`; ERA5-Land `swvl1` `+0.0174`, `swvl2` `+0.0086` $\text{m}^3/\text{m}^3$.
- **Sentinel-1 `VH` Anomalies (dB):** `water_wetland` T41 `-1.61`, T77 `-1.93`, T143 `-1.11`; `cropland` T41 `+0.24`, T77 `+0.06`, T143 `+0.35`.
- **Sentinel-2 Anomalies & Coverage:** `water_wetland` `MNDWI +0.500`, `NDVI -0.128` (`12.8` mean looks, valid frac `1.000`); `cropland` `MNDWI +0.056`, `NDVI +0.001` (`14.4` mean looks, valid frac `1.000`).
- **Why Investigate:** All sensors agree on post-monsoon wetness: CHIRPS +42.3 mm (+72.2 mm vs 1991-2020), ERA5 swvl1 +0.0174, water_wetland MNDWI +0.500, NDVI -0.128, and S1 VH -1.11 to -1.93 dB across all 3 tracks.
- **Evidence Gaps & Alternative Explanations:** Static WorldCover 2021 mask may capture seasonal channel/beel persistence; requires pixel-scale water mapping and gauge stages to distinguish standing floodwater from normal slow drainage.

### 2021 JJAS — `driest_monsoon_contrast`
- **Hydroclimate:** CHIRPS `-149.7 mm` (vs 2019–25) / `-283.3 mm` (vs 1991–2020); peak rain month `2021-06 (-5.0 mm)`; ERA5-Land `swvl1` `+0.0009`, `swvl2` `-0.0010` $\text{m}^3/\text{m}^3$.
- **Sentinel-1 `VH` Anomalies (dB):** `water_wetland` T41 `+0.34`, T77 `+0.17`, T143 `-0.53`; `cropland` T41 `+0.27`, T77 `+0.39`, T143 `+0.05`.
- **Sentinel-2 Anomalies & Coverage:** `water_wetland` `MNDWI +0.096`, `NDVI +0.001` (`11.9` mean looks, valid frac `1.000`); `cropland` `MNDWI -0.038`, `NDVI +0.068` (`14.3` mean looks, valid frac `1.000`).
- **Why Investigate:** Driest JJAS in 2019-2025 (-149.7 mm vs 2019-25; -283.3 mm vs 1991-2020); highest cropland NDVI (+0.068), negative cropland MNDWI (-0.038), and positive cropland S1 VH on MAIN_SWATH tracks (+0.27 to +0.39 dB).
- **Evidence Gaps & Alternative Explanations:** Despite dry rainfall, water_wetland MNDWI remained slightly positive (+0.096) and T143 VH was negative (-0.53 dB), showing east-vs-district footprint contrast.

### 2022 JJAS — `cropland_surface_water_peak_anomaly`
- **Hydroclimate:** CHIRPS `-14.4 mm` (vs 2019–25) / `-148.0 mm` (vs 1991–2020); peak rain month `2022-06 (+101.0 mm)`; ERA5-Land `swvl1` `-0.0002`, `swvl2` `+0.0009` $\text{m}^3/\text{m}^3$.
- **Sentinel-1 `VH` Anomalies (dB):** `water_wetland` T41 `-0.57`, T77 `-0.49`, T143 `+0.26`; `cropland` T41 `-0.16`, T77 `-0.18`, T143 `+0.16`.
- **Sentinel-2 Anomalies & Coverage:** `water_wetland` `MNDWI +0.002`, `NDVI -0.022` (`12.3` mean looks, valid frac `1.000`); `cropland` `MNDWI +0.064`, `NDVI -0.065` (`15.3` mean looks, valid frac `1.000`).
- **Why Investigate:** Strongest cropland MNDWI (+0.064) and most negative cropland NDVI (-0.065), with negative S1 VH on MAIN_SWATH tracks (-0.16 to -0.18 dB), despite near-average JJAS rainfall (-14.4 mm).
- **Evidence Gaps & Alternative Explanations:** Sub-seasonal May-June heavy rain events may drive early-monsoon cropland inundation masked in 4-month JJAS totals; T143 cropland VH (+0.16 dB) disagrees with MAIN_SWATH tracks.

### 2023 JJAS — `negative_wetland_water_index_contrast`
- **Hydroclimate:** CHIRPS `-6.9 mm` (vs 2019–25) / `-140.5 mm` (vs 1991–2020); peak rain month `2023-08 (+51.2 mm)`; ERA5-Land `swvl1` `-0.0039`, `swvl2` `-0.0040` $\text{m}^3/\text{m}^3$.
- **Sentinel-1 `VH` Anomalies (dB):** `water_wetland` T41 `+0.77`, T77 `+0.45`, T143 `+0.05`; `cropland` T41 `+0.36`, T77 `+0.21`, T143 `-0.16`.
- **Sentinel-2 Anomalies & Coverage:** `water_wetland` `MNDWI -0.162`, `NDVI +0.040` (`10.6` mean looks, valid frac `1.000`); `cropland` `MNDWI -0.061`, `NDVI +0.006` (`14.5` mean looks, valid frac `1.000`).
- **Why Investigate:** Strongest negative water_wetland MNDWI (-0.162), negative cropland MNDWI (-0.061), lowest ERA5 swvl1 (-0.0039), and positive S1 VH across all 3 tracks (+0.05 to +0.77 dB).
- **Evidence Gaps & Alternative Explanations:** Reflects reduced open-water fraction or increased emergent vegetation/exposed bars relative to 2019-2020, not necessarily drought without river-stage verification.

### 2025 JJAS — `wettest_monsoon_forcing_sensor_disagreement`
- **Hydroclimate:** CHIRPS `+352.7 mm` (vs 2019–25) / `+219.2 mm` (vs 1991–2020); peak rain month `2025-08 (+151.7 mm)`; ERA5-Land `swvl1` `-0.0030`, `swvl2` `-0.0027` $\text{m}^3/\text{m}^3$.
- **Sentinel-1 `VH` Anomalies (dB):** `water_wetland` T41 `+0.94`, T77 `+1.10`, T143 `+1.28`; `cropland` T41 `-0.11`, T77 `-0.02`, T143 `-0.13`.
- **Sentinel-2 Anomalies & Coverage:** `water_wetland` `MNDWI -0.115`, `NDVI +0.032` (`14.4` mean looks, valid frac `1.000`); `cropland` `MNDWI +0.009`, `NDVI -0.018` (`16.1` mean looks, valid frac `1.000`).
- **Why Investigate:** Wettest JJAS (+352.7 mm vs 2019-25; +219.2 mm vs 1991-2020), yet water_wetland MNDWI is negative (-0.115), ERA5 swvl1 is negative (-0.0030), and S1 VH is strongly positive (+0.94 to +1.28 dB across all 3 tracks).
- **Evidence Gaps & Alternative Explanations:** Strong sensor disagreement: heavy 2025 rainfall did not produce higher district-median MNDWI or lower S1 backscatter in WorldCover 2021 water_wetland; could reflect emergent vegetation, channel migration since 2021, or timing of clear S2 overpasses.

## 3. Seasonal Water Expansion vs. Flood Inundation & Data Needs
- **Distinction:** Elevated `MNDWI` paired with reduced `S1` backscatter in `water_wetland` or `cropland` reflects **seasonal surface-water expansion / wet-surface smoothing**, not necessarily damaging flood inundation.
- **Required Additional Data for Stronger Conclusions:** (1) Daily river-gauge water levels/discharge (Brahmaputra/Kolong/Kopili stations in Nagaon), (2) independent district flood-event inventories (e.g., ASDMA flood bulletins), and (3) targeted pixel-level SAR/optical water-extent mapping for the shortlisted windows (`2020 JJAS/ON`, `2022 JJAS`, `2025 JJAS`).
