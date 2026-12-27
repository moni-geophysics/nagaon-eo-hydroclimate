# Stage 4B Multisensor Relationships Quality Control Report (2019–2025)

- **Table Row Counts:** `multisensor_monthly_correlations.csv` (`342`), `multisensor_seasonal_correlations.csv` (`162`), `multisensor_antecedent_rainfall_correlations.csv` (`162`), `multisensor_relationships_summary.csv` (`42`).
- **Key & Sample-Size Integrity:** `0` duplicate keys; monthly `n=84` (`ASCENDING_41`, `ASCENDING_143`) and `n=81` (`DESCENDING_77`, 3 missing months dropped pairwise); seasonal complete `n=27` (`DJF 2019` excluded); scene-level antecedent `n=213` / `211` / `191` (`615` total scenes).
- **Multiple-Testing Correction:** Benjamini-Hochberg FDR applied within each family; `p_fdr_bh >= p_raw` verified everywhere.
- **Non-Causal & Scale Caveats:** Nominal p-values do not adjust for temporal autocorrelation; repeated district climate series represent common regional forcing.
