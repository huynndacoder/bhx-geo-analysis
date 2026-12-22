"""Create the store inventory and spatial assignment required for HCMC routing."""
from pathlib import Path
import re, unicodedata
import numpy as np
import pandas as pd
import geopandas as gpd
from sklearn.neighbors import BallTree

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs'
OUT.mkdir(exist_ok=True)

def norm(x):
    x=unicodedata.normalize('NFKC',str(x)).strip().casefold()
    return re.sub(r'^(thành phố|tỉnh|tp\.)\s*','',x).strip()
def attach_provinces(frame,provinces,near_m=1000):
    """Return spatial matches; coastal cell-centre gap matched to nearest polygon <=1 km.
    Any ambiguous or unassigned cells explicitly flagged."""
    pts=gpd.GeoDataFrame(frame.copy(),geometry=gpd.points_from_xy(frame.lng,frame.lat),crs=4326)
    p=provinces[['adm1_pcode','adm1_name','geometry']]
    j=gpd.sjoin(pts,p,how='left',predicate='within')
    # If more than one polygon contains a point, don't choose silently.
    repeated=j.index.duplicated(keep=False)
    if repeated.any():
        ambiguous=j.index[repeated].unique()
        j=j[~j.index.duplicated(keep='first')].copy()
        j.loc[ambiguous,['adm1_pcode','adm1_name']]=None
    else:ambiguous=[]
    j['province_match_method']=np.where(j.adm1_pcode.notna(),'within','unmatched')
    if len(ambiguous):j.loc[ambiguous,'province_match_method']='ambiguous'
    j['province_offset_m']=np.where(j.adm1_pcode.notna(),0.,np.nan)
    remaining=j[j.province_match_method.eq('unmatched')][['geometry']]
    if len(remaining):
        # UTM zone 48N gives metric distances with small regional distortion, only
        # used for matching near border/coast. Coverage distances remain Haversine.
        near=gpd.sjoin_nearest(remaining.to_crs(32648),p.to_crs(32648),how='left',
                               max_distance=near_m,distance_col='offset_m')
        near=near[~near.index.duplicated(keep=False)]
        good=near[near.adm1_pcode.notna()]
        j.loc[good.index,'adm1_pcode']=good.adm1_pcode
        j.loc[good.index,'adm1_name']=good.adm1_name
        j.loc[good.index,'province_match_method']='near_boundary_1km'
        j.loc[good.index,'province_offset_m']=good.offset_m
    return pd.DataFrame(j.drop(columns=['geometry','index_right'],errors='ignore')).sort_index()

def main():
    stores = pd.read_csv(ROOT / 'data/bhx_stores.csv')
    assert stores.storeId.is_unique and stores[['lat','lng']].notna().all().all()
    xy = np.radians(stores[['lat','lng']].to_numpy())
    dist, idx = BallTree(xy, metric='haversine').query(xy, k=2)
    stores['nearest_other_store_id'] = stores.storeId.to_numpy()[idx[:,1]]
    stores['nearest_other_store_km'] = dist[:,1] * 6371.0088
    # Match the original CSV round trip before spatial assignment.
    nearest = OUT / 'store_nearest_neighbor.csv'
    stores.to_csv(nearest, index=False, encoding='utf-8-sig')
    stores = pd.read_csv(nearest)
    adm = gpd.read_file(ROOT / 'data/external/vnm_admin1.geojson')
    adm = adm[(adm.level==1)&(adm.adm0_pcode=='VNM')].copy().to_crs(4326)
    assert adm.adm1_pcode.is_unique and adm.geometry.is_valid.all()
    joined = attach_provinces(stores, adm)
    joined['source_province_norm'] = joined.province_website.map(norm)
    joined['spatial_province_norm'] = joined.adm1_name.map(norm)
    joined['province_name_agrees'] = joined.adm1_name.notna() & (joined.source_province_norm == joined.spatial_province_norm)
    joined.to_csv(OUT / 'store_province_join.csv', index=False, encoding='utf-8-sig')
    print(f'Spatial assignment: {len(joined)} stores; {(joined.adm1_pcode=="VNM.032").sum()} in HCMC')
if __name__ == '__main__':
    main()
