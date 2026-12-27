# Methodological Decisions Log

This document records verified empirical findings, methodological decisions, and pending verification items for the Nagaon District multisensor Earth Observation and hydroclimatic analysis project (`2019–2025`).

---

## Decision 001: Sentinel-2 Overpass Grouping and MGRS Overlap Handling (2019–2025)

**Status:** Proposed (Grouping Key Verified by GEE Metadata Audit; Pending Overlap-Combination and Monsoon-Mask Verification)  
**Scope:** Sentinel-2 L2A (`COPERNICUS/S2_SR_HARMONIZED`) + Cloud Score+ (`GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED`)  
**Study Area & Period:** Nagaon District, Assam (MGRS Tiles `46RDP`, `46RDQ`, `46REQ`), 2019–2025

---

### 1. Verified Findings (Supported by Completed Audits)

1. **January 2020 Granule-Based Cloud-Masking Benchmark (`src/sentinel2/02_cloud_masking.py`):**
   - Evaluated Sen2Cor SCL (excluding classes `[0, 1, 3, 8, 9, 10]`) against Cloud Score+ (`cs_cdf >= 0.60`) over January 2020 (`outputs/tables/sentinel2_cloud_masking_comparison.csv`).
   - In the January 2020 dry-season benchmark and documented single-scene sample inspection (`src/sentinel2/verify_cloud_masking.py`), Cloud Score+ (`cs_cdf >= 0.60`) retained clear water/dark alluvial soil pixels that SCL flagged as cloud shadow (Class 3) and masked diffuse haze/thin cirrus pixels that SCL retained as bare soil/unclassified.
   - **Scope Limitation:** This benchmark was conducted exclusively for January 2020 (winter dry season) and **does not establish Cloud Score+ or SCL performance during monsoon months (JJAS)**.
2. **MGRS Tile-Overlap Double-Counting Problem (`src/sentinel2/verify_cloud_masking.py`):**
   - Nagaon spans three adjacent MGRS tiles (`46RDP`, `46RDQ`, `46REQ`) with ~10 km overlap strips.
   - Counting or compositing ungrouped granules double-counts pixels inside tile-overlap strips, inflating January 2020 maximum valid looks to **22** (SCL) and **20** (Cloud Score+) despite only 12 physical satellite overpasses.
3. **January 2020 Distinct-Overpass Validation (`outputs/tables/sentinel2_distinct_vs_granule_counts.csv`):**
   - Collapsing the **37 granules** in January 2020 into **12 distinct acquisition dates, with one identified acquisition per date**, reduced maximum valid looks to **11** (SCL) and **10** (Cloud Score+), reduced mean looks from **8.48** to **7.22** (SCL) and **8.43** to **7.12** (Cloud Score+), and revealed a zero-observation gap in SCL (Min = **0**, **99.9993%** area with $\ge 1$ look) vs. Cloud Score+ (Min = **2**, **100.00%** area with $\ge 1$ look).
4. **Full-Period Raw Scene Inventory Audit (`outputs/tables/sentinel2_raw_scenes.csv`, 2019–2025):**
   - The 2019–2025 archive contains **3,188 granules** (`46RDQ`: 1,066; `46RDP`: 1,062; `46REQ`: 1,060) across **1,029 distinct UTC calendar dates**, corresponding to **1,044 distinct `(spacecraft, id_part0)` acquisition groups** (`1,029 + 15`).
   - **973 dates** have 3 granules (one per MGRS tile, single `spacecraft`, single `id_part0`, single `id_part1`); **3 dates** (`2025-09-12`, `2025-10-02`, `2025-12-03`) have 1–2 granules; and the remaining **53 dates** (with 4–6 granules) comprise **38 split-segment dates** and **15 dual-acquisition dates** (mutually exclusive, 0 overlap).
5. **Fifteen Dual-Acquisition UTC Dates Identified:**
   - **15 UTC dates** contain two separate satellite acquisitions from different spacecraft and different sensing-start tokens (`id_part0`):
     - `2024-12-11` (6 granules): `Sentinel-2A` (`system:time_start` `1733892060756`–`1733892082418`, `04:41:00.756`–`04:41:22.418` UTC, internal span **21.66 s**) and `Sentinel-2C` (`system:time_start` `1733892087999`–`1733892109749`, `04:41:27.999`–`04:41:49.749` UTC, internal span **21.75 s**). Tile-by-tile, `Sentinel-2C` trails `Sentinel-2A` by **27.24–27.33 s** (~27 s inter-satellite offset); combined with the ~21.7 s swath traversal across the three MGRS tiles, this produces the **48.99 s** (~49 s) total `system:time_start` span across all 6 granules.
     - **14 dates in 2025** (`2025-04-02` to `2025-12-18` at 20-day intervals): `Sentinel-2B` (~`04:31` UTC) and `Sentinel-2A` (~`04:41` UTC), with `system:time_start` spans of ~610–638 s (~10 minutes) between the two spacecraft passes.
6. **Thirty-Eight Split-Segment Dates Identified:**
   - **38 UTC dates** (e.g., `2019-02-16`, `2020-01-02`) contain 4 or 5 granules with duplicate MGRS tiles that share the **same `spacecraft`** and **same sensing-start token (`id_part0`)** in `system:index`, but differ in the second token (`id_part1`, e.g., `20200102T043149_20200102T043308_T46RDP` vs. `20200102T043149_20200102T044108_T46RDP`).
   - **Timestamp Distinction:** The `id_part1` difference reflects separate processing/product-segment timestamps rather than separate satellite overpasses; the exported `system:time_start` values across granules on these 38 dates span 9.9–23.4 s across MGRS tiles.
7. **Live GEE Metadata & Cloud Score+ Audit (`COPERNICUS/S2_SR_HARMONIZED` & `GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED`, 2019–2025):**
   - **Metadata Completeness:** All **3,188** granules have `DATATAKE_IDENTIFIER`, `SENSING_ORBIT_NUMBER`, `SPACECRAFT_NAME`, `MGRS_TILE`, and `system:index` populated (**0** missing/null values).
   - **Grouping Key vs. `DATATAKE_IDENTIFIER`:** `(SPACECRAFT_NAME, id_part0)` produces **1,044** unique acquisition groups, whereas raw `DATATAKE_IDENTIFIER` produces **1,130** unique values because trailing processing-baseline suffixes (e.g., `_N02.11` vs. `_N05.00`) can differ between tiles belonging to the same physical acquisition. **0** raw `DATATAKE_IDENTIFIER` values map to multiple `(SPACECRAFT_NAME, id_part0)` groups, while **86** `(SPACECRAFT_NAME, id_part0)` groups contain multiple raw `DATATAKE_IDENTIFIER` values due to baseline-suffix differences.
   - **Dual-Acquisition & Split-Segment Verification:** All **15** dual-acquisition dates have **2** distinct `DATATAKE_IDENTIFIER` values (`2024-12-11` S2A+S2C share `SENSING_ORBIT_NUMBER = 133`; the 14 dates in 2025 pair S2B on orbit `90` with S2A on orbit `133`). All **38** split-segment dates have **1** `SENSING_ORBIT_NUMBER` and **1** `(SPACECRAFT_NAME, id_part0)` (**35** have 1 `DATATAKE_IDENTIFIER`; **3** have 2 `DATATAKE_IDENTIFIER` values from baseline-suffix differences).
   - **Cloud Score+ `system:index` Linkage:** Out of **3,188** Sentinel-2 granules, Cloud Score+ (`3,187` assets in AOI, `0` duplicates, `7` extra non-matching CS+ IDs) matches **3,180** granules, with **8 missing matches (0.25%)**:
     - `Sentinel-2C`: **206 / 206** matched (**100.0%**, 0 missing).
     - `Sentinel-2A`: **1,408 / 1,409** matched (**1 missing**: `2025-09-26` `20250926T042221_20250926T042221_T46RDQ`).
     - `Sentinel-2B`: **1,566 / 1,573** matched (**7 missing**: all 3 tiles `46RDP`/`46RDQ`/`46REQ` on `2023-03-24`, all 3 tiles on `2023-08-11`, and `46RDQ` on `2024-04-10`).
   - **Operational Limitation:** Full-period scripts must explicitly guard against or filter out the **8** granules lacking `cs_cdf` (including two entire overpasses on `2023-03-24` and `2023-08-11`) so `linkCollection()` followed by `.select("cs_cdf")` does not fail or produce unhandled band errors.

---

### 2. Proposed Methodological Decisions

1. **Reject Grouping by UTC Calendar Date Alone:**
   - Grouping solely by `YYYY-MM-dd` is rejected because it merges two separate satellite acquisitions on the 15 dual-acquisition dates in 2024–2025.
2. **Acquisition Grouping Key (Verified by GEE Metadata Audit):**
   - Group granules into one acquisition using **`(SPACECRAFT_NAME, id_part0)`** (where `id_part0` is the leading `YYYYMMDDTHHMMSS` sensing-start token extracted from `system:index`). Raw `DATATAKE_IDENTIFIER` is rejected as a direct grouping key unless stripped of its `_Nxx.xx` processing-baseline suffix.
   - Under this verified key, all **38 split-segment dates** remain grouped into **one overpass** and all **15 dual-acquisition dates** are cleanly separated into **two overpasses** (**1,044** total acquisitions).
