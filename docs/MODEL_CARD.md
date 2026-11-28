# Model card

**Task:** estimate positive UK unit sales per product for the next week in a historical dataset.

**Model:** histogram gradient boosted trees with Poisson loss; pooled over the selected SKUs. SKU is categorical; only past sales and known calendar features enter prediction.

**Intended use:** learning, reproducible evaluation and discussion of forecasting tradeoffs. Not validated for purchasing, staffing, financial decisions or a live retail business.

**Scope:** top 25 products chosen from pre-validation history, not the whole catalogue. Results exclude cold-start products and do not generalise automatically to other retailers or countries.

**Validation:** three expanding four-week folds; parameters selected before an untouched final twelve-week rolling one-step test. The original workbook checksum and exact dates are in `reports/metrics.json`.

**Metrics:** MAE in units, WAPE as a fraction, average signed bias, product errors, and empirical coverage of exploratory residual bands. WAPE is undefined when total absolute actual demand is zero and is represented as JSON null. Aggregate WAPE weights high-volume products heavily.

**Known limitations:** data from 2009-2011; missing stock availability; unobserved promotions; retained bulk-order spikes; cancellation exclusion means sales are not net of returns; zero-fill assumption; selected popular-product cohort; relatively short training history after 52-week lagging. No causal business impact is established.

**Deployment boundary:** no live endpoint or monitoring. Optional Snowflake SQL and Power BI measures require validation in their respective tools. Future improvements should use a new holdout, not repeatedly tune on this project's final test period.
