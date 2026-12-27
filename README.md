# Multi-Sensor Earth Observation and Hydroclimatic Analysis of Floodplain Dynamics in Nagaon District, Assam, India (2019–2025)

**Study Area:** Post-Bifurcation Nagaon District, Central Brahmaputra Valley, Assam, India (`2,591.55 km²`)  
**Observation Period:** January 2019 – December 2025  
**Climatic Reference:** 2019–2025 Short-Period Baseline & 1991–2020 CHIRPS Climatology (`2,010.31 mm/yr`)  
**Platform:** Google Earth Engine (GEE) Python API & Local Reproducible Python Analytics Stack  

---

## 1. Project Overview

This repository contains the complete, reproducible codebase, validated datasets, statistical robustness checks, methodological decision log (`docs/decisions.md`), and publication-ready figures for a **7-year (2019–2025) multi-sensor study of seasonal and interannual floodplain dynamics** in Nagaon District, Assam.

The project integrates **Sentinel-1 C-band SAR** (`629` scenes; `615` analysis-ready across three separated orbit tracks), **Sentinel-2 optical surface reflectance** (`3,188` granules grouped into `1,044` physical acquisitions), **CHIRPS daily precipitation**, and **ERA5-Land modeled volumetric soil water**, stratified across **ESA WorldCover v100 (2020)** landscape classes on a shared `EPSG:4326` nominal `20 m` grid. All analytical stages—including autocorrelation-adjusted significance testing ($N_{\text{eff}}$ and 5,000-replicate circular-block bootstraps) and alignment with independent documentary flood records (`2020`, `2022`, `2025`)—are complete.

> **Scientific Scope:** This is a **seasonal floodplain-dynamics study** using de-seasonalized proxy anomalies ($\sigma^0$, `NDVI`, `NDWI`, `MNDWI`, `NDTI`), **not** a pixel-level flood-extent mapping or direct soil-moisture retrieval study.

---

## 2. Research Objectives and Questions

**Central Research Question:**  
*How do seasonal and interannual surface-water and vegetation conditions across Nagaon's core floodplain strata (`cropland`, `tree_cover`, `water_wetland`) vary during 2019–2025, and how robustly do these satellite responses co-vary with district rainfall, antecedent wetting, and modeled soil-water anomalies after accounting for temporal autocorrelation, orbit geometry, and monsoon cloud-sampling bias?*

**Objectives:**
1. Characterize 2019–2025 monthly, seasonal (`DJF`, `MAM`, `JJAS`, `ON`), and annual hydroclimatic variability (CHIRPS, ERA5-Land) against `2019–2025` and `1991–2020` CHIRPS baselines.
2. Quantify multi-year seasonal cycles and interannual anomalies of Sentinel-2 spectral indices and track-separated Sentinel-1 backscatter ($\sigma^0_{\text{VV}}$, $\sigma^0_{\text{VH}}$, $\text{VH}/\text{VV}$) across `ESA WorldCover v100 (2020)` strata.
3. Evaluate de-seasonalized multi-sensor relationships using Spearman $\rho$, Benjamini–Hochberg FDR, Bretherton et al. (1999) effective sample size ($N_{\text{eff}}$), circular-block bootstrap confidence intervals ($B = 5{,}000$), and Sentinel-2 cloud-coverage sensitivity checks.
4. Contextualize anomalous monsoon and post-monsoon periods (`2020`, `2022`, `2025`) against independent documentary flood records.

---

## 3. Study Area

![Study Area Map of Nagaon District](outputs/figures/study_area_nagaon.png)

Present-day Nagaon District (`2,591.55 km²`, excluding Hojai District bifurcated in 2015) lies on the southern floodplain of the Brahmaputra River and its Kopili–Kolong tributary system in central Assam. The verified boundary ([nagaon_district.geojson](data/boundaries/nagaon_district.geojson)) was reconciled against Census of India 2011 Primary Census Abstract (Table A-1) records.

---

## 4. Datasets and Sources