3. **Planned Processing Sequence (Mask-Before-Combine):**
   - **Step 1:** Link `COPERNICUS/S2_SR_HARMONIZED` with `GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED` via `system:index`, explicitly filtering or guarding against the **8** granules missing Cloud Score+ assets.
   - **Step 2:** Apply cloud masking (`cs_cdf >= 0.60`, subject to monsoon verification) to **individual granules first**, before combining tiles.
   - **Step 3:** Combine all masked granules belonging to the same verified acquisition group into one overpass image using an overlap-combination rule to be selected after comparison (`.mosaic()` vs. `.mean()`/`.median()`).
   - **Step 4:** Count each combined acquisition **once per pixel** for valid-observation accounting and multi-year temporal compositing.

---

### 3. Verification Status & Items Pending Verification

- [x] **Verified Earth Engine Acquisition Metadata (`DATATAKE_IDENTIFIER`, `SENSING_ORBIT_NUMBER`, `SPACECRAFT_NAME`):** Verified across all 3,188 granules (2019–2025); `(SPACECRAFT_NAME, id_part0)` confirmed as the clean 1,044-acquisition grouping key.
- [x] **Verified Cloud Score+ `system:index` Linkage (2019–2025):** Verified **3,180 / 3,188** matched (`Sentinel-2C` **206 / 206**); **8** missing granules documented for explicit handling.
- [ ] **Compare Overlap-Combination Methods (`.mosaic()` vs. `.mean()` / `.median()`):** Test whether `.mosaic()`, `.mean()`, and `.median()` over MGRS tile-overlap strips produce significant reflectance or spectral-index differences within single acquisitions, and select the combination method based on that empirical comparison.
- [ ] **Assess Monsoon-Season Masking Performance (JJAS):** Evaluate `cs_cdf >= 0.60` validity and residual cloud/shadow contamination during peak monsoon months (2019–2025), since the January 2020 benchmark does not establish monsoon performance.

---

## Follow-Up Investigations & Decisions (2026-12-12)

The entries below incorporate the completed read-only Sentinel-2 overlap-combination, JJAS monsoon cloud-mask, missing-match fallback, spatial-resolution, and SCL processing-baseline audits. Decision 001 above is preserved as the historical record of the initial inventory and metadata audit.

---

## Decision 002: Sentinel-2 Physical Acquisition Grouping Key (Verified)

**Status:** Verified (`2026-12-12`)

- **Measured Evidence:**
  - Across the 2019–2025 `COPERNICUS/S2_SR_HARMONIZED` archive over Nagaon (**3,188** granules), `(SPACECRAFT_NAME, id_part0)` (where `id_part0` is the leading `YYYYMMDDTHHMMSS` token of `system:index`) yields **1,044** unique physical acquisition groups with **0** missing metadata properties.
  - All **15** dual-acquisition UTC dates (`2024-12-11` S2A+S2C and 14 dates in 2025 pairing S2B+S2A) are cleanly separated into two acquisitions, while all **38** split-segment dates remain unified into one acquisition each.
  - Raw `DATATAKE_IDENTIFIER` produces **1,130** unique values because **86** physical acquisitions contain tiles with differing trailing processing-baseline suffixes (`_Nxx.xx`).
- **Interpretation:** `(SPACECRAFT_NAME, id_part0)` accurately represents physical satellite overpasses over Nagaon, whereas UTC date alone merges dual-spacecraft dates and raw `DATATAKE_IDENTIFIER` splits single overpasses by baseline suffix.
- **Selected Decision:** Use **`(SPACECRAFT_NAME, id_part0)`** as the authoritative acquisition grouping key for all full-period Sentinel-2 processing.
- **Unresolved Limitations:** None for Nagaon (2019–2025).

---

## Decision 003: Same-Acquisition MGRS Overlap Combination (`median()`, Provisionally Supported)

**Status:** Provisionally Supported (`2026-12-12`)

- **Measured Evidence:**
  - Five representative acquisitions (`2019-01-12` clear S2A, `2019-03-15` moderate-cloud S2B, `2024-12-11` S2C on dual-acquisition date, `2019-03-08` 5-granule split-segment S2B, `2019-08-12` monsoon 4-granule split-segment S2B) were evaluated at `20 m` (`EPSG:32646`) strictly on genuine overlapping pixels (`valid_count >= 2`: 490,244 to 1,507,328 px).
  - Reversing granule order in `mosaic()` (`sort("system:index", True)` vs. `False`) changed values in `>88%` to `>99.9%` of overlapping pixels. On `2019-03-15` (moderate cloud), `mosaic()` order reversal produced 95th-percentile `|diff|` of **0.0520** (`B2`), **0.0299** (`B4`), **0.1650** (`NDVI`, RMSE 0.0729), and **0.2402** (`MNDWI`, RMSE 0.1064).
  - `mean()` and `median()` were identical (`0` difference) on all 4 acquisitions with `valid_count == 2` overlap, and agreed to `0.0000` median `|diff|` (`93.34%–93.43%` exact zero; max P95 `0.0011` reflectance, `0.0061` indices) on `2019-03-08` (`100,407` pixels with `valid_count >= 3`).
- **Interpretation:** Uncontrolled `mosaic()` introduces arbitrary, non-reproducible tile-order bias in MGRS overlap strips—especially near cloud edges. Both `mean()` and `median()` are order-invariant, and `median()` provides minor outlier protection when split-segment acquisitions yield $\ge 3$ overlapping granules.
- **Selected Decision:** Reject uncontrolled `mosaic()`. Use **`median()`** (after per-granule cloud masking) to combine overlapping MGRS granules belonging to the same `(SPACECRAFT_NAME, id_part0)` acquisition.
- **Unresolved Limitations:** Only **5 representative acquisitions** (out of 1,044) were tested; full-archive overlap sensitivity across all 1,044 acquisitions has not been exhaustively measured.

---

## Decision 004: Primary Monsoon Cloud Mask & Missing Cloud Score+ Fallback (Supported / Verified)

**Status:** Primary Mask Supported for JJAS Seasonal Compositing; Missing-Match Fallback Verified (`2026-12-12`)

- **Measured Evidence (JJAS 2019–2025 Coverage at `100 m`, `EPSG:32646`):**
  - Across all 7 JJAS seasons (June 1 – September 30, 2019–2025), Cloud Score+ (`cs_cdf >= 0.60`, one look per physical acquisition) achieved **100.00%** district area with $\ge 1$ valid observation (`0.00%` zero-observation area) and **93.95%–99.89%** area with $\ge 5$ valid observations:
    - `2019`: mean `13.24`, med `14`, min `1`, max `23`, $\ge 10$: `83.35%` (`CS+` only)
    - `2020`: mean `9.75`, med `10`, min `1`, max `19`, $\ge 10$: `59.44%` (`CS+` only)
    - `2021`: mean `13.25`, med `14`, min `1`, max `24`, $\ge 10$: `80.19%` (`CS+` only)
    - `2022`: mean `14.20`, med `15`, min `1`, max `28`, $\ge 10$: `84.65%` (`CS+` only)
    - `2023`: mean `13.51`, med `14`, min `2`, max `22`, $\ge 10$: `83.23%` (`CS+` only)
    - `2024`: mean `12.55`, med `13`, min `1`, max `23`, $\ge 10$: `79.11%` (`CS+` only)
    - `2025` (**corrected with explicit `SCL` fallback** on `1` unmatched granule): mean **`15.15`**, median **`15`**, min **`3`**, max **`28`**, $\ge 1$: **`100.00%`**, $\ge 3$: **`100.00%`**, $\ge 5$: **`99.89%`**, $\ge 10$: **`89.72%`**, $0$ obs: **`0.00%`** (vs. `14.58` mean and `89.08%` $\ge 10$ obs without fallback).
  - **Missing Cloud Score+ Fallback Verification (`20 m`, `EPSG:32646`):** After `s2.linkCollection(cs, ["cs", "cs_cdf"])`, Earth Engine still attaches empty/all-masked `"cs"` and `"cs_cdf"` band names to unmatched images, causing `img.bandNames().contains("cs_cdf")` to evaluate `True` and silently skip fallback. Using explicit `system:index` membership (`cs_ids.contains(system:index)`) correctly routed the unmatched granules to `SCL`:
    - `2023-08-11` (3 unmatched `S2B` granules, ~100% cloudy): recovered `+171` px (`+0.0026%` of Nagaon on that date; negligible `<0.0001` look change in 2023 JJAS seasonal mean).
    - `2025-09-26` (1 unmatched `S2A` granule `46RDQ`, 2.08% cloud): recovered **`+3,740,884` px** (`+57.7839` percentage points on that date, raising coverage from `33.65%` to `91.44%`).
  - **20 m vs. 100 m Subregion Check (`JJAS 2020`):** `100 m` reductions without prior `.reduceResolution()` sample the image pyramid at 100 m pixel centers rather than computing area-weighted sub-pixel fractions. Over a ~15 km × 16 km central plains subregion (`JJAS 2020`), `100 m` (`mean=10.19`, `>=5: 99.37%`, `min=3`) and `20 m` (`mean=10.21`, `>=5: 99.46%`, `min=2`) agreed within `0.09` pp on thresholds, while `min_obs` dropped by 1 look at native `20 m`.
