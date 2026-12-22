"""Reconcile every scope and independently recompute selected scenarios."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.sparse import load_npz
from scipy.sparse.csgraph import dijkstra
from model import load_model,solve
P=Path(__file__).resolve().parent; O=P/'outputs'; B=P.parent/'runs/edge_v1'
m=load_model(); c=pd.read_csv(O/'candidates_clean.csv'); w=pd.read_csv(O/'ward_summary.csv')
d0=pd.read_csv(B/'demand.csv.gz'); d=d0[d0.status.isin(['routed','no_path'])].reset_index(drop=True)
assert np.array_equal(d.cell_id.to_numpy(),m['demand_cell_id'])
assert np.allclose(d.population.to_numpy(),m['population'],rtol=1e-12,atol=1e-9)
assert np.array_equal(c.candidate_id.to_numpy(),np.arange(len(c)))
assert np.array_equal(c.ward_index.to_numpy(),m['candidate_ward'])
clean=pd.read_csv(O/'demand_clean.csv.gz',usecols=['cell_id','ward_index','status'])
clean=clean[clean.status.isin(['routed','no_path'])]
assert np.array_equal(clean.cell_id.to_numpy(),m['demand_cell_id'])
assert np.array_equal(clean.ward_index.to_numpy(),m['demand_ward'])
assert set(c.ward_code)==set(w.ward_code)
assert np.array_equal(c.ward_code.to_numpy(),w.ward_code.to_numpy()[m['candidate_ward']])
assert np.all((m['demand_ward']>=0)&(m['demand_ward']<len(w)))
assert np.all(m['baseline_distance'][m['demand_no_path']]==np.inf)
assert np.array_equal(d.status.eq('no_path').to_numpy(),m['demand_no_path'])
assert np.array_equal(d.network_city150_m.fillna(np.inf).to_numpy(),m['baseline_distance'])
assert np.isclose(w.population.sum(),d0.population.sum())
assert np.isclose(w.routed_population.sum(),m['population'][~m['demand_no_path']].sum())
assert np.isclose(w.unknown.sum(),d0.loc[d0.status.ne('routed'),'population'].sum())
assert np.isclose(w.covered.sum(),m['population'][m['baseline_distance']<=1000].sum())
G=load_npz(P.parent/'outputs/walking_graph.npz').tocsr()
checks=[];results=[]; selected=[]
names=['Củ Chi','Lái Thiêu','Long Hải','Hiệp Bình','Côn Đảo','Thạnh An']
scopes=[(int(w.index[w.ward_name.eq(name)][0]),name,3) for name in names]+[(None,'Toàn TP.HCM',10)]
for ward,name,k in scopes:
    r=solve(m,ward,k); choices=r['choices'].merge(c,on='candidate_id')
    target=np.ones(len(d),bool) if ward is None else m['demand_ward']==ward
    if len(choices):
        nd=dijkstra(G,directed=False,indices=choices.graph_node.to_numpy(),min_only=True)
        distance=np.minimum(nd[d.u.to_numpy()]+d.along_u_m.to_numpy()+d.snap_m.to_numpy(),
                            nd[d.v.to_numpy()]+d.along_v_m.to_numpy()+d.snap_m.to_numpy())
    else: distance=np.full(len(d),np.inf)
    hit=target&(m['baseline_distance']>1000)&(distance<=1000)
    actual=float(m['population'][hit].sum()); diff=abs(r['newly_covered']-actual)
    mismatch=int(np.count_nonzero(hit!=np.isin(m['demand_cell_id'],r['cells_newly_covered'])))
    assert diff<.01 and mismatch==0,(name,diff,mismatch)
    assert np.isclose(r['new_no_path'],m['population'][hit&m['demand_no_path']].sum())
    code='ALL' if ward is None else w.ward_code.iloc[ward]
    checks.append(dict(ward_code=code,ward_name=name,requested=k,selected=r['selected'],matrix_gain=r['newly_covered'],full_dijkstra_gain=actual,absolute_diff=diff,mismatch_cells=mismatch,new_no_path=r['new_no_path']))
    results.append(dict(ward_code=code,ward_name=name,baseline_population=float(w.population.sum() if ward is None else w.population.iloc[ward]),**{key:v for key,v in r.items() if key not in ('choices','cells_newly_covered','ward_index')}))
    selected.append(choices)
ref=pd.read_csv(B/'scenario_summary.csv').iloc[0]
assert abs(results[-1]['newly_covered']-ref.new_covered_population)<.01
pd.DataFrame(checks).to_csv(O/'scenario_verification.csv',index=False)
pd.DataFrame(results).to_csv(O/'example_scenarios.csv',index=False)
pd.concat(selected).to_csv(O/'example_selected_sites.csv',index=False)
for i in range(len(w)):
    previous=0.
    for k in range(1,11):
        r=solve(m,i,k); cs=r['choices'].candidate_id.to_numpy(int)
        assert len(cs)==len(set(cs.tolist())) and (m['candidate_ward'][cs]==i).all()
        assert -1e-6<=previous<=r['newly_covered']+1e-6 and r['selected']<=k
        assert r['after_covered']<=r['eligible_population']+1e-6
        assert np.isclose(r['newly_covered'],r['new_outside']+r['new_no_path'])
        previous=r['newly_covered']
print(pd.DataFrame(results).to_string(index=False))
print('PASS:',len(w)*10,'ward-budget cases;',len(checks),'independent Dijkstra scenarios')
