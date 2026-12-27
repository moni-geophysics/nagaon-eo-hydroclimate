# Sentinel-1 Analytical Inventory — Nagaon Project (2019–2025)

**Prepared:** `2026-12-13`  
**Scope:** Stage 3 preparation (read-only inventory of validated 2019–2025 Sentinel-1 SAR products, scripts, figures, and temporal aggregation methodology).  
**Tracks (Kept Strictly Separate):** `ASCENDING_41` ($\theta \approx 42.9^\circ$, `MAIN_SWATH`), `DESCENDING_77` ($\theta \approx 37.2^\circ$, `MAIN_SWATH`), `ASCENDING_143` ($\theta \approx 32.0^\circ$, `PARTIAL_EAST`).  
**Strata:** Core (`cropland`, `tree_cover`, `water_wetland`) vs. Exploratory (`built_up`, `other`).

---

## 1. Existing Sentinel-1 Tables (`outputs/tables/`)

| File | Dimensions | Date Coverage | Duplicate Keys | NaNs |
|---|---|---|---|---|
| [sentinel1_backscatter_timeseries.csv](file:///e:/satellite-earth-observation/outputs/tables/sentinel1_backscatter_timeseries.csv) | `629` rows × `24` cols | `2019-01-03` to `2025-12-28` | `0` (`scene_id`) | `0` |
| [sentinel1_stratified_timeseries.csv](file:///e:/satellite-earth-observation/outputs/tables/sentinel1_stratified_timeseries.csv) | `3,075` rows × `18` cols | `2019-01-03` to `2025-12-28` | `0` (`scene_id`, `stratum`) | `0` |
| [sentinel1_seasonal_anomalies.csv](file:///e:/satellite-earth-observation/outputs/tables/sentinel1_seasonal_anomalies.csv) | `1,845` rows × `26` cols | `2019-01-03` to `2025-12-28` | `0` (`scene_id`, `stratum`) | `0` |
| [sentinel1_hydroclimate_matchup.csv](file:///e:/satellite-earth-observation/outputs/tables/sentinel1_hydroclimate_matchup.csv) | `615` rows × `17` cols | `2019-01-03` to `2025-12-28` | `0` (`scene_id`) | `0` |

### Key Columns & Units
- **Backscatter:** `vv_db`, `vh_db`, `vh_vv_db` (decibels, $\sigma^0$ in $\text{dB}$); `vv_lin`, `vh_lin`, `vv_std_lin`, `vh_std_lin` (linear power, dimensionless $\text{m}^2/\text{m}^2$).
- **Geometry & Footprint:** `track_group`, `pass`, `relative_orbit`, `track_footprint` (`MAIN_SWATH` / `PARTIAL_EAST`), `mean_incidence_deg` (degrees).
- **QC & Coverage:** `valid_pixels`, `valid_fraction_grid`, `valid_fraction_true`, `valid_fraction`, `partial_acquisition_flag`, `low_coverage_flag`, `use_for_analysis` (`True` for `615` scenes, `False` for `14` scenes).
- **Strata:** `stratum` (5 classes in `sentinel1_stratified_timeseries.csv`; 3 core strata in `sentinel1_seasonal_anomalies.csv`), `is_exploratory` (`True` for `built_up` and `other`).
- **Scene-Level Anomalies (in `sentinel1_seasonal_anomalies.csv`):** `vv_harmonic_clim_db`, `vh_harmonic_clim_db`, `vv_harmonic_anomaly_db`, `vh_harmonic_anomaly_db`, `vv_monthly_clim_db`, `vh_monthly_clim_db`, `vv_monthly_anomaly_db`, `vh_monthly_anomaly_db`, plus 12-day antecedent rainfall (`antecedent_rainfall_12d_mm`) and its harmonic/monthly climatologies and anomalies.

---

## 2. Linear-Power vs. dB Spatial Averaging

In both [01_process_sar_collection.py](file:///e:/satellite-earth-observation/src/sentinel1/01_process_sar_collection.py) and [03_stratified_timeseries.py](file:///e:/satellite-earth-observation/src/sentinel1/03_stratified_timeseries.py), GEE `COPERNICUS/S1_GRD` (already orbit-corrected, thermal/border-noise removed, calibrated to $\sigma^0$ in dB, and terrain-corrected) is filtered with a joint noise-floor mask (`-35 dB < VV, VH < +20 dB`), converted pixel-wise to linear power ($10^{\text{dB}/10}$), spatially averaged in linear power over the district or $\ge 80\%$ pure WorldCover 20 m stratum mask (`EPSG:4326` shared grid), and converted back to dB ($10\log_{10}(\overline{\sigma^0_{\text{lin}}})$). The cross-ratio `vh_vv_db` is computed from the ratio of linear spatial means: $10\log_{10}(\overline{\sigma^0_{\text{VH,lin}}} / \overline{\sigma^0_{\text{VV,lin}}})$.

---

## 3. Coverage, Incidence Angles, Flags, and Missing Months

| Track Group | `use_for_analysis` (`True` / `False`) | `track_footprint` | Median $\theta$ (deg) | Median `valid_fraction_true` | Monthly Coverage (`2019–2025`) | Seasonal Scene Counts (`min–max`) |
|---|---|---|---|---|---|---|
| `ASCENDING_41` | `213` / `1` | `MAIN_SWATH` | `42.93°` | `0.9265` | `84/84` months (`1–3`/mo) | `DJF` `5–8`, `MAM` `7–8`, `JJAS` `9–12`, `ON` `5–5` |
| `ASCENDING_143` | `211` / `0` | `PARTIAL_EAST` | `32.00°` | `0.5488` | `84/84` months (`2–3`/mo) | `DJF` `5–8`, `MAM` `7–8`, `JJAS` `10–10`, `ON` `4–6` |
| `DESCENDING_77` | `191` / `13` | `MAIN_SWATH` | `37.22°` | `0.9962` | `81/84` months (`1–3`/mo; missing `2019-06`, `2020-06`, `2024-07`) | `DJF` `4–8`, `MAM` `6–8`, `JJAS` `6–10`, `ON` `5–5` |

- **Excluded scenes (`14` total):** `ASCENDING_41` `2020-05-27` (`0.5112`), `DESCENDING_77` `2019-07-22` (`0.1824`), and `12` `DESCENDING_77` truncated takes (`~0.0188` valid fraction) from `2025-08-13` through `2025-12-23`.
- **Stratum pixel counts (`valid_pixels` median):** `cropland` (`3.18M` T41, `3.29M` T77, `1.55M` T143), `tree_cover` (`1.70M`, `1.89M`, `1.32M`), `water_wetland` (`103k`, `167k`, `102k`); exploratory `built_up` (`39k`, `40k`, `24k`) and `other` (`227k`, `253k`, `134k`).

---

## 4. Existing Scripts, Figures, and Complete vs. Missing Stage 3 Work

### Existing Figures (`outputs/figures/`)
- [sentinel1_backscatter_qc.png](file:///e:/satellite-earth-observation/outputs/figures/sentinel1_backscatter_qc.png): District-mean VV, VH, VH/VV time series and monthly climatology by track (suitable for QC/methodology).
- [sentinel1_stratified_hydroclimate_qc.png](file:///e:/satellite-earth-observation/outputs/figures/sentinel1_stratified_hydroclimate_qc.png): Stratified VV and VH by track across `cropland`, `tree_cover`, `water_wetland` + CHIRPS daily rainfall (publication-quality QC/overview).
- [sentinel1_seasonal_anomalies.png](file:///e:/satellite-earth-observation/outputs/figures/sentinel1_seasonal_anomalies.png): Scene-level harmonic residuals ($\Delta\sigma^0_{\text{VV}}$, $\Delta\sigma^0_{\text{VH}}$) by track/stratum + 12-day antecedent rainfall anomalies (publication-quality).

### What Is Complete vs. Missing for Stage 3
- **Already Completed:** Scene-level stratified $\sigma^0$ extraction (`03_stratified_timeseries.py`), hydroclimate matchup (`extract_hydroclimate_timeseries.py`), and **scene-level** 2-harmonic DOY + discrete monthly-mean climatology/anomaly modeling (`01_seasonal_anomalies.py` + `climatology_model_comparison.csv`).
- **Missing for Stage 3:**
  1. **Monthly (`84` months) and seasonal (`DJF`, `MAM`, `JJAS`, `ON` across `2019–2025`) Sentinel-1 aggregated tables** per `(track_group, stratum)` for direct temporal alignment with Stage 1 (hydroclimate) and Stage 2 (Sentinel-2).
  2. **Interannual seasonal Sentinel-1 anomaly summaries** (e.g., `JJAS` and `ON` departures across `2019–2025` per track and stratum, including `VH/VV` cross-ratio anomalies which are not yet computed in `01_seasonal_anomalies.py`).
  3. **Explicit handling of `DESCENDING_77` missing months (`2019-06`, `2020-06`, `2024-07`) and `DJF 2019` partial boundary (`Jan–Feb 2019`)** in monthly/seasonal S1 tables.
  4. **Monthly/seasonal Sentinel-1 interannual figures** (monthly climatology cycles by core stratum and seasonal interannual anomalies per track).

---

## 5. Temporal Aggregation Method Comparison & Recommendation

Across the `747` non-empty `(track_group, core_stratum, year, month)` groups (`1–3` scenes/month):
1. **Arithmetic mean of scene-level linear power, then conversion to dB ($10\log_{10}(\overline{\sigma^0_{\text{lin}}})$):**
   - **Physical validity:** Preserves conservation of scattered electromagnetic power across time, matching the exact linear-space spatial averaging already used in `01_process_sar_collection.py` and `03_stratified_timeseries.py`.
   - **Cross-ratio consistency:** Allows `vh_vv_db` to be computed consistently as $10\log_{10}(\overline{\sigma^0_{\text{VH,lin}}} / \overline{\sigma^0_{\text{VV,lin}}})$.
2. **Median of scene-level linear power, then conversion to dB:**
   - Robust to single-scene outliers, but with `1–3` scenes per month in Nagaon, the median equals the mean for `n = 1` or `2` and discards 2 of 3 observations for `n = 3` (differing from linear mean by up to `0.905 dB` in VV).
3. **Arithmetic mean or median of scene-level dB values:**
   - Mathematically equals a **geometric mean** in linear power (Jensen's inequality: $\overline{\text{dB}} \le 10\log_{10}(\overline{\text{lin}})$). Observed monthly differences vs. linear-power mean have a small median (`0.0030 dB` VV, `0.0033 dB` VH) but reach `0.2285 dB` (VV) and `0.3960 dB` (VH) during rapid phenological/inundation transitions.

### Recommended Temporal Aggregation Method
Use the **arithmetic mean of scene-level linear-power values (`vv_lin`, `vh_lin`), converted to dB** ($10\log_{10}(\overline{\sigma^0_{\text{lin}}})$), with `vh_vv_db = 10 * log10(mean_vh_lin / mean_vv_lin)`, for all monthly and seasonal Sentinel-1 aggregations. Retain `n_scenes` per window, keep `ASCENDING_41`, `ASCENDING_143`, and `DESCENDING_77` strictly separate, and keep `built_up` and `other` flagged `is_exploratory = True`.

### Methodological Decisions to Add to `docs/decisions.md`
1. **Linear-power temporal averaging** for monthly/seasonal S1 composites (plus `vh_vv_db` from linear means).
2. **Track separation & missing-month handling:** Keep `ASCENDING_41`, `ASCENDING_143`, and `DESCENDING_77` separate; explicitly represent `DESCENDING_77`'s 3 missing months (`2019-06`, `2020-06`, `2024-07`) with `n_scenes = 0` and `NaN` backscatter rather than interpolating.
3. **`DJF 2019` partial boundary:** Match Stage 1/2 (`Jan–Feb 2019` only, `is_complete_season = False`), excluding `DJF 2019` from the `DJF` seasonal baseline.
4. **7-year reference period caveat** and **core vs. exploratory strata** separation.

### Single Most Important Next Implementation Task
Implement **`src/analysis/04_s1_temporal_seasonal.py`** (pure local Python, zero GEE requests) to generate monthly (`2019-01`..`2025-12`) and seasonal (`DJF`, `MAM`, `JJAS`, `ON`) linear-power-averaged Sentinel-1 backscatter (`vv_db`, `vh_db`, `vh_vv_db`) climatologies and interannual anomalies per `(track_group, stratum)`, ready for Stage 4 multi-sensor integration.
