# Validation record

Run on 28 November 2026 with Python 3.12.

5 tests passed. Packaging was built and required SQL/JSON resources were verified inside the wheel. GitHub Actions is configured but has not been run on GitHub.

- test_features_cannot_see_current_or_future_target
- test_sku_selection_does_not_use_holdout_sales
- test_zero_denominator_metric_is_explicit
- test_cleaning_cancellations_duplicates_nonproducts_and_edge_weeks
- test_predictions_do_not_change_when_current_target_changes
