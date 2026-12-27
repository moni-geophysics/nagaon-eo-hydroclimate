# Stage 7 Autocorrelation-Adjusted Statistical Robustness Report

**Random Seed:** `20261213` | **Bootstrap Replicates:** `5000` | **Block Lengths:** `3, 6, 12` months | **Max CI-Width Drift (2,500 vs 5,000):** `0.0285`

## 1. Summary of Robustness Classifications

family                    stratum        robustness_class
antecedent_monthly_agg    cropland       Weak                 3
                          tree_cover     Robust               2
                                         Weak                 1
monthly_radar_optical     water_wetland  Partially robust     1
                                         Robust              11
monthly_radar_soil_water  cropland       Partially robust     2
                                         Robust               9
                                         Weak                 1
                          tree_cover     Robust              12

## 2. Antecedent Rainfall Spacing Note
- Scene-level S1 acquisitions have irregular intervals (`6–24` days on `T41`/`T143`; `6–78` days on `DESCENDING_77`), so monthly AR(1) $N_{\text{eff}}$ is not applied to scene-level pairs (which remain exploratory Stage 4B evidence). Monthly-aggregated 12-day antecedent rainfall anomalies are tested here under `antecedent_monthly_agg`.

## 3. Detailed Results Table

                  family   track_group       stratum                  s1_var                     target_var  n_nominal   n_eff  spearman_rho  q_fdr_nominal  q_fdr_neff_adj  excl0_L3  excl0_L6  excl0_L12 robustness_class
   monthly_radar_optical  ASCENDING_41 water_wetland s1_vv_anom_2019_2025_db         s2_NDVI_anom_2019_2025         84 42.6058        0.5298         0.0000          0.0007      True      True       True           Robust
   monthly_radar_optical DESCENDING_77 water_wetland s1_vv_anom_2019_2025_db         s2_NDVI_anom_2019_2025         81 44.1497        0.6963         0.0000          0.0000      True      True       True           Robust
   monthly_radar_optical ASCENDING_143 water_wetland s1_vv_anom_2019_2025_db         s2_NDVI_anom_2019_2025         84 44.2197        0.4497         0.0000          0.0029      True      True       True           Robust
   monthly_radar_optical  ASCENDING_41 water_wetland s1_vh_anom_2019_2025_db         s2_NDVI_anom_2019_2025         84 41.3911        0.5307         0.0000          0.0007      True      True       True           Robust
   monthly_radar_optical DESCENDING_77 water_wetland s1_vh_anom_2019_2025_db         s2_NDVI_anom_2019_2025         81 46.0462        0.6671         0.0000          0.0000      True      True       True           Robust
   monthly_radar_optical ASCENDING_143 water_wetland s1_vh_anom_2019_2025_db         s2_NDVI_anom_2019_2025         84 36.5043        0.5492         0.0000          0.0008      True      True       True           Robust
   monthly_radar_optical  ASCENDING_41 water_wetland s1_vv_anom_2019_2025_db        s2_MNDWI_anom_2019_2025         84 44.4644       -0.3624         0.0008          0.0164      True      True       True           Robust
   monthly_radar_optical DESCENDING_77 water_wetland s1_vv_anom_2019_2025_db        s2_MNDWI_anom_2019_2025         81 44.6871       -0.6314         0.0000          0.0000      True      True       True           Robust
   monthly_radar_optical ASCENDING_143 water_wetland s1_vv_anom_2019_2025_db        s2_MNDWI_anom_2019_2025         84 46.0276       -0.4223         0.0001          0.0041      True      True       True           Robust
   monthly_radar_optical  ASCENDING_41 water_wetland s1_vh_anom_2019_2025_db        s2_MNDWI_anom_2019_2025         84 43.2867       -0.3500         0.0011          0.0210      True     False       True Partially robust
   monthly_radar_optical DESCENDING_77 water_wetland s1_vh_anom_2019_2025_db        s2_MNDWI_anom_2019_2025         81 46.5635       -0.5330         0.0000          0.0004      True      True       True           Robust
   monthly_radar_optical ASCENDING_143 water_wetland s1_vh_anom_2019_2025_db        s2_MNDWI_anom_2019_2025         84 38.5385       -0.4964         0.0000          0.0021      True      True       True           Robust
