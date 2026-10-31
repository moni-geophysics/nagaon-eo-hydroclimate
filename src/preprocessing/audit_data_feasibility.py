"""
Phase 1: Comprehensive Multi-Sensor Data Feasibility Audit for Nagaon District.
Queries Google Earth Engine live collections for:
1. Sentinel-2 L2A Harmonized (cloud cover, scene counts, valid pixels)
2. Sentinel-1 GRD IW (VV/VH, orbits, temporal gaps, S1B anomaly)
3. ERA5-Land Monthly (soil water layers, temperature, precipitation, evaporation, fluxes)
4. CHIRPS Daily (1991-2020 climatology and 2019-2025 daily series)
Outputs: Summary tables in outputs/tables/ and figure in outputs/figures/
"""

import os
import json
import ee
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt

def initialize_gee(project_id='satellite-earth-observation'):
    try:
        ee.Initialize(project=project_id)
        print(f"Earth Engine initialized with project: {project_id}")
    except Exception as e:
        print(f"Error initializing Earth Engine: {e}")
        raise

def load_boundary(geojson_path='data/boundaries/nagaon_district.geojson'):
    with open(geojson_path, 'r') as f:
        data = json.load(f)
    coords = data['features'][0]['geometry']['coordinates']
    return ee.Geometry.Polygon(coords)

def audit_sentinel1(region, start_date='2019-01-01', end_date='2026-01-01'):
    print("\n=======================================================")
    print("AUDITING SENTINEL-1 GRD IW OVER NAGAON DISTRICT (2019-2025)")
    print("=======================================================")
    
    s1 = (ee.ImageCollection('COPERNICUS/S1_GRD')
          .filterBounds(region)
          .filter(ee.Filter.eq('instrumentMode', 'IW'))
          .filterDate(start_date, end_date))
    
    # Extract metadata for all scenes
    def get_meta(img):
        return ee.Feature(None, {
            'id': img.id(),
            'date': img.date().format('YYYY-MM-dd'),
            'timestamp': img.get('system:time_start'),
            'pass': img.get('orbitProperties_pass'),
            'orbitNumber_start': img.get('orbitProperties_cycle'),
            'relativeOrbit': img.get('relativeOrbitNumber_start'),
            'transmitterReceiverPolarisation': img.get('transmitterReceiverPolarisation'),
            'sliceNumber': img.get('sliceNumber')
        })
    
    features = s1.map(get_meta).getInfo()['features']
    records = [f['properties'] for f in features]
    df = pd.DataFrame(records)
    
    df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms')
    df['year'] = df['datetime'].dt.year
    df['month'] = df['datetime'].dt.month
    df['year_month'] = df['datetime'].dt.to_period('M')
    
    print(f"Total Sentinel-1 IW scenes acquired: {len(df)}")
    
    # Orbit passes
    pass_counts = df['pass'].value_counts()
    print("\nAcquisitions by Orbit Pass:")
    for p, cnt in pass_counts.items():
        print(f"  {p}: {cnt} scenes ({cnt/len(df)*100:.1f}%)")
        
    # Relative orbits
    rel_orbits = df.groupby(['pass', 'relativeOrbit']).size().unstack(fill_value=0)
    print("\nRelative Orbits intersecting Nagaon:")
    print(rel_orbits)
    
    # Polarizations
    print("\nPolarizations:")
    print(df['transmitterReceiverPolarisation'].value_counts())
    
    # Yearly counts
    yearly = df.groupby(['year', 'pass']).size().unstack(fill_value=0)
    yearly['Total'] = yearly.sum(axis=1)
    print("\nYearly Acquisition Counts:")
    print(yearly)
    
    # Monthly counts
    monthly_pivot = df.pivot_table(index='month', columns='year', values='id', aggfunc='count', fill_value=0)
    print("\nMonthly Acquisition Counts Matrix (All Passes):")
    print(monthly_pivot)
    
    # Temporal gap analysis
    print("\nTemporal Gap Analysis (Delta t between consecutive acquisitions):")
    gap_records = []
    for p in ['ASCENDING', 'DESCENDING']:
        sub_df = df[df['pass'] == p].sort_values('datetime').copy()
        sub_df['prev_time'] = sub_df['datetime'].shift(1)
        sub_df['gap_days'] = (sub_df['datetime'] - sub_df['prev_time']).dt.total_seconds() / 86400.0
        
        for yr in range(2019, 2026):
            yr_gaps = sub_df[sub_df['year'] == yr]['gap_days'].dropna()
            if len(yr_gaps) > 0:
                gap_records.append({
                    'Pass': p,
                    'Year': yr,
                    'Acquisitions': len(yr_gaps) + 1,
                    'Min_Gap_Days': round(yr_gaps.min(), 2),
                    'Median_Gap_Days': round(yr_gaps.median(), 2),
                    'Mean_Gap_Days': round(yr_gaps.mean(), 2),
                    'Max_Gap_Days': round(yr_gaps.max(), 2)
                })
    df_gaps = pd.DataFrame(gap_records)
    print(df_gaps.to_string(index=False))
    
    os.makedirs('outputs/tables', exist_ok=True)
    df.to_csv('outputs/tables/sentinel1_raw_acquisitions.csv', index=False)
    yearly.to_csv('outputs/tables/sentinel1_yearly_counts.csv')
    df_gaps.to_csv('outputs/tables/sentinel1_temporal_gaps.csv', index=False)
    
    return df, yearly, df_gaps

