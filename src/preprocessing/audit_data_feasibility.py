"""
Phase 1 Data Feasibility Audit Script for Nagaon District, Assam.
Queries Sentinel-2, Sentinel-1, ERA5-Land, and CHIRPS coverage over the verified boundary.
"""

import os
import json
import ee
import geopandas as gpd
import pandas as pd
import matplotlib.pyplot as plt

def load_boundary(geojson_path):
    with open(geojson_path, 'r') as f:
        data = json.load(f)
    geom = data['features'][0]['geometry']
    return ee.Geometry(geom)

def audit_sentinel2(region, start_date='2019-01-01', end_date='2025-12-31'):
    print("\n--- Auditing Sentinel-2 SR Harmonized ---")
    s2 = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
          .filterBounds(region)
          .filterDate(start_date, end_date))
    
    total_scenes = s2.size().getInfo()
    print(f"Total Sentinel-2 scenes (2019-2025): {total_scenes}")
    
    # Yearly counts
    yearly_counts = {}
    for yr in range(2019, 2026):
        cnt = (s2.filterDate(f"{yr}-01-01", f"{yr}-12-31").size().getInfo())
        yearly_counts[yr] = cnt
        print(f"  Year {yr}: {cnt} scenes")
        
    return s2, yearly_counts

def audit_sentinel1(region, start_date='2019-01-01', end_date='2025-12-31'):
    print("\n--- Auditing Sentinel-1 GRD IW ---")
    s1 = (ee.ImageCollection('COPERNICUS/S1_GRD')
          .filterBounds(region)
          .filter(ee.Filter.eq('instrumentMode', 'IW'))
          .filterDate(start_date, end_date))
    
    total_scenes = s1.size().getInfo()
    print(f"Total Sentinel-1 IW scenes (2019-2025): {total_scenes}")
    
    asc = s1.filter(ee.Filter.eq('orbitProperties_pass', 'ASCENDING')).size().getInfo()
    desc = s1.filter(ee.Filter.eq('orbitProperties_pass', 'DESCENDING')).size().getInfo()
    print(f"  Ascending pass scenes: {asc}")
    print(f"  Descending pass scenes: {desc}")
    
    return s1, {'total': total_scenes, 'ascending': asc, 'descending': desc}

def audit_era5_land(region, start_date='2019-01-01', end_date='2025-12-31'):
    print("\n--- Auditing ERA5-Land Monthly ---")
    era5 = (ee.ImageCollection('ECMWF/ERA5_LAND/MONTHLY_AGGR')
            .filterBounds(region)
            .filterDate(start_date, end_date))
    
    count = era5.size().getInfo()
    bands = era5.first().bandNames().getInfo()
    print(f"Total ERA5-Land monthly images (2019-2025): {count}")
    print(f"Available band count: {len(bands)}")
    return era5, bands

def audit_chirps(region, start_date='1991-01-01', end_date='2025-12-31'):
    print("\n--- Auditing CHIRPS Daily ---")
    chirps = (ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY')
              .filterBounds(region)
              .filterDate(start_date, end_date))
    
    count = chirps.size().getInfo()
    print(f"Total CHIRPS daily images (1991-2025): {count}")
    return chirps, count

def main(project_id=None):
    if project_id:
        ee.Initialize(project=project_id)
    else:
        ee.Initialize()
        
    boundary_path = 'data/boundaries/nagaon_district.geojson'
    region = load_boundary(boundary_path)
    
    audit_sentinel2(region)
    audit_sentinel1(region)
    audit_era5_land(region)
    audit_chirps(region)

if __name__ == '__main__':
    import sys
    proj = sys.argv[1] if len(sys.argv) > 1 else None
    main(proj)
