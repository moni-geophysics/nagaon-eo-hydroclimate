# Phase 1: Data Feasibility and Study Area Audit Report

**Project Title:** Satellite Earth Observation and Hydroclimatic Data Analysis Using Google Earth Engine and Python  
**Primary Study Area:** Present-day Nagaon District, Assam, India (Post-Bifurcation Extent)  
**Primary Observation Period:** January 2019 – December 2025  
**Hydroclimatic Climatological Reference:** 1991–2020 (WMO 30-Year Baseline)  
**Author / Investigator:** M.Sc. Geophysics, IIT Kharagpur  
**Date:** October 30, 2026  

---

## 1. Study Area Delineation & Boundary Verification

### 1.1 Administrative History and Bifurcation
Nagaon District is situated on the south bank of the Brahmaputra River in the Central Brahmaputra Valley of Assam. Prior to 2015, the undivided district encompassed approximately $3,973\text{ km}^2$. 
On **August 15, 2015 (gazetted 2016)**, the Government of Assam bifurcated the district, carving out the southern revenue circles (Hojai, Doboka, and Lanka) to establish **Hojai District** ($\approx 1,452 - 1,686\text{ km}^2$). Although an administrative re-merger was temporarily proposed in late 2022 for delimitation, the Government of Assam officially re-established Hojai as an independent district in **August 2023**.

### 1.2 Boundary Data Source & Validation
* **Source:** OpenStreetMap (OSM) administrative boundary relation `2025972`, synchronized with the **Local Government Directory (LGD) Code 297** of the Ministry of Panchayati Raj, Government of India.
* **Geospatial Properties:**
  * **Coordinate Reference System:** EPSG:4326 (WGS 84 geographic coordinates).
  * **Projected CRS for Analysis:** EPSG:32646 (WGS 84 / UTM Zone 46N, Central Meridian 93°E).
  * **Calculated Projected Area:** **2,589.55 km²** (matches post-bifurcation district records excluding Hojai).
  * **Perimeter:** **570.42 km**.
  * **Bounding Extent:** 
    * Longitude: $92.3963^\circ\text{ E}$ to $93.3191^\circ\text{ E}$
    * Latitude: $25.9625^\circ\text{ N}$ to $26.7000^\circ\text{ N}$
* **Topological Checks:**
  * Verified using Shapely 2.2: `is_valid == True`.
  * Single contiguous polygon (2,186 exterior vertices, 0 interior rings/holes, 0 self-intersections).
  * Northern perimeter follows the active Brahmaputra riverbed channels and *chapories* (sandbars) bordering Sonitpur district.
