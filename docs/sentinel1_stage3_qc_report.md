# Stage 3 Sentinel-1 Quality Control Report (2019–2025)

- **Row & Key Completeness:** Monthly aggregates `1,260` rows, monthly climatology `180` rows, monthly anomalies `1,260` rows, seasonal aggregates `420` rows, seasonal climatology `60` rows, seasonal anomalies `420` rows, coverage diagnostics `1,680` rows; `0` duplicate keys.
- **Scene Conservation:** Monthly scene sums equal source `use_for_analysis` counts per track and stratum (`ASCENDING_41`: `213`, `ASCENDING_143`: `211`, `DESCENDING_77`: `191`; total `615` scenes).
- **Missing Track-Months:** Exactly `15` missing rows (`DESCENDING_77` in `2019-06`, `2020-06`, `2024-07` × `5` strata) retained with `n_scenes = 0`, `is_missing_window = True`, and `NaN` backscatter.
- **Linear-Power & dB Invariants:** All linear means positive; recomputed `10*log10(vv_lin_mean)`, `10*log10(vh_lin_mean)`, and `10*log10(vh_lin_mean / vv_lin_mean)` match outputs within `1e-12 dB`.
- **DJF 2019 Boundary:** Excluded from `DJF` baseline (`n_complete_seasons = 6` for `DJF`, `7` for `MAM`/`JJAS`/`ON`); `DJF 2019` anomaly columns are `NaN` (`15` rows); zero-mean anomaly invariant holds (`< 1e-12 dB`).
