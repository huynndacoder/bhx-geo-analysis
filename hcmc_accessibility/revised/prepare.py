"""EDA from raw BHX checkpoints, raster and boundary, then RQ2 administrative summary.
Reuses verified pedestrian routing and candidate-distance matrix, no new routing experiments.
"""
from pathlib import Path
import json,zipfile,hashlib
import numpy as np,pandas as pd, geopandas as gpd, shapely, rasterio
from shapely.strtree import STRtree
from rasterio.mask import mask
from rasterio.features import geometry_mask,geometry_window
from shapely.geometry import mapping
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from collections import Counter
P=Path(__file__).resolve().parent; ROOT=P.parent.parent; O=P/'outputs'; F=P/'figures'; BASE=P.parent/'runs/edge_v1'; O.mkdir(exist_ok=True); F.mkdir(exist_ok=True)
def dump(name,obj): (O/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=lambda v:v.item() if isinstance(v,np.generic) else str(v)))
def profile(frame,source,stage):
    out=[]
    for key in frame:
        v=frame[key]; blank=int(v.map(lambda x:isinstance(x,str) and not x.strip()).sum()) if not pd.api.types.is_numeric_dtype(v) else 0
        vals=v.dropna(); sample=vals.head(3).astype(str).str.slice(0,180).tolist()
        out.append(dict(source=source,stage=stage,field=key,dtype=str(v.dtype),rows=len(v),null_count=int(v.isna().sum()),blank_count=blank,unique_count=int(v.nunique(dropna=True)),examples=' | '.join(sample)))
    return pd.DataFrame(out)
def stats(vals,source,stage,field):
    a=np.asarray(vals,dtype=float); a=a[np.isfinite(a)]
    if not len(a): return dict(source=source,stage=stage,field=field,n=0)
    q=np.quantile(a,[0,.01,.25,.5,.75,.95,.99,1]); lo=q[2]-1.5*(q[4]-q[2]);hi=q[4]+1.5*(q[4]-q[2])
    return dict(source=source,stage=stage,field=field,n=len(a),mean=a.mean(),std=a.std(),min=q[0],p01=q[1],q1=q[2],median=q[3],q3=q[4],p95=q[5],p99=q[6],max=q[7],iqr_low=lo,iqr_high=hi,iqr_flag_count=int(((a<lo)|(a>hi)).sum()))
# 1) raw checkpoint inventory; NOT the flattened CSV alone.
checkpoints=sorted((ROOT/'data/checkpoints').glob('province_*.json'))
items=[];check=[]
for p in checkpoints:
    j=json.loads(p.read_text()); rows=j['stores']
    check.append(dict(file=p.name,province=j['province_website'],reported_total=j['reported_total'],actual_rows=len(rows),difference=len(rows)-j['reported_total'],observed_at=j['observed_at']))
    for r in rows: items.append(dict(r,province_website=j['province_website'],observed_at=j['observed_at'],checkpoint_file=p.name))
raw=pd.DataFrame(items); final=pd.read_csv(ROOT/'data/bhx_stores.csv'); chk=pd.DataFrame(check); chk.to_csv(O/'raw_checkpoint_counts.csv',index=False)
raw['lat']=pd.to_numeric(raw.lat,errors='coerce'); raw['lng']=pd.to_numeric(raw.lng,errors='coerce')
valid=raw.lat.between(-90,90)&raw.lng.between(-180,180)
vn_box=raw.lat.between(8,24)&raw.lng.between(102,110)
city=gpd.read_file(ROOT/'data/external/vnm_admin1.geojson').query("adm1_pcode=='VNM.032'").to_crs(4326)
city_geom=city.geometry.iloc[0]; shapely.prepare(city_geom)
inside_raw=shapely.covers(city_geom,shapely.points(raw.lng.to_numpy(),raw.lat.to_numpy())) & valid
raw['in_city']=inside_raw
# Extract actual 2026 admin2 from existing raw zip; no geocoding from address.
with zipfile.ZipFile(ROOT/'data/external/vnm_admin_boundaries.geojson.zip') as z:
    obj=json.load(z.open('vnm_admin2.geojson'))
