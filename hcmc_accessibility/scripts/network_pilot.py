"""HCMC pedestrian-network pilot. Uses existing PBF: no external routing API."""
from pathlib import Path
from array import array
from collections import Counter
import json,time
import numpy as np,pandas as pd,geopandas as gpd,rasterio
from rasterio.mask import mask
from shapely.geometry import mapping
from pyproj import Transformer
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix,save_npz
from scipy.sparse.csgraph import dijkstra,connected_components
from sklearn.neighbors import BallTree
import osmium
P=Path(__file__).resolve().parents[1];ROOT=P.parent; O=P/'outputs'
O.mkdir(exist_ok=True)
t0=time.time()
g=gpd.read_file(ROOT/'data/external/vnm_admin1.geojson')
region=g.loc[g.adm1_pcode.eq('VNM.032')].iloc[0]
xmin,ymin,xmax,ymax=region.geometry.bounds
margin=.12
bbox=(xmin-margin,ymin-margin,xmax+margin,ymax+margin)
tx=Transformer.from_crs(4326,32648,always_xy=True)
def inside(x,y):return bbox[0]<=x<=bbox[2] and bbox[1]<=y<=bbox[3]
allowed={'residential','living_street','service','unclassified','tertiary','secondary','primary','tertiary_link','secondary_link','primary_link','road','pedestrian','footway','path','steps','track','cycleway','corridor','trunk','trunk_link'}
deny={'no','private','customers','military','permit','delivery','agricultural','forestry'}
explicit={'yes','designated','permissive','destination'}
class WalkGraph(osmium.SimpleHandler):
    def __init__(self):
        super().__init__(); self.lookup={};self.lon=array('d');self.lat=array('d');self.u=array('i');self.v=array('i');self.blocked=set();self.audit=Counter();self.bytype=Counter()
    def node(self,n):
        t=n.tags
        if not t: return
        foot=t.get('foot','');access=t.get('access','');barrier=t.get('barrier','')
        if (foot in deny or (access in deny and foot not in explicit) or (barrier in {'wall','fence','hedge','yes'} and foot not in explicit)) and n.location.valid() and inside(n.location.lon,n.location.lat):
            self.blocked.add(n.id)
    def idx(self,n):
        i=self.lookup.get(n.ref)
        if i is None:
            i=len(self.lon);self.lookup[n.ref]=i;self.lon.append(n.location.lon);self.lat.append(n.location.lat)
        return i
    def way(self,w):
        t=w.tags;h=t.get('highway','');foot=t.get('foot','');access=t.get('access','');sidewalk=t.get('sidewalk','')
        if h not in allowed:return
        if foot in deny or (access in deny and foot not in explicit) or t.get('motorroad','')=='yes':return
        # Trunk roads only with affirmative foot access or tagged sidewalks.
        if h in {'trunk','trunk_link'} and foot not in explicit and sidewalk not in {'yes','both','left','right','separate'}:return
        prev=None; nseg=0
        for n in w.nodes:
            if not n.location.valid() or n.ref in self.blocked or not inside(n.location.lon,n.location.lat):
                prev=None;continue
            if prev is not None and prev.ref!=n.ref:
                a=self.idx(prev);b=self.idx(n)
                self.u.append(a);self.v.append(b);nseg+=1
            prev=n
        if nseg:self.audit['accepted_ways']+=1;self.bytype[h]+=nseg
handler=WalkGraph()
print('Extracting pedestrian topology...',flush=True)
handler.apply_file(str(ROOT/'data/external/vietnam-latest.osm.pbf'),locations=True,idx='flex_mem')
lon=np.asarray(handler.lon);lat=np.asarray(handler.lat); x,y=tx.transform(lon,lat)
u=np.asarray(handler.u,dtype=np.int32);v=np.asarray(handler.v,dtype=np.int32)
# Remove self-loops and deduplicate undirected edges by minimum projected length, never sum duplicate edge weights.
weight=np.hypot(x[u]-x[v],y[u]-y[v]);good=weight>.01
a=np.minimum(u[good],v[good]);b=np.maximum(u[good],v[good]);w=weight[good]
order=np.lexsort((w,b,a));a,b,w=a[order],b[order],w[order]; i=np.r_[True,(a[1:]!=a[:-1])|(b[1:]!=b[:-1])]
a,b,w=a[i],b[i],w[i]
N=len(x);G=coo_matrix((np.r_[w,w],(np.r_[a,b],np.r_[b,a])),shape=(N,N)).tocsr()
cnt,components=connected_components(G,directed=False);nodecounts=np.bincount(components)
save_npz(O/'walking_graph.npz',G)
np.savez_compressed(O/'walking_nodes.npz',lon=lon,lat=lat,component=components)
print('Graph nodes',N,'edges',len(w),'components',cnt,'largest nodes',nodecounts.max(),'elapsed',time.time()-t0,flush=True)
# Demand: retain positive population cells whose centres are inside the administrative boundary.
with rasterio.open(ROOT/'data/external/vnm_pop_2026_cn_100m.tif') as ds:
    im,aff=mask(ds,[mapping(region.geometry)],crop=True,filled=False,all_touched=False);img=im[0]
    good=(~np.ma.getmaskarray(img)) & np.isfinite(img.data) & (img.data>0)
    rr,cc=np.where(good);p=img.data[rr,cc].astype('float64')
    lons=aff.c+(cc+.5)*aff.a; lats=aff.f+(rr+.5)*aff.e
    dx=abs(aff.a)*111.32*np.cos(np.deg2rad(lats));dy=abs(aff.e)*110.57
    density=p/(dx*dy)
