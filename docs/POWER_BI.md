# Power BI import recipe

This is a reproducible integration guide, not a delivered `.pbix` file.

1. Run the pipeline and use **Get data > Text/CSV** to import `predictions.csv`, `weekly_sales.csv` and `product_metrics.csv`.
2. Name the tables `Predictions`, `WeeklySales` and `ProductMetrics`. Set `stock_code` to Text, `week` to Date and quantity/prediction fields to Decimal number.
3. Create a Product dimension with one distinct stock code per row and a Date dimension covering the dataset. Add one-to-many, single-direction relationships from dimensions to both fact tables. Do not join fact tables directly.
4. Add a product slicer and a week slicer. Show cards for observed units, predicted units, MAE, WAPE and bias. Plot actual versus forecast by week, and product-level WAPE in a bar chart.
5. Make the title explicit: **Historical one-week-ahead backtest, public UK retail data**. Use the holdout dates from `metrics.json`.

Suggested DAX measures (validate after import):

```dax
Actual Units = SUM(Predictions[units])
Forecast Units = SUM(Predictions[ml])
Absolute Error = SUMX(Predictions, ABS(Predictions[units] - Predictions[ml]))
MAE = DIVIDE([Absolute Error], COUNTROWS(Predictions))
WAPE = DIVIDE([Absolute Error], SUMX(Predictions, ABS(Predictions[units])))
Bias Units = AVERAGEX(Predictions, Predictions[ml] - Predictions[units])
Within Band =
    DIVIDE(
        COUNTROWS(FILTER(Predictions,
            Predictions[units] >= Predictions[lower_90] &&
            Predictions[units] <= Predictions[upper_90])),
        COUNTROWS(Predictions)
    )
```

Format WAPE and Within Band as percentages. Return blank for a zero denominator rather than inventing a percentage. Compare grouped measures with `model_metrics.csv` before publishing. Labels must say exploratory bands; coverage is not guaranteed.