allprops=pd.DataFrame([f['properties'] for f in obj['features']])
ward_features=[f for f in obj['features'] if f['properties']['adm1_pcode']=='VNM.032']
del obj
wards=gpd.GeoDataFrame.from_features(ward_features,crs=4326).sort_values('adm2_pcode').reset_index(drop=True)
assert len(wards)==168 and wards.adm2_pcode.is_unique
invalid_before=int((~wards.geometry.is_valid).sum())
wards.geometry=wards.geometry.make_valid()
assert wards.geometry.is_valid.all() and (~wards.geometry.is_empty).all()
wards['area_km2']=wards.to_crs(32648).geometry.area/1e6
ids=wards.adm2_pcode.to_numpy(); names=wards.adm2_name.to_numpy(); tree=STRtree(wards.geometry.to_numpy())
def assign(lng,lat):
    pts=shapely.points(np.asarray(lng),np.asarray(lat)); a,b=tree.query(pts,predicate='covered_by')
    ans=np.full(len(pts),-1,np.int32); order=np.lexsort((b,a)); aa,bb=a[order],b[order]
    if len(aa):
        keep=np.r_[True,aa[1:]!=aa[:-1]];ans[aa[keep]]=bb[keep]
    cnt=np.bincount(a,minlength=len(pts))
    return ans,cnt
store=pd.read_csv(BASE/'store_snap.csv'); store=store[store.in_city].copy().sort_values('storeId').reset_index(drop=True)
assert set(store.storeId)==set(final.loc[shapely.covers(city_geom,shapely.points(final.lng,final.lat)),'storeId'])
assert set(raw.storeId)==set(final.storeId)
shared=[col for col in final if col in raw];a_raw=raw[shared].sort_values('storeId').reset_index(drop=True);b_flat=final[shared].sort_values('storeId').reset_index(drop=True)
for col in shared:
    if col in ['lat','lng']:assert np.allclose(a_raw[col],b_flat[col],rtol=0,atol=1e-10)
    else:assert a_raw[col].eq(b_flat[col]).all(),col
raw.loc[raw.province_website.eq('Thành phố Hồ Chí Minh')!=raw.in_city,['storeId','storeAddress','lat','lng','province_website','in_city']].to_csv(O/'label_boundary_review.csv',index=False)
sw,sc=assign(store.lng,store.lat);store['ward_index']=sw;store['ward_code']=np.where(sw>=0,ids[np.maximum(sw,0)],'UNASSIGNED');store['ward_name']=np.where(sw>=0,names[np.maximum(sw,0)],'Chưa gán')
store.to_csv(O/'stores_clean.csv',index=False)
raw.to_csv(O/'stores_raw_extracted.csv',index=False)
# Raw raster EDA: window around actual city, then center-in-city mask, nodata vs zeros.
src=ROOT/'data/external/vnm_pop_2026_cn_100m.tif'
with rasterio.open(src) as ds:
    win=geometry_window(ds,[mapping(city_geom)]); arr=ds.read(1,window=win); tr=ds.window_transform(win)
    valid_data=np.isfinite(arr)&(arr!=ds.nodata)
    citypix=geometry_mask([mapping(city_geom)],out_shape=arr.shape,transform=tr,invert=True,all_touched=False)
    meta=dict(shape_full=list(ds.shape),bbox_shape=list(arr.shape),dtype=str(arr.dtype),crs=str(ds.crs),nodata=ds.nodata,resolution=list(ds.res),bbox_pixels=arr.size,city_pixels=int(citypix.sum()),outside_pixels=int((~citypix).sum()),city_nodata=int((citypix&~valid_data).sum()),city_zero=int((citypix&valid_data&(arr==0)).sum()),city_negative_non_nodata=int((citypix&valid_data&(arr<0)).sum()),city_positive=int((citypix&valid_data&(arr>0)).sum()),city_population=float(arr[citypix&valid_data&(arr>0)].sum(dtype=np.float64)))
    pos=arr[citypix&valid_data&(arr>0)];raw_valid=arr[citypix&valid_data]
    # Same source exact cell and weights: compare sorted values; coordinate same mask verified previous edge run.
    raster_raw_counts=pd.DataFrame([('Bbox (trước spatial clip)',arr.size),('Ngoài TP.HCM',meta['outside_pixels']),('Trong ranh TP.HCM',meta['city_pixels']),('Nodata trong TP.HCM',meta['city_nodata']),('0 dân trong TP.HCM',meta['city_zero']),('Âm khác nodata',meta['city_negative_non_nodata']),('Dương trong TP.HCM (giữ)',meta['city_positive'])],columns=['category','count'])
    raster_raw_counts.to_csv(O/'raster_raw_counts.csv',index=False)