- **Interpretation:** Cloud Score+ (`cs_cdf >= 0.60`) provides temporally consistent seasonal JJAS coverage across 2019–2025 without zero-observation gaps at the seasonal scale. Explicit `system:index` matching is mandatory so clear unmatched granules such as `2025-09-26` `46RDQ` are recovered via `SCL` rather than silently dropped.
- **Selected Decision:**
  1. Adopt **Cloud Score+ (`cs_cdf >= 0.60`)** as the primary mask for Sentinel-2 compositing and index extraction.
  2. Detect unmatched granules via **explicit `system:index` membership** against `GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED`, and apply **`SCL` masking (excluding `[0, 1, 3, 8, 9, 10]`)** as a fallback **only** to those unmatched granules.
- **Unresolved Limitations:**
  - The 2019–2025 district JJAS coverage statistics above are **100 m pyramid-sampled estimates**, not sub-pixel area-weighted fractions; isolated `<100 m` cloud/shadow holes may be smoothed.
  - On `2022-07-02`, `CS+` and `SCL` disagreed on `15.09%` of the district (`11.51%` `CS+`-only, concentrated at `15.56%` in `cropland`; `3.58%` `SCL`-only along cloud fringes); without ground truth, residual cumulus shadow-edge contamination at `cs_cdf = 0.60` remains an unquantified uncertainty.

---

## Decision 005: Empirical Record of SCL Processing-Baseline Behaviour

**Status:** Documented Empirical Observation (`2026-12-12`)

- **Measured Evidence:**
  - In JJAS 2019–2021, `97.3%–97.4%` of `COPERNICUS/S2_SR_HARMONIZED` granules carried `N02.xx`/`N03.xx` baselines (`SCL` mean JJAS obs: `11.26–15.17`, higher than `CS+` `9.75–13.25`). Starting in JJAS 2022–2025, `100%` of granules carried `N04.00`/`N05.xx` baselines (`SCL` mean obs dropped to `9.78–12.88`, below `CS+` `12.55–15.15`).
  - Across four comparable ~41–46% cloud JJAS acquisitions (`2019-08-02` `N02.13`, `2021-06-22` `N03.00`, `2022-07-02` `N04.00`, `2024-08-25` `N05.11`), `N04.00`/`N05.11` showed substantially lower `c7_unclass` (`5.0%–5.5%` vs. `13.8%–14.4%`), higher `c8_medCld` (`12.6%–15.7%` vs. `5.4%–5.5%`), higher `c3_shadow` (`7.0%–11.5%` vs. `1.5%–4.2%`, reaching `15.55%` in `cropland` on `2022-07-02`), and `0.00%` `c10_cirrus` (vs. `1.7%–2.4%`). Notably, `2019-08-02` (`N02.13`) and `2022-07-02` (`N04.00`) had nearly identical `CS+` clear fractions (`57.81%` vs. `57.48%`), yet `SCL` valid fraction dropped by `12.76` percentage points (`62.31% -> 49.55%`).
- **Interpretation:** The measured `SCL` class-distribution differences and post-2021 drop in `SCL` valid coverage are **associated with** the `N04.00`/`N05.xx` processing-baseline transition, though **causation is not established** (scene-level weather, cloud morphology, and surface flood state also vary between dates).
- **Selected Decision:** Do not rely on `SCL` as the primary multi-year mask across 2019–2025; restrict `SCL` strictly to fallback on the 8 unmatched `CS+` granules.
- **Unresolved Limitations:** Class-level `SCL` differences were measured on four representative acquisitions rather than every scene in the 3,188-granule archive, and interannual weather/surface variability cannot be fully decoupled from baseline changes without paired dual-baseline reprocessing of identical scenes.

---

## Decision 006: Remaining Implementation Requirements for Full-Period Sentinel-2 Processing

**Status:** Pending Implementation (`2026-12-12`)

Before executing full-period (2019–2025) Sentinel-2 spectral index extraction (`NDVI`, `NDWI`, `MNDWI`, `NDTI`), the pipeline must satisfy the following requirements:

1. **Native-Resolution Index Calculation & 10 m / 20 m Grid Alignment:**
   - Optical reflectance bands (`B2, B3, B4, B8` at 10 m; `B11, B12` at 20 m) must be scaled by `10000.0` (while keeping `SCL` and `cs_cdf` unscaled) and reduced at native `20 m` resolution aligned to the ESA WorldCover 2020 pure-strata masks (`cropland`, `tree_cover`, `water_wetland`).
2. **Monthly and Seasonal Valid-Observation Reporting:**
   - Every monthly and seasonal (`DJF`, `MAM`, `JJAS`, `ON`) stratum record must report both valid physical acquisition counts and spatial `valid_fraction` (fraction of pure stratum pixels with $\ge 1$ valid observation).
3. **Monthly Cloud-Coverage Limitations (June–July):**
   - Because peak monsoon months (June: `1.86%` clear scenes; July: `2.57%` clear scenes) suffer severe optical occlusion, monthly index values in June–July must be flagged when `valid_fraction` is low, and seasonal `JJAS` composites must be retained alongside monthly series to avoid biased regional means from small clear slivers.
4. **GEE Memory and Restricted Noncommercial Compute Constraints:**
   - Interactive `20 m` reductions over full-season `JJAS 2025` (`62` acquisitions / `184` granules) hit `User memory limit exceeded`, and the `satellite-earth-observation` project has entered restricted noncommercial compute quota mode. Full-period extraction must therefore process in small temporal chunks (e.g., month-by-month or year-by-year batches with `tileScale >= 4`), avoid unnecessary `.getInfo()` round-trips, and combine reducers where possible.

---

## Decision 007: Shared WorldCover/Sentinel-1/Sentinel-2 Analysis Grid

**Date:** `2026-12-12`  
**Status:** Selected for Analysis Grid; Resampling Implementation Pending (`2026-12-12`)

- **Measured Evidence:**
  - **WorldCover Source (`ESA/WorldCover/v100`):** `EPSG:4326`, native affine transform `[8.333333333333333e-05, 0, -180, 0, -8.333333333333333e-05, 84]`, nominal scale `9.2766 m` (`~89.24 m²` actual cell area near Nagaon).
  - **Existing Pure-Strata Masks:** `EPSG:4326`, affine transform `[0.0001796630568239043, 0, 0, 0, -0.0001796630568239043, 0]`, nominal scale `20 m` (actual cell area near Nagaon: `~356.94 m²`).
  - **Sentinel-1 Alignment:** Existing Sentinel-1 stratified reductions (`src/sentinel1/03_stratified_timeseries.py`) use these exact `EPSG:4326`, nominal `20 m` pure-strata masks.
  - **Cross-Grid Cropland Pixel Count Audit:**
    - Existing cropland mask evaluated on existing `EPSG:4326` grid: **`3,691,417`** pixels.
    - Existing `EPSG:4326` cropland mask re-evaluated on `EPSG:32646` (`20 m`): **`3,293,065`** pixels.
    - Rebuilding the $\ge 80\%$ purity mask directly on `EPSG:32646` (`20 m`): **`3,282,291`** pixels.
    - Discrepancy between re-evaluating the existing mask on UTM vs. rebuilding on UTM: **`10,774` pixels (`~0.33%`)**.
- **Interpretation:**
  - The existing `EPSG:4326` grid has geographically rectangular cells (`~17.9 m × 20.0 m`, `~356.94 m²` near Nagaon) rather than square UTM (`400 m²`) cells.
  - Reprojecting an already-thresholded binary mask to UTM is not equivalent to rebuilding the $\ge 80\%$ purity mask directly on a UTM grid.
  - Switching to a UTM grid would alter stratum membership and require reprocessing and revalidating completed Sentinel-1 and WorldCover outputs under restricted GEE compute quota.
- **Selected Decision:**
  - Preserve the existing **`EPSG:4326`, nominal `20 m`** WorldCover/Sentinel-1 grid for Sentinel-2 stratified reductions.
  - Do not regenerate existing WorldCover strata or Sentinel-1 results merely to obtain square UTM cells.
  - Explicitly document the shared `EPSG:4326` grid, affine transform, and actual `~356.94 m²` pixel area in all Sentinel-2 outputs and documentation.
- **Unresolved Implementation Requirement:**
  - Verify and document Earth Engine resampling behaviour for continuous Sentinel-2 reflectance bands (and Sentinel-1 backscatter) when evaluated on the shared `EPSG:4326`, nominal `20 m` grid.
  - Keep categorical masks (`SCL`, WorldCover) on nearest-neighbour resampling.
  - Do not assume that `scale=20` alone guarantees exact grid alignment; specify the verified projection/transform (`crs="EPSG:4326"` / transform) explicitly where necessary.

---

## Decision 008: January 2020 Pilot Audit & Pre-Scaling Revisions

**Date:** `2026-12-12`  
**Status:** Validated Pilot Findings; Proposed Implementation Revisions (`2026-12-12`)