def audit_sentinel2(region, start_date='2019-01-01', end_date='2026-01-01'):
    print("\n=======================================================")
    print("AUDITING SENTINEL-2 L2A HARMONIZED OVER NAGAON (2019-2025)")
    print("=======================================================")
    
    s2 = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
          .filterBounds(region)
          .filterDate(start_date, end_date))
          
    def get_s2_meta(img):
        return ee.Feature(None, {
            'id': img.id(),
            'date': img.date().format('YYYY-MM-dd'),
            'timestamp': img.get('system:time_start'),
            'cloud_pct': img.get('CLOUDY_PIXEL_PERCENTAGE'),
            'mgrs_tile': img.get('MGRS_TILE'),
            'spacecraft': img.get('SPACECRAFT_NAME')
        })
        
    features = s2.map(get_s2_meta).getInfo()['features']
    records = [f['properties'] for f in features]
    df = pd.DataFrame(records)
    
    df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms')
    df['year'] = df['datetime'].dt.year
    df['month'] = df['datetime'].dt.month
    
    print(f"Total Sentinel-2 scenes acquired: {len(df)}")
    print(f"MGRS Tile distribution:\n{df['mgrs_tile'].value_counts()}")
    print(f"Spacecraft distribution:\n{df['spacecraft'].value_counts()}")
    
    yearly_s2 = df.groupby('year').agg(
        Total_Scenes=('id', 'count'),
        Mean_Cloud_Pct=('cloud_pct', 'mean'),
        Median_Cloud_Pct=('cloud_pct', 'median'),
        Scenes_Below_20Pct_Cloud=('cloud_pct', lambda x: (x < 20).sum()),
        Scenes_Below_50Pct_Cloud=('cloud_pct', lambda x: (x < 50).sum())
    )
    print("\nYearly Sentinel-2 Summary:")
    print(yearly_s2)
    
    monthly_s2 = df.groupby('month').agg(
        Total_Scenes=('id', 'count'),
        Mean_Cloud_Pct=('cloud_pct', 'mean'),
        Scenes_Below_20Pct_Cloud=('cloud_pct', lambda x: (x < 20).sum())
    )
    monthly_s2['Clear_Scene_Fraction_pct'] = (monthly_s2['Scenes_Below_20Pct_Cloud'] / monthly_s2['Total_Scenes']) * 100
    print("\nSeasonal / Monthly Cloud Severity Profile across 2019-2025:")
    print(monthly_s2)
    
    yearly_s2.to_csv('outputs/tables/sentinel2_yearly_summary.csv')
    monthly_s2.to_csv('outputs/tables/sentinel2_monthly_cloud_profile.csv')
    df.to_csv('outputs/tables/sentinel2_raw_scenes.csv', index=False)
    
    return df, yearly_s2, monthly_s2

