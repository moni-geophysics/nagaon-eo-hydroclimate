# Publication-Readiness Audit — Nagaon Project (2019–2025)

**Date:** `2026-12-13` (Updated post-Stage 7)  
**Recommended Framing:** Seasonal Floodplain-Dynamics Study (not Flood-Event Mapping)

---

## 1. Status of Identified Issues (`publication_gap_register.csv`)

### Remaining Critical Boundaries (Enforced by Scope & Terminology)
- **`G7` (Correlation vs. Causation & Proxy Terminology)** & **`G8` (No Pixel-Level Flood Maps / In-Situ Ground Truth):** Resolved at the project-framing level by keeping the manuscript strictly scoped as a **Seasonal Floodplain-Dynamics Study** using proxy anomalies (`NDVI`, `MNDWI`, `NDTI`, $\sigma^0$) rather than flood-extent mapping or direct soil-moisture/turbidity retrieval.

### Important but Manageable Limitations (Documented & Quantified)
- **`G5` (Temporal Autocorrelation) — NOW RESOLVED BY STAGE 7:** Evaluated via Bretherton et al. (1999) $N_{\text{eff}}$ + BH-FDR and circular-block bootstrap (`B = 5,000`, `L = 3, 6, 12` mo). `water_wetland` Radar–Optical (`11/12` `Robust`), `tree_cover` Radar–Soil Water (`12/12` `Robust`), and `MAIN_SWATH` `cropland` Radar–Soil Water survive; `cropland` `T143` `VH`–`swvl2` and monthly-aggregated `cropland` 12d antecedent rainfall are transparently downgraded to `Weak` (and scene-level antecedent rainfall remains exploratory).
- **`G1` (Static `ESA WorldCover v100, 2020` Mask):** Dynamic channel/vegetation shifts since 2020 remain an explicit limitation and hypothesis for `2025 JJAS`.
- **`G3` (S2 Monsoon Cloud Gaps) & `G4` (Coarse ~9 km ERA5-Land):** Mitigated via S2 high-coverage sensitivity (`n = 71–74`) and strict district-scale interpretation of `swvl1`/`swvl2`.
- **`G9` (Documentary Specificity):** Preserved via tiered evidence strength in `flood_event_evidence_register.md`.

### Minor Limitations (Acknowledged)
- **`G2`** (S1 track incidence-angle/footprint differences — kept separate), **`G6`** (BH-FDR applied), **`G10`** (contrasting candidate regimes), and **`G11`** (short 7-year baseline, 6 complete `DJF` seasons).

---

## 2. Optional Future Work vs. Immediate Readiness
- **No additional analysis is essential before manuscript drafting.** All 7 stages of data extraction, QC, integration, autocorrelation-adjusted robustness, and documentary alignment are complete and numerically traceable.
- **Optional pre-submission polish (only if desired):**
  1. Regenerate `sentinel2_mask_verification_diagnostics.png` (Supplementary Fig. S1) to fix its overlapping suptitle.
  2. Optional lightweight GEE check of `ESA WorldCover v200 (2021)` or 2025 water persistence in `water_wetland` to further probe `2025 JJAS`.

## 3. Verdict
**Ready to proceed directly to manuscript drafting.**