### 1. Validated Pilot Findings (`src/sentinel2/03_pilot_jan2020_indices.py`)
- **Acquisition Grouping & Compositing:** Confirmed `(SPACECRAFT_NAME, id_part0)` collapsed `37` January 2020 granules into `12` physical acquisitions, median-combined overlapping granules per acquisition, computed `NDVI`, `NDWI`, `MNDWI`, and turbidity-proxy `NDTI` per acquisition before monthly median compositing, and counted distinct physical acquisitions per pixel (`Max = 10`, matching the audited benchmark).
- **Cloud Score+ Matching:** Explicit `system:index` membership confirmed `37/37` matched granules (`0` SCL fallback executions in Jan 2020).
- **Unweighted Reducers & Shared Grid:** Explicit `EPSG:4326` (`SHARED_TRANSFORM`) with `.unweighted()` on both stratum denominators and reductions yielded exact `valid_fraction = 1.000000` (`zero_obs_pixels = 0`) across all 5 strata.

### 2. Audit Concerns & Proposed Implementation Revisions
1. **Cloud-Boundary Resampling Order:**
   - *Concern:* Applying `.resample("bilinear")` before `.updateMask(valid_mask)` allows masked cloudy pixels to contribute to bilinear neighborhoods of adjacent valid pixels along cloud edges.
   - *Revision:* Apply `.updateMask(valid_mask)` **before** `.resample("bilinear")` on scaled continuous optical bands (`B2, B3, B4, B8, B11`), while keeping categorical masks (`SCL`, `cs_cdf` threshold, WorldCover strata) on nearest-neighbour resampling.
2. **GEE Request Count Before Scaling (15/month $\rightarrow$ 1–2/month):**
   - *Concern:* The initial pilot made `15` separate `reduceRegion().getInfo()` calls per month (`3` per stratum $\times$ `5` strata), which would total `1,260` requests across 84 months under restricted noncommercial quota.
   - *Revision:* Compute static `total_stratum_pixels` once across all 5 strata in a single multi-band reduction, and pack all 5 strata $\times$ 4 indices and `valid_acq_count` into multi-band images reduced in 1–2 requests per month, tracking valid pixel counts separately for each index.
3. **Negative Harmonized Surface Reflectance:**
   - *Concern & Clarification:* Earth Engine's `normalizedDifference()` automatically masks pixels where either input band is negative (rather than producing out-of-range ratios). Rather than blindly clamping indices, the pilot will first inspect and quantify whether negative reflectance (`< 0.0`) occurs in `B2, B3, B4, B8, B11` across strata in January 2020 and whether it reduces per-index valid pixel counts.

---

## Decision 009: July 2025 Monsoon Stress-Test Validation (`src/sentinel2/03_pilot_jan2020_indices.py`)

**Date:** `2026-12-12`  
**Status:** Validated Monsoon Stress-Test (`2026-12-12`)

- **Measured Stress-Test Evidence (July 2025, `N05.11` Baseline, `S2A` + `S2B` + `S2C`):**
  - **Acquisitions & Cloud Score+ Matching:** `51` granules collapsed into `17` physical acquisitions (`0` duplicate `acq_key`), cleanly separating the dual-acquisition dates `2025-07-11` (`S2A` + `S2B`) and `2025-07-31` (`S2A` + `S2B`). All `51/51` granules matched Cloud Score+ (`0` unmatched, `0` SCL fallback).
  - **Per-Acquisition District Coverage:** `4` acquisitions (`2025-07-01`, `2025-07-06`, `2025-07-16`, `2025-07-28`) had `0` valid pixels (`0.00%` district coverage), and `4` more (`2025-07-08`, `2025-07-09`, `2025-07-19`, `2025-07-24`) had `<15%` coverage (`1.68%–14.48%`). Most July 2025 coverage came from `2025-07-11` (`78.68%`, `82.96%`) and `2025-07-31` (`86.21%`, `91.12%`).
  - **Stratum Coverage & Valid Acquisition Counts (vs. Jan 2020):**
    - `cropland`: `valid_fraction = 0.999961` (`145` zero-obs px), `valid_acq_count` mean `4.61` (med `4`, min `0`, max `10`) vs. Jan 2020 mean `7.50`.
    - `tree_cover`: `valid_fraction = 0.996476` (`7,448` zero-obs px), `valid_acq_count` mean `3.95` (med `4`, min `0`, max `10`) vs. Jan 2020 mean `6.61`.
    - `water_wetland`: `valid_fraction = 1.000000` (`0` zero-obs px), `valid_acq_count` mean `3.69` (med `3`, min `1`, max `9`) vs. Jan 2020 mean `5.37`.
    - `built_up` (*exploratory*): `valid_fraction = 0.998222` (`79` zero-obs px), mean `4.32` (med `4`, min `0`, max `9`).
    - `other` (*exploratory*): `valid_fraction = 0.999782` (`62` zero-obs px), mean `4.40` (med `4`, min `0`, max `9`).
  - **Negative Reflectance & Per-Index Counts:** `0` negative (`< 0.0`) reflectance pixels detected across all 5 optical bands and all 5 strata; `NDVI`, `NDWI`, `MNDWI`, and `NDTI` had identical `valid_pixels` per stratum and remained within `[-1.0, +1.0]` (`0` NaNs, `0` duplicates).
- **Interpretation:** The revised v2 pipeline handles peak-monsoon cloud occlusion, 3-spacecraft (`S2A/S2B/S2C`) dual-acquisition dates, `N05.11` processing baseline, zero-observation pixels, and batched 2-request monthly reductions without memory errors or `NaN` failures.
- **Unresolved Caveat:** Even though July 2025 achieved `>99.6%` spatial `valid_fraction`, valid looks were heavily concentrated on two dates (`2025-07-11` and `2025-07-31`), and `2019–2024` JJAS months (with 2 satellites instead of 3) may exhibit lower `valid_fraction`—reinforcing Decision 006's requirement to report `valid_fraction` and `valid_acq_count` for every month and retain seasonal `JJAS` composites.

---

## Decision 010: Descriptive Temporal Sampling & Distinct-Date Diagnostics (`src/sentinel2/03_pilot_jan2020_indices.py`)

**Date:** `2026-12-12`  
**Status:** Diagnostics Implemented; Quality Thresholds Proposed Only (`2026-12-12`)

### 1. Implemented Diagnostics (Descriptive Only — Zero Extra GEE Requests)
- **Frequency Histogram Integration:** Combined `ee.Reducer.frequencyHistogram()` into the existing 5-band `valid_acq_count` reduction (`Request B`), requiring **0 additional GEE requests** and adding negligible memory overhead because `valid_acq_count` is integer-valued (`0..20`).
- **Observation-Count Categories Recorded Per Stratum:** Pixel counts and percentages for `0`, `1`, `2–3`, `4–7`, and `>= 8` valid physical acquisitions (`sentinel2_pilot_{tag}_temporal_sampling.csv`), verified to sum to `100.00%` of `total_stratum_pixels` (`hist_sum_pixels == total_stratum_pixels`).
- **Physical Acquisitions vs. Distinct UTC Dates:** Explicitly separated `physical_acquisitions_total` / `physical_acquisitions_valid` from `distinct_utc_dates_total` / `distinct_utc_dates_valid` so dual-spacecraft dates (`2025-07-11`, `2025-07-31`) are not double-counted as separate calendar dates:
  - **January 2020 (`jan2020_diag`):** `12` physical acquisitions (`10` valid) across `12` distinct UTC dates (`10` valid). `0%` zero-obs across all strata; `30.52%–63.59%` of pixels achieved `>= 8` looks.
  - **July 2025 (`jul2025_diag`):** `17` physical acquisitions (`13` valid) across `15` distinct UTC dates (`11` valid). `0` obs ranged `0.000%–0.352%`, `1` obs `0.501%–4.547%`, `2–3` obs `15.984%–56.755%`, `4–7` obs `41.840%–80.552%`, and `>= 8` obs `0.905%–3.445%`.

### 2. Proposed Quality Thresholds (Not Hard-Coded in Extraction)
- No hard exclusion thresholds are enforced during extraction; all monthly and seasonal records will be exported with full descriptive `valid_fraction`, `distinct_utc_dates_valid`, and observation-count histogram columns so downstream correlation/trend analyses can apply sensitivity filters transparently (e.g., flagging months where `valid_fraction < 0.50` or `distinct_utc_dates_valid < 2`).

---

## Decision 011: Approved Full-Period Sentinel-2 Production Architecture (`2019–2025`)

**Date:** `2026-12-12`  
**Status:** Architecture Approved (`2026-12-12`); Production Execution Pending Controlled Validation

### 1. Basis in Experimentally Validated Findings (Decisions 001–010)
- All scientific choices in the production pipeline inherit directly from validated pilot and audit results: `(SPACECRAFT_NAME, id_part0)` grouping (`1,044` acquisitions across `3,188` granules), Cloud Score+ (`cs_cdf >= 0.60`) with explicit `system:index` `SCL` fallback (`8` unmatched granules), per-granule masking before `median()` overlap combination, mask-before-bilinear-resampling (`SHARED_CRS = "EPSG:4326"`, `SHARED_TRANSFORM`), acquisition-level index computation (`NDVI`, `NDWI`, `MNDWI`, turbidity-proxy `NDTI`) before temporal compositing, and `.unweighted()` multi-band reductions.

