# Satellite Earth Observation and Hydroclimatic Data Analysis

**Study Area:** Present-day Nagaon District, Central Brahmaputra Valley, Assam, India (Post-Bifurcation Extent, 2,591.55 km²)  
**Observation Period:** January 2019 – December 2025  
**Hydroclimatic Climatological Reference:** 1991–2020 (WMO 30-Year Baseline)  
**Platform:** Google Earth Engine (GEE) Python API & Python Geospatial Stack  

---

## 1. Research Overview

This repository hosts an Earth Observation (EO) and hydroclimatic data analysis framework designed to investigate seasonal and interannual couplings between hydrological forcing, vegetation dynamics, and microwave radar backscatter in the flood-prone subtropical plains of the Brahmaputra Valley.

### Central Research Question:
*How do seasonal and interannual variations in precipitation and soil-water conditions relate to vegetation dynamics and radar backscatter across agricultural and non-agricultural landscapes in Nagaon District?*

---

## 2. Satellite & Hydroclimatic Data Sources

| Sensor / Dataset | Asset ID | Native Spatial Res. | Key Variables & Bands | Role in Research |
| :--- | :--- | :---: | :--- | :--- |
| **Sentinel-2 L2A (Harmonized)** | `COPERNICUS/S2_SR_HARMONIZED` | 10 m / 20 m | $B2, B3, B4, B8, B11, SCL$ | Surface reflectance, vegetation vigor (NDVI), water dynamics (NDWI) |
| **Cloud Score+ (S2 Harmonized)** | `GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED` | 10 m / 20 m | `cs`, `cs_cdf` (clear-sky probability) | Deep-learning optical QA filtering and cloud/shadow masking |
| **Sentinel-1 C-Band SAR GRD** | `COPERNICUS/S1_GRD` | 10 m pixel spacing | Dual-pol $VV, VH$, incident angle | All-weather surface roughness, soil moisture proxy, inundation |
| **ERA5-Land Monthly Reanalysis** | `ECMWF/ERA5_LAND/MONTHLY_AGGR` | 0.1° (~9 km) | 4-layer soil water ($0\text{--}289\text{ cm}$), $T_{2m}$, $ET$ | Root-zone soil moisture and surface energy budget |
| **CHIRPS Daily Precipitation** | `UCSB-CHG/CHIRPS/DAILY` | 0.05° (~5.5 km) | Daily rainfall ($mm/\text{day}$) | 30-year climatology baseline and daily precipitation anomalies |
| **ESA WorldCover 10m (2020)** | `ESA/WorldCover/v100/2020` | 10 m | Discrete land cover classes | Agricultural (Cropland) vs. Non-Agricultural stratification |

---

## 3. Repository Structure

