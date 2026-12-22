"""Build the 500 m candidate matrix for the current 1-km coverage model."""
from pathlib import Path
import sys,time,json,subprocess
import numpy as np,pandas as pd,geopandas as gpd,shapely
from pyproj import Transformer
from scipy.spatial import cKDTree
from scipy.sparse import load_npz,csr_matrix
from scipy.sparse.csgraph import dijkstra
P=Path(__file__).resolve().parents[1];ROOT=P.parent; O=P/'runs/edge_v1'
SPACING=500
reuse='--reuse-cache' in sys.argv
B=O/'matrix_cache';B.mkdir(exist_ok=True);t0=time.time()
d0=pd.read_csv(O/'demand.csv.gz');d=d0.loc[d0.status.eq('routed')].reset_index(drop=True)
s=pd.read_csv(O/'store_snap.csv');s=s[s.in_city]
p=d.population.to_numpy();base=d.network_city150_m.to_numpy()
u=d.u.to_numpy(np.int32);v=d.v.to_numpy(np.int32);da=d.along_u_m.to_numpy()+d.snap_m.to_numpy();db=d.along_v_m.to_numpy()+d.snap_m.to_numpy()
e=np.load(O/'edge_index.npz');x=e['x'];y=e['y'];lon=e['lon'];lat=e['lat']
G=load_npz(P/'outputs/walking_graph.npz').tocsr(); n=G.shape[0]
fwd=Transformer.from_crs(4326,32648,always_xy=True);inv=Transformer.from_crs(32648,4326,always_xy=True)
dx,dy=fwd.transform(d.lng.to_numpy(),d.lat.to_numpy())
# Eligible vertex pool is both endpoints of accepted demand projections. Filter geometry and proximity to current supply.
pool=np.unique(np.r_[u,v])
region=gpd.read_file(ROOT/'data/external/vnm_admin1.geojson').query("adm1_pcode=='VNM.032'").to_crs(32648).geometry.iloc[0]
shapely.prepare(region);pool=pool[shapely.covers(region,shapely.points(x[pool],y[pool]))]
sx,sy=fwd.transform(s.lng.to_numpy(),s.lat.to_numpy())
ds,_=cKDTree(np.c_[sx,sy]).query(np.c_[x[pool],y[pool]],workers=2)
pool=pool[ds>=100]
def grid_candidates(pool,spacing):
 ix=np.floor(x[pool]/spacing).astype(np.int64);iy=np.floor(y[pool]/spacing).astype(np.int64)
 key=ix*1000000+iy;mid=np.hypot(x[pool]-(ix+.5)*spacing,y[pool]-(iy+.5)*spacing)
 order=np.lexsort((pool,mid,key));key=key[order];first=np.r_[True,key[1:]!=key[:-1]]
 return np.sort(pool[order[first]])
nodes=grid_candidates(pool,SPACING);nca=len(nodes)
print('candidate nodes',nca,'eligible road vertices',len(pool),'resolved population',p.sum(),flush=True)
c=pd.DataFrame(dict(candidate_id=np.arange(nca),graph_node=nodes,lng=lon[nodes],lat=lat[nodes],utm_x=x[nodes],utm_y=y[nodes]))
c.to_csv(O/'candidate_sites.csv',index=False)
def write(name,arr,dtype): np.asarray(arr,dtype=dtype).tofile(B/(name+'.bin'))

if reuse:
 assert np.array_equal(np.fromfile(B/'candidates.bin',dtype='<i4'),nodes)
 assert np.allclose(np.fromfile(B/'population.bin',dtype='<f8'),p,rtol=1e-10,atol=1e-9)
else:
 write('indptr',G.indptr,'int32');write('indices',G.indices,'int32');write('weights',G.data,'float64')
 attach_nodes=np.r_[u,v];attach_ids=np.tile(np.arange(len(d),dtype=np.int32),2);attach_cost=np.r_[da,db]
 order=np.argsort(attach_nodes,kind='stable');cnt=np.bincount(attach_nodes,minlength=n)
 write('demand_ptr',np.r_[0,np.cumsum(cnt)],'int32');write('demand_id',attach_ids[order],'int32');write('demand_cost',attach_cost[order],'float64');write('population',p,'float64');write('candidates',nodes,'int32')
 exe=O/'limited_routes'
 subprocess.run(['g++','-O3','-std=c++17',str(P/'scripts/limited_routes.cpp'),'-o',str(exe)],check=True)
 subprocess.run([str(exe),str(B),'1250.001'],check=True)
rec=np.fromfile(B/'coverage.bin',dtype=[('candidate','<i4'),('demand','<i4'),('dist','<f4')]);print('network records',len(rec),flush=True)
assert np.all(rec['dist']>=0) and (rec['candidate'].max()<nca) and (rec['demand'].max()<len(d))
# Independent citywide K=10 regression check for the current objective.
keep=rec['dist']<=1000
M=csr_matrix((np.ones(keep.sum(),np.float32),(rec['candidate'][keep],rec['demand'][keep])),shape=(nca,len(d)))
assert M.data.max(initial=0)==1
unmet=base>1000
remaining=p*unmet
allowed=np.ones(nca,bool); seq=[]
for _ in range(10):
 scores=M@remaining; scores[~allowed]=-1
 j=int(np.argmax(scores))
 if scores[j]<=1e-8: break
 hit=M.indices[M.indptr[j]:M.indptr[j+1]]
 remaining[hit]=0; allowed[j]=False; seq.append(j)
assert seq
hit=np.asarray(M[np.array(seq)].sum(axis=0)).ravel()>0
nd=dijkstra(G,directed=False,indices=nodes[seq],min_only=True)
dest=np.minimum(nd[u]+da,nd[v]+db)
actual=float(p[unmet&(dest<=1000)].sum())
matrix_gain=float(p[unmet&hit].sum())
assert abs(actual-matrix_gain)<.01
row=dict(threshold_m=1000,method='network_greedy',budget=10,new_covered_population=actual,final_coverage_pct=100*(p[~unmet].sum()+actual)/p.sum())
pd.DataFrame([row]).to_csv(O/'scenario_summary.csv',index=False)
print('Citywide K=10 full-graph verification:',actual, 'matrix:',matrix_gain, flush=True)
