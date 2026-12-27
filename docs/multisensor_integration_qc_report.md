# Stage 4A Multisensor Integration Quality Control Report (2019–2025)

- **Row & Key Completeness:** Monthly integrated `756` rows (`84 × 3 × 3`), seasonal integrated `252` rows (`28 × 3 × 3`), coverage summary `1,008` rows; `0` duplicate keys.
- **Join Integrity:** All joins enforced `validate='many_to_one'`; deduplicated climate (`84` monthly, `28` seasonal) and S2 (`252` monthly) tables match Stage 1–2 source tables identically (`pd.testing.assert_frame_equal`).
- **Missingness Preserved:** `9` missing S1 core rows (`DESCENDING_77` in `2019-06`, `2020-06`, `2024-07` × `3` strata) retain `s1_n_scenes=0` and `NaN` backscatter; `0` missing S2 windows.
- **Partial `DJF 2019`:** All `9` `DJF 2019` rows retain `is_complete_season=False` and `NaN` short-period anomalies across S1, S2, and CHIRPS.
