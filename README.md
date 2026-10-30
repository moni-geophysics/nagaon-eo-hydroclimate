# Satellite Earth Observation and Hydroclimatic Data Analysis

**Study Area:** Present-day Nagaon District, Central Brahmaputra Valley, Assam, India  
**Observation Period:** January 2019 – December 2025  
**Hydroclimatic Reference Period:** 1991–2020  
**Platform:** Google Earth Engine (GEE) & Python Scientific Stack  

## Research Question
*How do seasonal and interannual variations in precipitation and soil-water conditions relate to vegetation dynamics and radar backscatter across agricultural and non-agricultural landscapes in Nagaon district?*

## Core Scientific Components
1. **Optical Remote Sensing (Sentinel-2 L2A):** Surface reflectance processing, cloud/shadow masking (Cloud Score+ / SCL), vegetation & water index formulation (NDVI, EVI, NDMI, NDWI), and temporal compositing.
2. **Synthetic Aperture Radar (Sentinel-1 GRD):** Dual-polarization (VV, VH) backscatter analysis, orbit pass separation (Ascending vs Descending), linear-power domain averaging, and flood/roughness dynamics.
3. **Hydroclimatic Reanalysis (ERA5-Land):** Multi-depth volumetric soil water (0–7 cm, 7–28 cm, 28–100 cm, 100–289 cm), temperature, evaporation components, and surface energy fluxes.
4. **Gridded Precipitation (CHIRPS):** High-resolution daily precipitation, 1991–2020 baseline climatology, and precipitation anomalies.

## Project Structure
```text
satellite-earth-observation/
├── gee/                       # Standalone Google Earth Engine JavaScript scripts
│   ├── sentinel2/             # S2 L2A Harmonized processing & index compositing
│   ├── sentinel1/             # S1 GRD IW backscatter extraction & linear averaging
│   └── hydroclimate/          # ERA5-Land & CHIRPS climatology extraction
├── src/                       # Modular Python packages
│   ├── preprocessing/         # GEE batch reduction & tabular export routines
│   ├── analysis/              # Time-series analysis, lag correlation & depth dynamics
│   └── visualization/         # Publication-grade hydrological figures
├── notebooks/                 # Documented Jupyter notebooks for experiments 1-4
├── data/                      # Geospatial boundaries & processed tabular datasets
│   ├── boundaries/            # Verified administrative boundaries (GeoJSON)
│   └── processed/             # Cleaned time-series tables (CSV/Parquet)
├── outputs/                   # Figures and summary tables
│   ├── figures/
│   └── tables/
├── docs/                      # Methodological notes, dataset sheets, feasibility reports
├── .gitignore                 # Strict exclusion of .venv, tokens, rasters
├── requirements.txt           # Pinned reproducible dependencies
└── README.md
```

## Setup & Environment
Detailed installation and execution instructions are documented in [docs/](file:///E:/satellite-earth-observation/docs).
