"""Sensitivity of RQ1; use existing distances, no new network assumptions."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
P=Path(__file__).resolve().parent; O=P/'outputs'; B=P.parent/'runs/edge_v1'
def main():
    d=pd.read_csv(B/'demand.csv.gz')
    keys=pd.read_csv(O/'demand_clean.csv.gz',usecols=['cell_id','ward_code'])
    assert d.cell_id.equals(keys.cell_id)
    d['ward_code']=keys.ward_code
    w=pd.read_csv(O/'ward_summary.csv'); p=d.population
    comparable=w.loc[w.routed_population.gt(0),'ward_code']
    main=d.network_city150_m; cols=[f'network_city{s}_m' for s in [50,150,300]]
    common=d[cols].notna().all(axis=1)
    def summarize(dist,t,mask=None):
        if mask is None: mask=pd.Series(True,index=d.index)
        routed=mask&dist.notna(); covered=routed&dist.le(t)
        total=float(p[mask].sum());rp=float(p[routed].sum()); cp=float(p[covered].sum())
        return dict(total_population=total,routed_population=rp,covered_population=cp,outside_population=rp-cp,unknown_population=total-rp,coverage_pct_routed=100*cp/rp if rp else np.nan,confirmed_pct_all=100*cp/total if total else np.nan)
    threshold=[];rank=[]
    for t in [750,1000,1250]:
        threshold.append(dict(threshold_m=t,**summarize(main,t)))
        vals=d.loc[main.gt(t)].groupby('ward_code').population.sum().reindex(w.ward_code,fill_value=0)
        rank.append(vals.rename(t))
    ranks=pd.concat(rank,axis=1); ranknums=ranks.loc[comparable].rank(ascending=False,method='average').reindex(ranks.index)
    baseline=ranknums[1000]; rr=[]
    for t in ranks:
        top=set(ranks.loc[comparable,t].sort_values(ascending=False,kind='stable').head(10).index)
        base=set(ranks.loc[comparable,1000].sort_values(ascending=False,kind='stable').head(10).index)
        rho=float(spearmanr(baseline.loc[comparable],ranknums.loc[comparable,t]).statistic)
        rr.append(dict(threshold_m=t,spearman_vs_1000=rho,top10_overlap=len(base&top),comparable_wards=len(comparable)))
    rankout=pd.DataFrame({'ward_code':ranks.index})
    for t in ranks:
        rankout[f'outside_{t}']=ranks[t].to_numpy(); rankout[f'rank_{t}']=ranknums[t].to_numpy()
    rankout.merge(w[['ward_code','ward_name']],on='ward_code').to_csv(O/'threshold_ward_ranks.csv',index=False)
    pd.DataFrame(rr).to_csv(O/'ranking_stability.csv',index=False)
    pd.DataFrame(threshold).to_csv(O/'threshold_sensitivity.csv',index=False)
    snap=[]
    for s,col in zip([50,150,300],cols):
        for sample,mask in [('all',None),('matched',common)]:
            snap.append(dict(snap_m=s,sample=sample,**summarize(d[col],1000,mask)))
    pd.DataFrame(snap).to_csv(O/'snap_sensitivity.csv',index=False)
    pd.DataFrame([dict(method=method,**summarize(dist,1000,main.notna())) for method,dist in [('Haversine',d.haversine_m),('Network',main)]]).to_csv(O/'distance_comparison.csv',index=False)
    print('Sensitivity:',len(d),'cells; three thresholds and snap limits')
if __name__=='__main__':main()