def audit_era5_and_chirps(region):
    print("\n=======================================================")
    print("AUDITING ERA5-LAND MONTHLY & CHIRPS DAILY OVER NAGAON")
    print("=======================================================")
    
    # 1. ERA5-Land
    era5 = (ee.ImageCollection('ECMWF/ERA5_LAND/MONTHLY_AGGR')
            .filterBounds(region)
            .filterDate('2019-01-01', '2026-01-01'))
    
    era5_count = era5.size().getInfo()
    print(f"ERA5-Land Monthly Total Images (2019-2025): {era5_count}")
    era5_bands = era5.first().bandNames().getInfo()
    print(f"ERA5-Land Available Bands count: {len(era5_bands)}")
    target_bands = [
        'volumetric_soil_water_layer_1', 'volumetric_soil_water_layer_2',
        'volumetric_soil_water_layer_3', 'volumetric_soil_water_layer_4',
        'temperature_2m', 'total_precipitation_sum', 'total_evaporation_sum',
        'potential_evaporation_sum', 'surface_latent_heat_flux_sum',
        'surface_sensible_heat_flux_sum'
    ]
    missing = [b for b in target_bands if b not in era5_bands]
    print(f"Target bands verified in ERA5-Land: {len(target_bands) - len(missing)}/{len(target_bands)}")
    if missing:
        print(f"  Missing bands: {missing}")
    else:
        print("  All 10 target hydroclimatic bands are present!")
        
    # 2. CHIRPS Daily
    chirps_clim = (ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY')
                   .filterBounds(region)
                   .filterDate('1991-01-01', '2021-01-01'))
    chirps_clim_cnt = chirps_clim.size().getInfo()
    print(f"\nCHIRPS Climatological Baseline (1991-2020) Images: {chirps_clim_cnt} (Expected: ~10,958)")
    
    chirps_recent = (ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY')
                     .filterBounds(region)
                     .filterDate('2019-01-01', '2026-01-01'))
    chirps_rec_cnt = chirps_recent.size().getInfo()
    print(f"CHIRPS Observation Period (2019-2025) Images: {chirps_rec_cnt}")
    
    # Compute regional annual cycle comparison (CHIRPS vs ERA5-Land precipitation)
    print("\nExtracting Monthly Mean Precipitation Climatology (CHIRPS vs ERA5-Land)...")
    
    # CHIRPS monthly means
    months = list(range(1, 13))
    chirps_monthly = []
    era5_monthly = []
    
    for m in months:
        # CHIRPS 1991-2020 mean for month m
        c_m = (chirps_clim.filter(ee.Filter.calendarRange(m, m, 'month'))
               .select('precipitation').sum() # total sum over 30 years
               .divide(30.0)) # average monthly total in mm
        c_mean = c_m.reduceRegion(ee.Reducer.mean(), region, 5000).get('precipitation').getInfo()
        chirps_monthly.append(round(c_mean, 2) if c_mean else 0)
        
        # ERA5-Land monthly mean total precipitation (in meters * 1000 = mm)
        e_m = (era5.filter(ee.Filter.calendarRange(m, m, 'month'))
               .select('total_precipitation_sum').mean()
               .multiply(1000.0))
        e_mean = e_m.reduceRegion(ee.Reducer.mean(), region, 10000).get('total_precipitation_sum').getInfo()
        era5_monthly.append(round(e_mean, 2) if e_mean else 0)
        
    precip_df = pd.DataFrame({
        'Month': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
        'CHIRPS_Clim_1991_2020_mm': chirps_monthly,
        'ERA5_Land_Mean_2019_2025_mm': era5_monthly
    })
    print("\nPrecipitation Annual Cycle Comparison (Nagaon District):")
    print(precip_df.to_string(index=False))
    precip_df.to_csv('outputs/tables/precipitation_annual_cycle.csv', index=False)
    
    return era5_count, chirps_clim_cnt, precip_df