| Dataset | GEE Asset ID | Native Resolution | Variables / Bands Used | Coverage (2019–2025) |
|---|---|---|---|---|
| **Sentinel-1 GRD** | `COPERNICUS/S1_GRD` | 10 m spacing (analyzed at 20 m) | `VV`, `VH` ($\sigma^0$ dB), `angle` | `629` IW dual-pol scenes (`425` ASC, `204` DESC); `615` `use_for_analysis` |
| **Sentinel-2 L2A (Harmonized)** | `COPERNICUS/S2_SR_HARMONIZED` | 10 m / 20 m | `B2`, `B3`, `B4`, `B8`, `B11`, `SCL` | `3,188` granules $\to$ `1,044` physical acquisitions |
| **Cloud Score+ (S2)** | `GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED` | 10 m / 20 m | `cs_cdf` (`>= 0.60`) | `3,180 / 3,188` matched (`8` SCL fallback granules) |
| **CHIRPS Daily** | `UCSB-CHG/CHIRPS/DAILY` | 0.05° (~5.5 km) | `precipitation` (`mm/day`) | `2,574` days (`2018-12-15` to `2025-12-31`) + `1991–2020` clim |
| **ERA5-Land Daily** | `ECMWF/ERA5_LAND/DAILY_AGGR` | 0.1° (~9 km, ~30–35 cells) | `volumetric_soil_water_layer_1` (`0–7 cm`), `layer_2` (`7–28 cm`) | `2,557` days (`2019-01-01` to `2025-12-31`) |
| **ESA WorldCover (2020)** | `ESA/WorldCover/v100` | 10 m (aggregated to 20 m $\ge 80\%$) | `Map` (5 landscape strata) | Single-epoch `2020` baseline |

---

## 5. Methodology and Processing Workflow

All methodological decisions are documented chronologically in [docs/decisions.md](docs/decisions.md) (Decisions `001`–`023`).

### 5.1 Sentinel-1 SAR Processing (`src/sentinel1/`)
- Uses `COPERNICUS/S1_GRD` (already orbit-corrected, border/thermal-noise removed, $\sigma^0$ calibrated, and terrain-corrected in GEE; preprocessing is not duplicated).
- Keeps all three orbit tracks strictly separate: `ASCENDING_41` ($\theta \approx 42.93^\circ$, `MAIN_SWATH`, `213` scenes), `DESCENDING_77` ($\theta \approx 37.22^\circ$, `MAIN_SWATH`, `191` scenes, missing `2019-06`, `2020-06`, `2024-07`), and `ASCENDING_143` ($\theta \approx 32.00^\circ$, `PARTIAL_EAST`, `211` scenes, `~54.9%` district coverage).
- Applies a joint noise-floor mask (`-35 dB < VV, VH < +20 dB`), averages in **linear power** ($10^{\text{dB}/10}$) spatially and temporally before reconverting to dB, and derives $\text{VH}/\text{VV}$ from linear means.

### 5.2 Sentinel-2 Preprocessing, Cloud Masking & Spectral Indices (`src/sentinel2/`)
- Groups `3,188` granules into `1,044` unique physical acquisitions via `(SPACECRAFT_NAME, id_part0)` to eliminate MGRS tile-overlap double-counting.
- Masks individual granules prior to `median()` overlap combination using Cloud Score+ (`cs_cdf >= 0.60`) for `3,180` matched granules and `SCL` fallback for `8` unmatched granules (never treating missing CS+ as clear).
- Applies masks before bilinear resampling onto the shared `EPSG:4326` `20 m` grid (`tileScale`-harmonized denominators).
- Computes four dimensionless normalized-difference indices per physical acquisition before forming `84` monthly and `28` seasonal (`DJF`, `MAM`, `JJAS`, `ON`) pixel-wise temporal medians:
  - `NDVI = (B8 - B4) / (B8 + B4)`
  - `NDWI = (B3 - B8) / (B3 + B8)` (McFeeters)
  - `MNDWI = (B3 - B11) / (B3 + B11)` (Xu)
  - `NDTI = (B4 - B3) / (B4 + B3)` (relative turbidity-related proxy, not calibrated suspended sediment)

