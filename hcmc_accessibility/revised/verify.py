from pathlib import Path
import numpy as np,pandas as pd,json
from scipy.sparse import load_npz
from scipy.sparse.csgraph import dijkstra
from model import load_model,solve
P=Path(__file__).resolve().parent;O=P/'outputs';B=P.parent/'runs/edge_v1'
m=load_model();c=pd.read_csv(O/'candidates_clean.csv');w=pd.read_csv(O/'ward_summary.csv');d0=pd.read_csv(B/'demand.csv.gz');d=d0[d0.status.eq('routed')].reset_index(drop=True)
assert np.array_equal(d.cell_id.to_numpy(),m['demand_cell_id'])
# Verify the same 1-km model reproduces archived citywide K=10 and selected wards via full graph.
ref=pd.read_csv(B/'scenario_summary.csv').query("threshold_m==1000 and method=='network_greedy' and budget==10").iloc[0]
r=solve(m,None,10);assert abs(r['newly_covered']-ref.new_covered_population)<.01
G=load_npz(P.parent/'outputs/walking_graph.npz').tocsr()
ranks=w.sort_values('outside',ascending=False).head(3)
checks=[];results=[];selected=[]
for wr in ranks.itertuples():
    ward=int(c.loc[c.ward_code.eq(wr.ward_code),'ward_index'].iloc[0]); r=solve(m,ward,3)
    choices=r['choices'].merge(c,on='candidate_id')
    assert (choices.ward_code==wr.ward_code).all()
    nd=dijkstra(G,directed=False,indices=choices.graph_node.to_numpy(),min_only=True)
    distance=np.minimum(nd[d.u.to_numpy()]+d.along_u_m.to_numpy()+d.snap_m.to_numpy(),nd[d.v.to_numpy()]+d.along_v_m.to_numpy()+d.snap_m.to_numpy())
    hit=(m['demand_ward']==ward)&(m['baseline_distance']>1000)&(distance<=1000)
    actual=float(m['population'][hit].sum());diff=abs(r['newly_covered']-actual)
    mismatch=int(np.count_nonzero(hit!=np.isin(m['demand_cell_id'],r['cells_newly_covered'])))
    assert diff<.01 and mismatch==0,(wr.ward_name,diff,mismatch)
    checks.append(dict(ward_code=wr.ward_code,ward_name=wr.ward_name,requested=3,selected=r['selected'],matrix_gain=r['newly_covered'],full_dijkstra_gain=actual,absolute_diff=diff,mismatch_cells=mismatch))
    results.append(dict(ward_code=wr.ward_code,ward_name=wr.ward_name,baseline_population=wr.population,unknown=wr.unknown,**{k:v for k,v in r.items() if k not in ('choices','cells_newly_covered','ward_index')}))
    selected.append(choices)
pd.DataFrame(checks).to_csv(O/'scenario_verification.csv',index=False)
pd.DataFrame(results).to_csv(O/'example_scenarios.csv',index=False)
pd.concat(selected).to_csv(O/'example_selected_sites.csv',index=False)
print(pd.DataFrame(results).to_string(index=False))
# Every administrative unit: no outside points, no duplicate recommendations, bounded and nonnegative.
for i in range(168):
    rr=solve(m,i,3);cs=rr['choices'].candidate_id.to_numpy(int)
    assert len(cs)==len(set(cs.tolist())) and (m['candidate_ward'][cs]==i).all()
    assert rr['newly_covered']>=0 and rr['after_covered']<=rr['routed_population']+1e-6
print('PASS: 168 scopes, 3 independently recalculated ward scenarios, citywide regression')