demand=pd.read_csv(BASE/'demand.csv.gz',usecols=['cell_id','lat','lng','population','cell_area_km2','population_density_per_km2','snap_m','status','network_city150_m'])
assert len(demand)==len(pos) and np.allclose(np.sort(demand.population),np.sort(pos),rtol=1e-7,atol=1e-9)
assert demand.cell_id.is_unique and demand.population.gt(0).all()
dw,dc=assign(demand.lng,demand.lat);demand['ward_index']=dw
demand['ward_code']=np.where(dw>=0,ids[np.maximum(dw,0)],'UNASSIGNED')
demand['access_group']=np.select([demand.status.ne('routed'),demand.network_city150_m.le(1000)],['unknown','covered'],default='outside')
assert demand.loc[demand.status.eq('routed'),'network_city150_m'].notna().all() and demand.loc[demand.status.ne('routed'),'network_city150_m'].isna().all()
demand.to_csv(O/'demand_clean.csv.gz',index=False,compression='gzip')
candidates=pd.read_csv(BASE/'candidate_sites.csv');cw,cc=assign(candidates.lng,candidates.lat);candidates['ward_index']=cw;candidates['ward_code']=np.where(cw>=0,ids[np.maximum(cw,0)],'UNASSIGNED')
assert np.array_equal(candidates.candidate_id,np.arange(len(candidates)))
candidates.to_csv(O/'candidates_clean.csv',index=False)
# Ward summary: resident's own polygon. Other wards' existing stores remain potential destinations.
A=wards[['adm2_pcode','adm2_name','area_km2','geometry']].rename(columns={'adm2_pcode':'ward_code','adm2_name':'ward_name'})
C=demand.groupby('ward_code').agg(population=('population','sum'),cells=('cell_id','size'))
B=demand.pivot_table(index='ward_code',columns='access_group',values='population',aggfunc='sum',fill_value=0)
T=A.drop(columns='geometry').set_index('ward_code').join(C).join(B).join(store.groupby('ward_code').size().rename('store_count')).join(candidates.groupby('ward_code').size().rename('candidate_count')).fillna(0).reset_index()
T['routed_population']=T.covered+T.outside
T['density_per_km2']=T.population/T.area_km2
T['coverage_pct_routed']=100*T.covered/T.routed_population.replace(0,np.nan)
T['coverage_pct_all_confirmed']=100*T.covered/T.population.replace(0,np.nan)
T['outside_pct_routed']=100*T.outside/T.routed_population.replace(0,np.nan)
T['unknown_pct']=100*T.unknown/T.population.replace(0,np.nan)
T['stores_per_10000']=10000*T.store_count/T.population.replace(0,np.nan)
T.to_csv(O/'ward_summary.csv',index=False)
assert np.all(sc==1) and np.all(dc==1) and np.all(cc==1)
rq2=demand.pivot_table(index='ward_code',columns='status',values='population',aggfunc='sum',fill_value=0).reindex(ids,fill_value=0).reset_index()
rq2.to_csv(O/'rq2_scope_population.csv',index=False)
A.to_file(O/'wards.geojson',driver='GeoJSON')
display=A.copy();display.geometry=display.to_crs(32648).simplify(25,preserve_topology=True).to_crs(4326)
display.to_file(O/'wards_display.geojson',driver='GeoJSON')
# Explicit high-value review records; none removed by distribution alone.
demand.nlargest(20,'population_density_per_km2').to_csv(O/'density_outlier_review.csv',index=False)
demand.nlargest(20,'network_city150_m').to_csv(O/'route_outlier_review.csv',index=False)
# Coverage matrix identity; outside and no_path demand can be gained, no_snap excluded.
d=demand[demand.status.isin(['routed','no_path'])].reset_index(drop=True); cache=BASE/'matrix_cache'; p=d.population.to_numpy()
assert np.allclose(np.fromfile(cache/'population.bin',dtype='<f8'),p,rtol=1e-10,atol=1e-9)
assert np.array_equal(np.fromfile(cache/'candidates.bin',dtype='<i4'),candidates.graph_node.to_numpy())
rec=np.fromfile(cache/'coverage.bin',dtype=[('candidate','<i4'),('demand','<i4'),('dist','<f4')])
assert rec['demand'].min()>=0 and rec['demand'].max()<len(d) and rec['candidate'].max()<len(candidates)
base_distance=d.network_city150_m.fillna(np.inf).to_numpy()
elig=base_distance>1000
rec=rec[(rec['dist']<=1000)&elig[rec['demand']]]
# Check no duplicate candidate-demand, deterministic sorted.
order=np.lexsort((rec['demand'],rec['candidate']));r=rec[order]; pair=r['candidate'].astype('i8')*len(d)+r['demand'];assert np.unique(pair).size==len(pair)
np.savez_compressed(O/'coverage_model.npz',candidate=r['candidate'],demand=r['demand'],demand_cell_id=d.cell_id.to_numpy(),demand_ward=d.ward_index.to_numpy(),population=p,baseline_distance=base_distance,demand_no_path=d.status.eq('no_path').to_numpy(),candidate_ward=cw)
# EDA profiles (nulls in optional metadata are not quality failures).
profiles=[profile(raw.drop(columns='in_city'),'BHX checkpoint','raw'),profile(final,'BHX CSV','flattened'),profile(store,'BHX TP.HCM','after'),profile(allprops,'HDX admin2','raw'),profile(A.drop(columns='geometry'),'HDX TP.HCM','after'),profile(demand,'WorldPop+network','after')]
pd.concat(profiles,ignore_index=True).to_csv(O/'field_profile.csv',index=False)
numeric=[]
for stage,ss in [('raw_national',raw),('raw_city',raw[inside_raw]),('after_city',store)]:
 for col in ['lat','lng']: numeric.append(stats(ss[col],'BHX',stage,col))
