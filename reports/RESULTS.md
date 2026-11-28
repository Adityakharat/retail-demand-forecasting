# Observed evaluation results

Public UCI Online Retail II, 25 products, 300 product-week observations. Test weeks: 2011-09-12 to 2011-11-28.

| Model | WAPE | MAE (units) | Bias (units) |
|---|---:|---:|---:|
| ml | 59.39% | 273.80 | -88.75 |
| seasonal_naive | 103.41% | 476.75 | 233.87 |
| last_week | 66.88% | 308.36 | -14.21 |
| rolling_mean_4 | 56.76% | 261.70 | -31.64 |

ML WAPE is 42.6% lower than seasonal naive. Compare all baselines; this is an error comparison, not business savings.

Exploratory interval coverage: 92.0%. These bands are not guaranteed calibrated.

Rolling one-week-ahead evaluation allows realised prior test-week sales as lags. It is not a twelve-week-ahead forecast. Product selection and parameter tuning precede the final holdout. See metrics.json for the complete protocol.
