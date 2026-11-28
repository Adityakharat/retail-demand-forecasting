import hashlib,json,platform
from pathlib import Path
import importlib.metadata
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .data import aggregate_weekly,load_transactions,select_panel
from .model import FEATURES,features,predict_period,score

MODELS = ["ml", "seasonal_naive", "last_week", "rolling_mean_4"]

def run(path, output="reports", top_n=25):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    weekly,audit=aggregate_weekly(load_transactions(path))
    dates=sorted(weekly.week.unique())
    if len(dates)<90: raise ValueError("At least 90 complete weeks required")
    test_start=pd.Timestamp(dates[-12]);test_end=pd.Timestamp(dates[-1])
    validation_start=pd.Timestamp(dates[-24]); validation_end=pd.Timestamp(dates[-13])
    panel,codes=select_panel(weekly,validation_start,top_n)
    frame=features(panel,codes)
    # Three expanding four-week folds before the untouched final twelve weeks.
    configs=[{"max_leaf_nodes":7,"l2_regularization":20}, {"max_leaf_nodes":15,"l2_regularization":10}, {"max_leaf_nodes":15,"l2_regularization":40}]
    validation=[]
    for config in configs:
        pieces=[]
        for i in range(3):
            start=validation_start+pd.Timedelta(weeks=4*i)
            pred,_=predict_period(frame,start,start+pd.Timedelta(weeks=3),config)
            pieces.append(pred)
        preds=pd.concat(pieces)
        validation.append({"params":config,"metrics":score(preds.units,preds.ml)})
    chosen=min(validation,key=lambda x:x['metrics']['wape'])['params']
    test,model=predict_period(frame,test_start,test_end,chosen)
    metrics={name:score(test.units,test[name]) for name in MODELS}
    # Split-conformal residual bands from pre-test validation. Empirical test
    # coverage is reported; exchangeability is not guaranteed for time series.
    calibration,_=predict_period(frame,validation_start,validation_end,chosen)
    residual=np.abs(calibration.units-calibration.ml)
    qlevel=min(1,np.ceil((len(residual)+1)*.9)/len(residual))
    q=float(np.quantile(residual,qlevel,method='higher'))
    test['lower_90']=np.maximum(0,test.ml-q);test['upper_90']=test.ml+q
    coverage=float(((test.units>=test.lower_90)&(test.units<=test.upper_90)).mean())
    result={"dataset":"UCI Online Retail II", "source_sha256":hashlib.sha256(Path(path).read_bytes()).hexdigest(),
        "selection_cutoff_exclusive":str(validation_start.date()),"selected_products":codes,
        "validation_start":str(validation_start.date()),"validation_end":str(validation_end.date()),
        "test_start":str(test_start.date()),"test_end":str(test_end.date()),
        "protocol":"Rolling one-week-ahead; fixed final model; prior realised test weeks allowed as lag inputs. Not a 12-week-ahead forecast.",
        "validation":validation,"selected_params":chosen,"test_metrics":metrics,
        "interval_90":{"absolute_residual_quantile":q,"test_coverage":coverage,"mean_width":float((test.upper_90-test.lower_90).mean()),"caveat":"Exploratory pooled residual bands, not guaranteed calibrated under temporal drift; tuning and calibration share validation data."},
        "environment":{"python":platform.python_version(),**{p:importlib.metadata.version(p) for p in ['numpy','pandas','scikit-learn','matplotlib']}}}
    (output/'metrics.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    (output/'data_quality.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
    test[['stock_code','week','units',*MODELS,'lower_90','upper_90']].to_csv(output/'predictions.csv',index=False)
    panel.to_csv(output/'weekly_sales.csv',index=False)
    pd.DataFrame([{'model':k,**v} for k,v in metrics.items()]).to_csv(output/'model_metrics.csv',index=False)
    product_scores=[]
    for code,g in test.groupby('stock_code'):
        product_scores.append({'stock_code':code,**score(g.units,g.ml)})
    pd.DataFrame(product_scores).to_csv(output/'product_metrics.csv',index=False)
    plt.rcParams.update({'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False})
    summed=test.groupby('week')[['units','ml','seasonal_naive','rolling_mean_4']].sum()
    fig,axes=plt.subplots(1,2,figsize=(13,4.6),gridspec_kw={'width_ratios':[1.7,1]})
    for col,label,color in [('units','Observed sales','#162d40'),('ml','Gradient boosting','#087f8c'),('seasonal_naive','Last year','#cf7d23')]:
        axes[0].plot(summed.index,summed[col],label=label,color=color,linewidth=2)
    axes[0].set_title('Untouched test period: weekly unit sales',loc='left',weight='bold');axes[0].set_ylabel('Units');axes[0].legend(frameon=False);axes[0].tick_params(axis='x',rotation=30)
    axes[1].barh(MODELS,[metrics[k]['wape']*100 for k in MODELS],color=['#087f8c','#cf7d23','#8997a3','#8997a3'])
    axes[1].set_xlabel('WAPE (%) - lower is better');axes[1].set_title('Model and baseline comparison',loc='left',weight='bold')
    fig.suptitle(f'Retail demand forecasting | {len(codes)} products | 12 test weeks',x=.04,ha='left',weight='bold',fontsize=15)
    fig.tight_layout();fig.savefig(output/'forecast_evaluation.png',dpi=170);plt.close(fig)
    return result