s=pd.read_csv(ROOT/'outputs/store_province_join.csv')
city=s.loc[s.adm1_pcode.eq(region.adm1_pcode)].copy().reset_index(drop=True)
tree=cKDTree(np.c_[x,y])
sx,sy=tx.transform(city.lng.to_numpy(),city.lat.to_numpy());sd,sn=tree.query(np.c_[sx,sy],workers=2)
px,py=tx.transform(lons,lats);pdst,pn=tree.query(np.c_[px,py],workers=2)
R=6371008.8
bt=BallTree(np.radians(city[['lat','lng']].to_numpy()),metric='haversine')
direct,di=bt.query(np.radians(np.c_[lats,lons]));direct=direct.ravel()*R;di=di.ravel()
dframe=pd.DataFrame({'lat':lats,'lng':lons,'population':p,'population_density_per_km2':density,'nearest_walk_node':pn,'demand_snap_m':pdst,'nearest_store_haversine_m':direct,'haversine_store_id':city.storeId.to_numpy()[di]})
city['snap_m']=sd;city['graph_node']=sn;city['component']=components[sn];city['accepted_150m']=sd<=150
city.to_csv(O/'hcmc_store_snap.csv',index=False)
# Virtual source links to each store node, weight equals independent off-network connector.
def solve(store_mask):
    nodes=sn[store_mask];conn=sd[store_mask];ids=city.storeId.to_numpy()[store_mask]
    order=np.lexsort((conn,nodes));nodes,conn,ids=nodes[order],conn[order],ids[order];first=np.r_[True,nodes[1:]!=nodes[:-1]]
    nodes,conn,ids=nodes[first],np.maximum(conn[first],.0001),ids[first]
    ext=coo_matrix((np.r_[w,w,conn],(np.r_[a,b,np.full(len(nodes),N)],np.r_[b,a,nodes])),shape=(N+1,N+1)).tocsr()
    d,pre=dijkstra(ext,directed=True,indices=N,return_predecessors=True)
    assert d.shape==(N+1,)
    return d,pre,dict(zip(nodes.tolist(),ids.tolist()))
dist,pre,sources=solve(sd<=150)
print('Stores',len(city),'demand cells',len(p),'estimated population',p.sum(),'accepted stores',sum(sd<=150),flush=True)
pop=p.sum()
rows=[];contracts=[]
for snap in [50,150,300]:
    ds1,_,_=solve(sd<=snap)
    raw=ds1[pn]+pdst
    routed=(pdst<=snap)&np.isfinite(raw)
    vals=np.where(routed,raw,np.nan);dframe[f'network_m_snap{snap}']=vals
    # A route with straight-line node connectors cannot be shorter than the citywide shortest straight-line distance, except small projection scale error.
    delta=raw-direct
    # report numerical/model diagnostic rather than silently clipping.
    bad=routed & (delta < -np.maximum(10,0.003*direct))
    assert not bad.any(), f'network distance smaller than direct on {bad.sum()} cells'
    no_snap=pdst>snap;no_source=(~np.isfinite(raw))&(~no_snap)
    contracts.append({'max_snap_m':snap,'accepted_stores':int((sd<=snap).sum()),'demand_cells':int(len(p)),'routed_cells':int(routed.sum()),'routed_population':float(p[routed].sum()),'no_demand_snap_population':float(p[no_snap].sum()),'no_path_population':float(p[no_source].sum()),'population_weighted_network_mean_m':float(np.average(raw[routed],weights=p[routed])),'population_weighted_direct_mean_m_same_sample':float(np.average(direct[routed],weights=p[routed]))})
    for threshold in [1000/3,2000/3,500,1000,1500,2000,3000]:
        direct_cover=direct<=threshold
        # Matched-sample result separates route distance effect from missing graph/snap data.
        a1=(direct_cover&routed);b1=(raw<=threshold)&routed
        rows.append({'snap_m':snap,'threshold_m':threshold,'walk_min_at_4kmh':threshold/4000*60,'total_population':pop,'resolved_population':float(p[routed].sum()),'direct_covered_population':float(p[direct_cover].sum()),'network_confirmed_covered_population':float(p[b1].sum()),'network_coverage_lower_pct':float(100*p[b1].sum()/pop),'network_coverage_upper_pct':float(100*(p[b1].sum()+p[~routed].sum())/pop),'direct_matched_coverage_pct':float(100*p[a1].sum()/p[routed].sum()),'network_matched_coverage_pct':float(100*p[b1].sum()/p[routed].sum()),'direct_only_matched_population':float(p[a1&~b1].sum())})
