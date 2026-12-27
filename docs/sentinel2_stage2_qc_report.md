# Stage 2 Sentinel-2 Quality Control Report (2019–2025)

- **Row & Key Completeness:** Monthly climatology `36` rows (`12 × 3`), Monthly anomalies `252` rows (`84 × 3`), Seasonal climatology `12` rows (`4 × 3`), Seasonal anomalies `84` rows (`28 × 3`); `0` duplicate keys.
- **DJF 2019 Boundary:** Excluded from `DJF` climatology (`n_complete_seasons = 6` for `DJF`, `7` for `MAM`/`JJAS`/`ON`); `DJF 2019` anomaly columns are `NaN` (`3` rows), `0` unexpected NaNs elsewhere.
- **Anomaly Zero-Mean Invariant:** Maximum absolute mean anomaly across `(month, stratum)` and complete `(season, stratum)` groups is `< 1e-12` for all four indices.
- **Bounds:** All `{IDX}_median` values lie within `[-1, 1]`; all `{IDX}_valid_fraction` values lie within `[0, 1]`.