### 2. Approved Production Design Decisions (`04_extract_s2_indices_2019_2025.py` & `validate_s2_indices.py`)
1. **Monthly & Seasonal Composites From Physical Acquisitions:**
   - `84` monthly (`2019-01`..`2025-12`) and `28` seasonal (`DJF`, `MAM`, `JJAS`, `ON` for `2019..2025`) composites are built directly from underlying physical-acquisition index collections (`acq_indices_col`), never by averaging monthly medians.
   - **DJF Boundary Convention:** `DJF YYYY` spans `Dec (YYYY-1)` + `Jan YYYY` + `Feb YYYY`. `DJF 2019` is preserved as a partial `Jan–Feb 2019` season (`is_complete_season = False`; Dec 2018 is not retrieved). `Dec 2025` is retained in monthly outputs only (`DJF 2026` is outside seasonal scope).
2. **Unambiguous Coverage & NDVI-Based Sampling Fields:**
   - Spatial coverage is tracked per index (`{idx}_valid_pixels`, `{idx}_zero_obs_pixels`, `{idx}_valid_fraction`, `{idx}_flag_low_spatial_coverage`), while temporal acquisition histograms (`ndvi_valid_acq_count_*`, `ndvi_obs_0_px`..`ndvi_obs_ge8_px`) are explicitly labeled NDVI-based. Proposed quality flags (`*_flag_low_spatial_coverage`, `flag_sparse_dates`) remain descriptive only.
3. **Cross-Year Lazy Reconstruction, Checkpointing & Manifests:**
   - Collection graph construction (`build_lazy_acq_collection`) is decoupled from metadata/coverage `.getInfo()` extraction (`extract_monthly_acq_inventory`), allowing `Dec (Y-1)` to be reconstructed lazily on resume with **0** extra `.getInfo()` calls and **0** repeated coverage queries.
   - Each year writes `4` atomic CSVs (`s2_monthly_{year}`, `s2_seasonal_{year}`, `s2_sampling_{year}`, `s2_acquisitions_{year}`) and a versioned `manifest_{year}.json` (pipeline/schema version, `config_fingerprint`, expected keys, row counts, SHA-256 checksums) **only after** validation passes. Incompatible `config_fingerprint` values raise an error rather than silently overwriting checkpoints.
4. **Memory-Fallback & Retry Separation:**
   - `gee_with_retry()` retries transient HTTP/timeout errors (`max_retries = 4`) but **immediately propagates** `"User memory limit exceeded"` so `reduce_window_stats()` triggers a 5-stratum spatial fallback (`tileScale=16`) preserving identical grids, masks, and definitions.
   - Structural GEE request budget: **`393`** baseline (`1` startup + `336` monthly + `56` seasonal) up to **`463`** worst-case if all `7` `JJAS` seasons require 5-stratum fallback on both Requests A and B (transient retries tracked separately).

---

## Decision 012: Controlled Validation Results (Jan 2020 Parity & JJAS 2025 Stress Test)

**Date:** `2026-12-12`  
**Status:** Controlled Validation Complete (`2026-12-12`)