### 5.3 Land-Cover Stratification (`src/preprocessing/extract_landscape_masks.py`)
- Aggregates 10 m `ESA WorldCover v100 (2020)` to the shared `20 m` grid (`~356.94 m²` cell area near Nagaon), retaining cells with $\ge 80\%$ class purity (`2,255.33 km²`, `87.03%` of district):
  - **Core strata:** `cropland` (`1,317.85 km²`, `50.85%`), `tree_cover` (`754.22 km²`, `29.10%`), `water_wetland` (`66.13 km²`, `2.55%`).
  - **Exploratory strata (excluded from primary conclusions):** `built_up` (`15.86 km²`, `0.61%`), `other` (`101.27 km²`, `3.91%`).

### 5.4 Hydroclimatic & Multi-Sensor Statistical Analysis (`src/hydroclimate/`, `src/analysis/`)
- Aggregates daily CHIRPS and ERA5-Land (`swvl1`, `swvl2`) to monthly (`84`), seasonal (`28`, with `DJF 2019` flagged partial `Jan–Feb 2019` only and excluded from the `DJF` baseline), and annual (`7`) series.
- Computes de-seasonalized Spearman ($\rho$) and Pearson ($r$) correlations across Radar–Optical, Radar–Soil Water, and Radar–Rainfall families (`06_multisensor_relationships.py`), followed by **Stage 7** autocorrelation controls (`10_autocorrelation_robustness.py`): Bretherton et al. (1999) $N_{\text{eff}}$ + Benjamini–Hochberg FDR and paired circular-block bootstrap ($B = 5{,}000$, $L \in \{3, 6, 12\}$ months, `SEED = 20261213`).

---

## 6. Major Quantitative Findings

1. **Hydroclimatic Contrast (`2019–2025`):** Mean annual CHIRPS rainfall was `1,840.21 mm/yr` (below the `1991–2020` climatology of `2,010.31 mm/yr`). Six of seven years (`2019–2024`) had negative `JJAS` departures (`-140.49` to `-283.31 mm`), with **`2021`** as the driest year (`1,530.24 mm`; lowest `swvl1 = 0.3849 m³/m³`) and **`2025`** as the wettest (`2,343.43 mm`; `JJAS 2025 = 1,504.24 mm`).
2. **Autocorrelation-Robust Radar–Optical Coupling in `water_wetland`:** Across all three tracks ($n_{\text{nom}} = 81\text{–}84$, $N_{\text{eff}} = 36.5\text{–}46.6$), de-seasonalized S1 `VV`/`VH` anomalies correlate positively with S2 `NDVI` ($\rho = +0.450\text{ to }+0.696$) and negatively with `MNDWI` ($\rho = -0.350\text{ to }-0.631$; `11/12` `Robust`, `1/12` `Partially robust`, all $q_{\text{FDR,adj}} \le 0.0210$), persisting under high-coverage S2 filtering (`n = 71–74`).
3. **Soil-Water & Antecedent Wetting in `cropland` and `tree_cover`:** Monthly S1 anomalies correlate positively with ERA5-Land `swvl1`/`swvl2` anomalies across `tree_cover` (`12/12` `Robust`, $N_{\text{eff}} = 69.3\text{–}80.1$, $q_{\text{FDR,adj}} \le 0.0037$) and `MAIN_SWATH` `cropland` ($\rho = +0.298\text{ to }+0.391$), whereas `ASCENDING_143` `cropland` `VH`–`swvl2` (`Weak`, $q = 0.0708$) and monthly-aggregated `cropland` 12-day antecedent rainfall (`Weak`) do not survive autocorrelation adjustment (scene-level 12-day antecedent rainfall $\rho = +0.208\text{ to }+0.320$ remains exploratory).
4. **Distinct Stratum Seasonal Cycles:** `cropland` peaks in post-monsoon `ON` (`NDVI = 0.589`, S1 `VH/VV = -6.11` to `-6.50 dB`), while `water_wetland` peaks in `JJAS` (`MNDWI = +0.353` vs. `-0.216` in `DJF`).
5. **Documentary Flood Alignment (`2020`, `2022`) vs. `2025 JJAS` Divergence:** Nagaon DDMP 2022 gauge peaks (`18 May` Kampur `62.17 m`; `18 June` Kampur `62.20 m` / Raha `61.24 m`) and *Sentinel Assam* (`28 Sep 2020`, Raha) align within 0–10 days of sharp `MAIN_SWATH` S1 negative anomalies (`-2.08` to `-4.09 dB`). Conversely, wet `2025 JJAS` (`+352.74 mm`) exhibits positive `water_wetland` `VH` (`+0.94` to `+1.28 dB`) and negative `MNDWI` (`-0.115`), highlighting vegetation/channel dynamics under a static 2020 land-cover mask.

