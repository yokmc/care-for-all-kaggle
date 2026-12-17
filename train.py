"""Care for All: deterministic, CPU-only research prototype.
Synthetic outcomes are illustrative, not animal-welfare or fundraising evidence.
Use --csv only with authorized competition data; raw records are never exported.
"""
from pathlib import Path
import argparse, json, hashlib, platform, time
import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, log_loss
SEED=20261216
COLS=['cat','log_age','photos','sterilized_yes','sterilized_unknown','vaccinated_yes','vaccinated_unknown']
EXTRA=['age_sq','photos_sq','cat_age','cat_photos','age_photos']
def encode(frame, nonlinear=False):
    cat=(frame.Type==2).astype(float).to_numpy()
    age=np.log1p(frame.Age.to_numpy(float))/np.log(121)
    photos=frame.PhotoAmt.to_numpy(float)/20
    s=frame.Sterilized.to_numpy(int); v=frame.Vaccinated.to_numpy(int)
    cols=[cat,age,photos,(s==1).astype(float),(s==3).astype(float),(v==1).astype(float),(v==3).astype(float)]
    if nonlinear: cols += [age**2,photos**2,cat*age,cat*photos,age*photos]
    return np.column_stack(cols)
def synthetic(n=12000):
    rng=np.random.default_rng(SEED)
    group=rng.integers(0,420,n)
    cat=rng.binomial(1,.54,n)
    age=np.minimum(120,np.maximum(0,np.round(rng.gamma(1.8,7,n)))).astype(int)
    photo=np.minimum(20,rng.poisson(3.6,n))
    ster=rng.choice([1,2,3],n,p=[.32,.54,.14])
    vac=rng.choice([1,2,3],n,p=[.49,.35,.16])
    a=np.log1p(age)/np.log(121); ph=photo/20
    # Generative scenario only. Nonlinearities, group variation, random outcomes.
    latent=-.60+2.1*a-2.5*ph+.35*cat-.35*(ster==1)-.32*(vac==1)+.20*(vac==3)+2.2*(a-.5)**2+1.2*cat*a+rng.normal(0,.55,420)[group]
    y=rng.binomial(1,1/(1+np.exp(-latent)))
    return pd.DataFrame(dict(Type=cat+1,Age=age,PhotoAmt=photo,Sterilized=ster,Vaccinated=vac,RescuerID=group,late=y))
def load_csv(path):
    d=pd.read_csv(path)
    required=['Type','Age','PhotoAmt','Sterilized','Vaccinated','RescuerID','AdoptionSpeed']
    if not set(required)<=set(d.columns): raise ValueError('Missing required fields: '+str(set(required)-set(d.columns)))
    raw_rows=len(d)
    if "PetID" in d.columns: d=d.drop_duplicates(subset=["PetID"],keep="first")
    d=d[required].copy()
    for k in required:
        if k!='RescuerID': d[k]=pd.to_numeric(d[k],errors='coerce')
    d=d.dropna().reset_index(drop=True)
    d=d[d.Type.isin([1,2]) & d.Age.between(0,120) & d.PhotoAmt.between(0,20) & d.Sterilized.isin([1,2,3]) & d.Vaccinated.isin([1,2,3]) & d.AdoptionSpeed.isin([0,1,2,3,4])].reset_index(drop=True)
    print(f'Historical input: {raw_rows} rows; eligible complete rows after duplicate/feature-domain filtering: {len(d)}. Excluded rows: {raw_rows-len(d)}.')
    d['late']=(d.AdoptionSpeed>=3).astype(int)
    if len(d)<1000 or d.RescuerID.nunique()<10: raise ValueError('Insufficient data for grouped evaluation')
    return d
def scores(y,p):
    return {'n':int(len(y)),'prevalence':float(np.mean(y)),'auroc':float(roc_auc_score(y,p)),'pr_auc':float(average_precision_score(y,p)),'brier':float(brier_score_loss(y,p)),'log_loss':float(log_loss(y,p,labels=[0,1]))}
