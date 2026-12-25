"""Fit compact, browser-executable weight regression to BodyM silhouettes.
BodyM: Amazon Science, CC BY-NC 4.0, noncommercial research only.
Do not publish subject IDs, weights, or masks. Only learned coefficients and aggregate metrics.
"""
import json, math, os
from pathlib import Path
import numpy as np
from sklearn.linear_model import Ridge, HuberRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error
P=Path(os.environ.get('BODYM_CACHE_DIR','.bodym-cache'));OUT=P/'model.json'
BANDS=[(.21,.28),(.28,.34),(.34,.40),(.40,.46),(.46,.52),(.52,.58),(.58,.65),(.65,.72),(.72,.80)]
def features(row, mode='full'):
    h=row['height']; f=np.array(row['front']['bands']);s=np.array(row['side']['bands'])
    fr=np.array(row['front']['run']);sr=np.array(row['side']['run'])
    # cm and volume terms. The normalized silhouette is scaled to known height.
    area=(f*s)*(h**3)/1000
    torso=np.mean(fr[15:43]*sr[15:43])*h**3/1000
    whole=np.mean(fr*sr)*h**3/1000
    return np.r_[h, f*h,s*h,area,torso,whole]
def baseline(r):
    return math.pi/4*np.mean(np.array(r['front']['sum'])*np.array(r['side']['sum']))*r['height']**3/1000
def photo_quality(r):
    f=np.array(r['front']['bands']);s=np.array(r['side']['bands'])
    a=f[1:5].mean();b=s[1:5].mean()
    return .13<=a<=.36 and .08<=b<=.27 and .43<=b/a<=.99
def metrics(y,p):
    e=np.abs(y-p); return {'n':int(len(y)), 'mae':round(float(e.mean()),2),'rmse':round(float(np.sqrt(np.mean(e**2))),2),'median_abs':round(float(np.median(e)),2),'p90_abs':round(float(np.quantile(e,.9)),2),'bias':round(float((p-y).mean()),2),'within_10kg':round(float(np.mean(e<=10)*100),1)}
rows=[]
for line in (P/'features.jsonl').read_text().splitlines():
    try:rows.append(json.loads(line))
    except:pass
# Verify subject-disjoint splits, remove overlap from training as a precaution.
testids={r['id'] for r in rows if r['split']!='train'}
sets={s:[r for r in rows if r['split']==s and (s!='train' or r['id'] not in testids)] for s in ['train','testA','testB']}
for s,v in sets.items():print(s,'n=',len(v),'quality pass',sum(photo_quality(r) for r in v))
tr=sets['train'];X=np.array([features(r) for r in tr]);y=np.array([r['weight'] for r in tr])
if len(tr)<150 or len(sets['testB'])<30:raise ValueError('too few samples')
cv=KFold(n_splits=5,shuffle=True,random_state=192)
candidates=[]
for a in [.1,1,3,10,20,50,100]:
    model=make_pipeline(StandardScaler(),Ridge(alpha=a))
    xx=cross_val_predict(model,X,y,cv=cv)
    candidates.append((mean_absolute_error(y,xx),f'Ridge {a}',model))
for eps in [1.4,1.8]:
    model=make_pipeline(StandardScaler(),HuberRegressor(epsilon=eps,alpha=.5,max_iter=1000))
    xx=cross_val_predict(model,X,y,cv=cv);candidates.append((mean_absolute_error(y,xx),f'Huber {eps}',model))
for depth in [2,3]:
    model=GradientBoostingRegressor(n_estimators=160,max_depth=depth,min_samples_leaf=10,learning_rate=.04,loss='huber',random_state=74)
    xx=cross_val_predict(model,X,y,cv=cv);candidates.append((mean_absolute_error(y,xx),f'GB {depth}',model))
candidates.sort(key=lambda a:a[0]);print('CV',[(n,round(e,3)) for e,n,_ in candidates]);best_cv,name,model=candidates[0]
# Use the compact, robust regression if near the strongest model; selection uses training CV only.
if not hasattr(model,'named_steps'):
    linear=min((c for c in candidates if hasattr(c[2],'named_steps')),key=lambda c:c[0])
    if linear[0]<best_cv+.3:best_cv,name,model=linear
model.fit(X,y)
print('selected',name,'CV MAE',best_cv)
agg={}
for s,rr in sets.items():
    if not rr:continue
    xx=np.array([features(r) for r in rr]); yy=np.array([r['weight'] for r in rr])
    pp=model.predict(xx);old=np.array([baseline(r) for r in rr])
    agg[s]={'model':metrics(yy,pp),'baseline':metrics(yy,old)}
    ok=np.array([photo_quality(r) for r in rr])
    if ok.any():agg[s]['quality_pass']={'coverage_pct':round(float(ok.mean()*100),1),'model':metrics(yy[ok],pp[ok]),'baseline':metrics(yy[ok],old[ok])}
    slim=(yy>=55)&(yy<=70)
    if slim.any():agg[s]['55_to_70kg']={'model':metrics(yy[slim],pp[slim]),'baseline':metrics(yy[slim],old[slim])}
    print(s,json.dumps(agg[s]))
# Export aggregate and coefficients. No raw records.
if hasattr(model,'named_steps'):
    scaler=model.named_steps['standardscaler'];reg=list(model.named_steps.values())[-1]
    coef=reg.coef_/scaler.scale_;intercept=float(reg.intercept_-np.dot(coef,scaler.mean_))
    weights={'kind':'linear','intercept':round(intercept,10),'coef':coef.round(10).tolist()}
else:
    trees=[]
    for est in model.estimators_[:,0]:
        t=est.tree_
        trees.append({'l':t.children_left.tolist(),'r':t.children_right.tolist(),'f':t.feature.tolist(),'t':t.threshold.round(9).tolist(),'v':t.value.ravel().round(9).tolist()})
    weights={'kind':'gb','initial':float(model.init_.constant_.ravel()[0]),'rate':float(model.learning_rate),'trees':trees}
artifact={'version':'bodym-2026-12-25-v1','source':'https://registry.opendata.aws/bodym/','license':'CC BY-NC 4.0, noncommercial research only','model':name,'cv_mae':round(best_cv,2),'bands':BANDS,'height_bounds':[round(float(min(r['height'] for r in tr)),2),round(float(max(r['height'] for r in tr)),2)],'metrics':agg,'weights':weights}
OUT.write_text(json.dumps(artifact,separators=(',',':'))+'\n')
print('artifact bytes',OUT.stat().st_size)