---

## 7. Visual Results

| Annual Hydroclimate Variability | Sentinel-2 Monthly Seasonal Cycles |
| :---: | :---: |
| ![Annual Hydroclimate](outputs/figures/hydroclimate_annual_variability_2019_2025.png) | ![S2 Monthly Cycles](outputs/figures/sentinel2_monthly_seasonal_cycles_2019_2025.png) |

| Sentinel-1 Monthly Seasonal Cycles | Multisensor Correlation Heatmaps |
| :---: | :---: |
| ![S1 Monthly Cycles](outputs/figures/sentinel1_monthly_seasonal_cycles_2019_2025.png) | ![Correlation Heatmaps](outputs/figures/multisensor_correlation_heatmaps_2019_2025.png) |

| Stage 7 Autocorrelation Robustness | Stage 5B Candidate Timelines (2020–2025) |
| :---: | :---: |
| ![Autocorrelation Robustness](outputs/figures/autocorrelation_robustness_comparison.png) | ![Candidate Timelines](outputs/figures/floodplain_candidate_timeseries_2020_2025.png) |

---

## 8. Repository Structure

```text
nagaon-eo-hydroclimate/
├── data/
│   ├── boundaries/                      # Verified post-bifurcation polygon (nagaon_district.geojson)
│   └── processed/                       # Local checkpoint directory (gitignored)
├── docs/                                # Methodological decisions, QC reports, synthesis & manuscript prep
│   ├── decisions.md                     # Decisions 001–023
│   ├── final_scientific_synthesis.md    # Stage 6/8 scientific synthesis
│   ├── publication_readiness_audit.md   # Gap & readiness audit
│   ├── manuscript_outline.md            # Target paper structure
│   ├── manuscript_evidence_map.md       # Numerical traceability map
│   ├── manuscript_figure_table_plan.md  # Compact 7-figure / 5-table plan
│   ├── flood_event_evidence_register.md # Independent documentary flood records (2020, 2022, 2025)
│   └── *_qc_report.md / *_inventory.md  # Stage 1–7 inventories and QC reports
├── outputs/
│   ├── figures/                         # 300 DPI publication-quality PNG figures
│   └── tables/                          # Validated extraction, anomaly, correlation & synthesis CSVs
├── src/
│   ├── preprocessing/                   # Feasibility audit & ESA WorldCover v100 20 m strata masks
│   ├── sentinel1/                       # S1 collection processing, noise audit, stratification & QC
│   ├── sentinel2/                       # S2 inspection, CS+ benchmark, 2019–2025 pipeline & validator
│   ├── hydroclimate/                    # Daily CHIRPS & ERA5-Land extraction + S1 matchup
│   ├── analysis/                        # Stages 1–7 local Python scripts (01_.. to 10_..)
│   └── visualization/                   # Study-area & stratified QC figures
├── .gitignore
├── LICENSE                              # MIT License
├── requirements.txt                     # Pinned Python dependencies
└── README.md
```

---

## 9. Installation and Reproducibility

