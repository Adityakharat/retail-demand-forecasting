import numpy as np
import pandas as pd
import pytest
from demandcast.data import aggregate_weekly,select_panel
from demandcast.model import features,FEATURES,score,predict_period

def panel():
    weeks=pd.date_range('2020-01-06',periods=104,freq='W-MON')
    return pd.DataFrame({'week':list(weeks)*2,'stock_code':['10000']*104+['20000']*104,'units':list(np.arange(104)+5)*2,'revenue':1,'transaction_lines':1})

def test_features_cannot_see_current_or_future_target():
    original=panel(); cutoff=pd.Timestamp('2021-09-06')
    changed=original.copy();changed.loc[changed.week>=cutoff,'units']=999999
    a=features(original,['10000','20000']);b=features(changed,['10000','20000'])
    pd.testing.assert_frame_equal(a.loc[a.week<=cutoff,FEATURES],b.loc[b.week<=cutoff,FEATURES])

def test_sku_selection_does_not_use_holdout_sales():
    raw=panel();cutoff=pd.Timestamp('2021-07-05')
    _,a=select_panel(raw,cutoff,1)
    raw.loc[(raw.week>=cutoff)&raw.stock_code.eq('20000'),'units']=1e8
    _,b=select_panel(raw,cutoff,1)
    assert a==b

def test_zero_denominator_metric_is_explicit():
    assert score([0,0],[1,2])['wape'] is None
    assert score([0,0],[1,2])['mae']==1.5
    with pytest.raises(ValueError):score([],[])

def test_cleaning_cancellations_duplicates_nonproducts_and_edge_weeks():
    raw=pd.DataFrame({'Invoice':['1','2','C3','4','5','6'], 'StockCode':['10000','10000','10000','POST','10000','10000'],
        'Quantity':[1,2,9,8,-3,1], 'InvoiceDate':pd.to_datetime(['2020-01-01','2020-01-08','2020-01-08','2020-01-08','2020-01-08','2020-01-15']),
        'Price':1,'Country':'United Kingdom'})
    raw=pd.concat([raw,raw.iloc[[1]]])
    weekly,audit=aggregate_weekly(raw)
    assert weekly.units.sum()==2
    assert audit['raw_rows']==7 and audit['clean_rows']==1

def test_predictions_do_not_change_when_current_target_changes():
    raw=panel();codes=['10000','20000'];first=pd.Timestamp('2021-11-01')
    a=features(raw,codes);pred,_=predict_period(a,first,first,{'max_iter':5})
    raw.loc[raw.week>=first,'units']=100000
    b=features(raw,codes);other,_=predict_period(b,first,first,{'max_iter':5})
    np.testing.assert_allclose(pred.ml,other.ml)
