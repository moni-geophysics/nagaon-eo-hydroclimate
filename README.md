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
  *Note on `valid_fraction`:* In `sentinel1_backscatter_timeseries.csv`, `valid_fraction` is defined as `valid_pixels / total_district_pixels`, where the denominator is $7,260,495$ pixels (from `ee.Image.constant(1)` at 20 m scale in EPSG:4326 unprojected space, corresponding to $\approx 2,904.20\text{ km}^2$). Against this raster denominator, the measured median coverage fractions are **83.13%** for Track 41, **89.20%** for Track 77 (capturing 100% of the true ellipsoidal $2,591.55\text{ km}^2$ boundary), and **49.25%** for Track 143 (which systematically covers only eastern Nagaon).
* **Landscape Zonal Stratification (ESA WorldCover 2020 v100):**  
  Extracted native 10 m land cover over Nagaon (55.66% Cropland, 33.29% Tree Cover, 1.27% Built-up, 2.87% Water/Wetland, 6.91% Other). Constructed 20 m pure strata masks aligned to Sentinel-1 GRD resolution requiring $\ge 80\%$ pure subpixels per 20 m cell. Retained 87.03% of district area ($2,527.38\text{ km}^2$, 6,318,454 pure cells) while filtering out 12.97% mixed boundary pixels ($376.82\text{ km}^2$). Explicitly documented that Class 40 represents generalized cropland (both wet paddy and non-paddy crops) and constitutes a static single-epoch snapshot (2020) of a dynamic fluvial floodplain. Flagged `built_up` and `other` as exploratory (`is_exploratory = True`) due to extreme angular sensitivity and class heterogeneity.
* **Stratified SAR Backscatter Time Series & Exact Linear Consistency:**  
  Extracted linear power mean backscatter ($\sigma^0_{\mathrm{VV}}$, $\sigma^0_{\mathrm{VH}}$, and cross-polarization ratio) across all 5 pure landscape strata for all 615 usable Sentinel-1 scenes (3,075 stratum observations). Validated mathematical linear consistency against whole-district means (mean absolute difference $0.12\text{ dB}$ for VV, $0.06\text{ dB}$ for VH). Verified exact numerical consistency by reducing all 5 pure strata combined ($\Omega_{\text{pure}}$) in a single reduction versus the pixel-weighted combination of separate strata across 10 benchmark scenes: maximum difference $< 0.027\text{ dB}$ in $\sigma^0_{\mathrm{VV}}$ and $< 0.016\text{ dB}$ in $\sigma^0_{\mathrm{VH}}$ (mean difference $\approx 0.01\text{ dB}$).
* **Built-up Stratum & Overlapping Footprint Audit:**  
  Audited Track 143 built-up backscatter (24,291 pixels, mean $\sigma^0_{\mathrm{VV}} \approx -0.95\text{ dB}$, $\sigma^0_{\mathrm{VH}} \approx -9.76\text{ dB}$) against Tracks 41 and 77 within the identical overlapping eastern footprint ($\approx 25,000$ pixels). Demonstrated that T41 and T77 over this exact same area yield $\sigma^0_{\mathrm{VV}} = -5.80\text{ dB}$ and $-4.33\text{ dB}$ respectively (within $\approx 0.28\text{ dB}$ of their whole-district means), confirming that the $+4.8\text{ dB}$ elevation in Track 143 is overwhelmingly driven by steep incidence angle geometry ($\theta \approx 31.1^\circ$ vs $43.2^\circ$, a $12.1^\circ$ disparity) enhancing double-bounce corner reflection on urban structures, rather than land-cover heterogeneity.
* **Hydroclimatic Time Series & SAR Matchup (2019–2025):**  
  Extracted 2,574 daily CHIRPS rainfall records (same-day, 3-day, 7-day, 12-day antecedent accumulation) and 2,557 daily ERA5-Land volumetric soil water records (layer 1: $0\text{--}7\text{ cm}$, layer 2: $7\text{--}28\text{ cm}$). Built the 615-row exact hydroclimatic matchup dataset for all usable S1 acquisitions without missing values. Documented that ERA5-Land is a model reanalysis (~9 km resolution, ~30–35 grid cells covering Nagaon's 2,591.55 km² area), and noted CHIRPS product finality (final calibrated gauge-blend vs. near-real-time updates).
* **Multi-Temporal Stratified QC Visualization:**  
  Produced publication-quality diagnostics (`outputs/figures/sentinel1_stratified_hydroclimate_qc.png`, 300 DPI) displaying stratified SAR trajectories per track group alongside daily rainfall.
* **Seasonal Climatology & Anomaly Analysis (Task 1.3):**  
  Computed per-track, per-stratum monthly climatologies and anomalies for the 3 core strata (*Cropland*, *Tree Cover*, *Water/Wetland*) and 12-day antecedent rainfall across 1,845 observations ($615 \times 3$). Produced [sentinel1_seasonal_anomalies.csv](outputs/tables/sentinel1_seasonal_anomalies.csv) and publication diagnostic figure [sentinel1_seasonal_anomalies.png](outputs/figures/sentinel1_seasonal_anomalies.png) (300 DPI) displaying anomaly trajectories against horizontal zero baselines without temporal smoothing or correlation modeling.

### B. In Progress / Planned Components (Not Yet Implemented):
* **Sentinel-2 Multi-Year Index Time Series (Task 2):** Full-period (2019–2025) NDVI, NDWI, and MNDWI computation with seasonal median compositing (JJAS) during cloud-occluded monsoon periods.
* **Multi-Sensor Integration & Lag Modeling (Task 3):** Harmonizing time series into a unified monthly master dataset, evaluating lagged cross-correlations, and analyzing hydroclimatic extremes (2020 and 2022).

---

## 6. License & Citation

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.
