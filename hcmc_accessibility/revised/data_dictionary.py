"""Build a compact data dictionary and report-ready pipeline figure."""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
P=Path(__file__).resolve().parent; O=P/'outputs'; F=P/'figures'
def main():
    raw=pd.read_csv(O/'stores_raw_extracted.csv');d=pd.read_csv(O/'demand_clean.csv.gz');w=pd.read_csv(O/'ward_summary.csv')
    definitions={
      'storeId':'Mã cửa hàng duy nhất','storeAddress':'Địa chỉ công bố','storeLocation':'Tên/vị trí cửa hàng','lat':'Vĩ độ (độ)','lng':'Kinh độ (độ)','provinceId':'Mã tỉnh theo website','districtId':'Mã nguồn website, không dùng làm mã quận','wardId':'Mã nguồn website','isStoreVirtual':'Cửa hàng ảo','openHour':'Giờ mở cửa công bố','province_website':'Danh mục tỉnh/thành trên website','observed_at':'Thời điểm thu thập','checkpoint_file':'Tên tệp dữ liệu thu thập',
      'cell_id':'Mã ô dân số','population':'Dân số ước tính (người/ô)','cell_area_km2':'Diện tích ô (km²)','population_density_per_km2':'Dân số trên km²','snap_m':'Khoảng cách đến đoạn đường gần nhất trong bán kính 300 m. Mô hình chính chỉ chấp nhận các điểm cách đường không quá 150 m.','status':'routed: tìm được tuyến; no_path: ghép được vào đường nhưng không tìm được tuyến đến BHX; no_snap: không ghép được trong 150 m','network_city150_m':'Khoảng cách đi bộ đến BHX gần nhất trong TP.HCM (m); để trống nếu chưa tìm được tuyến','ward_index':'Chỉ số địa giới cấp xã','ward_code':'Mã địa giới HDX','access_group':'covered: trong 1 km; outside: ngoài 1 km; unknown: chưa xác định tuyến',
      'ward_name':'Tên đơn vị cấp xã','area_km2':'Diện tích địa giới (km²)','store_count':'Số BHX trong địa giới','candidate_count':'Số ứng viên hợp lệ','covered':'Dân số có tuyến trong 1 km','outside':'Dân số có tuyến ngoài 1 km','unknown':'Dân số chưa xác định tuyến','coverage_pct_routed':'Độ phủ trong nhóm có tuyến (%)'}
    def observed(a):
        a=a.dropna()
        if len(a)==0:return 'Không có giá trị'
        if pd.api.types.is_bool_dtype(a):return ', '.join(map(str,a.unique()))
        if pd.api.types.is_integer_dtype(a):return f'{a.min():,} – {a.max():,}'
        if pd.api.types.is_numeric_dtype(a):return f'{a.min():.6g} – {a.max():.6g}'
        if a.nunique()<=5:return ' / '.join(map(str,a.unique()))
        return f'{a.nunique():,} giá trị riêng'
    rows=[]
    for source,frame,keys in [('BHX raw toàn quốc',raw,[x for x in raw if x!='in_city']),('Nhu cầu TP.HCM',d,list(d)),('Tổng hợp cấp xã TP.HCM',w,['ward_code','ward_name','area_km2','population','store_count','candidate_count','covered','outside','unknown','coverage_pct_routed'])]:
        for k in keys:
            v=frame[k]; rows.append(dict(source=source,field=k,dtype=str(v.dtype),domain=observed(v),missing=int(v.isna().sum()),meaning='Dân số ước tính trong địa giới (người)' if k=='population' and source=='Tổng hợp cấp xã TP.HCM' else definitions.get(k,k)))
    for field,dtype,domain,meaning in [('population','float32','>= 0; nodata -99999','Dân số ước tính của mỗi ô WorldPop'),('geometry','Polygon/MultiPolygon','168 đơn vị cấp xã trong TP.HCM','Ranh giới HDX'),('adm2_pcode','String','Mã duy nhất','Mã đơn vị cấp xã HDX'),('highway','OSM tag','Tùy loại đường','Loại đường'),('foot','OSM tag','Có thể thiếu','Quyền đi bộ'),('access','OSM tag','Có thể thiếu','Quyền tiếp cận'),('sidewalk','OSM tag','Có thể thiếu','Thông tin vỉa hè')]:
        rows.append(dict(source='Nguồn bổ trợ',field=field,dtype=dtype,domain=domain,missing=None,meaning=meaning))
    for field,meaning in [('eligible_population','Dân số ghép được vào mạng đường'),('new_outside','Dân số ngoài 1 km được phục vụ thêm'),('new_no_path','Dân số trước đây chưa tìm được tuyến đến BHX, nay được phục vụ thêm'),('newly_covered','Tổng dân số được phục vụ thêm, mỗi ô chỉ tính một lần'),('after_pct','Tỷ lệ dân số trong 1 km sau mô phỏng, tính trên nhóm ghép được vào đường')]:
        rows.append(dict(source='RQ2 TP.HCM',field=field,dtype='Float',domain='0–100' if field=='after_pct' else '>= 0 người',missing=None,meaning=meaning))
    for field,dtype,domain,meaning in [
        ('candidate_id','Integer','0 đến số ứng viên − 1','Khóa ứng viên'),
        ('graph_node','Integer','Chỉ số nút hợp lệ','Nút mạng đường của ứng viên'),
        ('lat / lng','Float','Tọa độ bên trong TP.HCM','Vị trí ứng viên đại diện'),
        ('step','Integer','1–10','Thứ tự chọn'),
        ('marginal_population','Float','>= 0 người','Dân số được phục vụ thêm tại mỗi lần chọn'),
        ('cumulative_population','Float','>= 0 người','Tổng dân số được phục vụ thêm đến lần chọn hiện tại'),
        ('before_pct','Float','0–100 hoặc null','Tỷ lệ dân số trong 1 km trước mô phỏng, tính trên nhóm ghép được vào đường'),
        ('gain_std','Float','>= 0 người','Độ lệch chuẩn lợi ích Random'),
        ('overlap_ratio','Float','0–1','Tỷ lệ dân số bị tính trùng nếu cộng riêng từng vùng phục vụ')]:
        rows.append(dict(source='RQ2 TP.HCM',field=field,dtype=dtype,domain=domain,missing=None,meaning=meaning))
    df=pd.DataFrame(rows);df['missing']=df['missing'].astype('Int64');df.to_csv(O/'data_dictionary.csv',index=False)
    fig,ax=plt.subplots(figsize=(11,6.2));ax.set(xlim=(0,12),ylim=(0,8));ax.axis('off')
    nodes=[(6,7.3,'BHX toàn quốc · WorldPop · HDX · OSM'),(6,6.15,'Khám phá và kiểm tra dữ liệu gốc'),(6,5,'Lọc và ghép dữ liệu theo ranh TP.HCM'),(6,3.85,'Mạng đường đi bộ · tính khoảng cách'),(6,2.7,'Khám phá dữ liệu sau xử lý (TP.HCM)'),(3,1.5,'RQ1 · Độ phủ và độ nhạy'),(9,1.5,'RQ2 · So sánh cách chọn vị trí'),(6,.35,'Kiểm chứng và trình bày kết quả')]
    for x,y,label in nodes:
        width=5.7 if x==6 else 4.8
        ax.add_patch(FancyBboxPatch((x-width/2,y-.34),width,.68,boxstyle='round,pad=.04',facecolor='#eef7f3',edgecolor='#247a61',lw=1.3))
        ax.text(x,y,label,ha='center',va='center',fontsize=10.5)
    for a,b in [(0,1),(1,2),(2,3),(3,4),(4,5),(4,6),(5,7),(6,7)]:
        x,y,_=nodes[a];xx,yy,_=nodes[b]
        ax.annotate('',xy=(xx,yy+.35),xytext=(x,y-.35),arrowprops=dict(arrowstyle='->',color='#52635c',lw=1.3))
    fig.tight_layout();fig.savefig(F/'analysis_pipeline.png',dpi=200,bbox_inches='tight');plt.close(fig)
if __name__=='__main__':main()