* **File Location:** [`data/boundaries/nagaon_district.geojson`](file:///E:/satellite-earth-observation/data/boundaries/nagaon_district.geojson).
* **Visualization:** Saved to [`outputs/figures/study_area_nagaon.png`](file:///E:/satellite-earth-observation/outputs/figures/study_area_nagaon.png).

---

## 2. Multi-Sensor Dataset Feasibility Assessment

### 2.1 Optical Remote Sensing: Sentinel-2 L2A Surface Reflectance
* **GEE Collection:** `COPERNICUS/S2_SR_HARMONIZED`
* **Native Resolution:** 10 m (B2, B3, B4, B8), 20 m (B5, B6, B7, B8A, B11, B12), 60 m (B1, B9).
* **MGRS Tile Coverage:** Tile `46RCH` and `46RDH` (Relative Orbits R012 and R055).
* **Nominal Revisit Frequency:** 5 days (with twin satellites S2A and S2B).
* **Monsoon Cloud Challenge:**
  * The Central Brahmaputra Valley experiences heavy southwest monsoon rainfall from June to September.
  * Over 80–90% of raw optical scenes acquired between June and August exhibit severe cloud and cloud-shadow contamination.
* **Cloud & Shadow Masking Strategy:**
  * *Option 1 (Baseline):* Scene Classification Layer (SCL) filtering out classes 3 (cloud shadows), 8 (medium cloud probability), 9 (high cloud probability), and 10 (thin cirrus).
  * *Option 2 (Recommended Modern Method):* **Cloud Score+ (`GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED`)**, applying a quality threshold (`cs >= 0.65`). Cloud Score+ demonstrates superior boundary delineation for tropical convective clouds and shadow fringes compared to standard QA60 bitmasking.
* **Temporal Compositing Feasibility:**
  * Strict 10-day compositing is **infeasible** during peak monsoon due to persistent zero-valid-pixel swaths.
  * Monthly median compositing is feasible for pre-monsoon (March–May) and post-monsoon/winter (October–February).
  * For peak monsoon (June–August), **seasonal or bi-monthly median compositing** is required, coupled with explicit reporting of valid-pixel percentages.

### 2.2 Synthetic Aperture Radar (SAR): Sentinel-1 C-Band GRD
* **GEE Collection:** `COPERNICUS/S1_GRD`
* **Instrument Mode:** Interferometric Wide Swath (`IW`), Ground Range Detected (`GRD`).
* **Polarizations:** Dual-polarization (`VV` and `VH`).
* **Nominal Spatial Resolution:** 10 m pixel spacing (effective range/azimuth resolution $\approx 20\text{ m} \times 22\text{ m}$).
* **Orbit Passes & Diurnal Timing:**
  * **Ascending:** Evening acquisition ($\approx 17:40\text{ IST}$, local solar evening).
  * **Descending:** Morning acquisition ($\approx 05:50\text{ IST}$, local solar dawn).
  * *Critical Rule:* Ascending and Descending acquisitions must be analyzed as separate time series due to differences in look angle ($\theta \approx 31^\circ - 44^\circ$) and diurnal canopy moisture (morning dew vs afternoon transpiration).
* **Critical Constellation Event (Sentinel-1B Anomaly):**
  * On **23 December 2021**, Sentinel-1B suffered an unrecoverable power supply failure; ESA ended its operational mission in August 2022.
  * **Impact on Nagaon Time Series:** Between 2019 and 2021, Sentinel-1 provided a 6-day revisit (S1A + S1B). From January 2022 through 2024, revisit frequency dropped to 12 days (S1A only). This is an essential observational limitation that must be highlighted in research presentations.
* **Mathematical Power Averaging Protocol:**
  * GEE stores Sentinel-1 GRD in decibels ($\sigma^0_{\text{dB}} = 10 \log_{10} \sigma^0_{\text{linear}}$).
  * Direct arithmetic averaging in dB violates physical conservation of energy and introduces a negative bias:
    $$\bar{\sigma}^0_{\text{linear}} = \frac{1}{N} \sum_{i=1}^N 10^{\sigma^0_{i,\text{dB}} / 10}$$
    $$\bar{\sigma}^0_{\text{dB}} = 10 \log_{10} \left( \bar{\sigma}^0_{\text{linear}} \right)$$
  * All zonal reductions and temporal composites will be executed strictly in the linear domain before converting back to dB.

### 2.3 Land Surface Reanalysis: ERA5-Land Monthly
* **GEE Collection:** `ECMWF/ERA5_LAND/MONTHLY_AGGR`
* **Native Spatial Resolution:** $0.1^\circ \times 0.1^\circ$ ($\approx 9 - 11\text{ km}$).
* **District Footprint:** Nagaon District intersects approximately 25–30 ERA5-Land grid cells.
* **Key Variables & Verified Units:**
  1. `volumetric_soil_water_layer_1`: 0–7 cm depth ($m^3/m^3$, scale factor 1.0).
  2. `volumetric_soil_water_layer_2`: 7–28 cm depth ($m^3/m^3$).
  3. `volumetric_soil_water_layer_3`: 28–100 cm depth ($m^3/m^3$).
  4. `volumetric_soil_water_layer_4`: 100–289 cm depth ($m^3/m^3$).
  5. `temperature_2m`: Air temperature at 2 m (Kelvin; subtract 273.15 for °C).
  6. `total_precipitation_sum`: Monthly total precipitation in meters of water equivalent (multiply by 1,000 for mm).
  7. `total_evaporation_sum`: Monthly total evaporation in meters of water equivalent.  
     *Sign Convention Note:* In ECMWF IFS archive conventions, downward fluxes are positive. Evaporation is an upward moisture flux and is stored as **negative values**.
  8. `potential_evaporation_sum`: Monthly potential evaporation (meters).
  9. `surface_latent_heat_flux_sum`: Monthly accumulated latent heat flux ($J/m^2$).
  10. `surface_sensible_heat_flux_sum`: Monthly accumulated sensible heat flux ($J/m^2$).
* **Scientific Caveat:** ERA5-Land is a model reanalysis driven by atmospheric forcing (IFS Cy41r2) and the H-TESSEL land-surface model. It is not an independent ground observation, but a physically consistent benchmark.

### 2.4 Gridded Precipitation: CHIRPS Daily
* **GEE Collection:** `UCSB-CHG/CHIRPS/DAILY`
* **Native Spatial Resolution:** $0.05^\circ \times 0.05^\circ$ ($\approx 5.5\text{ km}$).
* **Temporal Coverage:** 1981 to present (covers the complete **1991–2020** climatological baseline).
* **Product Characteristics:** Blends thermal infrared Cold Cloud Duration (CCD) satellite observations with calibrated atmospheric station gauges. Ideal for regional monsoon rainfall anomaly detection and precipitation extremes over the Brahmaputra floodplain.

---

## 3. Spatial Resolution Harmonization Strategy

| Sensor / Product | Data Type | Native Spatial Support | Temporal Frequency | Primary Analytical Role |
| :--- | :--- | :--- | :--- | :--- |
| **Sentinel-2 L2A** | Optical SR | 10 m – 20 m | 5 days (monsoon gaps) | Canopy greenness (NDVI, EVI) & moisture (NDMI, NDWI) |
| **Sentinel-1 GRD** | C-Band SAR | 10 m pixel spacing | 6–12 days | Surface roughness, water inundation, volume scattering |
| **CHIRPS Daily** | Satellite-Gauge | 0.05° (~5.5 km) | Daily | Meteorological forcing, baseline climatology (1991–2020) |
| **ERA5-Land** | Land Reanalysis | 0.1° (~10 km) | Monthly | Vertical soil-moisture profile (0–289 cm), heat & water fluxes |

### Multi-Scale Analytical Framework:
1. **Macro-Scale Zonal Dynamics (District Level):** Spatial mean extraction over the verified Nagaon boundary across all four datasets. This provides a unified monthly time series (2019–2025) for lag-correlation and depth-profile evaluation.
2. **Meso-Scale Gridded Attribution (0.05° Grid):** Optical and SAR indices aggregated to the 0.05° CHIRPS grid to evaluate intra-district spatial gradients (riverine floodplains vs upland agricultural zones) without artificially oversampling coarse reanalysis data.

---

## 4. Technical Summary & Implementation Readiness

| Dataset | Feasibility Status | Key Technical Consideration | Action Plan |
| :--- | :--- | :--- | :--- |
| **Nagaon Boundary** | **READY** | Post-bifurcation verified (excl. Hojai, 2,589.55 km²). | Loaded in `data/boundaries/nagaon_district.geojson`. |
| **Sentinel-2** | **READY** | Severe monsoon cloud contamination. | Implement Cloud Score+ and seasonal compositing. |
| **Sentinel-1** | **READY** | 6-day to 12-day transition in 2022; linear averaging needed. | Separate orbits; execute reductions in linear power. |
| **ERA5-Land** | **READY** | Negative evaporation sign convention; multi-layer soil water. | Convert units to mm, °C, and volumetric fraction ($m^3/m^3$). |
| **CHIRPS** | **READY** | Full 1991–2020 record available. | Compute 30-year monthly climatology and standard anomalies. |

---

## 5. Limitations & Interview Talking Points
1. **SAR $\sigma^0$ Ambiguity:** SAR backscatter responds simultaneously to soil dielectric permittivity (moisture), surface roughness, and vegetation structure. Backscatter cannot be interpreted as soil moisture alone without controlling for phenological growth or waterlogging.
2. **Sentinel-1B Revisit Decoupling:** Revisit frequency dropped by 50% after December 2021, altering temporal sampling density across the 2019–2025 observation window.
3. **Reanalysis Independence:** ERA5-Land soil moisture is a model product with parameterizations for soil texture and root uptake; it is not in-situ ground truth.