```text
satellite-earth-observation/
├── data/
│   ├── boundaries/                      # Cadastral & GIS administrative polygons
│   │   ├── nagaon_district.geojson      # Verified post-bifurcation Nagaon polygon (2,591.55 km²)
│   │   └── README.md                    # Detailed Census 2011 Table A-1 cadastral reconciliation
│   └── processed/                       # Integrated time-series tables (CSV/Parquet)
├── docs/                                # Detailed technical reports & feasibility audits
│   └── phase1_data_feasibility_report.md# Live GEE empirical feasibility and revisit audit
├── outputs/
│   ├── figures/                         # High-resolution (300 DPI) publication diagnostics
│   │   ├── study_area_nagaon.png
│   │   ├── phase1_dataset_feasibility.png
│   │   ├── sentinel1_backscatter_qc.png
│   │   ├── sentinel1_stratified_hydroclimate_qc.png
│   │   ├── sentinel1_seasonal_anomalies.png
│   │   ├── sentinel2_cloud_masking_comparison.png
│   │   └── sentinel2_mask_verification_diagnostics.png
│   └── tables/                          # Summary statistics and audit CSV exports
│       ├── sentinel1_raw_acquisitions.csv
│       ├── sentinel1_temporal_gaps.csv
│       ├── sentinel1_yearly_counts.csv
│       ├── sentinel1_backscatter_timeseries.csv
│       ├── sentinel1_noise_pixel_audit.csv
│       ├── sentinel1_stratified_timeseries.csv
│       ├── sentinel1_seasonal_anomalies.csv
│       ├── climatology_model_comparison.csv
│       ├── builtup_overlap_audit.csv
│       ├── exact_linear_consistency_benchmark.csv
│       ├── worldcover_raw_classes_10m.csv
│       ├── landscape_strata_summary.csv
│       ├── chirps_daily_rainfall_2019_2025.csv
│       ├── era5_land_daily_soil_water_2019_2025.csv
│       ├── sentinel1_hydroclimate_matchup.csv
│       ├── sentinel2_raw_scenes.csv
│       ├── sentinel2_monthly_cloud_profile.csv
│       ├── sentinel2_yearly_summary.csv
│       ├── precipitation_annual_cycle.csv
│       ├── sentinel2_cloud_masking_comparison.csv
│       └── sentinel2_distinct_vs_granule_counts.csv
├── src/                                 # Modular Python source packages
│   ├── preprocessing/                   # GEE feasibility and spatial query engines
│   │   ├── audit_data_feasibility.py
│   │   └── extract_landscape_masks.py   # ESA WorldCover 2020 20m pure strata extraction
│   ├── sentinel1/                       # Sentinel-1 SAR extraction, QA & validation
│   │   ├── 01_process_sar_collection.py # Full linear-domain extraction engine
│   │   ├── 02_audit_noise_floor.py      # Multi-temporal noise floor (< -35 dB) audit
│   │   ├── 03_stratified_timeseries.py  # Stratified backscatter extraction (5 strata)
│   │   ├── audit_builtup_and_exact_consistency.py # T143 built-up overlap audit & exact benchmark
│   │   ├── plot_s1_qc.py                # 300 DPI backscatter & climatology visualizer
│   │   ├── validate_s1_timeseries.py    # 6-point district-level validation suite
│   │   └── validate_stratified_timeseries.py # 5-point stratified SAR validation suite
│   ├── hydroclimate/                    # CHIRPS rainfall & ERA5-Land soil moisture
│   │   └── extract_hydroclimate_timeseries.py # Daily rainfall, soil water & S1 matchup
│   ├── sentinel2/                       # Sentinel-2 processing, QA, and validation
│   │   ├── 01_inspect_collection.py     # Collection inspection and metadata parsing
│   │   ├── 02_cloud_masking.py          # SCL vs. Cloud Score+ masking & compositing
│   │   └── verify_cloud_masking.py      # Distinct overpasses & spatial disagreement audit
│   ├── analysis/                        # Time-series analysis, lag modeling & synthesis
│   │   └── 01_seasonal_anomalies.py     # Climatology and seasonal anomalies extraction
│   └── visualization/                   # Publication-grade geospatial and hydrograph plots
│       ├── plot_study_area.py           # District boundary cartographic visualizer
│       └── plot_stratified_hydroclimate_qc.py # 300 DPI stratified SAR & rainfall visualizer
├── .gitignore                           # Strict exclusion of virtualenv, credentials, raw rasters
├── LICENSE                              # MIT License
├── requirements.txt                     # Pinned reproducible scientific dependencies
└── README.md
```

---

## 4. Environment Setup & Earth Engine Authentication

### 4.1 Clone Repository and Create Virtual Environment
```bash
git clone https://github.com/<your-username>/nagaon-eo-hydroclimate.git
cd nagaon-eo-hydroclimate

# Create an isolated virtual environment
python -m venv .venv

# Activate the virtual environment
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

# Install pinned dependencies
pip install -r requirements.txt
```