monthly_radar_soil_water  ASCENDING_41      cropland s1_vv_anom_2019_2025_db era5_swvl1_anom_2019_2025_m3m3         84 61.0319        0.3670         0.0014          0.0046      True      True       True           Robust
monthly_radar_soil_water DESCENDING_77      cropland s1_vv_anom_2019_2025_db era5_swvl1_anom_2019_2025_m3m3         81 73.7353        0.3713         0.0014          0.0035      True      True       True           Robust
monthly_radar_soil_water ASCENDING_143      cropland s1_vv_anom_2019_2025_db era5_swvl1_anom_2019_2025_m3m3         84 61.1070        0.3912         0.0011          0.0037      True      True       True           Robust
monthly_radar_soil_water  ASCENDING_41      cropland s1_vh_anom_2019_2025_db era5_swvl1_anom_2019_2025_m3m3         84 63.5659        0.3606         0.0014          0.0046      True      True       True           Robust
monthly_radar_soil_water DESCENDING_77      cropland s1_vh_anom_2019_2025_db era5_swvl1_anom_2019_2025_m3m3         81 79.2292        0.3679         0.0014          0.0035      True      True       True           Robust
monthly_radar_soil_water ASCENDING_143      cropland s1_vh_anom_2019_2025_db era5_swvl1_anom_2019_2025_m3m3         84 66.7332        0.2459         0.0252          0.0472      True     False      False Partially robust
monthly_radar_soil_water  ASCENDING_41      cropland s1_vv_anom_2019_2025_db era5_swvl2_anom_2019_2025_m3m3         84 58.4571        0.2977         0.0065          0.0248      True      True      False Partially robust
monthly_radar_soil_water DESCENDING_77      cropland s1_vv_anom_2019_2025_db era5_swvl2_anom_2019_2025_m3m3         81 72.5358        0.3487         0.0017          0.0037      True      True       True           Robust
monthly_radar_soil_water ASCENDING_143      cropland s1_vv_anom_2019_2025_db era5_swvl2_anom_2019_2025_m3m3         84 58.5391        0.3721         0.0014          0.0046      True      True       True           Robust
monthly_radar_soil_water  ASCENDING_41      cropland s1_vh_anom_2019_2025_db era5_swvl2_anom_2019_2025_m3m3         84 61.2305        0.3023         0.0059          0.0202      True      True       True           Robust
monthly_radar_soil_water DESCENDING_77      cropland s1_vh_anom_2019_2025_db era5_swvl2_anom_2019_2025_m3m3         81 78.9247        0.3484         0.0017          0.0037      True      True       True           Robust
monthly_radar_soil_water ASCENDING_143      cropland s1_vh_anom_2019_2025_db era5_swvl2_anom_2019_2025_m3m3         84 64.7125        0.2261         0.0386          0.0708     False     False      False             Weak
monthly_radar_soil_water  ASCENDING_41    tree_cover s1_vv_anom_2019_2025_db era5_swvl1_anom_2019_2025_m3m3         84 72.7799        0.3738         0.0014          0.0035      True      True       True           Robust
monthly_radar_soil_water DESCENDING_77    tree_cover s1_vv_anom_2019_2025_db era5_swvl1_anom_2019_2025_m3m3         81 80.0604        0.4349         0.0003          0.0003      True      True       True           Robust
monthly_radar_soil_water ASCENDING_143    tree_cover s1_vv_anom_2019_2025_db era5_swvl1_anom_2019_2025_m3m3         84 75.1243        0.3535         0.0015          0.0037      True      True       True           Robust
monthly_radar_soil_water  ASCENDING_41    tree_cover s1_vh_anom_2019_2025_db era5_swvl1_anom_2019_2025_m3m3         84 70.8522        0.3776         0.0014          0.0035      True      True       True           Robust
monthly_radar_soil_water DESCENDING_77    tree_cover s1_vh_anom_2019_2025_db era5_swvl1_anom_2019_2025_m3m3         81 78.7472        0.5035         0.0000          0.0000      True      True       True           Robust
monthly_radar_soil_water ASCENDING_143    tree_cover s1_vh_anom_2019_2025_db era5_swvl1_anom_2019_2025_m3m3         84 73.5915        0.3584         0.0014          0.0037      True      True       True           Robust
monthly_radar_soil_water  ASCENDING_41    tree_cover s1_vv_anom_2019_2025_db era5_swvl2_anom_2019_2025_m3m3         84 71.4077        0.3575         0.0014          0.0037      True      True       True           Robust
monthly_radar_soil_water DESCENDING_77    tree_cover s1_vv_anom_2019_2025_db era5_swvl2_anom_2019_2025_m3m3         81 79.8978        0.4441         0.0003          0.0003      True      True       True           Robust
monthly_radar_soil_water ASCENDING_143    tree_cover s1_vv_anom_2019_2025_db era5_swvl2_anom_2019_2025_m3m3         84 74.0206        0.3465         0.0017          0.0037      True      True       True           Robust
monthly_radar_soil_water  ASCENDING_41    tree_cover s1_vh_anom_2019_2025_db era5_swvl2_anom_2019_2025_m3m3         84 69.2664        0.3572         0.0014          0.0037      True      True       True           Robust
monthly_radar_soil_water DESCENDING_77    tree_cover s1_vh_anom_2019_2025_db era5_swvl2_anom_2019_2025_m3m3         81 78.3611        0.5123         0.0000          0.0000      True      True       True           Robust
monthly_radar_soil_water ASCENDING_143    tree_cover s1_vh_anom_2019_2025_db era5_swvl2_anom_2019_2025_m3m3         84 72.3112        0.3518         0.0015          0.0037      True      True       True           Robust
  antecedent_monthly_agg  ASCENDING_41      cropland s1_vv_anom_2019_2025_db           ant_rain_12d_anom_mm         84 84.0000        0.1398         0.3069          0.3069     False     False      False             Weak
  antecedent_monthly_agg DESCENDING_77      cropland s1_vv_anom_2019_2025_db           ant_rain_12d_anom_mm         81 79.9655        0.2208         0.0953          0.0982     False     False      False             Weak
  antecedent_monthly_agg ASCENDING_143      cropland s1_vv_anom_2019_2025_db           ant_rain_12d_anom_mm         84 84.0000        0.0731         0.6102          0.6102     False     False      False             Weak
  antecedent_monthly_agg  ASCENDING_41    tree_cover s1_vv_anom_2019_2025_db           ant_rain_12d_anom_mm         84 84.0000        0.3138         0.0109          0.0109      True      True       True           Robust
  antecedent_monthly_agg DESCENDING_77    tree_cover s1_vv_anom_2019_2025_db           ant_rain_12d_anom_mm         81 80.8707        0.4507         0.0001          0.0001      True      True       True           Robust
  antecedent_monthly_agg ASCENDING_143    tree_cover s1_vv_anom_2019_2025_db           ant_rain_12d_anom_mm         84 84.0000        0.0550         0.6194          0.6194     False     False      False             Weak
