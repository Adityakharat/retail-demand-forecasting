"""Rolling one-week-ahead predictions; lagged actuals become available after each week."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

FEATURES = ["sku", "week_sin", "week_cos", "lag_1", "lag_2", "lag_4", "lag_13", "lag_52", "mean_4", "mean_13", "std_4", "zero_share_13"]

def features(panel, codes):
    frame = panel.sort_values(["stock_code", "week"]).copy()
    mapping = {code: i for i, code in enumerate(codes)}
    frame["sku"] = frame.stock_code.map(mapping)
    if frame.sku.isna().any(): raise ValueError("Unseen product: select a trained SKU")
    week_number = frame.week.dt.isocalendar().week.astype(float)
    frame["week_sin"] = np.sin(2 * np.pi * week_number / 52.18)
    frame["week_cos"] = np.cos(2 * np.pi * week_number / 52.18)
    grouped = frame.groupby("stock_code", sort=False)["units"]
    for lag in [1, 2, 4, 13, 52]: frame[f"lag_{lag}"] = grouped.shift(lag)
    for window in [4, 13]:
        frame[f"mean_{window}"] = grouped.transform(lambda x: x.shift(1).rolling(window).mean())
    frame["std_4"] = grouped.transform(lambda x: x.shift(1).rolling(4).std(ddof=0))
    frame["zero_share_13"] = grouped.transform(lambda x: x.shift(1).eq(0).astype(float).rolling(13).mean())
    return frame.dropna(subset=FEATURES).reset_index(drop=True)

def estimator(params=None):
    options = dict(max_iter=180, learning_rate=.06, max_leaf_nodes=15, l2_regularization=10,
                   min_samples_leaf=20, loss="poisson", early_stopping=False, random_state=42,
                   categorical_features=[0])
    options.update(params or {})
    return HistGradientBoostingRegressor(**options)

def score(actual, predicted):
    actual, predicted = np.asarray(actual, float), np.asarray(predicted, float)
    if actual.size == 0 or actual.shape != predicted.shape: raise ValueError("Aligned non-empty observations required")
    if not np.isfinite(actual).all() or not np.isfinite(predicted).all(): raise ValueError("Nonfinite metric input")
    error = np.abs(actual - predicted)
    return {"mae": float(error.mean()), "wape": float(error.sum()/np.abs(actual).sum()) if np.abs(actual).sum() else None,
            "bias_units": float((predicted-actual).mean()), "n": len(actual)}

def predict_period(frame, start, end, params=None):
    train = frame.loc[frame.week < start]
    test = frame.loc[frame.week.between(start, end)].copy()
    if train.empty or test.empty: raise ValueError("Empty train or evaluation partition")
    model = estimator(params).fit(train[FEATURES], train.units)
    test["ml"] = np.maximum(0, model.predict(test[FEATURES]))
    test["seasonal_naive"] = test.lag_52
    test["last_week"] = test.lag_1
    test["rolling_mean_4"] = test.mean_4
    return test, model