def run(csv=None,out=Path('.')):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    mode='HISTORICAL' if csv else 'SYNTHETIC'
    frame=load_csv(csv) if csv else synthetic()
    tr,rest=next(GroupShuffleSplit(n_splits=1,train_size=.6,random_state=SEED).split(frame,groups=frame.RescuerID))
    va0,te0=next(GroupShuffleSplit(n_splits=1,train_size=.5,random_state=SEED+1).split(frame.iloc[rest],groups=frame.iloc[rest].RescuerID))
    va,te=rest[va0],rest[te0]
    assert not set(frame.iloc[tr].RescuerID)&set(frame.iloc[va].RescuerID)
    assert not set(frame.iloc[tr].RescuerID)&set(frame.iloc[te].RescuerID)
    assert not set(frame.iloc[va].RescuerID)&set(frame.iloc[te].RescuerID)
    train,val,test=[frame.iloc[i] for i in (tr,va,te)]
    base=train.late.mean()
    models={}; evals={}
    evals['B0']={'validation':scores(val.late,np.full(len(val),base)), 'test':scores(test.late,np.full(len(test),base))}
    for name,nonlinear in [('B1',False),('M1',True)]:
        model=LogisticRegression(C=1,max_iter=1000,random_state=SEED).fit(encode(train,nonlinear),train.late)
        models[name]=model
        evals[name]={key:scores(d.late,model.predict_proba(encode(d,nonlinear))[:,1]) for key,d in [('validation',val),('test',test)]}
    b,m=evals['B1']['validation'],evals['M1']['validation']
    selected='M1' if m['brier']<=.95*b['brier'] and m['auroc']>=b['auroc'] else 'B1'
    model=models[selected]; nonlinear=selected=='M1'; p=model.predict_proba(encode(test,nonlinear))[:,1]
    # Paired group bootstrap: Brier improvement vs constant on the untouched test set.
    g=test.RescuerID.to_numpy(); y=test.late.to_numpy(); unique=np.unique(g); rng=np.random.default_rng(SEED+2)
    delta=(y-base)**2-(y-p)**2
    sums=np.array([delta[g==i].sum() for i in unique]); counts=np.array([(g==i).sum() for i in unique])
    reps=[]
    for _ in range(500):
        ids=rng.integers(0,len(unique),len(unique)); reps.append(float(sums[ids].sum()/counts[ids].sum()))
    intervals=np.quantile(reps,[.025,.975]).tolist()
    subgroup={species:scores(y[mask],p[mask]) for species,mask in [('dog',test.Type.to_numpy()==1),('cat',test.Type.to_numpy()==2)] if len(np.unique(y[mask]))==2}
    calibration=[]
    for lo in np.arange(0,1,.1):
        hi=lo+.1; mask=(p>=lo)&(p<hi if hi<.999999 else p<=1)
        if mask.any(): calibration.append({'n':int(mask.sum()),'mean_prediction':float(p[mask].mean()),'observed_fraction':float(y[mask].mean())})
    # No raw records or rescuer identifiers exported.
    payload={'version':'CFA-R1','mode':mode,'selected':selected,'features':COLS+(EXTRA if nonlinear else []),'coef':model.coef_[0].tolist(),'intercept':float(model.intercept_[0]),'n':len(frame),'split_counts':{k:len(d) for k,d in [('train',train),('validation',val),('test',test)]},'evaluation':evals,'subgroups':subgroup,'calibration':calibration,'paired_brier_improvement_vs_B0_CI95':intervals,'seed':SEED,'versions':{'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'sklearn':sklearn.__version__},'source_sha256':hashlib.sha256(Path(csv).read_bytes()).hexdigest() if csv else None,'limitations':'Synthetic labels are generated, not measured. Historical data predicts listing outcomes, not actual shelter duration, medical urgency or donations. No causal inference.'}
    gate=evals[selected]['test']['brier']<=.95*evals['B0']['test']['brier'] and evals[selected]['test']['auroc']>=evals['B0']['test']['auroc']+.05 and intervals[0]>0
    payload['prototype_gate']=bool(gate)
    payload['version_hash']=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()[:16]
    (out/'model.js').write_text('window.CFA_MODEL = '+json.dumps(payload,ensure_ascii=False,separators=(',',':'))+';\n')
    (out/'metrics.json').write_text(json.dumps(payload,indent=2))
    print(json.dumps({k:payload[k] for k in ['mode','selected','n','split_counts','evaluation','subgroups','paired_brier_improvement_vs_B0_CI95','prototype_gate','version_hash']},indent=2))
    return payload
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--csv'); parser.add_argument('--out',default='demo')
    args=parser.parse_args(); run(args.csv,args.out)