pd.DataFrame(rows).to_csv(O/'coverage_comparison.csv',index=False)
pd.DataFrame(contracts).to_csv(O/'snap_sensitivity.csv',index=False)
dframe.to_csv(O/'hcmc_demand_accessibility.csv.gz',index=False,compression='gzip')
# Reconstruct real graph paths for 8 ranked high demand cells whose direct distance misses the 1-km path threshold.
raw=dist[pn]+pdst;good=(pdst<=150)&np.isfinite(raw)
idx=np.where(good&(direct<=1000)&(raw>1000))[0]
selected=idx[np.argsort(-p[idx])[:8]]
features=[]; checks=[]
for i in selected:
    n=int(pn[i]);path=[n]
    while pre[n]!=N:
        nxt=int(pre[n])
        assert nxt>=0 and len(path)<N
        n=nxt;path.append(n)
    store_id=sources[n];ss=city.loc[city.storeId.eq(store_id)].iloc[0]
    edge_steps=np.array([float(G[a0,b0]) for a0,b0 in zip(path,path[1:])])
    rec=float(pdst[i]+edge_steps.sum()+ss.snap_m)
    assert abs(rec-raw[i])<1e-4,(rec,raw[i])
    coords=[[float(lons[i]),float(lats[i])]]+[[float(lon[j]),float(lat[j])] for j in path]+[[float(ss.lng),float(ss.lat)]]
    props={'population':float(p[i]),'direct_m':float(direct[i]),'network_m':float(raw[i]),'store_id':int(store_id),'node_edges':len(path)-1,'demand_snap_m':float(pdst[i]),'store_snap_m':float(ss.snap_m)}
    features.append({'type':'Feature','geometry':{'type':'LineString','coordinates':coords},'properties':props});checks.append(props)
(O/'sample_routes.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features},ensure_ascii=False))
pd.DataFrame(checks).to_csv(O/'sample_route_checks.csv',index=False)
audit={'scope':region.adm1_name,'adm1_code':region.adm1_pcode,'boundary_updated':str(region.updated),'boundary_area_sqkm':float(region.area_sqkm),'boundary_bbox':list(region.geometry.bounds),'graph_bbox':list(bbox),'store_count':len(city),'grid_positive_cells':len(p),'population':pop,'graph_nodes':N,'undirected_edges':int(len(w)),'graph_road_length_km':float(w.sum()/1000),'components':cnt,'largest_component_node_count':int(nodecounts.max()),'road_types_by_segments':dict(handler.bytype),'accepted_ways':handler.audit['accepted_ways'],'path_checks':len(checks),'limitations':['Walking graph only; explicit foot/access restrictions, trunk explicit permission/sidewalk tags, no ferries, no validation of all OSM legal rules/crossings/sidewalks, no real speeds','Nearest-node connector length is straight-line estimated; snap sensitivity 50/150/300 m, unresolved demand retained in denominators','Demand limited to current HCMC, supply HCMC stores only; graph has bbox buffer but crossing stores outside city excluded','WorldPop 2026 modeled estimates; weights not people observations','Graph edge lengths projected UTM48N; routing via OSM junction node topology; graph does not assess every barrier or sidewalk detail','Nominal walking 4 km/h for conversion only, not live travel time'],'elapsed_seconds':time.time()-t0}
(O/'network_pilot_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
print(json.dumps(audit,ensure_ascii=False,indent=2),flush=True)
print(pd.DataFrame(contracts).to_string(index=False),flush=True)
print(pd.DataFrame(rows).query('snap_m==150').to_string(index=False),flush=True)
