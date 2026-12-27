# Sentinel-2 Analytical Inventory — Nagaon Project (2019–2025)

**Prepared:** `2026-12-13`  
**Scope:** Stage 2 preparation (read-only inventory of validated 2019–2025 Sentinel-2 production outputs, scripts, and figures).  
**Primary Strata:** `cropland`, `tree_cover`, `water_wetland` (`built_up` and `other` are retained as **exploratory only**).  
**Indices:** `NDVI`, `NDWI`, `MNDWI`, `NDTI` (turbidity proxy).

---

## 1. Existing Inputs and Outputs

### 1.1 Validated Production Tables (`outputs/tables/`)
All four merged tables passed full-period independent validation ([validate_s2_indices.py](file:///e:/satellite-earth-observation/src/sentinel2/validate_s2_indices.py)) with exact 1:1 agreement against the seven yearly checkpoints (`data/processed/s2_checkpoints/`):

| File | Dimensions | Date / Window Coverage | Duplicate Keys |
|---|---|---|---|
| [sentinel2_stratified_indices_monthly.csv](file:///e:/satellite-earth-observation/outputs/tables/sentinel2_stratified_indices_monthly.csv) | `420` rows × `50` cols | `2019-01` to `2025-12` (`84` months × `5` strata) | `0` |
| [sentinel2_stratified_indices_seasonal.csv](file:///e:/satellite-earth-observation/outputs/tables/sentinel2_stratified_indices_seasonal.csv) | `140` rows × `51` cols | `2019` to `2025` (`28` seasons: `DJF`, `MAM`, `JJAS`, `ON` × `5` strata) | `0` |
| [sentinel2_temporal_sampling_summary.csv](file:///e:/satellite-earth-observation/outputs/tables/sentinel2_temporal_sampling_summary.csv) | `560` rows × `28` cols | `420` monthly + `140` seasonal rows (`2019–2025`) | `0` |
| [sentinel2_physical_acquisitions_2019_2025.csv](file:///e:/satellite-earth-observation/outputs/tables/sentinel2_physical_acquisitions_2019_2025.csv) | `1,044` rows × `11` cols | `2019-01-02` to `2025-12-31` (`3,188` granules) | `0` |

### 1.2 Scripts (`src/sentinel2/`)
- [01_inspect_collection.py](file:///e:/satellite-earth-observation/src/sentinel2/01_inspect_collection.py): Phase 1 raw granule inventory (`3,188` granules).
- [02_cloud_masking.py](file:///e:/satellite-earth-observation/src/sentinel2/02_cloud_masking.py) & [verify_cloud_masking.py](file:///e:/satellite-earth-observation/src/sentinel2/verify_cloud_masking.py): January 2020 SCL vs. Cloud Score+ benchmark and MGRS overlap audit.
- [03_pilot_jan2020_indices.py](file:///e:/satellite-earth-observation/src/sentinel2/03_pilot_jan2020_indices.py): January 2020 and July 2025 diagnostic pilots.
- [04_extract_s2_indices_2019_2025.py](file:///e:/satellite-earth-observation/src/sentinel2/04_extract_s2_indices_2019_2025.py): Validated 2019–2025 production pipeline (Decision 011 & 012).
- [validate_s2_indices.py](file:///e:/satellite-earth-observation/src/sentinel2/validate_s2_indices.py): Full-period validation suite.

### 1.3 Existing Sentinel-2 Figures (`outputs/figures/`)
1. [sentinel2_cloud_masking_comparison.png](file:///e:/satellite-earth-observation/outputs/figures/sentinel2_cloud_masking_comparison.png) (`869 KB`):
   - **Purpose:** January 2020 single-granule (`20200102T043149_20200102T043308_T46RDP`) and monthly composite comparison of SCL vs. Cloud Score+ (`cs_cdf >= 0.60`).
   - **Final Report Suitability:** **Methodology/Benchmark Appendix only (not primary results).** Panels `(g)` and `(h)` display granule-based counts (up to 20–22 looks) superseded by physical-acquisition grouping; the suptitle overlaps top-row panel headers; covers dry-season Jan 2020 only.
2. [sentinel2_mask_verification_diagnostics.png](file:///e:/satellite-earth-observation/outputs/figures/sentinel2_mask_verification_diagnostics.png) (`517 KB`):
   - **Purpose:** January 2020 verification contrasting granule-based counts `(a)` vs. distinct-overpass counts `(b)` (2–10 looks), plus single-scene RGB `(c)` and SCL vs. CS+ spatial agreement/disagreement `(d)`.
   - **Final Report Suitability:** **Useful as a supplementary methodology figure if regenerated with clean title spacing** (current suptitle overlaps `(a)` and `(b)` titles).

---

## 2. Verified Column and Data Descriptions

### 2.1 Monthly & Seasonal Index Tables (`420` and `140` rows)
- **Temporal & Stratum Keys:** `year` (`2019..2025`), `month` (`1..12`) in monthly; `season_year` (`2019..2025`), `season` (`DJF`, `MAM`, `JJAS`, `ON`), `is_complete_season` (`False` only for `DJF 2019`, `Jan–Feb 2019` only; `True` for all other 27 seasons) in seasonal; `stratum` (`cropland`, `tree_cover`, `water_wetland`, `built_up`, `other`) and `is_exploratory` (`True` for `built_up` and `other`).
- **Temporal & Spatial Meaning:** Each index value (`NDVI`, `NDWI`, `MNDWI`, `NDTI`, dimensionless normalized-difference ratios in `[-1, 1]`) is computed **per physical acquisition** `(SPACECRAFT_NAME, id_part0)` after cloud masking (`cs_cdf >= 0.60` or SCL fallback for 8 unmatched granules) and median overlap combination, then reduced via **pixel-wise temporal median** across all valid acquisitions in the month/season on the shared `EPSG:4326` nominal `20 m` WorldCover grid (`~356.94 m²` cell area). Spatial statistics (`median`, `mean`, `std`, `min`, `max`) summarize the valid pixels within each stratum.
- **Observation & Coverage Fields:**
  - `physical_acquisitions_total`, `physical_acquisitions_valid`, `distinct_utc_dates_total`, `distinct_utc_dates_valid`, `flag_sparse_dates` (`0` rows `True`).
  - `total_stratum_pixels`, `ndvi_valid_acq_count_{mean,median,min,max}`.
  - Per-index (`NDVI`, `NDWI`, `MNDWI`, `NDTI`): `{IDX}_valid_pixels`, `{IDX}_zero_obs_pixels`, `{IDX}_valid_fraction` (in `[0, 1]`), `{IDX}_flag_low_spatial_coverage` (`2` monthly rows `True`: `2020-07` `water_wetland` `0.338` and `other` `0.469`; `0` seasonal rows `True`).
- **Missing Values & Existing Anomalies:** `0` NaNs in both tables (`0` zero-valid-pixel stratum windows). **No climatology or anomaly fields exist yet** in either table.

### 2.2 Temporal Sampling Summary (`560` rows × `28` cols)
- **Columns:** `window_type` (`monthly` or `seasonal`), `year`, `month` (`140` NaNs on seasonal rows), `season_year`/`season`/`is_complete_season` (`420` NaNs on monthly rows), `stratum`, `is_exploratory`, `total_stratum_pixels`, `ndvi_hist_sum_pixels` (`== total_stratum_pixels`), and 5 NDVI-based pixel-observation bins (`ndvi_obs_0_{px,pct}`, `ndvi_obs_1_{px,pct}`, `ndvi_obs_2_3_{px,pct}`, `ndvi_obs_4_7_{px,pct}`, `ndvi_obs_ge8_{px,pct}`).
- **Observed Sampling Contrast (Core Strata):**
  - **Dry season (`DJF`, `Nov–Mar`):** Monthly median `NDVI_valid_fraction = 1.000`, `ndvi_valid_acq_count_mean` medians `6.5–8.2` looks; seasonal `DJF` `ndvi_obs_ge8_pct` median `97.7%` (`cropland`).
  - **Monsoon (`JJAS`, especially `Jun–Aug`):** Monthly `ndvi_valid_acq_count_mean` drops to medians of `2.34–2.46` looks (`min = 0.369` in `2020-07` `water_wetland`, where `ndvi_obs_0_pct = 66.16%`). Across full `JJAS` seasons, `NDVI_valid_fraction = 1.000` in all 28 seasons (`0%` zero-obs pixels), with `ndvi_valid_acq_count_mean` between `8.02` and `16.10` looks.

### 2.3 Physical Acquisitions (`1,044` rows × `11` cols)
- **Columns:** `acq_key`, `utc_date` (`2019-01-02` to `2025-12-31`), `spacecraft` (`Sentinel-2B`: `510`, `Sentinel-2A`: `466`, `Sentinel-2C`: `68`), `id_part0`, `granule_count` (`3,188` total), `mgrs_tiles`, `cs_matched_granules` (`3,180`), `scl_fallback_granules` (`8` granules across `4` acquisitions), `mean_granule_cloud_pct`, `district_valid_pixels`, `district_valid_fraction`.
- `0` NaNs; `131 / 1,044` acquisitions had `district_valid_pixels == 0` (fully cloud-masked).

---

## 3. Completed vs. Missing Analysis

| Analysis Item | Status | Evidence / Gap |
|---|---|---|
| Observation-availability & valid-pixel diagnostics | **Completed (data)**; **Missing (2019–2025 plots)** | Full diagnostics exist in `sentinel2_temporal_sampling_summary.csv` and monthly/seasonal tables; no 2019–2025 visual summary figure exists yet. |
| Monthly seasonal-cycle / climatology summaries | **Missing** | No 7-year calendar-month climatology table or annual-cycle plot exists for any index or stratum. |
| Seasonal comparisons across years (`2019–2025`) | **Missing** | Raw seasonal medians exist in `sentinel2_stratified_indices_seasonal.csv`, but no cross-year synthesis table or multi-year seasonal figure exists. |
| Interannual anomalies (`NDVI`, `NDWI`, `MNDWI`, `NDTI`) | **Missing** | No anomaly columns (`observed - 7yr_mean/median`) or standardized departure tables/figures exist. |
| Year-to-year comparisons per core stratum | **Missing** | No interannual comparison across `cropland`, `tree_cover`, and `water_wetland` has been compiled. |
| Spatial maps supporting interpretation | **Missing** | No 2019–2025 spatial index maps (e.g., dry vs. monsoon `NDVI`/`MNDWI` or wet-2025 vs. dry-2021 `JJAS` spatial composites) exist in `outputs/figures/`. |

---

## 4. Recommended Stage 2 Analytical Workflow (No GEE Required for Tables/Time-Series)

1. **Step 2.1 — Monthly Climatology & Anomaly Extraction (`src/analysis/03_s2_seasonal_interannual.py`):**
   - Filter to the 3 primary strata (`cropland`, `tree_cover`, `water_wetland`); keep `built_up` and `other` out of primary plots (or in an exploratory appendix).
   - Compute 7-year (`2019–2025`) calendar-month climatologies (mean and median of `*_median`, plus IQR/std) and monthly anomalies (`obs - 7yr_calendar_month_mean`), retaining `ndvi_valid_acq_count_mean` and `NDVI_valid_fraction` in every output row.
   - Compute 7-year seasonal baselines (`DJF` baseline from complete `DJF 2020–2025` only, matching Decision 013; `MAM`, `JJAS`, `ON` from `2019–2025`) and seasonal anomalies for all 4 indices.
2. **Step 2.2 — Observation-Sampling & Quality-Context Audit:**
   - Flag/annotate low-sampling months (e.g., `ndvi_valid_acq_count_mean < 2.0` or `NDVI_valid_fraction < 0.80`, notably `2020-07` and `2021-06`/`2022-06`) on all monthly anomaly tables and figures without silently dropping or fabricating data.
3. **Step 2.3 — Interannual Stratum & Index Synthesis:**
   - Compare `cropland` phenology (`NDVI`, `MNDWI`), `water_wetland` inundation/turbidity-proxy dynamics (`MNDWI`, `NDWI`, `NDTI`), and `tree_cover` stability across dry (`2021`) vs. wet (`2025`) years.
4. **Step 2.4 — Optional Targeted Spatial Maps (Separate Small GEE Export):**
   - If spatial maps are needed for the final report, generate 1–2 lightweight GEE visual composites (e.g., `2021` vs. `2025` `JJAS` `MNDWI`/`NDVI` over Nagaon) strictly for visualization, without altering production tables.

---

## 5. Data-Quality Concerns and Scientific Limitations

1. **Pixel-wise temporal medians & monsoon sampling asymmetry:** Monthly monsoon medians (Jun–Aug) rely on far fewer valid observations per pixel (median `2.3–2.5` looks vs. `6.5–8.2` in dry months) and can be dominated by 1–2 clear dates; `2020-07` has `NDVI_valid_fraction = 0.338` in `water_wetland`.
2. **Cloud-missingness vs. surface change:** Reduced valid fractions or missing pixels under cloud cover must never be interpreted as land-cover or hydrological change.
3. **Static WorldCover 2021 mask:** Applied uniformly across 2019–2025; does not capture river-channel migration, seasonal water-edge shifts, or crop-type rotation (Class 40 mixes paddy and non-paddy crops).
4. **`DJF 2019` partial season:** Covers `Jan–Feb 2019` only (`22` valid acquisitions vs. `32–36` in `2020–2025`); must not be included in the `DJF` multi-year baseline calculation.
5. **`NDTI` proxy limitation:** `(B4-B3)/(B4+B3)` is a relative spectral turbidity proxy, not calibrated suspended sediment concentration.
6. **Exploratory strata:** `built_up` (`44,427` px) and `other` (`283,782` px) must remain excluded from primary scientific claims.
7. **Short 7-year baseline:** `2019–2025` anomalies measure departures relative to a 7-year record, not 30-year normals.

---

## 6. Proposed Figures and Tables for Final Report

### Proposed Stage 2 Tables (`outputs/tables/`)
1. `sentinel2_monthly_anomalies_2019_2025.csv` (`252` rows: `84` months × `3` core strata, retaining `*_median`, `*_clim_2019_2025`, `*_anom_2019_2025`, `ndvi_valid_acq_count_mean`, `NDVI_valid_fraction`).
2. `sentinel2_seasonal_anomalies_2019_2025.csv` (`84` rows: `28` seasons × `3` core strata, with `is_complete_season` and `DJF 2019` excluded from `DJF` baseline).

### Proposed Stage 2 Figures (`outputs/figures/`, 300 DPI)
1. `sentinel2_seasonal_cycles_2019_2025.png`: 4-panel (`NDVI`, `NDWI`, `MNDWI`, `NDTI`) 7-year monthly climatology (mean + IQR) by core stratum, with mean valid acquisition count overlay/subplot.
2. `sentinel2_interannual_seasonal_anomalies_2019_2025.png`: Multi-panel seasonal (`DJF`, `MAM`, `JJAS`, `ON`) interannual anomalies (`2019–2025`) for `cropland` (`NDVI`, `MNDWI`) and `water_wetland` (`MNDWI`, `NDTI`), with `DJF 2019` marked partial.
3. `sentinel2_sampling_coverage_qc_2019_2025.png`: 2019–2025 monthly valid observation frequency and `NDVI_valid_fraction` heatmap/time series across core strata, explicitly highlighting monsoon sampling bottlenecks (e.g., `2020-07`).
4. *(Optional spatial figure)* `sentinel2_spatial_contrast_2021_vs_2025_jjas.png`: Spatial `MNDWI` and `NDVI` comparison between dry `JJAS 2021` and wet `JJAS 2025`.