for stage,x in [('raw_city_valid_including_zero',raw_valid),('raw_city_positive',pos),('after_city',demand.population)]:
 numeric.append(stats(x,'WorldPop',stage,'population'))
for col in ['population_density_per_km2','snap_m','network_city150_m']:
 numeric.append(stats(demand[col],'Demand','after',col))
numeric.append(stats(store.snap_m,'BHX','after','snap_m'))
numeric.append(stats(store.nearest_other_store_km,'BHX','after','nearest_other_store_km'))
numeric.append(stats(T.density_per_km2,'HDX ward','after','density_per_km2'))
pd.DataFrame(numeric).to_csv(O/'numeric_profile.csv',index=False)
# Specific anomaly flags with raw values, never automatic IQR deletion.
near=store[store.nearest_other_store_km.lt(.05)].copy()
city_raw=raw[inside_raw]; flags=[]
for _,row in raw.loc[~valid|~vn_box|raw.storeId.duplicated(keep=False)|raw.duplicated(['lat','lng'],keep=False)|raw.isStoreVirtual.eq(True)].iterrows():
  reasons=[]
  if not (-90<=row.lat<=90 and -180<=row.lng<=180): reasons.append('invalid_lat_lng')
  if not (8<=row.lat<=24 and 102<=row.lng<=110):reasons.append('outside_approx_vietnam_bbox')
  if raw.storeId.eq(row.storeId).sum()>1:reasons.append('duplicate_store_id')
  if raw[['lat','lng']].eq([row.lat,row.lng]).all(axis=1).sum()>1:reasons.append('identical_coordinate')
  if row.isStoreVirtual:reasons.append('virtual_store')
  flags.append(dict(storeId=row.storeId,lat=row.lat,lng=row.lng,flag=';'.join(reasons)))
