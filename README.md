# Retail demand forecasting

A reproducible Python and SQL project that forecasts **one week of product sales at a time** and compares gradient boosting with three simple baselines. Built as an independent portfolio project by Aditya Kharat with AI-assisted implementation; uses public retail data, not employer or client data.

![Forecast evaluation](reports/forecast_evaluation.png)

## What this demonstrates

- Auditable ETL for a two-year retail transaction workbook.
- SQL aggregation at product/week grain, dimensional product keys and complete weekly panels.
- Lag and rolling features that never use the current target or future sales.
- Three chronological validation folds, an untouched final test window and explicit model selection.
- MAE, WAPE, bias, product-level errors and exploratory residual intervals.
- CSV outputs, a Power BI import recipe, tests and GitHub Actions.

## Measured results

See [the observed results](reports/RESULTS.md), [machine-readable metrics](reports/metrics.json) and [validation record](reports/TEST_RESULTS.md).

## Quick start

Use Python 3.12, the tested version. From this repository folder:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements-lock.txt
python -m pip install --no-deps -e .
python -m pytest -q
python -m demandcast --download --output reports
```

The last command downloads approximately 44 MB and reads about one million rows; allow several minutes. Alternatively, supply an existing workbook:

```bash
python -m demandcast --input /path/to/online_retail_II.xlsx --output reports
```

No cloud account is required. Inspect the committed `reports/metrics.json` and chart before running the full pipeline. `requirements-lock.txt` records the environment used for the included results.

## Data and target

Source: [UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii), Daqing Chen (2012), [DOI 10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The source and transformed aggregates retain this attribution; the code license does not relicense the data. The pipeline transforms transactions to weekly UK unit sales. Downloaded raw files are ignored by Git; committed aggregates contain no customer identifiers.

The target is **observed positive unit sales**, not latent customer demand, net returns, profitability or an inventory recommendation. The data cannot establish stock availability. Missing product/week sales become zero; that can also reflect unavailability or discontinuation. Wholesaler orders and promotions can create spikes.

Cleaning rules and sequential exclusion counts are in `reports/data_quality.json`: remove exact duplicate source rows, invalid required fields, non-UK records, cancellations, nonpositive prices/quantities, non-product stock codes, and the first/last partial weeks. Missing customer IDs do not remove otherwise usable product sales. The code does not trim outliers using future data.

## Evaluation design

```mermaid
flowchart LR
    A[UCI workbook] --> B[Audited cleaning]
    B --> C[SQL weekly aggregation]
    C --> D[Select products using training history]
    D --> E[Lagged features]
    E --> F[3 expanding validation folds]
    F --> G[Freeze hyperparameters]
    G --> H[12-week rolling one-step holdout]
    H --> I[Metrics, plots and BI exports]
```

The top 25 products are chosen by sales **before validation begins**, with at least 52 active training weeks. Three four-week expanding folds select hyperparameters using pooled validation WAPE. The final model is fit before the test period and kept fixed. For each test week, prior realised test-week sales are allowed as lag inputs. This represents a rolling one-week-ahead decision, **not one forecast issued 12 weeks in advance**.

Baselines are last year's corresponding week (`lag_52`), last week's sales, and the previous four-week mean. The model uses Poisson histogram gradient boosting with SKU, calendar, lag and shifted rolling features. The annual calendar cycle is approximate; 52-week lags do not exactly align all holidays.

`reports/metrics.json` is the source of truth for observed results, dates, parameters, source checksum and library versions. Do not select a different configuration based on the final holdout. A model may lose to a baseline; retain that result and discuss why.

Pooled absolute validation residuals provide an exploratory 90% band. The validation set is also used for tuning, and time-series residuals need not be exchangeable. The code reports holdout coverage; it does **not** promise calibrated 90% coverage or use the bands to claim business savings.

## Power BI handoff

See [the import and DAX guide](docs/POWER_BI.md). The project produces ready-to-import CSVs and suggested measures. A `.pbix` dashboard is **not** included, and no live Snowflake deployment is claimed. The optional [Snowflake SQL](sql/snowflake_weekly_sales.sql) demonstrates a warehouse equivalent; it has not been executed in a Snowflake account.

## Repository map

| Path | Purpose |
|---|---|
| `demandcast/data.py`, `weekly.sql` | Ingestion, data audit and SQL transformation |
| `demandcast/model.py` | Causal lag features, estimator and metrics |
| `demandcast/pipeline.py` | Model selection, holdout and exports |
| `tests/` | Leakage, cleaning, cohort-selection and metric checks |
| `reports/` | Actual evaluation artifacts from the public data |
| `docs/MODEL_CARD.md` | Intended use and practical limitations |

## Interview walkthrough

1. Explain why randomly splitting transaction rows would leak time information.
2. Show that the cohort is selected without seeing validation/test popularity.
3. Trace a lag feature to the precise observation available at forecast time.
4. Compare the model with **all** baselines and inspect high-error products.
5. Explain the difference between sales and unmet demand, and why reported WAPE is not profit.
6. Show the tests and describe what would be needed for deployment: fresh data, monitoring, promotion/stock signals and independent calibration.

## References

- [Histogram gradient boosting](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingRegressor.html)
- [Time-series validation](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html)

This project contains no production customer data and is not associated with any employer. Review and understand the implementation before presenting it as your portfolio work.