### 4.2 Authenticate Google Earth Engine
1. Register a non-commercial Google Cloud Project on the [Google Earth Engine Sign-Up Portal](https://earthengine.google.com/).
2. Authenticate the CLI using your registered Google account:
   ```bash
   earthengine authenticate
   ```
3. Set your default Google Cloud Project ID:
   ```bash
   earthengine set_project <your-project-id>
   ```
4. All Python scripts dynamically detect project root via `pathlib.Path(__file__).resolve().parents[2]` and run identically from PowerShell, Bash, or inside PyCharm regardless of IDE working directory configurations.

---

## 5. Project Status & Verified Accomplishments

To maintain scientific integrity, this section explicitly delineates completed milestones from ongoing and planned stages:

### A. Completed Components:
* **Study Area Boundary Cadastral Reconciliation:**  
  Reconciled published area discrepancies between Government of Assam portals (2,287 km² profile vs. 2,608.79 km² agricultural statistics) by auditing Census of India 2011 Primary Census Abstract (Table A-1). Established the verified 2,591.55 km² study area polygon incorporating the 7 constituent revenue circles and active Brahmaputra river thalweg dynamics.
* **Empirical Multi-Sensor Feasibility Audit (2019–2025):**  
  Queried live GEE collections across 3,188 Sentinel-2 granules, 629 Sentinel-1 dual-pol SAR scenes, 84 ERA5-Land monthly reanalyses, and 10,958 daily CHIRPS rainfall records. Characterized peak monsoon optical cloud occlusions (<2.6% clear scenes in June–July) and Sentinel-1 track geometry (systematic 12-day per-track revisit cadence; note that previously reported "5–7 day revisit" was an artifact of unstratified pooling of Tracks 41 & 143, which cannot be merged due to $10.9^\circ$ angular disparity).
* **Sentinel-2 Cloud Masking Benchmark (January 2020):**  
  Benchmarked rule-based Sen2Cor Scene Classification Layer (SCL) against deep-learning Google Cloud Score+ (`cs_cdf >= 0.60`). Proved that Cloud Score+ eliminates false-shadow masking over river channels and captures diffuse winter morning radiation haze.
* **MGRS Tile-Overlap & Overpass Audit:**  
  Identified and resolved a 10 km MGRS tile-overlap counting artifact, separating apparent granule looks (up to 20–22 looks) from physical satellite overpasses (2–10 looks across 12 dates in January 2020), and confirmed 100% spatial completeness at native 20 m sensor resolution.
* **Sentinel-1 SAR Multi-Temporal Backscatter Extraction (2019–2025):**  
  Processed all 629 dual-pol ($VV, VH$) Sentinel-1 IW scenes across 7 years stratified by orbital track group (`ASCENDING_41`, `ASCENDING_143`, `DESCENDING_77`). Applied linear power domain spatial averaging ($10^{\text{dB}/10}$) to eliminate Jensen's inequality decibel bias ($0.928\text{ dB}$ underestimation demonstrated). Quantified angular viewing geometry decay ($10.9^\circ$ incidence angle difference inducing a $1.78\text{ dB}$ offset in $\sigma^0_{\text{VV}}$ and $1.36\text{ dB}$ in $\sigma^0_{\text{VH}}$ between Tracks 41 and 143). Classified track footprint properties (`MAIN_SWATH` vs. `PARTIAL_EAST`), audited noise floor dynamics ($< -35\text{ dB}$), and produced publication-grade 300 DPI multi-temporal QC diagnostics.
  *Note on `valid_fraction`:* In `sentinel1_backscatter_timeseries.csv`, coverage is explicitly documented under two metrics:
  - `valid_fraction_grid`: Valid pixels divided by the unprojected 20 m raster grid cells within the bounding polygon ($7,277,874$ cells, nominal $\approx 2,911.15\text{ km}^2$ if multiplied by $400\text{ m}^2$). On this grid scale, the medians are **83.14%** (T41), **89.39%** (T77), and **49.25%** (T143).
  - `valid_fraction_true`: Valid pixel area (computed via `ee.Image.pixelArea()`) divided by the true geodesic district area ($2,596.32\text{ km}^2$). On this true physical scale, the medians are **92.65%** for Track 41 ($2,400.8\text{ km}^2$), **99.62%** for Track 77 ($2,581.7\text{ km}^2$), and **54.88%** for Track 143 ($1,422.3\text{ km}^2$).
  - *Correction:* Previously reported values of 99.98% (T41/T77) and 52.92% (T143) were artifacts of using Track 77's own valid-pixel envelope or internal valid masks as the denominator instead of the verified district polygon.
* **Landscape Zonal Stratification (ESA WorldCover 2020 v100):**  
  Extracted native 10 m land cover over Nagaon using exact geodesic `pixelArea()` integration: Cropland ($1,442.43\text{ km}^2$, 55.66%), Tree Cover ($862.53\text{ km}^2$, 33.28%), Bare/sparse ($101.18\text{ km}^2$, 3.90%), Grassland ($73.28\text{ km}^2$, 2.83%), Water bodies ($53.09\text{ km}^2$, 2.05%), Built-up ($32.95\text{ km}^2$, 1.27%), Wetland ($21.16\text{ km}^2$, 0.82%), Shrubland ($4.93\text{ km}^2$, 0.19%), totaling $2,591.54\text{ km}^2$.
  Constructed 20 m pure strata masks aligned to Sentinel-1 GRD resolution requiring $\ge 80\%$ pure subpixels per 20 m cell. Retained 87.03% of district area ($2,255.33\text{ km}^2$, 6,318,454 pure cells) while filtering out 12.97% mixed boundary pixels ($336.21\text{ km}^2$, 959,420 cells).
  Pure strata areas: Cropland ($1,317.85\text{ km}^2$, 50.85%), Tree Cover ($754.22\text{ km}^2$, 29.10%), Water/Wetland ($66.13\text{ km}^2$, 2.55%), Built-up ($15.86\text{ km}^2$, 0.61%), and Other ($101.27\text{ km}^2$, 3.91%).
  Explicitly documented that Class 40 represents generalized cropland (both wet paddy and non-paddy crops) and constitutes a static single-epoch snapshot (2020) of a dynamic fluvial floodplain. Flagged `built_up` and `other` as exploratory (`is_exploratory = True`) due to extreme angular sensitivity and class heterogeneity, and excluded them from core anomaly analysis and figures.
* **Stratified SAR Backscatter Time Series & Exact Linear Consistency:**  
  Extracted linear power mean backscatter ($\sigma^0_{\mathrm{VV}}$, $\sigma^0_{\mathrm{VH}}$, and cross-polarization ratio) across all 5 pure landscape strata for all 615 usable Sentinel-1 scenes (3,075 stratum observations). Validated mathematical linear consistency against whole-district means (mean absolute difference $0.12\text{ dB}$ for VV, $0.06\text{ dB}$ for VH). Verified exact numerical consistency by reducing all 5 pure strata combined in a single reduction versus the pixel-weighted combination of separate strata across 10 benchmark scenes: exactly **0 pixel difference** (0.00%) and maximum backscatter difference $< 0.0034\text{ dB}$ in $\sigma^0_{\mathrm{VH}}$ and $< 0.0023\text{ dB}$ in $\sigma^0_{\mathrm{VV}}$ (resolving a prior 1.4% script discrepancy caused by an intermediate reprojection step).
* **Built-up Stratum & Overlapping Footprint Audit:**  
  Audited Track 143 built-up backscatter (24,291 pixels, mean $\sigma^0_{\mathrm{VV}} \approx -0.95\text{ dB}$, $\sigma^0_{\mathrm{VH}} \approx -9.76\text{ dB}$) against Tracks 41 and 77 within the identical overlapping eastern footprint ($\approx 25,000$ pixels). In this identical overlapping zone, Tracks 41 and 77 yield $\sigma^0_{\mathrm{VV}} = -5.80\text{ dB}$ and $-4.33\text{ dB}$ respectively (within $\approx 0.28\text{ dB}$ of their whole-district means). This supports the **hypothesis** that the $+4.8\text{ dB}$ elevation in Track 143 is primarily driven by viewing geometry: Track 143 observes at a shallower near-range incidence angle closer to nadir ($\theta \approx 31.1^\circ$ vs. $43.2^\circ$ for Track 41, a $12.1^\circ$ angular disparity), which strongly amplifies dihedral corner reflections from vertical walls and structures, rather than genuine differences in urban density.
* **Hydroclimatic Time Series & SAR Matchup (2019–2025):**  
  Extracted 2,574 daily CHIRPS rainfall records (same-day, 3-day, 7-day, 12-day antecedent accumulation) and 2,557 daily ERA5-Land volumetric soil water records (layer 1: $0\text{--}7\text{ cm}$, layer 2: $7\text{--}28\text{ cm}$). Built the 615-row exact hydroclimatic matchup dataset for all usable S1 acquisitions without missing values. Documented that ERA5-Land is a model reanalysis (~9 km resolution, ~30–35 grid cells covering Nagaon's 2,591.55 km² area), and noted CHIRPS product finality (final calibrated gauge-blend vs. near-real-time updates).
* **Multi-Temporal Stratified QC Visualization:**  
  Produced publication-quality diagnostics (`outputs/figures/sentinel1_stratified_hydroclimate_qc.png`, 300 DPI) displaying stratified SAR trajectories per track group across the core strata (Cropland, Tree Cover, Water/Wetland) alongside daily rainfall, with exploratory strata removed.
* **Harmonic Seasonal Climatology & Anomaly Analysis (Task 1.3):**  
  Implemented harmonic regression climatology (annual + semiannual cycles, $\omega_1 = 2\pi/365.25$, $\omega_2 = 4\pi/365.25$) on day-of-year across 1,845 core stratum observations ($615 \times 3$) and 12-day antecedent rainfall. Anomaly defined as the regression residual ($\Delta\sigma^0 = \sigma^0 - \hat{\sigma}^0_{\mathrm{harm}}$).
  *Comparison with Discrete Monthly Mean:* Evaluated in [climatology_model_comparison.csv](outputs/tables/climatology_model_comparison.csv). While discrete monthly averaging forces calendar-month mean residuals to zero by definition (at the expense of unphysical step discontinuities across month boundaries), the harmonic model preserves temporal continuity across day-of-year. For Tree Cover, the harmonic model achieves lower or identical residual standard deviation ($\sigma_{\mathrm{res}} \approx 0.16\text{--}0.23\text{ dB}$). For Cropland and Water/Wetland, smooth harmonic curves leave month-to-month mean residual biases of $0.35\text{--}0.52\text{ dB}$, reflecting steep, non-sinusoidal transitions during monsoon onset and flood recession.
  Produced [sentinel1_seasonal_anomalies.csv](outputs/tables/sentinel1_seasonal_anomalies.csv) and publication diagnostic figure [sentinel1_seasonal_anomalies.png](outputs/figures/sentinel1_seasonal_anomalies.png) (300 DPI) displaying harmonic anomaly trajectories against zero baselines without temporal smoothing.
* **Empirical Revisit Continuity (Rebutting the "24-Day Post-2021" Assumption):**  
  Empirical revisit-gap histograms per track and year confirm that Sentinel-1A maintained its regular **12-day nominal repeat cadence** continuously across all years 2019–2025. Over Nagaon, Sentinel-1B was rarely scheduled over these tracks in 2019–2021; thus, the December 2021 loss of Sentinel-1B did *not* cause revisit intervals to drop to 24 days. Across 2022–2025, over 95% of revisit gaps remained exactly 12 days for all three tracks (with only 1–2 isolated 24-day gaps per year resulting from missed acquisitions).

### B. In Progress / Planned Components (Not Yet Implemented):
* **Sentinel-2 Multi-Year Index Time Series (Task 2):** Full-period (2019–2025) NDVI, NDWI, and MNDWI computation with seasonal median compositing (JJAS) during cloud-occluded monsoon periods.
* **Multi-Sensor Integration & Lag Modeling (Task 3):** Harmonizing time series into a unified monthly master dataset, evaluating lagged cross-correlations, and analyzing hydroclimatic extremes (2020 and 2022).

---

## 6. License & Citation

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.
