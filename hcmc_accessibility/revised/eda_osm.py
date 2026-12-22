"""Raw OSM road-way inventory, optional tag completeness and graph-after checks."""
from pathlib import Path
import json
from collections import Counter
import numpy as np,pandas as pd,osmium
from scipy.sparse import load_npz
P=Path(__file__).resolve().parent; ROOT=P.parent.parent; O=P/'outputs'
class RoadAudit(osmium.SimpleHandler):
    def __init__(self):
        super().__init__();self.count=Counter();self.highway=Counter();self.foot=Counter();self.access=Counter();self.sidewalk=Counter()
    def way(self,w):
        self.count['all_ways']+=1
        h=w.tags.get('highway')
        if not h:return
        self.count['highway_ways']+=1; self.highway[h]+=1
        self.foot[w.tags.get('foot','(absent)')]+=1;self.access[w.tags.get('access','(absent)')]+=1;self.sidewalk[w.tags.get('sidewalk','(absent)')]+=1
        self.count['ways_less_than_2_refs']+=len(w.nodes)<2
        if len(w.nodes)>1 and len(w.nodes)==2 and w.nodes[0].ref==w.nodes[1].ref:
            self.count['two_identical_refs']+=1
h=RoadAudit();h.apply_file(str(ROOT/'data/external/vietnam-latest.osm.pbf'),locations=False)
stats=[]
for tag,c in [('highway',h.highway),('foot',h.foot),('access',h.access),('sidewalk',h.sidewalk)]:
    for v,n in c.most_common():stats.append(dict(tag=tag,value=v,count=n,pct=100*n/h.count['highway_ways']))
pd.DataFrame(stats).to_csv(O/'osm_raw_tags.csv',index=False)
G=load_npz(P.parent/'outputs/walking_graph.npz').tocsr();D=np.load(P.parent/'outputs/walking_nodes.npz');e=G.data[::2] # use all directed entries for distribution, equal mirrored values
w=G.data;comp=np.bincount(D['component']);q=np.quantile(w,[0,.25,.5,.75,.95,.99,1])
after=dict(graph_nodes=G.shape[0],undirected_edges=G.nnz//2,components=len(comp),largest_component_nodes=int(comp.max()),self_loops=int(np.count_nonzero(G.diagonal())),nonfinite_edges=int((~np.isfinite(w)).sum()),nonpositive_edges=int((w<=0).sum()),asymmetry_nnz=int((G-G.T).nnz),length_m_quantiles=dict(zip(['min','q1','median','q3','p95','p99','max'],q.tolist())),edge_length_km=float(w.sum()/2000))
audit=json.loads((P.parent/'outputs/network_pilot_audit.json').read_text())
res=dict(raw_scope='National PBF, all ways and highway-tagged ways; not comparable directly with city-buffer graph segments',raw_counts=dict(h.count),raw_optional_tags_missing={f:int(c.get('(absent)',0)) for f,c in [('foot',h.foot),('access',h.access),('sidewalk',h.sidewalk)]},after_scope='TP.HCM bounding rectangle plus 0.12° margin; pedestrian approximation',accepted_ways=audit['accepted_ways'],road_types_by_segments=audit['road_types_by_segments'],after=after)
(O/'osm_eda.json').write_text(json.dumps(res,indent=2));print(json.dumps(res,indent=2))