### 9.1 Environment Setup
```bash
git clone https://github.com/moni-geophysics/nagaon-eo-hydroclimate.git
cd nagaon-eo-hydroclimate
python -m venv .venv
# Windows (PowerShell): .\.venv\Scripts\Activate.ps1
# Linux / macOS:        source .venv/bin/activate
pip install -r requirements.txt
```

### 9.2 Google Earth Engine Authentication (Only Needed to Re-Run GEE Extractions)
1. Register a noncommercial Google Cloud Project at [earthengine.google.com](https://earthengine.google.com/).
2. Run `earthengine authenticate` and `earthengine set_project <your-project-id>`.
3. All scripts resolve paths dynamically via `Path(__file__).resolve().parents[2]`.

### 9.3 Execution Sequence
- **Local-only analytical reproduction (no GEE credentials needed; uses committed `outputs/tables/`):**
  ```bash
  python src/analysis/01_seasonal_anomalies.py
  python src/analysis/02_hydroclimate_baseline.py
  python src/analysis/03_s2_seasonal_interannual.py
  python src/analysis/04_s1_temporal_seasonal.py
  python src/analysis/05_multisensor_integration.py
  python src/analysis/06_multisensor_relationships.py
  python src/analysis/07_floodplain_screening.py
  python src/analysis/08_candidate_period_investigation.py
  python src/analysis/09_flood_evidence_integration.py
  python src/analysis/10_autocorrelation_robustness.py
  ```
- **Full GEE extraction & validation (optional, requires GEE quota):**
  Run `src/preprocessing/extract_landscape_masks.py`, `src/sentinel1/01_process_sar_collection.py` & `03_stratified_timeseries.py`, `src/hydroclimate/extract_hydroclimate_timeseries.py`, and `src/sentinel2/04_extract_s2_indices_2019_2025.py` + `src/sentinel2/validate_s2_indices.py`.

---

## 10. Limitations and Future Research Directions

- **Static land-cover mask:** `ESA WorldCover v100 (2020)` is a single-epoch snapshot applied across 2019–2025 and cannot track river-channel migration or crop-type shifts (notably relevant to `2025 JJAS` divergence).
- **Coarse hydroclimate scale:** ERA5-Land (`~9 km`, ~30–35 cells) represents regional modeled soil hydrology, not parcel-level soil moisture.
- **Optical monsoon cloud gaps:** Summer months (`Jun–Aug`) have lower Sentinel-2 look counts (`2.3–2.5` median looks/pixel; `2020-07` `water_wetland` minimum `33.8%` valid coverage).
- **No pixel-level flood maps or in-situ validation:** Future work incorporating daily CWC river-gauge hydrographs and targeted SAR/optical inundation mapping over `2020` and `2022` would directly complement this seasonal dynamics baseline.

---

## 11. Data Citations & Acknowledgements

- **Sentinel-1 & Sentinel-2:** European Space Agency (ESA) Copernicus Programme, accessed via Google Earth Engine (`COPERNICUS/S1_GRD`, `COPERNICUS/S2_SR_HARMONIZED`).
- **Cloud Score+:** Google (`GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED`).
- **CHIRPS:** Funk et al. (2015), Climate Hazards Center InfraRed Precipitation with Station data (`UCSB-CHG/CHIRPS/DAILY`).
- **ERA5-Land:** Muñoz Sabater (2019), Copernicus Climate Change Service (`ECMWF/ERA5_LAND/DAILY_AGGR`).
- **ESA WorldCover:** Zanaga et al. (2021), ESA WorldCover 10 m 2020 v100 (`ESA/WorldCover/v100`).
- **Documentary Flood Records:** Nagaon District Disaster Management Plan (DDMP) 2022 (ASDMA), *Sentinel Assam* (28 Sep 2020), and Assam Economic Survey 2025–26.

## 12. License

Released under the **MIT License** — see [LICENSE](LICENSE). Satellite and reanalysis datasets remain subject to their respective provider licenses.
