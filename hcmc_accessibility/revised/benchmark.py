"""Fair comparison on the same candidate/demand matrix, including no_path."""
from pathlib import Path
import time
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from model import load_model,scope_matrix,solve
O=Path(__file__).resolve().parent/'outputs'
SEED=20261222; REPEATS=100; MAX_K=10

def main():
    m=load_model(); w=pd.read_csv(O/'ward_summary.csv'); p=m['population']; n=len(m['candidate_ward'])
    rows=[]
    for scope in [None,*range(len(w))]:
        target,allowed,ci,di=scope_matrix(m,scope); candidates=np.flatnonzero(allowed)
        matrix=csr_matrix((np.ones(len(ci),dtype=np.uint8),(ci,di)),shape=(n,len(p)))
        weights=matrix@p
        total=float(p[target].sum()); baseline=float(p[target&(m['baseline_distance']<=1000)].sum())
        code='ALL' if scope is None else w.ward_code.iloc[scope]
        name='Toàn TP.HCM' if scope is None else w.ward_name.iloc[scope]
        def curve(seq):
            seen=set(); gross=0.; cumulative=[]; overlap=[]; gains=[]; old=0.
            for k in range(MAX_K):
                if k<len(seq):
                    j=int(seq[k]); ids=matrix.indices[matrix.indptr[j]:matrix.indptr[j+1]]
                    new=[i for i in ids if i not in seen]; seen.update(new)
                    old+=float(p[new].sum()); gross+=float(weights[j])
                cumulative.append(old); overlap.append(1-old/gross if gross>0 else 0.)
                gains.append(old-(cumulative[-2] if k else 0.))
            return np.array([cumulative,overlap,gains])
        t=time.perf_counter(); result=solve(m,scope,MAX_K); greedy_sites=result['choices'].candidate_id.to_numpy(int); g=curve(greedy_sites); gt=time.perf_counter()-t
        assert np.isclose(g[0,-1],result['newly_covered'])
        t=time.perf_counter(); top=candidates[np.lexsort((candidates,-weights[candidates]))][:MAX_K]; v=curve(top); tt=time.perf_counter()-t
        scope_seed=SEED+(scope+1 if scope is not None else 0)
        rng=np.random.default_rng(scope_seed)
        t=time.perf_counter(); sims=np.array([curve(rng.choice(candidates,size=min(MAX_K,len(candidates)),replace=False)) for _ in range(REPEATS)]); rt=(time.perf_counter()-t)/REPEATS
        for method,values,sd,seconds,runs,sites in [('Greedy',g,np.zeros(MAX_K),gt,1,len(greedy_sites)),('Top-K',v,np.zeros(MAX_K),tt,1,len(top)),('Random',sims.mean(axis=0),sims[:,0,:].std(axis=0),rt,REPEATS,min(MAX_K,len(candidates)))]:
            for k in range(1,MAX_K+1):
                gain=values[0,k-1]
                assert -1e-6<=gain<=total-baseline+1e-5
                rows.append(dict(ward_code=code,ward_name=name,k=k,method=method,eligible_candidates=len(candidates),selected=min(k,sites),eligible_population=total,baseline_covered=baseline,newly_covered=gain,gain_std=sd[k-1],after_pct=100*(baseline+gain)/total if total else np.nan,marginal_gain=values[2,k-1],overlap_ratio=values[1,k-1],curve_seconds=seconds,repeats=runs,seed=scope_seed if method=='Random' else np.nan))
    df=pd.DataFrame(rows);df.to_csv(O/'benchmark_results.csv',index=False)
    pvt=df.pivot(index=['ward_code','ward_name','k'],columns='method',values='newly_covered').reset_index()
    pvt['greedy_minus_topk']=pvt.Greedy-pvt['Top-K'];pvt['greedy_minus_random']=pvt.Greedy-pvt.Random
    pvt['improvement_over_topk_pct']=100*pvt.greedy_minus_topk/pvt['Top-K'].replace(0,np.nan)
    pvt.to_csv(O/'benchmark_summary.csv',index=False)
    df[df.method.eq('Greedy')][['ward_code','ward_name','k','marginal_gain','newly_covered','after_pct']].to_csv(O/'marginal_gain.csv',index=False)
    local=pvt[pvt.ward_code.ne('ALL')]
    agg=local.groupby('k').agg(scopes=('ward_code','size'),greedy_total=('Greedy','sum'),topk_total=('Top-K','sum'),random_total=('Random','sum'),greedy_wins=('greedy_minus_topk',lambda x:(x>1e-6).sum()),greedy_ties=('greedy_minus_topk',lambda x:(x.abs()<=1e-6).sum()),greedy_losses=('greedy_minus_topk',lambda x:(x< -1e-6).sum()))
    agg.reset_index().to_csv(O/'benchmark_all_wards.csv',index=False)
    print('Benchmark:',len(df),'rows;',len(w),'wards;',REPEATS,'random repetitions')
if __name__=='__main__':main()
