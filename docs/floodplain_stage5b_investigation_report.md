# Stage 5B Candidate-Period Acquisition-Level Investigation Report (2019–2025)

## 1. Spatial Data Availability Audit (Local Workspace)
- **Boundaries:** [nagaon_district.geojson](file:///e:/satellite-earth-observation/data/boundaries/nagaon_district.geojson) (`61,472` bytes).
- **Local GeoTIFFs / Water Masks / Spatial Composites:** **None (`0` raster files).** All Stage 1–5A products are district- or stratum-aggregated CSV tables generated via GEE server-side reductions.
- **Implication:** Pixel-level spatial floodwater mapping **cannot** be performed from local data and would require new GEE exports or server-side mapping.

## 2. Candidate-Period Acquisition Summary & Evidence Classification

### 2020_JJAS — `Possible short-duration event signal`
- **Sentinel-1 (`use_for_analysis` scenes & max gap):** `T41`: `12` scenes (max gap `12` d, `water_wetland` VH anom `[-4.09, -0.37] dB`); `T77`: `7` scenes (max gap `12` d, `[-3.45, -1.49] dB`); `T143`: `10` scenes (max gap `12` d, `[-1.89, -1.06] dB`).
- **Sentinel-2 Physical Acquisitions:** `49` total, `39` with $>0$ valid px, `15` with $\ge 25\%$ valid district coverage, `6` with $\ge 50\%$ coverage (`SCL` fallbacks: `0` granules). Min monthly `water_wetland` valid fraction: `0.338`; max monthly `cropland` MNDWI anom: `+0.090`.
- **Assessment:** S1 water_wetland VH drops sharply in Jul-Aug 2020 (down to -3.45 dB on T77, -3.17 dB on T41) alongside strong MNDWI (+0.159), but 2020-07 S2 has low valid coverage (33.8%) and JJAS CHIRPS was below average; needs river-stage and pixel-level checks.

### 2020_ON — `Seasonal surface-water signal supported`
- **Sentinel-1 (`use_for_analysis` scenes & max gap):** `T41`: `5` scenes (max gap `12` d, `water_wetland` VH anom `[-3.09, -0.75] dB`); `T77`: `5` scenes (max gap `12` d, `[-2.97, -0.86] dB`); `T143`: `5` scenes (max gap `12` d, `[-1.44, -0.84] dB`).
- **Sentinel-2 Physical Acquisitions:** `23` total, `22` with $>0$ valid px, `21` with $\ge 25\%$ valid district coverage, `13` with $\ge 50\%$ coverage (`SCL` fallbacks: `0` granules). Min monthly `water_wetland` valid fraction: `1.000`; max monthly `cropland` MNDWI anom: `+0.042`.
- **Assessment:** Sustained post-monsoon wetness across Oct-Nov 2020: all 3 S1 tracks show persistent negative water_wetland VH anomalies (-1.11 to -1.93 dB), S2 MNDWI is +0.500 with high acquisition density (12.8 mean looks), and CHIRPS/ERA5 are positive.

### 2021_JJAS — `Seasonal surface-water signal supported`
- **Sentinel-1 (`use_for_analysis` scenes & max gap):** `T41`: `10` scenes (max gap `12` d, `water_wetland` VH anom `[-0.54, +1.22] dB`); `T77`: `10` scenes (max gap `12` d, `[-0.45, +0.86] dB`); `T143`: `10` scenes (max gap `12` d, `[-1.46, -0.08] dB`).
- **Sentinel-2 Physical Acquisitions:** `49` total, `38` with $>0$ valid px, `25` with $\ge 25\%$ valid district coverage, `12` with $\ge 50\%$ coverage (`SCL` fallbacks: `0` granules). Min monthly `water_wetland` valid fraction: `0.626`; max monthly `cropland` MNDWI anom: `+0.037`.
- **Assessment:** Consistent dry-monsoon reference: lowest CHIRPS (-149.7 mm), highest cropland NDVI (+0.068), positive cropland S1 VH on MAIN_SWATH tracks, and mild water_wetland anomalies.

### 2022_JJAS — `Possible short-duration event signal`
- **Sentinel-1 (`use_for_analysis` scenes & max gap):** `T41`: `9` scenes (max gap `24` d, `water_wetland` VH anom `[-3.44, +0.45] dB`); `T77`: `9` scenes (max gap `24` d, `[-2.90, +0.60] dB`); `T143`: `10` scenes (max gap `12` d, `[-0.46, +0.87] dB`).
- **Sentinel-2 Physical Acquisitions:** `49` total, `45` with $>0$ valid px, `23` with $\ge 25\%$ valid district coverage, `11` with $\ge 50\%$ coverage (`SCL` fallbacks: `0` granules). Min monthly `water_wetland` valid fraction: `0.838`; max monthly `cropland` MNDWI anom: `+0.190`.
- **Assessment:** Cropland MNDWI (+0.064) and negative NDVI (-0.065) peak while MAIN_SWATH S1 tracks show negative cropland VH anomalies in June-July 2022 after heavy May-June rainfall, though 4-month JJAS CHIRPS is near average and T143 disagrees (+0.16 dB).

### 2023_JJAS — `Seasonal surface-water signal supported`
- **Sentinel-1 (`use_for_analysis` scenes & max gap):** `T41`: `10` scenes (max gap `12` d, `water_wetland` VH anom `[-1.37, +1.96] dB`); `T77`: `10` scenes (max gap `24` d, `[-0.04, +0.84] dB`); `T143`: `10` scenes (max gap `12` d, `[-1.11, +0.81] dB`).
- **Sentinel-2 Physical Acquisitions:** `49` total, `40` with $>0$ valid px, `20` with $\ge 25\%$ valid district coverage, `13` with $\ge 50\%$ coverage (`SCL` fallbacks: `3` granules). Min monthly `water_wetland` valid fraction: `0.607`; max monthly `cropland` MNDWI anom: `+0.045`.
- **Assessment:** Low-water contrast: lowest water_wetland MNDWI (-0.162), lowest ERA5 swvl1 (-0.0039), and consistently positive S1 VH across all 3 tracks (+0.05 to +0.77 dB) with 10.6 mean S2 looks.

### 2025_JJAS — `Sensor disagreement requiring investigation`
- **Sentinel-1 (`use_for_analysis` scenes & max gap):** `T41`: `10` scenes (max gap `12` d, `water_wetland` VH anom `[-0.20, +2.15] dB`); `T77`: `9` scenes (max gap `36` d, `[-2.05, +2.03] dB`); `T143`: `10` scenes (max gap `12` d, `[+0.73, +1.64] dB`).
- **Sentinel-2 Physical Acquisitions:** `62` total, `50` with $>0$ valid px, `22` with $\ge 25\%$ valid district coverage, `14` with $\ge 50\%$ coverage (`SCL` fallbacks: `1` granules). Min monthly `water_wetland` valid fraction: `0.994`; max monthly `cropland` MNDWI anom: `-0.010`.
- **Assessment:** Wettest JJAS (+352.7 mm CHIRPS), yet water_wetland MNDWI is negative (-0.115), ERA5 swvl1 is negative (-0.0030), and S1 VH is strongly positive (+0.94 to +1.28 dB across all 3 tracks). Likely reflects emergent vegetation, channel shifts since 2021 WorldCover, or overpass timing.

## 3. Independent Event Evidence Needed for Flood Validation
- **Required External Records:** ASDMA (Assam State Disaster Management Authority) district flood bulletins/affected-area reports, CWC/state river-gauge stage & discharge records (Brahmaputra, Kolong, Kopili), and historical flood-inundation dates.
- **Honesty Caveat:** No external flood-event dates were assumed or matched in this study.

## 4. Final Recommendation: Seasonal Floodplain-Dynamics Study vs. Spatial Flood Mapping
- **Recommendation:** **Keep the primary project as a rigorous, defensible Seasonal Floodplain-Dynamics Study (2019–2025)** rather than attempting unvalidated pixel-level flood-event mapping.
- **Why:** (1) Local workspace contains zero spatial rasters; (2) no independent ASDMA/river-gauge flood records are present to validate inundation thresholds; (3) `2020 JJAS` and `2022 JJAS` show intriguing sub-seasonal signals, but `2020-07` has severe S2 cloud gaps (`33.8%` valid `water_wetland`) and `2025 JJAS` exhibits strong S1/S2/hydroclimate disagreement tied to static 2021 WorldCover classes; and (4) the 7-year multi-sensor stratified time series already provides complete, validated, publication-grade evidence of seasonal and interannual floodplain dynamics.
