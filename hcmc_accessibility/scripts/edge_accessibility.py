"""Audited nearest-edge walking accessibility. Reuse immutable pilot OSM topology.
Distances use projected road-segment length and two straight connector lengths.
No inference of pedestrian safety or travel time from actual observations.
"""
from pathlib import Path
import hashlib,json,time,platform,sys
import numpy as np,pandas as pd,geopandas as gpd,shapely,rasterio
from rasterio.mask import mask
from shapely.geometry import mapping
from shapely import STRtree
from pyproj import Transformer,Geod
from scipy.sparse import load_npz,csr_matrix,hstack,vstack
from scipy.sparse.csgraph import dijkstra,connected_components
from scipy.spatial import cKDTree
from sklearn.neighbors import BallTree
from scipy.stats import describe
P=Path(__file__).resolve().parents[1]; ROOT=P.parent; OLD=P/'outputs'
O=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else P/'runs/edge_v1';O.mkdir(parents=True,exist_ok=True)
t0=time.time()
def dump(name,obj): (O/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False,default=lambda x:x.item() if isinstance(x,np.generic) else str(x)))
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
files=['data/bhx_stores.csv','data/crawl_audit.json','data/validation.json','data/external/vnm_admin1.geojson','data/external/vnm_pop_2026_cn_100m.tif','data/external/vietnam-latest.osm.pbf','outputs/store_province_join.csv','hcmc_accessibility/outputs/walking_graph.npz','hcmc_accessibility/outputs/walking_nodes.npz','hcmc_accessibility/outputs/hcmc_demand_accessibility.csv.gz']
manifest=[dict(path=f,bytes=(ROOT/f).stat().st_size,sha256=sha(ROOT/f)) for f in files]
dump('input_manifest.json',{'files':manifest,'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'shapely':shapely.__version__,'scipy':__import__('scipy').__version__,'geopandas':gpd.__version__,'command':' '.join(sys.argv)})
reg=gpd.read_file(ROOT/'data/external/vnm_admin1.geojson').query("adm1_pcode=='VNM.032'").iloc[0]
trans=Transformer.from_crs(4326,32648,always_xy=True);inv=Transformer.from_crs(32648,4326,always_xy=True)
bd=gpd.GeoSeries([reg.geometry],crs=4326).to_crs(32648).iloc[0]
allstores=pd.read_csv(ROOT/'outputs/store_province_join.csv')
raw=pd.read_csv(ROOT/'data/bhx_stores.csv')
assert set(raw.storeId)==set(allstores.storeId) and raw.storeId.is_unique and allstores.storeId.is_unique
in_city=shapely.covers(reg.geometry,shapely.points(allstores.lng,allstores.lat))
assert np.array_equal(in_city,allstores.adm1_pcode.eq('VNM.032').to_numpy())
sx_all,sy_all=trans.transform(allstores.lng.to_numpy(),allstores.lat.to_numpy())
near=shapely.dwithin(bd,shapely.points(sx_all,sy_all),5000)
s=allstores.loc[near].copy().reset_index(drop=True);s['in_city']=in_city[near]
sx,sy=sx_all[near],sy_all[near]
with rasterio.open(ROOT/'data/external/vnm_pop_2026_cn_100m.tif') as ds:
 im,aff=mask(ds,[mapping(reg.geometry)],crop=True,filled=False,all_touched=False)
 img=im[0]; valid=(~np.ma.getmaskarray(img))&np.isfinite(img.data)&(img.data>0)
 rr,cc=np.where(valid);p=img.data[rr,cc].astype(float);lons=aff.c+(cc+.5)*aff.a;lats=aff.f+(rr+.5)*aff.e
 rasterinfo={'crs':str(ds.crs),'source_shape':list(ds.shape),'bounds':list(ds.bounds),'resolution':list(ds.res),'nodata':ds.nodata}
 assert abs(aff.b)+abs(aff.d)<1e-12
# Geodesic polygon area varies by latitude. Compute once per occupied raster row.
geo=Geod(ellps='WGS84'); unique_r,ir=np.unique(rr,return_inverse=True)
area=[]
for row in unique_r:
 la=aff.f+(row+.5)*aff.e; dx=abs(aff.a)/2;dy=abs(aff.e)/2
 ar,_=geo.polygon_area_perimeter([-dx,dx,dx,-dx],[la-dy,la-dy,la+dy,la+dy]);area.append(abs(ar)/1e6)
area=np.array(area)[ir]
old=pd.read_csv(OLD/'hcmc_demand_accessibility.csv.gz')
assert len(old)==len(p) and np.allclose(old.lat,lats,atol=1e-9,rtol=0) and np.allclose(old.lng,lons,atol=1e-9,rtol=0)
assert np.allclose(p,old.population,atol=1e-7,rtol=1e-8)
px,py=trans.transform(lons,lats)
dump('baseline_audit.json',{'raw_store_count':len(raw),'unique_store_ids':int(raw.storeId.nunique()),'raw_null_counts':raw.isna().sum().to_dict(),'city_polygon_stores':int(in_city.sum()),'city_assignment_equal':True,'duplicate_coordinate_pairs':int(raw.duplicated(['lat','lng']).sum()),'boundary_buffer_stores':int((~s.in_city).sum()),'admin_code':reg.adm1_pcode,'boundary_updated':reg.updated,'boundary_area_sqkm':reg.area_sqkm,'demand_cells':len(p),'population':p.sum(),'pilot_cells_and_weights_reproduced':True,'raster':rasterinfo,'official_merger_scale':14002598,'official_scale_definition':'2025 administrative restructuring population scale, not same-year census or WorldPop total','official_scale_url':'https://tongdieutrakinhte2026.nso.gov.vn/Blog/Detail/don-vi-hanh-chinh-viet-nam'})
print('Population reproduced',len(p),p.sum(),'stores',int(in_city.sum()),'buffer supply',int((~s.in_city).sum()),flush=True)
G=load_npz(OLD/'walking_graph.npz').tocsr(); N=G.shape[0]
nodes=np.load(OLD/'walking_nodes.npz');lon=nodes['lon'];lat=nodes['lat'];comp=nodes['component'];x,y=trans.transform(lon,lat)
assert N==len(x)==len(comp) and (G-G.T).nnz==0 and G.data.min()>0
from scipy.sparse import triu
up=triu(G,k=1,format='coo'); a,b,w=up.row.astype(np.int32),up.col.astype(np.int32),up.data
assert np.allclose(np.hypot(x[a]-x[b],y[a]-y[b]),w)
del up
# Exact nearest segment within max snap via local STRtrees. Each point tile queries segments whose bbox intersects tile expanded by max radius.
minx=np.minimum(x[a],x[b]);maxx=np.maximum(x[a],x[b]);miny=np.minimum(y[a],y[b]);maxy=np.maximum(y[a],y[b])
def snap(qx,qy,maxdist=300,tile=10000):
 n=len(qx);ei=np.full(n,-1,np.int32);t=np.full(n,np.nan);dd=np.full(n,np.inf)
 ix=np.floor(qx/tile).astype(np.int64);iy=np.floor(qy/tile).astype(np.int64)
 keys=ix*1000000+iy;order=np.argsort(keys);ks=keys[order];cuts=np.r_[0,np.flatnonzero(ks[1:]!=ks[:-1])+1,n]
 for lo,hi in zip(cuts[:-1],cuts[1:]):
  jj=order[lo:hi];xx=ix[jj[0]]*tile;yy=iy[jj[0]]*tile
  ee=np.flatnonzero((maxx>=xx-maxdist)&(minx<=xx+tile+maxdist)&(maxy>=yy-maxdist)&(miny<=yy+tile+maxdist))
  if not len(ee):continue
  ls=shapely.linestrings(np.stack([np.column_stack([x[a[ee]],y[a[ee]]]),np.column_stack([x[b[ee]],y[b[ee]]])],axis=1))
  tree=STRtree(ls);hits,d=tree.query_nearest(shapely.points(qx[jj],qy[jj]),max_distance=maxdist,return_distance=True,all_matches=True)
  if not hits.size:continue
  # Deterministic ties by edge index. Use returned exact distances.
  pairs=np.lexsort((ee[hits[1]],d,hits[0]));di=hits[0,pairs];first=np.r_[True,di[1:]!=di[:-1]];pairs=pairs[first]
  k=jj[hits[0,pairs]];e=ee[hits[1,pairs]]
  dx=x[b[e]]-x[a[e]];dy=y[b[e]]-y[a[e]]
  frac=np.clip(((qx[k]-x[a[e]])*dx+(qy[k]-y[a[e]])*dy)/(w[e]**2),0,1)
  ei[k]=e;t[k]=frac;dd[k]=np.hypot(qx[k]-(x[a[e]]+frac*dx),qy[k]-(y[a[e]]+frac*dy))
  assert np.allclose(dd[k],d[pairs],atol=1e-6)
 return ei,t,dd
print('Snapping to segments...',flush=True)
de,dt,ds=snap(px,py);se,st,ss=snap(sx,sy)
print('Snapping complete',time.time()-t0,'demand accepted <=300m',sum(ds<=300),'stores',sum(ss<=300),flush=True)
edge_snap_farther=np.isfinite(ds)&(ds>old.demand_snap_m.to_numpy()+1e-5) # isolated nodes have no incident routable edge
print('Edge snap farther than nearest vertex:',int(edge_snap_farther.sum()),flush=True)
def edge_fields(e,t,d):
 ok=e>=0;u=np.where(ok,a[np.maximum(e,0)],-1);v=np.where(ok,b[np.maximum(e,0)],-1)
 return u,v,np.where(ok,t*w[np.maximum(e,0)],np.nan),np.where(ok,(1-t)*w[np.maximum(e,0)],np.nan)
du,dv,da,db=edge_fields(de,dt,ds);su,sv,sa,sb=edge_fields(se,st,ss)
d=pd.DataFrame(dict(cell_id=np.arange(len(p)),lat=lats,lng=lons,population=p,cell_area_km2=area,population_density_per_km2=p/area,edge_id=de,edge_fraction=dt,snap_m=np.where(np.isfinite(ds),ds,np.nan),u=du,v=dv,along_u_m=da,along_v_m=db))
s['edge_id']=se;s['edge_fraction']=st;s['snap_m']=np.where(np.isfinite(ss),ss,np.nan);s['u']=su;s['v']=sv;s['along_u_m']=sa;s['along_v_m']=sb
# Add a virtual source with cheapest store-to-endpoint weights (no duplicate summation).
def solve(storemask,maxsnap,return_pre=False):
 accepted=np.flatnonzero(storemask&(ss<=maxsnap));assert len(accepted)
 ends=np.r_[su[accepted],sv[accepted]];cost=np.r_[ss[accepted]+sa[accepted],ss[accepted]+sb[accepted]];sid=np.r_[accepted,accepted]
 order=np.lexsort((s.storeId.to_numpy()[sid],cost,ends));ends,cost,sid=ends[order],cost[order],sid[order]
 first=np.r_[True,ends[1:]!=ends[:-1]];ends,cost,sid=ends[first],cost[first],sid[first]
 rootrow=csr_matrix((np.maximum(cost,1e-8),(np.zeros(len(ends),int),ends)),shape=(1,N))
 ext=vstack([G,rootrow],format='csr');ext=hstack([ext,csr_matrix((N+1,1))],format='csr')
 dist,pre=dijkstra(ext,directed=True,indices=N,return_predecessors=True);del ext
 ok=(de>=0)&(ds<=maxsnap)
 raw=np.full(len(p),np.inf);ep=np.full(len(p),-1,np.int32)
 va=dist[du[ok]]+da[ok];vb=dist[dv[ok]]+db[ok];raw[ok]=ds[ok]+np.minimum(va,vb);ep[ok]=np.where(va<=vb,du[ok],dv[ok])
 # Direct movement along the SAME segment is essential: endpoint detours overestimate close points.
 direct_store=np.full(len(p),-1,np.int32)
 ix=np.argsort(de);dex=de[ix]
 for j in accepted:
  l=np.searchsorted(dex,se[j],'left');r=np.searchsorted(dex,se[j],'right')
  ids=ix[l:r];ids=ids[ok[ids]]
  direct=ds[ids]+ss[j]+np.abs(dt[ids]-st[j])*w[se[j]]
  take=direct<raw[ids];raw[ids[take]]=direct[take];direct_store[ids[take]]=j
 # All raw missing are either snap failure or graph component without accessible store.
 raw[~ok]=np.inf
 return dict(raw=raw,dist=dist,pre=pre,endpoint=ep,direct_store=direct_store,root_stores=dict(zip(ends.tolist(),sid.tolist())),accepted=accepted)
def hav(mask):
 bs=BallTree(np.radians(s.loc[mask,['lat','lng']].to_numpy()),metric='haversine')
 hh,ii=bs.query(np.radians(np.c_[lats,lons]));return hh.ravel()*6371008.8,s.loc[mask,'storeId'].to_numpy()[ii.ravel()]
city=s.in_city.to_numpy();direct,hi=hav(city);near_direct,near_id=hav(np.ones(len(s),bool))
d['haversine_m']=direct;d['haversine_store_id']=hi
def wm(values,weights):return float(np.average(values,weights=weights)) if len(values) else np.nan
def wp(v,p,q):
 idx=np.argsort(v);return float(v[idx][np.searchsorted(np.cumsum(p[idx]),q*p.sum())])
stats=[];cov=[];solutions={}
for label,mask0,sn,h in [('city50',city,50,direct),('city150',city,150,direct),('city300',city,300,direct),('buffer150',np.ones(len(s),bool),150,near_direct)]:
 sol=solve(mask0,sn); rawd=sol['raw']; valid=np.isfinite(rawd);snap_ok=(ds<=sn)
 # numerical lower bound tolerance for projection vs spherical distances (raw-to-target).
 assert not (valid & (rawd<h-np.maximum(10,.004*h))).any()
 stats.append(dict(config=label,snap_limit_m=sn,stores_accepted=len(sol['accepted']),routed_cells=int(valid.sum()),routed_population=p[valid].sum(),no_snap_population=p[~snap_ok].sum(),no_path_population=p[snap_ok&~valid].sum(),weighted_mean_network_m=wm(rawd[valid],p[valid]),weighted_mean_direct_m=wm(h[valid],p[valid]),weighted_median_network_m=wp(rawd[valid],p[valid],.5),weighted_p90_network_m=wp(rawd[valid],p[valid],.9)))
 for threshold in [250,1000/3,500,2000/3,750,1000,1250,1500,2000,3000]:
  aa=h<=threshold;bb=rawd<=threshold
  cov.append(dict(config=label,threshold_m=threshold,total_population=p.sum(),resolved_population=p[valid].sum(),confirmed_network_covered=p[bb].sum(),direct_matched_pct=100*p[aa&valid].sum()/p[valid].sum(),network_matched_pct=100*p[bb].sum()/p[valid].sum(),lower_citywide_pct=100*p[bb].sum()/p.sum(),upper_citywide_pct=100*(p[bb].sum()+p[~valid].sum())/p.sum(),direct_only_population=p[aa&valid&~bb].sum()))
 d['network_'+label+'_m']=np.where(valid,rawd,np.nan)
 if label=='city150':main=sol
 else: del sol
 print(label,stats[-1],flush=True)
d['status']=np.where(ds>150,'no_snap',np.where(np.isfinite(main['raw']),'routed','no_path'))
# Matched sensitivity for all thresholds + prior node-pilot model.
common=np.isfinite(d.network_city50_m)&np.isfinite(d.network_city150_m)&np.isfinite(d.network_city300_m)&np.isfinite(d.network_buffer150_m)&np.isfinite(old.network_m_snap150)
paired=[]
for col,array in [('haversine',direct),('node150',old.network_m_snap150.to_numpy())]+[(k,d['network_'+k+'_m'].to_numpy()) for k in ['city50','city150','city300','buffer150']]:
 for threshold in [1000/3,2000/3,750,1000,1250]:
  paired.append(dict(config=col,threshold_m=threshold,common_population=p[common].sum(),coverage_pct=100*p[common&(array<=threshold)].sum()/p[common].sum(),weighted_mean_m=wm(array[common],p[common])))
pd.DataFrame(paired).to_csv(O/'matched_sensitivity.csv',index=False)
pd.DataFrame(stats).to_csv(O/'snap_comparison.csv',index=False);pd.DataFrame(cov).to_csv(O/'accessibility_by_threshold.csv',index=False)
# 30 stratified, seeded sample (geographic proxy strata). Compare reverse endpoint solve independently
# using original graph and separately enumerated store endpoints; reconstruct actual paths.
rng=np.random.default_rng(20261221);rrt=main['raw'];resolved=np.isfinite(rrt)
boundary=bd.boundary
shapely.prepare(boundary)
border=shapely.dwithin(boundary,shapely.points(px,py),1500)
# Spatial proxy groups: dense versus sparse, high-detour, near-border, no-path or no-snap.
density=p/area;detour=rrt/np.maximum(direct,20);used=set();sample=[]
for lab,mask0 in [('dense',resolved&(density>=np.quantile(density,.75))),('sparse',resolved&(density<=np.quantile(density,.25))),('high_detour',resolved&(direct>100)&(detour>=2)),('boundary',resolved&border),('unresolved',~resolved)]:
 candidates=np.array([j for j in np.flatnonzero(mask0) if j not in used]);sel=rng.choice(candidates,min(6,len(candidates)),replace=False)
 for j in sel:used.add(int(j));sample.append((lab,int(j)))
accepted=main['accepted'];checks=[];features=[]
def projected(e,t):
 return [float(x[a[e]]+t*(x[b[e]]-x[a[e]])),float(y[a[e]]+t*(y[b[e]]-y[a[e]]))]
for lab,i in sample:
 if not resolved[i]:
  checks.append(dict(cell_id=i,stratum=lab,status=d.status.iloc[i],model_m=np.nan,independent_m=np.nan,abs_error_m=np.nan,store_id=np.nan,external_check='pending'));continue
 # Dijkstra from both demand edge endpoints; limit to modeled distance+1 because paths longer cannot improve.
 dd2=dijkstra(G,directed=False,indices=[du[i],dv[i]],limit=rrt[i]+1)
 vals=np.minimum(dd2[0]+da[i],dd2[1]+db[i])
 alt=np.minimum(vals[su[accepted]]+sa[accepted],vals[sv[accepted]]+sb[accepted])+ss[accepted]+ds[i]
 same=se[accepted]==de[i];alt[same]=np.minimum(alt[same],ss[accepted[same]]+ds[i]+np.abs(st[accepted[same]]-dt[i])*w[de[i]])
 independent=float(alt.min());error=abs(independent-rrt[i]);assert error<1e-4,(i,error)
 if main['direct_store'][i]>=0:
  j=main['direct_store'][i];pathxy=[[px[i],py[i]],projected(de[i],dt[i]),projected(se[j],st[j]),[sx[j],sy[j]]]
 else:
  u=int(main['endpoint'][i]);path=[u]
  while main['pre'][u]!=N:
   u=int(main['pre'][u]);assert u>=0 and len(path)<N;path.append(u)
  j=main['root_stores'][u]
  pathxy=[[px[i],py[i]],projected(de[i],dt[i])]+[[x[k],y[k]] for k in path]+[projected(se[j],st[j]),[sx[j],sy[j]]]
 xy=np.array(pathxy);total=np.hypot(np.diff(xy[:,0]),np.diff(xy[:,1])).sum();assert abs(total-rrt[i])<1e-4,(i,total,rrt[i])
 ll=np.array(inv.transform(xy[:,0],xy[:,1])).T
 direct_same=geo.inv(lons[i],lats[i],s.lng.iloc[j],s.lat.iloc[j])[2]
 props=dict(cell_id=i,stratum=lab,store_id=int(s.storeId.iloc[j]),population=float(p[i]),network_m=float(rrt[i]),direct_to_same_store_m=float(direct_same),direct_to_nearest_m=float(direct[i]),demand_connector_m=float(ds[i]),store_connector_m=float(ss[j]),store_address=str(s.storeAddress.iloc[j]))
 features.append(dict(type='Feature',geometry=dict(type='LineString',coordinates=ll.tolist()),properties=props))
 checks.append(dict(cell_id=i,stratum=lab,status='routed',model_m=rrt[i],independent_m=independent,abs_error_m=error,store_id=int(s.storeId.iloc[j]),external_check='pending'))
pd.DataFrame(checks).to_csv(O/'route_validation.csv',index=False);dump('sample_routes.geojson',{'type':'FeatureCollection','features':features})
# Check components and store supply.
nodecnt=np.bincount(comp);assert (comp[a]==comp[b]).all()
sc=np.bincount(comp[su[accepted]],minlength=len(nodecnt));fc=np.zeros(len(nodecnt));valid=de>=0
np.add.at(fc,comp[du[valid]],p[valid]);cc=pd.DataFrame(dict(component=np.arange(len(nodecnt)),nodes=nodecnt,attached_population=fc,accepted_city_stores=sc))
cc.sort_values('attached_population',ascending=False).to_csv(O/'component_audit.csv',index=False)
d.to_csv(O/'demand.csv.gz',index=False,compression='gzip');s.to_csv(O/'store_snap.csv',index=False)
np.savez_compressed(O/'edge_index.npz',a=a,b=b,w=w,x=x,y=y,lon=lon,lat=lat)
dump('routing_audit.json',{'graph_nodes':N,'edges':len(a),'components':len(nodecnt),'largest_component_nodes':nodecnt.max(),'route_checks':len(checks),'numerically_checked':len(features),'independent_check_max_m':max(z['abs_error_m'] for z in checks if z['status']=='routed'),'external_validation':'not performed; same graph independent numeric comparison only','component_model':'pilot topology; straight connector to nearest segment, not verified entrance/foot access; no elevation/barrier crossing checks on connectors; no ferries or live traffic','boundary_sensitivity':'BHX up to 5 km beyond HCMC boundary; graph extent inherited from pilot','elapsed_s':time.time()-t0})
print('COMPLETE',time.time()-t0,flush=True)