pd.DataFrame(flags,columns=['storeId','lat','lng','flag']).to_csv(O/'raw_store_anomalies.csv',index=False)
near[['storeId','storeAddress','lat','lng','nearest_other_store_id','nearest_other_store_km']].to_csv(O/'nearby_store_review.csv',index=False)
unc=demand[demand.status.ne('routed')].groupby('status').agg(cells=('cell_id','size'),population=('population','sum')).reset_index()
unc.to_csv(O/'unknown_routes.csv',index=False)
# Raw and after count table and clearly separated outliers.
audit=dict(raw_checkpoints=len(checkpoints),raw_rows=len(raw),raw_fields=len(raw.columns)-1,raw_null_cells=int(raw.drop(columns='in_city').isna().sum().sum()),raw_blank_cells=int(sum(raw[k].map(lambda x:isinstance(x,str) and not x.strip()).sum() for k in raw)),raw_duplicate_id_rows=int(raw.storeId.duplicated().sum()),raw_duplicate_coordinates=int(raw.duplicated(['lat','lng']).sum()),raw_invalid_coordinates=int((~valid).sum()),raw_outside_vietnam_bbox=int((~vn_box).sum()),raw_virtual=int(raw.isStoreVirtual.sum()),raw_reported_sum=int(chk.reported_total.sum()),footer_total=json.loads((ROOT/'data/crawl_audit.json').read_text())['footer_total'],raw_city_rows=int(inside_raw.sum()),flattened_rows=len(final),after_city_stores=len(store),raw_to_flat_unique_id_match=True,raw_to_flat_shared_fields_match=shared,flattened_generated_fields=sorted(set(final)-set(raw)),raw_fields_definition='checkpoint store keys + observation metadata + checkpoint_file; in_city generated for QA',city_label_raw_rows=int(raw.province_website.eq('Thành phố Hồ Chí Minh').sum()),stores_within_50m=len(near),ward_raw_national=len(allprops),ward_count=len(wards),geometry_invalid_before=invalid_before,ward_missing_store_count=int((sw<0).sum()),ward_tie_store_count=int((sc>1).sum()),ward_missing_population_cells=int((dw<0).sum()),ward_missing_population=float(demand.loc[dw<0,'population'].sum()),ward_tie_demand_count=int((dc>1).sum()),ward_missing_candidates=int((cw<0).sum()),ward_tie_candidates=int((cc>1).sum()),population_total=float(demand.population.sum()),routed_population=float(demand.loc[demand.status.eq('routed'),'population'].sum()),covered_population=float(demand.loc[demand.access_group.eq('covered'),'population'].sum()),outside_population=float(demand.loc[demand.access_group.eq('outside'),'population'].sum()),unknown_population=float(demand.loc[demand.access_group.eq('unknown'),'population'].sum()),candidate_count=len(candidates),matrix_records=len(rec),raster=meta)
dump('audit.json',audit)
# data lineage with counts and exact observed reasons
flow=pd.DataFrame([('BHX','Raw checkpoint',len(raw),None,'27 file lưu phản hồi/metadata'),('BHX','CSV chuẩn hóa',len(final),len(raw)-len(final),'Đối chiếu ID, trường dữ liệu'),('BHX','Điểm trong ranh TP.HCM',len(store),len(final)-len(store),'Loại đúng phạm vi, không phải outlier'),('BHX','Gán được phường/xã',int((sw>=0).sum()),int((sw<0).sum()),'Point-in-polygon; chưa gán giữ riêng'),('WorldPop','Pixel trong ranh',meta['city_pixels'],meta['outside_pixels'],'Mask tâm pixel'),('WorldPop','Pixel dân số dương',len(demand),meta['city_pixels']-len(demand),'Nodata / 0 dân / âm nếu có'),('WorldPop','Có khoảng cách mạng',int(demand.status.eq('routed').sum()),int(demand.status.ne('routed').sum()),'Không loại khỏi tổng; nhóm chưa xác định riêng'),('HDX','Đơn vị hành chính toàn quốc',len(allprops),None,'Admin2 từ ZIP gốc'),('HDX','Đơn vị thuộc TP.HCM',len(wards),len(allprops)-len(wards),'Mã adm1 VNM.032')],columns=['dataset','stage','rows','not_in_stage','reason']);flow.to_csv(O/'data_flow.csv',index=False)
print(json.dumps(audit,ensure_ascii=False,indent=2))
print('Top wards\n',T.sort_values('outside',ascending=False)[['ward_name','population','store_count','outside','unknown','coverage_pct_routed']].head(10).to_string(index=False))
# EDA plots with explicit scales. Figures support offline presentation.
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,ax=plt.subplots(1,2,figsize=(11,4),layout='constrained')
v=chk.sort_values('actual_rows',ascending=False).head(12);ax[0].barh(v.province[::-1],v.actual_rows[::-1],color='#237a9b');ax[0].set_title('12 tỉnh, thành có nhiều bản ghi nhất');ax[0].set_xlabel('Bản ghi')
ax[1].scatter(raw.lng,raw.lat,s=3,alpha=.35,label='Toàn quốc');ax[1].scatter(city_raw.lng,city_raw.lat,s=4,color='#e66a2d',label='Trong TP.HCM');ax[1].set_title('Phân bố tọa độ cửa hàng');ax[1].set(xlabel='Kinh độ',ylabel='Vĩ độ');ax[1].legend()
fig.savefig(F/'eda_raw_stores.png',dpi=180);plt.close(fig)
fig,ax=plt.subplots(1,2,figsize=(10,3.8),layout='constrained')
ax[0].hist(np.log10(raw_valid+1),bins=45,color='#237a9b');ax[0].set(xlabel='log10(dân số + 1)',ylabel='Số ô',title='Ô dân số hợp lệ trong TP.HCM (gồm 0)')
ax[1].hist(np.log10(demand.population+1),bins=45,color='#1f9477');ax[1].set(xlabel='log10(dân số + 1)',ylabel='Số ô',title='Ô có dân số lớn hơn 0 sau khi lọc')
fig.savefig(F/'eda_population.png',dpi=180);plt.close(fig)
fig,ax=plt.subplots(1,2,figsize=(10,3.8),layout='constrained')
ax[0].hist(store.snap_m.dropna(),bins=35,color='#237a9b');ax[0].axvline(150,color='#ad3f3f',ls='--');ax[0].set(xlabel='Khoảng cách từ BHX đến đường gần nhất (m)',ylabel='Cửa hàng',title='Khoảng cách từ cửa hàng đến mạng đường')
ax[1].hist(np.log10(demand.loc[demand.status.eq('routed'),'network_city150_m']+1),bins=55,color='#1f9477');ax[1].set(xlabel='log10(khoảng cách đi bộ tính bằng mét + 1)',ylabel='Số ô',title='Khoảng cách đi bộ đến BHX gần nhất')
fig.savefig(F/'eda_network.png',dpi=180);plt.close(fig)
print('COMPLETE')