### 1. Observed Validation Evidence (Outputs Written to Temporary Scratch Directory)
- **Test 1 — January 2020 Parity (`initial_tile_scale=4`, `12.3s`, `4` monthly GEE requests + `1` startup):**
  - Exact `0` difference against [sentinel2_pilot_jan2020_diag_acquisitions.csv](file:///e:/satellite-earth-observation/outputs/tables/sentinel2_pilot_jan2020_diag_acquisitions.csv), [sentinel2_pilot_jan2020_diag_stratified_indices.csv](file:///e:/satellite-earth-observation/outputs/tables/sentinel2_pilot_jan2020_diag_stratified_indices.csv), and [sentinel2_pilot_jan2020_diag_temporal_sampling.csv](file:///e:/satellite-earth-observation/outputs/tables/sentinel2_pilot_jan2020_diag_temporal_sampling.csv) across all 12 acquisitions, `distinct_utc_dates_valid`, all 5 histogram bins, all 4 per-index valid pixel counts, and all 20 index statistics (`max |diff| = 0.0` floating-point exact).
- **Test 2 — `JJAS 2025` Stress Test (`initial_tile_scale=8`, `237.5s`, `10` structural requests: `4` meta + `4` cov + `2` seasonal stats):**
  - Processed all `62` physical acquisitions (`50` with $>0$ valid district px), `184` granules, and `55` distinct UTC dates in **1** Request A call and **1** Request B call (`0` memory errors, `0` fallback calls, `0` transient retries, `0` NaNs).
  - Measured `JJAS 2025` NDVI valid acquisition means: `cropland` `16.10` (min `4`, max `28`), `tree_cover` `14.08` (min `2`, max `28`), `water_wetland` `14.38` (min `6`, max `27`), `built_up` `15.13` (min `5`, max `27`), `other` `15.97` (min `4`, max `28`).
  - **Observed `+1` Pixel `tileScale` Boundary Discrepancy:** `JJAS 2025` (`tileScale=8`) returned `NDVI_valid_pixels = 3,691,418` (`cropland`) and `185,492` (`water_wetland`) vs. `tot_px = 3,691,417` and `185,491` computed at `tileScale=4` (`+1` boundary pixel, `0.00003%`–`0.0005%`).

### 2. Root Cause & Harmonized `tileScale` Fix (`2026-12-12`)
- **Root Cause Verified (`task-2401`):** Even with `.clip(aoi)`, Earth Engine's `reduceRegion(..., geometry=aoi, tileScale=...)` partitions the polygon into internal compute tiles whose split boundaries depend on `tileScale`. Across `tileScale=4`, `8`, and `16`, boundary-tie rasterization shifts `cropland` by `1` pixel (`3,691,417` at `tileScale=4` vs. `3,691,418` at `tileScale=8` vs. `3,691,417` at `tileScale=16`) and `water_wetland` by `1` pixel (`185,491` at `tileScale=4` vs. `185,492` at `tileScale=8`/`16`).
- **Harmonized Methodology (`src/sentinel2/04_extract_s2_indices_2019_2025.py`):** Preserved the exact `EPSG:4326` grid, `SHARED_TRANSFORM`, AOI, and stratum definitions, and matched each reduction's `total_stratum_pixels` denominator to the exact `tileScale` used for that reduction (`tot_px_by_scale` precomputed for `tileScale=4` and `8` at startup, plus lazy `16` only if memory fallback triggers).
- **Re-Verified `JJAS 2025` Controlled Test (`22.5s`):** Confirmed `valid_pixels <= total_stratum_pixels`, `valid_pixels + zero_obs_pixels == total_stratum_pixels`, `valid_fraction == 1.0`, `ndvi_hist_sum_pixels == total_stratum_pixels`, and `ndvi_obs_0_px == NDVI_zero_obs_pixels` hold strictly (`0` pixel discrepancy) across all 5 strata and all 4 indices (`cropland`: `3,691,418 / 3,691,418`; `water_wetland`: `185,492 / 185,492`). All January 2020 and earlier pilot outputs (`tileScale=4`) remain completely unchanged.

---

## Decision 013: Stage 1 Hydroclimatic Baseline and Anomaly Methodology (2019–2025)

**Date:** `2026-12-13`  
**Status:** Proposed Analytical Methodology (Stage 1)

### 1. Input Provenance & Separation of Products
- **Observed/Merged Satellite-Gauge Precipitation (`UCSB-CHG/CHIRPS/DAILY`, ~5.5 km):** [chirps_daily_rainfall_2019_2025.csv](file:///e:/satellite-earth-observation/outputs/tables/chirps_daily_rainfall_2019_2025.csv) (`2,574` daily records, `2018-12-15` to `2025-12-31`, `mm/day`).
- **Modeled Reanalysis Soil Water (`ECMWF/ERA5_LAND/DAILY_AGGR`, ~9 km, ~30–35 cells over Nagaon):** [era5_land_daily_soil_water_2019_2025.csv](file:///e:/satellite-earth-observation/outputs/tables/era5_land_daily_soil_water_2019_2025.csv) (`2,557` daily records, `2019-01-01` to `2025-12-31`, `soil_water_layer_1_m3m3` [0–7 cm] and `soil_water_layer_2_m3m3` [7–28 cm] in $\text{m}^3/\text{m}^3$).
- **Historical Rainfall Climatology:** [precipitation_annual_cycle.csv](file:///e:/satellite-earth-observation/outputs/tables/precipitation_annual_cycle.csv) provides `CHIRPS_Clim_1991_2020_mm` (30-year 1991–2020 monthly mean CHIRPS totals in `mm/month`, computed in `audit_data_feasibility.py`) and `ERA5_Land_Mean_2019_2025_mm` (2019–2025 monthly mean ERA5-Land `total_precipitation_sum` in `mm/month`).
- CHIRPS rainfall and ERA5-Land modeled soil water are kept strictly distinct in naming, units, and interpretation; ERA5-Land is treated as district-scale modeled hydrology, not parcel- or stratum-level observations.

### 2. Temporal Aggregation & Cross-Year `DJF` Convention
- **Monthly (`84` rows, `2019-01`..`2025-12`):** CHIRPS monthly totals (`sum(rainfall_mm)` in `mm/month`); ERA5-Land monthly means (`mean(swvl1)`, `mean(swvl2)` in $\text{m}^3/\text{m}^3$).
- **Annual (`7` rows, `2019..2025`):** CHIRPS annual totals (`mm/year`); ERA5-Land annual means ($\text{m}^3/\text{m}^3$).
- **Seasonal (`28` rows, `DJF`, `MAM`, `JJAS`, `ON` for `2019..2025`):**
  - `DJF YYYY` spans `Dec (YYYY-1)` + `Jan YYYY` + `Feb YYYY`, matching the Sentinel-2 production `DJF` convention (Decision 011).
  - **`DJF 2019` Partial Boundary:** Because ERA5-Land begins `2019-01-01` and the study period begins `2019-01-01`, `DJF 2019` uses `Jan–Feb 2019` only (`59` days) and is explicitly flagged `is_complete_season = False` (while `2020–2025` `DJF` and all `MAM`, `JJAS`, `ON` seasons have `is_complete_season = True`).
  - `Dec 2025` is retained in monthly (`2025-12`) and annual (`2025`) outputs only; `DJF 2026` is outside the 2019–2025 seasonal scope.

### 3. Reference Periods & Anomaly Definitions
- **Short-Period (2019–2025) Anomalies:** Monthly, seasonal, and annual anomalies for both CHIRPS and ERA5-Land `swvl1`/`swvl2` are computed as `observed - mean_2019_2025` for the corresponding calendar month, season, or 7-year annual mean (with `DJF` 2019–2025 mean computed over complete `DJF 2020–2025` for `DJF`? *Analytical choice:* compute the `DJF` 7-year reference mean from complete `DJF 2020–2025` only so partial `DJF 2019` does not bias the `DJF` baseline downward, while still reporting `DJF 2019` absolute values and marking its anomaly/flag as partial). All columns explicitly note the short 2019–2025 reference period, not 30-year climate normals.
- **Historical CHIRPS Comparison (`1991–2020`):** Where `CHIRPS_Clim_1991_2020_mm` is available, CHIRPS 2019–2025 monthly, seasonal, and annual totals are also compared against the 1991–2020 CHIRPS climatology (`chirps_anom_vs_1991_2020_mm` and `chirps_pct_of_1991_2020`), using `Jan+Feb` (`28.52 mm`) for partial `DJF 2019`. No 1991–2020 climatology is fabricated for ERA5-Land soil water.

---

## Decision 014: Stage 2 Sentinel-2 Seasonal and Interannual Climatology & Anomaly Methodology (2019–2025)

**Date:** `2026-12-13`  
**Status:** Proposed Analytical Methodology (Stage 2)

### 1. Core Strata & Indices
- Analysis is restricted to the three primary WorldCover strata: `cropland`, `tree_cover`, and `water_wetland`. Exploratory strata (`built_up`, `other`) are excluded from primary climatology/anomaly tables and figures.
- All four validated indices (`NDVI`, `NDWI`, `MNDWI`, `NDTI`) are analyzed in their original dimensionless normalized-difference units (`[-1, 1]`). `NDTI` is interpreted strictly as a relative turbidity-related proxy, not calibrated suspended sediment concentration.

### 2. Climatology & Equal-Weight Averaging
- Input values (`{IDX}_median` in `sentinel2_stratified_indices_monthly.csv` and `sentinel2_stratified_indices_seasonal.csv`) are already **spatial medians of pixel-wise temporal medians** of acquisition-level indices within each month/season and stratum.
- **Equal-Year / Equal-Season Averaging:** Climatological means (`{IDX}_clim_2019_2025_mean`) are computed as the **unweighted arithmetic mean** across the 7 years (`n = 7` for all 12 calendar months and for `MAM`, `JJAS`, `ON`; `n = 6` for complete `DJF 2020–2025`). Years are not weighted by valid acquisition count or valid pixel count so that dry-year/cloud-free years do not dominate the multi-year reference; instead, sampling diagnostics are carried alongside every row for transparent interpretation.
- **Short-Period Reference Caveat:** These climatologies represent 7-year (`2019–2025`, or 6-year `2020–2025` for `DJF`) study-period baselines, **not** 30-year climate normals.

### 3. Anomaly Definitions & Partial `DJF 2019` Handling
- **Monthly anomalies (`252` rows):** `observed {IDX}_median - {IDX}_clim_2019_2025_mean` for the matching `(month, stratum)`. All 84 months (`2019-01`..`2025-12`) are retained.
- **Seasonal anomalies (`84` rows):** `observed {IDX}_median - {IDX}_clim_2019_2025_mean` for the matching `(season, stratum)`.
- **Exclusion of Partial `DJF 2019`:** Because `DJF 2019` includes `Jan–Feb 2019` only (`is_complete_season = False`, missing `Dec 2018`), `DJF 2019` is **excluded** from the `DJF` climatological reference (`n = 6` complete `DJF 2020–2025` seasons) and its seasonal anomaly columns (`{IDX}_anom_2019_2025`) are set to `NaN` so partial and complete `DJF` composites are not conflated.

### 4. Observation-Availability Diagnostics
- Every monthly and seasonal row retains `physical_acquisitions_total`, `physical_acquisitions_valid`, `distinct_utc_dates_total`, `distinct_utc_dates_valid`, `ndvi_valid_acq_count_{mean,median,min,max}`, and per-index `{IDX}_valid_pixels` and `{IDX}_valid_fraction` (plus `ndvi_obs_0_pct` and `ndvi_obs_ge8_pct` from `sentinel2_temporal_sampling_summary.csv`).
- `ndvi_valid_acq_count_*` is explicitly documented as an NDVI-derived acquisition-count diagnostic (though in this validated dataset `{IDX}_valid_pixels == NDVI_valid_pixels` for all 420 monthly and 140 seasonal rows).

---

## Decision 015: Stage 3 Sentinel-1 Temporal and Seasonal Aggregation Methodology (2019–2025)

**Date:** `2026-12-13`  
**Status:** Proposed Analytical Methodology (Stage 3)

### 1. Track Separation & Strata Scope
- All three orbit tracks remain strictly separate in every table and figure: `ASCENDING_41` ($\theta \approx 42.93^\circ$, `MAIN_SWATH`), `DESCENDING_77` ($\theta \approx 37.22^\circ$, `MAIN_SWATH`), and `ASCENDING_143` ($\theta \approx 32.00^\circ$, `PARTIAL_EAST`). Tracks are never pooled or averaged together.
- All five WorldCover 20 m pure strata are processed, with `cropland`, `tree_cover`, and `water_wetland` designated as core (`is_exploratory = False`) and `built_up` and `other` flagged as exploratory (`is_exploratory = True`).

### 2. Linear-Power Temporal Aggregation
- Scene-level `use_for_analysis == True` observations (`615` scenes) are aggregated to monthly (`84` months) and seasonal (`28` seasons: `DJF`, `MAM`, `JJAS`, `ON`) windows by taking the **arithmetic mean of scene-level linear power** (`vv_lin`, `vh_lin`), then converting to decibels: $\sigma^0_{\text{dB}} = 10\log_{10}(\overline{\sigma^0_{\text{lin}}})$.
- The cross-polarization ratio is computed from the aggregated linear means: $(\text{VH}/\text{VV})_{\text{dB}} = 10\log_{10}(\overline{\sigma^0_{\text{VH,lin}}} / \overline{\sigma^0_{\text{VV,lin}}})$.
- Scene-level dB values are not averaged for the primary analysis, preserving consistency with the linear-space spatial averaging used in `01_process_sar_collection.py` and `03_stratified_timeseries.py`.

### 3. Missing Months & Partial `DJF 2019` Boundary
- Missing track-month combinations — specifically `DESCENDING_77` in `2019-06`, `2020-06`, and `2024-07` (`15` track-month-stratum rows) — are explicitly retained with `n_scenes = 0`, `is_missing_window = True`, and `NaN` backscatter values rather than being filled with zero or interpolated.
- Consistent with Stages 1 and 2, `DJF YYYY` spans `Dec (YYYY-1)` + `Jan YYYY` + `Feb YYYY`. Partial `DJF 2019` (`Jan–Feb 2019` only, `is_complete_season = False`) is retained in descriptive seasonal aggregates but **excluded** from the complete-season `DJF` baseline (`n = 6` complete `DJF 2020–2025`), with its seasonal anomaly fields set to `NaN`.

### 4. Short-Period Reference & Physical Interpretation Caveats
- Monthly and seasonal climatologies are unweighted arithmetic means across available years (`n = 7`, or `n = 6` for `DESCENDING_77` June/July and `DJF`) of linear-power-derived dB values; these are 7-year study-period references, not 30-year normals.
- Backscatter ($\sigma^0_{\text{VV}}$, $\sigma^0_{\text{VH}}$, $\text{VH}/\text{VV}$) is a composite response to vegetation structure, surface roughness, soil/canopy moisture, open-water wind/wave roughness, and viewing geometry ($\theta$); it is not treated as a direct retrieval of soil moisture or flood extent.


---

## Decision 016: Stage 4A Multisensor Integration and Harmonization Methodology (2019–2025)

**Date:** `2026-12-13`  
**Status:** Proposed Analytical Methodology (Stage 4A)

### 1. Integration Keys, Long-Format Structure & Provenance
- Two separate harmonized tables are produced from Stages 1–3 (`2019–2025`, core strata `cropland`, `tree_cover`, `water_wetland` only):
  - **Monthly integrated table (`756` rows):** Keyed uniquely by `(year, month, track_group, stratum)` (`84` months × `3` tracks × `3` core strata).
  - **Seasonal integrated table (`252` rows):** Keyed uniquely by `(season_year, season, track_group, stratum)` (`28` seasons × `3` tracks × `3` core strata; `DJF`, `MAM`, `JJAS`, `ON`).
- **Explicit Source Hierarchy & Duplication Safeguard:**
  - **District Hydroclimate (`year, month` or `season_year, season`):** CHIRPS rainfall (`mm`, ~5.5 km) and ERA5-Land modeled soil water (`swvl1` 0–7 cm, `swvl2` 7–28 cm in $\text{m}^3/\text{m}^3$, ~9 km) are district-level variables (`climate_spatial_scale = 'district_mean'`). In the long-format tables they repeat across the 3 tracks and 3 strata (`9×` per window); downstream Stage 4B/C statistical analyses **must** deduplicate climate variables to `(year, month)` / `(season_year, season)` or analyze per `(track_group, stratum)` so sample size ($n=84$ months / $n=28$ seasons) is never inflated.
  - **Sentinel-2 Optical (`year, month, stratum` or `season_year, season, stratum`):** Shared across the 3 Sentinel-1 tracks (`3×` per stratum-window); pixel-wise temporal medians of acquisition-level indices (`NDVI`, `NDWI`, `MNDWI`, `NDTI`, dimensionless) on the 20 m shared grid, with `ndvi_valid_acq_count_*` explicitly labeled NDVI-derived.
  - **Sentinel-1 SAR (`year, month, track_group, stratum` or `season_year, season, track_group, stratum`):** Linear-power-averaged $\sigma^0_{\text{VV}}$, $\sigma^0_{\text{VH}}$, and $\text{VH}/\text{VV}$ ($\text{dB}$) on the same 20 m grid, with `ASCENDING_41`, `DESCENDING_77`, and `ASCENDING_143` kept strictly separate.

### 2. Missingness, Partial `DJF 2019` & Spatial-Scale Caveats
- Missing Sentinel-1 track-months (`DESCENDING_77`: `2019-06`, `2020-06`, `2024-07`, `9` core rows) remain `NaN` with `s1_is_missing_window = True` and `s1_n_scenes = 0` (never zero-filled).
- Partial `DJF 2019` (`Jan–Feb 2019` only, `is_complete_season = False`) is preserved with `NaN` for all short-period (`2019–2025`) seasonal anomalies across S1, S2, and CHIRPS, and is flagged for exclusion from complete-season comparisons.
- Spatial-scale mismatch (~9 km ERA5-Land vs. ~5.5 km CHIRPS vs. 20 m S1/S2 strata) and static WorldCover 2021 caveats are preserved via explicit metadata columns; no correlation, regression, or lag modeling is performed in Stage 4A.


---

## Decision 017: Stage 4B Multisensor Statistical Relationships Methodology (2019–2025)

**Date:** `2026-12-13`  
**Status:** Proposed Analytical Methodology (Stage 4B)

### 1. Analysis Families, Strata, & Track Separation
- All relationships are evaluated strictly within each `(track_group, stratum)` combination for the three core strata (`cropland`, `tree_cover`, `water_wetland`) and three separate tracks (`ASCENDING_41`, `DESCENDING_77`, `ASCENDING_143`). Tracks are never pooled.
- **Three Primary Families:**
  1. **Radar–Rainfall:** Monthly/seasonal S1 anomalies (`s1_vv_anom_2019_2025_db`, `s1_vh_anom_2019_2025_db`) vs. CHIRPS rainfall (`chirps_rainfall_mm` and `chirps_anom_2019_2025_mm`); plus **scene-level** and **monthly track-mean** antecedent 3-, 7-, and 12-day rainfall (`antecedent_rainfall_{3d,7d,12d}_mm`) matched via `sentinel1_hydroclimate_matchup.csv` against scene-level S1 harmonic anomalies (`vv_harmonic_anomaly_db`, `vh_harmonic_anomaly_db` from `sentinel1_seasonal_anomalies.csv`) and raw `vv_db`/`vh_db`.
  2. **Radar–Soil Water:** Monthly/seasonal S1 anomalies (`s1_vv_anom`, `s1_vh_anom`) vs. ERA5-Land `swvl1` (0–7 cm) and `swvl2` (7–28 cm), distinguishing raw soil-water levels (`era5_swvl*_mean_m3m3`) from anomalies (`era5_swvl*_anom_2019_2025_m3m3`).
  3. **Radar–Optical:** Monthly/seasonal S1 anomalies (`s1_vv_anom`, `s1_vh_anom`, `s1_vh_vv_anom`) vs. S2 primary optical anomalies (`s2_NDVI_anom_2019_2025`, `s2_MNDWI_anom_2019_2025`), plus raw-level comparisons to distinguish shared seasonality from interannual co-variability.
- **Primary vs. Secondary Temporal Resolution:** Monthly (`n = 84` for T41/T143; `n = 81` for T77 due to 3 missing months) is primary; seasonal (`n = 27` complete seasons `2019–2025` excluding partial `DJF 2019`, or `n = 6`–`7` within individual seasons) is secondary.

### 2. Correlation, Multiple-Testing & Sensitivity Controls
- **Statistics:** Spearman rank correlation ($\rho$, primary) and Pearson correlation ($r$, secondary), always reporting exact sample size $n$ and nominal two-sided $p$-values.
- **Benjamini–Hochberg FDR Correction:** Applied within each clearly defined analysis family (`monthly_radar_rainfall`, `monthly_radar_soil_water`, `monthly_radar_optical`, `seasonal_all`, `antecedent_scene_level`, `antecedent_monthly_agg`), reporting both `p_raw` and `p_fdr_bh`.
- **Sensitivity Checks:**
  - Raw-value vs. anomaly correlations (separating seasonal co-cycle from de-seasonalized anomalies).
  - Sentinel-2 monsoon sampling sensitivity (comparing all `84`/`81` months vs. high-coverage subset `s2_NDVI_valid_fraction >= 0.80` and `s2_ndvi_valid_acq_count_mean >= 2.0`).
  - Missing S1 months (`DESCENDING_77`: `2019-06`, `2020-06`, `2024-07`) are dropped pairwise (`dropna()`), never zero-filled.
- **Non-Causal & Scale Caveats:** Nominal $p$-values ignore temporal autocorrelation; repeated district-level CHIRPS/ERA5-Land values represent common regional forcing, not independent replicates; correlations do not imply causation, soil-moisture retrieval, or flood-extent mapping.


---

## Decision 018: Stage 5A Exploratory Floodplain Dynamics Screening Methodology (2019–2025)

**Date:** `2026-12-13`  
**Status:** Proposed Analytical Methodology (Stage 5A)

### 1. Screening Scope & Non-Event-Mapping Principle
- Stage 5A screens all `14` monsoon (`JJAS`) and post-monsoon (`ON`) seasonal windows from `2019–2025` (plus their `42` constituent monthly windows for sub-seasonal timing context) using the harmonized Stage 4A tables.
- This is strictly an **exploratory multisensor anomaly screening** across district hydroclimate and the three core 20 m strata (`cropland`, `tree_cover`, `water_wetland`). It does **not** produce pixel-level flood maps, validate flood events, or establish causal attribution.

### 2. Multi-Sensor Screening Criteria & Candidate Diversity
- Each `(season_year, season)` window in `JJAS` and `ON` is evaluated using:
  - **Hydroclimate:** CHIRPS rainfall anomalies (`chirps_anom_2019_2025_mm`, `chirps_anom_vs_1991_2020_mm`) and ERA5-Land `swvl1`/`swvl2` anomalies.
  - **Sentinel-1 (3 tracks kept separate):** `s1_vv_anom_2019_2025_db` and `s1_vh_anom_2019_2025_db` for `cropland` and `water_wetland` (`tree_cover` retained as a stability reference).
  - **Sentinel-2:** `s2_MNDWI_anom_2019_2025` and `s2_NDVI_anom_2019_2025` for `cropland` and `water_wetland`, paired with `s2_ndvi_valid_acq_count_mean` and `s2_NDVI_valid_fraction`.
- To avoid selecting only the wettest year (`2025`), candidate periods are shortlisted across **diverse hydrological and sensor-agreement regimes**: (1) extreme wet monsoon forcing, (2) strong optical surface-water (`MNDWI`) / negative `S1` backscatter anomalies under moderate/deficit rainfall, (3) dry-monsoon / deficit contrast, and (4) sensor-disagreement / sampling-caveat periods.
- Seasonal water expansion signals (e.g., higher `MNDWI` in `water_wetland` or `cropland` combined with lower `S1` backscatter) are explicitly distinguished from confirmed flood inundation, which requires independent hydrometric/flood-inventory records or pixel-scale SAR/optical flood mapping.


---

## Decision 019: Stage 5B Candidate-Period Acquisition-Level Investigation Methodology (2019–2025)

**Date:** `2026-12-13`  
**Status:** Proposed Analytical Methodology (Stage 5B)

### 1. Candidate Periods & Acquisition-Level Scope
- Investigates the six Stage 5A candidate periods at acquisition/daily resolution: `2020 JJAS`, `2020 ON`, `2021 JJAS` (dry comparison), `2022 JJAS`, `2023 JJAS` (low-water comparison), and `2025 JJAS`.
- **Sentinel-1:** Uses all scene-level `use_for_analysis == True` observations from `sentinel1_stratified_timeseries.csv`, `sentinel1_backscatter_timeseries.csv`, and `sentinel1_seasonal_anomalies.csv`, keeping `ASCENDING_41`, `DESCENDING_77`, and `ASCENDING_143` strictly separate.
- **Sentinel-2:** Uses `sentinel2_physical_acquisitions_2019_2025.csv` for exact acquisition dates, spacecraft, Cloud Score+/SCL fallback counts, and `district_valid_fraction`, paired with `sentinel2_monthly_anomalies_2019_2025.csv` for monthly `NDVI`, `NDWI`, `MNDWI`, and `NDTI` anomalies and `ndvi_valid_acq_count_mean`. (Acquisition-level per-stratum S2 index tables were not exported in the production pipeline and are not fabricated.)

### 2. Spatial Data Audit & Evidence Classification
- Local workspace is audited for existing GeoTIFFs, water masks, composites, and vector boundaries before deciding whether pixel-level flood mapping is justified.
- Each candidate period is classified into one of four evidence categories:
  1. `Seasonal surface-water signal supported`
  2. `Possible short-duration event signal`
  3. `Sensor disagreement requiring investigation`
  4. `Insufficient observation coverage`
- No GEE requests, pixel-level flood maps, or flood-event claims are made in Stage 5B.


---

## Decision 020: Stage 5C Independent Flood Evidence Integration Methodology (2019–2025)

**Date:** `2026-12-13`  
**Status:** Proposed Analytical Methodology (Stage 5C)

### 1. Documentary Evidence Hierarchy & Spatial/Temporal Safeguards
- Independent documentary records are categorized by spatial specificity and evidence strength:
  1. **Station-level river-gauge peak (`Strongest local hydrological evidence`):** Nagaon DDMP 2022 (Kopili at Kampur, Kolong at Raha — both within present-day Nagaon district).
  2. **District-level news/disaster report (`Moderate district-level evidence`):** *Sentinel Assam* (28 Sep 2020, Raha/Nagaon).
  3. **Statewide multi-district wave summary (`Coarse regional evidence`):** Assam Economic Survey 2025–26 (Wave 1: 31 May–22 Jul 2025, Nagaon among affected districts).
  4. **Unverified bulletin list (`Low/unverified Nagaon specificity`):** ASDMA 2020 flood alert archive dates (10, 11, 12, 30 Jul 2020 — individual bulletins not verified for Nagaon-specific applicability).
- **Strict Non-Validation Principle:** Documentary flood records are compared against nearest before/during/after Sentinel-1 (`ASCENDING_41`, `DESCENDING_77`, `ASCENDING_143` kept separate) and Sentinel-2 acquisition dates. Gauge peaks or district reports do **not** prove pixel-level or stratum-level inundation, and radar anomalies are **not** termed flood detections.


---

## Decision 021: Stage 6 Final Scientific Synthesis & Publication-Readiness Audit (2019–2025)

**Date:** `2026-12-13`  
**Status:** Complete (Synthesis & Audit)

### 1. Synthesis Framing & Publication Scope
- All project evidence across Stages 1–5C (`2019–2025`) is synthesized under a **Seasonal Floodplain-Dynamics** framing rather than unvalidated pixel-level flood-event mapping.
- All findings retain strict track separation (`ASCENDING_41`, `DESCENDING_77`, `ASCENDING_143`), core vs. exploratory strata separation (`cropland`, `tree_cover`, `water_wetland` primary; `built_up`, `other` exploratory), short-period (`2019–2025`) baseline caveats, and explicit distinction between correlation, surface-water expansion signals, and documentary flood evidence.
- No new GEE exports, flood maps, or machine-learning models are introduced; all Stage 1–5C tables and prior decisions (`001–020`) remain unmodified.


---

## Decision 022: Stage 7 Autocorrelation-Adjusted Statistical Robustness Methodology (2019–2025)

**Date:** `2026-12-13`  
**Status:** Proposed Analytical Methodology (Stage 7)

### 1. Scope & Principal Relationships
- Evaluates temporal autocorrelation sensitivity on the principal Stage 4B monthly anomaly relationships (`n = 84` for `T41`/`T143`, `n = 81` for `T77` with 3 missing months preserved as `NaN`):
  - **Family `monthly_radar_optical` (`water_wetland`, 12 tests):** S1 `VV`/`VH` anomalies vs. S2 `NDVI`/`MNDWI` anomalies across 3 separate tracks.
  - **Family `monthly_radar_soil_water` (`cropland` & `tree_cover`, 24 tests):** S1 `VV`/`VH` anomalies vs. ERA5-Land `swvl1`/`swvl2` anomalies across 3 separate tracks.
- Tracks are never pooled as independent replicates.

### 2. Complementary Autocorrelation Adjustments
- **Method A — Effective Sample Size ($N_{\text{eff}}$):** Lag-1 autocorrelation ($r_{1,x}, r_{1,y}$) is estimated on contiguous non-missing monthly pairs of the rank-transformed anomaly series. Using the Bretherton et al. (1999) AR(1) approximation $N_{\text{eff}} = \min\!\left(N, \max\!\left(3, N \frac{1 - r_{1,x} r_{1,y}}{1 + r_{1,x} r_{1,y}}\right)\right)$, significance is recalculated via $t = \rho\sqrt{(N_{\text{eff}}-2)/(1-\rho^2)}$ ($df = N_{\text{eff}}-2$). Limitations: assumes stationary AR(1) decay and treats missing `DESCENDING_77` months pairwise.
- **Method B — Paired Circular-Block Bootstrap ($B = 5{,}000$, seed `20261213`):** Contiguous blocks of length $L \in \{3, 6, 12\}$ months are resampled with replacement on the 84-month calendar grid, preserving exact `(x_t, y_t)` pairing and missingness, yielding 95% percentile confidence intervals for Spearman $\rho$.
- **Multiple Testing:** Benjamini–Hochberg FDR (`q_fdr_adj`) is applied to the $N_{\text{eff}}$-adjusted $p$-values within each original Stage 4B family.
- **Antecedent Rainfall Spacing:** Scene-level S1 timestamps are inspected for irregular gaps; monthly-aggregated antecedent rainfall anomalies are tested via $N_{\text{eff}}$/block bootstrap, while irregular scene-level correlations are retained as exploratory evidence rather than misapplying a fixed-step monthly AR(1) formula.


---

## Decision 023: Stage 8 Manuscript Preparation Foundation & Terminology Standardization (2019–2025)

**Date:** `2026-12-13`  
**Status:** Approved Manuscript Foundation

### 1. Standardized Terminology & WorldCover Reconciliation
- **WorldCover Product Verified:** All Sentinel-1 and Sentinel-2 stratified extractions use **`ESA/WorldCover/v100` (2020 epoch, 10 m aggregated to 20 m $\ge 80\%$ purity)** (`src/preprocessing/extract_landscape_masks.py`, `src/sentinel1/03_stratified_timeseries.py`, `src/sentinel2/04_extract_s2_indices_2019_2025.py`). Any earlier informal mentions of "WorldCover 2021" in `docs/` are superseded by **`ESA WorldCover v100 (2020)`**.
- **Standardized Terms:**
  - Study period: `2019–2025`; Seasons: `DJF`, `MAM`, `JJAS`, `ON` (`DJF 2019` partial `Jan–Feb 2019`, excluded from `DJF` baseline).
  - Core strata: `cropland`, `tree_cover`, `water_wetland`; Exploratory strata (excluded from primary conclusions): `built_up`, `other`.
  - Sentinel-1 tracks (kept strictly separate): `ASCENDING_41` ($\theta \approx 42.93^\circ$, `MAIN_SWATH`), `DESCENDING_77` ($\theta \approx 37.22^\circ$, `MAIN_SWATH`), `ASCENDING_143` ($\theta \approx 32.00^\circ$, `PARTIAL_EAST`).
  - Sentinel-2 indices: `NDVI`, `NDWI`, `MNDWI`, `NDTI` (relative turbidity-related proxy, not calibrated SSC).
  - ERA5-Land: `soil_water_layer_1` (`swvl1`, 0–7 cm, $\text{m}^3/\text{m}^3$) and `soil_water_layer_2` (`swvl2`, 7–28 cm, $\text{m}^3/\text{m}^3$), ~9 km modeled district mean.
  - Rainfall baselines: `2019–2025` short-period reference vs. `1991–2020` CHIRPS climatology.
  - Framing: **Seasonal floodplain dynamics** and **event-associated radar responses** (never "flood detection", "flood-extent mapping", or "direct soil-moisture retrieval").

### 2. Integration of Stage 7 Autocorrelation Robustness
- Manuscript claims incorporate Stage 7 `N_eff` (Bretherton et al. 1999) + BH-FDR (`q_fdr_neff_adj`) and paired circular-block bootstrap 95% CIs (`B = 5,000`, `L = 3, 6, 12` mo) separately. Weak/partially robust links (`cropland` `T143` `VH`–`swvl2`, monthly-aggregated `cropland` 12d antecedent rainfall) are not described as robust; scene-level antecedent rainfall remains exploratory.