def plot_feasibility_summary(df_s1, df_s2, df_gaps, precip_df):
    print("\nGenerating Phase 1 Feasibility Diagnostic Figure...")
    fig, axes = plt.subplots(2, 2, figsize=(14, 11), dpi=300)
    
    # Panel 1: S2 Monthly Acquisitions & Cloud Severity
    ax1 = axes[0, 0]
    monthly_s2 = df_s2.groupby('month').agg(
        Total=('id', 'count'),
        Cloud=('cloud_pct', 'mean'),
        Clear=('cloud_pct', lambda x: (x < 20).sum())
    )
    month_labels = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    ax1.bar(monthly_s2.index - 0.2, monthly_s2['Total'], width=0.4, color='#2b8cbe', label='Total S2 Scenes (2019-2025)')
    ax1.bar(monthly_s2.index + 0.2, monthly_s2['Clear'], width=0.4, color='#7bccc4', label='Clear Scenes (<20% Cloud)')
    ax1_twin = ax1.twinx()
    ax1_twin.plot(monthly_s2.index, monthly_s2['Cloud'], color='#e34a33', marker='o', linewidth=2, label='Mean Cloud %')
    ax1.set_xticks(range(1, 13))
    ax1.set_xticklabels(month_labels)
    ax1.set_title('A. Sentinel-2 L2A Monthly Acquisitions & Cloud Severity', fontweight='bold', fontsize=11)
    ax1.set_xlabel('Month', fontweight='semibold')
    ax1.set_ylabel('Total Scene Count', fontweight='semibold')
    ax1_twin.set_ylabel('Mean Cloud Cover (%)', color='#e34a33', fontweight='semibold')
    ax1.legend(loc='upper left', framealpha=0.9)
    ax1_twin.legend(loc='upper right', framealpha=0.9)
    ax1.grid(True, linestyle=':', alpha=0.6)
    
    # Panel 2: S1 Monthly Acquisitions by Orbit Pass
    ax2 = axes[0, 1]
    s1_monthly_pass = df_s1.pivot_table(index='month', columns='pass', values='id', aggfunc='count', fill_value=0)
    ax2.bar(s1_monthly_pass.index - 0.2, s1_monthly_pass['ASCENDING'], width=0.4, color='#e6550d', label='Ascending (Evening ~17:40)')
    ax2.bar(s1_monthly_pass.index + 0.2, s1_monthly_pass['DESCENDING'], width=0.4, color='#3182bd', label='Descending (Morning ~05:50)')
    ax2.set_xticks(range(1, 13))
    ax2.set_xticklabels(month_labels)
    ax2.set_title('B. Sentinel-1 SAR Monthly Acquisitions by Pass', fontweight='bold', fontsize=11)
    ax2.set_xlabel('Month', fontweight='semibold')
    ax2.set_ylabel('Scene Count (2019-2025)', fontweight='semibold')
    ax2.legend(loc='upper right', framealpha=0.9)
    ax2.grid(True, linestyle=':', alpha=0.6)
    
    # Panel 3: S1 Temporal Gap Distribution (Showing S1B Failure Impact)
    ax3 = axes[1, 0]
    asc_gaps = df_gaps[df_gaps['Pass'] == 'ASCENDING']
    desc_gaps = df_gaps[df_gaps['Pass'] == 'DESCENDING']
    ax3.plot(asc_gaps['Year'], asc_gaps['Median_Gap_Days'], marker='s', color='#e6550d', linewidth=2, label='Ascending Median Gap (days)')
    ax3.plot(desc_gaps['Year'], desc_gaps['Median_Gap_Days'], marker='o', color='#3182bd', linewidth=2, label='Descending Median Gap (days)')
    ax3.axvline(2021.98, color='red', linestyle='--', linewidth=1.5, label='Sentinel-1B Outage (23 Dec 2021)')
    ax3.set_title('C. Sentinel-1 Inter-Pass Temporal Gap Evolution (2019-2025)', fontweight='bold', fontsize=11)
    ax3.set_xlabel('Year', fontweight='semibold')
    ax3.set_ylabel('Median Days Between Consecutive Passes', fontweight='semibold')
    ax3.legend(loc='upper left', framealpha=0.9)
    ax3.grid(True, linestyle=':', alpha=0.6)
    
    # Panel 4: Precipitation Annual Cycle (CHIRPS vs ERA5-Land)
    ax4 = axes[1, 1]
    ax4.plot(precip_df['Month'], precip_df['CHIRPS_Clim_1991_2020_mm'], marker='o', color='#2ca25f', linewidth=2.2, label='CHIRPS Baseline (1991-2020)')
    ax4.plot(precip_df['Month'], precip_df['ERA5_Land_Mean_2019_2025_mm'], marker='^', color='#8856a7', linewidth=2.2, linestyle='--', label='ERA5-Land Mean (2019-2025)')
    ax4.set_title('D. Precipitation Annual Cycle over Nagaon District', fontweight='bold', fontsize=11)
    ax4.set_xlabel('Month', fontweight='semibold')
    ax4.set_ylabel('Monthly Precipitation (mm)', fontweight='semibold')
    ax4.legend(loc='upper left', framealpha=0.9)
    ax4.grid(True, linestyle=':', alpha=0.6)
    
    plt.tight_layout()
    out_fig = 'outputs/figures/phase1_dataset_feasibility.png'
    plt.savefig(out_fig, dpi=300)
    plt.close()
    print(f"Feasibility diagnostic figure saved to: {out_fig}")

def main():
    initialize_gee('satellite-earth-observation')
    region = load_boundary('data/boundaries/nagaon_district.geojson')
    
    df_s1, yearly_s1, df_gaps = audit_sentinel1(region)
    df_s2, yearly_s2, monthly_s2 = audit_sentinel2(region)
    era5_cnt, chirps_cnt, precip_df = audit_era5_and_chirps(region)
    
    plot_feasibility_summary(df_s1, df_s2, df_gaps, precip_df)
    print("\nPhase 1 Feasibility Audit Execution Complete!")

if __name__ == '__main__':
    main()
