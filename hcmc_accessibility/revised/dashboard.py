"""BHX TP.HCM: two research questions and exploratory data analysis."""
from pathlib import Path
import json
import numpy as np,pandas as pd,streamlit as st
import plotly.express as px,plotly.graph_objects as go
from model import load_model,solve
P=Path(__file__).resolve().parent;O=P/'outputs'
st.set_page_config(page_title='BHX TP.HCM | Phân tích không gian',layout='wide',initial_sidebar_state='expanded')
st.html('''
<style>
:root {--bhx-border:#d4d4d4;--bhx-ink:#000000;--bhx-surface:#ffffff;}
html,body,[data-testid="stAppViewContainer"],[data-testid="stMain"],[data-testid="stMainBlockContainer"],[data-testid="stHeader"],[data-testid="stSidebar"],[data-testid="stSidebarContent"] {background:#ffffff;color:#000000;}
[data-testid="stMainBlockContainer"] {padding-top:2.6rem;max-width:1510px;}
[data-testid="stSidebar"] {border-right:1px solid var(--bhx-border);}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {padding-top:1.1rem;}
.bhx-brand {display:flex;align-items:center;gap:11px;margin:4px 0 27px;color:#000;}
.bhx-mark {background:#fff;color:#000;border:1px solid #000;border-radius:10px;font-size:14px;font-weight:750;letter-spacing:-.3px;padding:11px 9px;line-height:1;}
.bhx-brand strong {font-size:16px;line-height:1.4;color:#000;}
.bhx-brand small {display:block;color:#000;font-size:12px;margin-top:1px;}
.bhx-nav-label {font-size:12px;color:#000;font-weight:650;margin:4px 0 5px;}
[data-testid="stSidebar"] [data-testid="stButton"] button {justify-content:flex-start;text-align:left;padding:.7rem .8rem;border-radius:9px;min-height:45px;font-size:.89rem;font-weight:550;box-shadow:none;background:#fff;color:#000;}
[data-testid="stSidebar"] [data-testid="stButton"] button [data-testid="stMarkdownContainer"] {width:100%;text-align:left;}
[data-testid="stSidebar"] [data-testid="stButton"] button [data-testid="stMarkdownContainer"] p {text-align:left;color:#000;}
[data-testid="stSidebar"] [data-testid="stButton"] button[kind="primary"] {background:#fff;border:1.5px solid #000;color:#000;font-weight:700;}
[data-testid="stSidebar"] [data-testid="stButton"] button[kind="secondary"] {background:#fff;border:1px solid transparent;color:#000;}
[data-testid="stSidebar"] [data-testid="stButton"] button[kind="secondary"]:hover {background:#fff;border-color:#a3a3a3;color:#000;}
[data-testid="stSidebar"] [data-testid="stButton"] button:focus-visible {outline:2px solid #000;outline-offset:2px;}
[data-testid="stMetric"] {background:#fff;border:1px solid #d4d4d4;min-height:105px;padding:17px 18px;border-radius:13px;box-shadow:0 2px 5px rgba(0,0,0,.025);}
[data-testid="stMetricLabel"] {color:#000;}
[data-testid="stMetricValue"] {font-size:clamp(1.6rem,2.25vw,2.15rem);font-weight:680;letter-spacing:-.045em;color:#000;}
[data-testid="stMarkdownContainer"] h1 {font-size:clamp(1.7rem,2.9vw,2.55rem);letter-spacing:-.045em;font-weight:720;color:#000;}
[data-testid="stMarkdownContainer"] h2,[data-testid="stMarkdownContainer"] h3 {color:#000;letter-spacing:-.022em;}
[data-testid="stMarkdownContainer"] h3 {margin-top:.6rem;}
[data-testid="stMarkdownContainer"],[data-testid="stMarkdownContainer"] p,[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p,[data-testid="stWidgetLabel"],[data-testid="stWidgetLabel"] p {color:#000!important;opacity:1!important;}
[data-testid="stPlotlyChart"],[data-testid="stDataFrame"],[data-testid="stTable"] {border:1px solid #d4d4d4;border-radius:12px;overflow:hidden;background:#fff;}
[data-testid="stPlotlyChart"] {padding:7px 9px 2px;}
[data-testid="stExpander"],[data-testid="stExpander"] details,[data-testid="stExpander"] summary {background:#fff;color:#000;border-radius:10px;}
[data-testid="stDownloadButton"] button,[data-testid="stButton"] button {border-color:#d4d4d4;color:#000;border-radius:9px;background:#fff;}
[data-testid="stDownloadButton"] button:hover,[data-testid="stButton"] button:hover {background:#fff;color:#000;border-color:#000;}
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div,
[data-testid="stTextInput"] [data-baseweb="input"],
[data-testid="stNumberInput"] [data-baseweb="input"],
[data-testid="stTextInput"] input,[data-testid="stNumberInput"] input {background-color:#fff!important;color:#000!important;border-color:#d4d4d4;}
[data-baseweb="popover"],[data-baseweb="menu"],[role="listbox"],[role="option"] {background:#fff!important;color:#000!important;}
[role="option"]:hover,[role="option"][aria-selected="true"] {background:#fff!important;color:#000!important;outline:1px solid #aaa;outline-offset:-1px;}
[data-testid="stAlert"] [data-baseweb="notification"] {background:#fff!important;color:#000!important;border:1px solid #d4d4d4;}
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] {color:#000!important;}
</style>
''')
px.defaults.template='plotly_white'
px.defaults.color_discrete_sequence=['#207760','#e68b43','#226bd7','#d32380','#879e93']
@st.cache_data
def data(snapshot_version):
    return dict(a=json.loads((O/'audit.json').read_text()),osm=json.loads((O/'osm_eda.json').read_text()),
        raw=pd.read_csv(O/'stores_raw_extracted.csv'),store=pd.read_csv(O/'stores_clean.csv'),
        demand=pd.read_csv(O/'demand_clean.csv.gz'),ward=pd.read_csv(O/'ward_summary.csv'),
        candidate=pd.read_csv(O/'candidates_clean.csv'),geo=json.loads((O/'wards_display.geojson').read_text()),
        fields=pd.read_csv(O/'field_profile.csv'),num=pd.read_csv(O/'numeric_profile.csv'))
@st.cache_resource
def model(snapshot_version): return load_model()
required_outputs = (
    'audit.json', 'osm_eda.json', 'stores_raw_extracted.csv', 'stores_clean.csv',
    'demand_clean.csv.gz', 'ward_summary.csv', 'candidates_clean.csv',
    'wards_display.geojson', 'field_profile.csv', 'numeric_profile.csv',
    'coverage_model.npz', 'raw_checkpoint_counts.csv', 'raster_raw_counts.csv',
    'osm_raw_tags.csv', 'data_flow.csv', 'label_boundary_review.csv',
    'nearby_store_review.csv', 'unknown_routes.csv', 'density_outlier_review.csv',
    'route_outlier_review.csv','rq2_scope_population.csv','benchmark_results.csv','benchmark_summary.csv',
    'threshold_sensitivity.csv','snap_sensitivity.csv','ranking_stability.csv','distance_comparison.csv','data_dictionary.csv',
)
missing_outputs = [name for name in required_outputs if not (O / name).is_file()]
missing_outputs += [f'figures/{name}' for name in ('eda_raw_stores.png','eda_population.png','eda_network.png','analysis_pipeline.png') if not (P/'figures'/name).is_file()]
if missing_outputs:
    st.error('Thiếu dữ liệu để hiển thị. Hãy khôi phục dữ liệu đã lưu và chạy quy trình xử lý theo hướng dẫn trong README.')
    st.caption('Tệp còn thiếu: ' + ', '.join(missing_outputs))
    st.stop()
D=data((O/'audit.json').stat().st_mtime_ns);a=D['a'];W=D['ward'];S=D['store'];raw=D['raw'];demand=D['demand'];C=D['candidate'];geo=D['geo']
f=lambda x:f'{x:,.0f}'
pct=lambda x:f'{x:.2f}%' if pd.notna(x) else 'Không xác định'
if 'bhx_page' not in st.session_state:
    st.session_state.bhx_page='access'
def navigate(target): st.session_state.bhx_page=target
st.sidebar.markdown('<div class="bhx-brand"><span class="bhx-mark">BHX</span><div><strong>Bách Hóa Xanh</strong><small>Phân tích không gian · TP.HCM</small></div></div>',unsafe_allow_html=True)
def nav_button(key,label):
    st.sidebar.button(label,key='nav_'+key,type='primary' if st.session_state.bhx_page==key else 'secondary',width='stretch',on_click=navigate,args=(key,))
st.sidebar.markdown('<div class="bhx-nav-label">Câu hỏi nghiên cứu</div>',unsafe_allow_html=True)
nav_button('access','RQ1 · Khả năng tiếp cận')
nav_button('selection','RQ2 · Đề xuất vị trí')
st.sidebar.markdown('<div class="bhx-nav-label" style="margin-top:22px">Khám phá dữ liệu (EDA)</div>',unsafe_allow_html=True)
nav_button('raw','Dữ liệu gốc')
nav_button('after','Dữ liệu sau xử lý')
page=st.session_state.bhx_page
st.sidebar.divider()
st.sidebar.caption('Phân tích TP.HCM theo địa giới năm 2026, với ngưỡng đi bộ 1 km.')
COL_LABELS={
    'storeLocation':'Tên/vị trí cửa hàng','provinceId':'Mã tỉnh nguồn','districtId':'Mã quận nguồn','wardId':'Mã phường nguồn','isStoreVirtual':'Cửa hàng ảo','openHour':'Giờ mở cửa','observed_at':'Thời điểm thu thập','checkpoint_file':'Tệp dữ liệu gốc','source':'Nguồn','stage':'Giai đoạn','field':'Trường dữ liệu','dtype':'Kiểu dữ liệu','rows':'Số bản ghi','null_count':'Giá trị thiếu (null)','blank_count':'Chuỗi rỗng','unique_count':'Giá trị riêng biệt','examples':'Ví dụ',
    'n':'Số giá trị','mean':'Trung bình','std':'Độ lệch chuẩn','min':'Nhỏ nhất','p01':'P1','q1':'Q1','median':'Trung vị','q3':'Q3','p95':'P95','p99':'P99','max':'Lớn nhất','iqr_low':'Cận dưới IQR','iqr_high':'Cận trên IQR','iqr_flag_count':'Số giá trị cần rà soát (IQR)',
    'dataset':'Bộ dữ liệu','not_in_stage':'Số mục ngoài nhóm','reason':'Lý do','province':'Tỉnh / thành','reported_total':'Số công bố','actual_rows':'Số thu được','difference':'Chênh lệch',
    'category':'Nhóm dữ liệu','count':'Số lượng','tag':'Tag OSM','value':'Giá trị','pct':'Tỷ lệ (%)','status':'Trạng thái','cells':'Số ô',
    'storeId':'Mã BHX','storeAddress':'Địa chỉ cửa hàng','lat':'Vĩ độ','lng':'Kinh độ','province_website':'Địa phương trên website','in_city':'Trong TP.HCM','nearest_other_store_id':'Mã cửa hàng khác gần nhất','nearest_other_store_km':'Khoảng cách đến cửa hàng gần nhất (km)',
    'ward_name':'Phường / xã / đặc khu','ward_code':'Mã địa giới','area_km2':'Diện tích (km²)','population':'Dân số ước tính','density_per_km2':'Mật độ (người/km²)','store_count':'Số BHX','stores_per_10000':'BHX / 10.000 dân',
    'outside':'Dân số ngoài 1 km','outside_pct_routed':'Tỷ lệ ngoài 1 km trong nhóm có tuyến (%)','unknown':'Chưa xác định tuyến','unknown_pct':'Tỷ lệ chưa xác định tuyến (%)','coverage_pct_routed':'Độ phủ trong nhóm có tuyến (%)',
    'new_outside':'Phục vụ thêm từ nhóm ngoài 1 km','new_no_path':'Phục vụ thêm từ nhóm chưa tìm được tuyến','sample':'Tập so sánh','comparable_wards':'Số đơn vị cấp xã có tuyến','routed_population':'Dân số có tuyến','covered_population':'Dân số trong 1 km','unknown_population':'Dân số chưa xác định','confirmed_pct_all':'Tỷ lệ dân số có tuyến trong 1 km (%)','step':'Thứ tự chọn','marginal_population':'Dân số được phục vụ thêm','cumulative_population':'Dân số được phục vụ thêm (lũy kế)','cell_id':'Mã ô dân số','cell_area_km2':'Diện tích ô (km²)','population_density_per_km2':'Mật độ ô (người/km²)','snap_m':'Khoảng cách đến đường gần nhất (m)','network_city150_m':'Khoảng cách theo đường đi bộ (m)','ward_index':'Chỉ số địa giới','access_group':'Nhóm tiếp cận'
}
def show_table(df):
    display=df.copy()
    if 'status' in display:
        display['status']=display['status'].replace({'no_path':'Không tìm thấy tuyến','no_snap':'Không ghép được trong 150 m','routed':'Có tuyến'})
    if 'access_group' in display:
        display['access_group']=display['access_group'].replace({'outside':'Ngoài 1 km','covered':'Trong 1 km','unknown':'Chưa xác định'})
    display_values={
        'stage':{'raw':'Dữ liệu gốc','flattened':'Sau chuẩn hóa CSV','after':'Sau xử lý','raw_national':'Dữ liệu gốc toàn quốc','raw_city':'Dữ liệu gốc TP.HCM','after_city':'Sau lọc TP.HCM','Raw checkpoint':'Tệp dữ liệu gốc','raw_city_valid_including_zero':'Ô hợp lệ trong TP.HCM (gồm 0)','raw_city_positive':'Ô có dân số lớn hơn 0','Pixel trong ranh':'Ô trong ranh TP.HCM','Pixel dân số dương':'Ô có dân số lớn hơn 0','Có khoảng cách mạng':'Ô xác định được tuyến'},
        'source':{'BHX checkpoint':'BHX từ tệp thu thập','BHX raw toàn quốc':'BHX gốc toàn quốc','HDX admin2':'HDX cấp xã','Demand':'Ô dân số','HDX ward':'HDX cấp xã','WorldPop+network':'WorldPop và mạng đường'},
        'reason':{'27 file lưu phản hồi/metadata':'27 tệp lưu dữ liệu và thông tin thu thập','Đối chiếu ID, trường dữ liệu':'Đối chiếu mã cửa hàng và các trường dữ liệu','Loại đúng phạm vi, không phải outlier':'Chỉ giữ cửa hàng nằm trong TP.HCM','Point-in-polygon; chưa gán giữ riêng':'Gán địa giới theo tọa độ; giữ riêng điểm chưa xác định','Mask tâm pixel':'Chọn ô có tâm nằm trong ranh giới','Nodata / 0 dân / âm nếu có':'Chỉ giữ ô có dân số lớn hơn 0','Không loại khỏi tổng; nhóm chưa xác định riêng':'Giữ riêng nhóm chưa xác định tuyến trong tổng dân số','Admin2 từ ZIP gốc':'Dữ liệu hành chính cấp xã từ tệp ZIP gốc','Mã adm1 VNM.032':'Lọc theo mã TP.HCM VNM.032'},
        'category':{'Bbox (trước spatial clip)':'Vùng bao trước khi lọc theo ranh giới','Nodata trong TP.HCM':'Ô NoData trong TP.HCM','0 dân trong TP.HCM':'Ô có dân số bằng 0','Âm khác nodata':'Ô có giá trị âm khác NoData','Dương trong TP.HCM (giữ)':'Ô có dân số lớn hơn 0 (giữ lại)'},
        'value':{'(absent)':'Không có thuộc tính'}
    }
    for column,translations in display_values.items():
        if column in display:display[column]=display[column].replace(translations)
    st.dataframe(display.rename(columns=COL_LABELS),hide_index=True,width='stretch')
def csv(df,name,label='Tải bảng CSV'):
    st.download_button(label,df.to_csv(index=False).encode('utf-8-sig'),name,'text/csv')
def streetmap(fig,center=None,zoom=None,height=590):
    # Fit the complete current city, including Côn Đảo.
    if center is None:center=dict(lat=10.06,lon=106.95)
    if zoom is None:zoom=7.0
    fig.update_layout(map=dict(style='open-street-map',center=center,zoom=zoom),height=height,margin=dict(l=0,r=0,t=38,b=0),legend=dict(orientation='h',y=1.015,x=0,font=dict(size=11)),paper_bgcolor='white')
    return fig
def store_layer(fig,ss=S):
    if len(ss):fig.add_trace(go.Scattermap(name='BHX hiện có',lat=ss.lat,lon=ss.lng,mode='markers',showlegend=True,marker=dict(color='#126be0',size=7,opacity=.72),text=ss.storeAddress,hovertemplate='%{text}<extra>BHX</extra>'))
def ward_poly(fig,wdf,z=None,label='',g=geo):
    if z is None:
        fig.add_trace(go.Choroplethmap(geojson=g,locations=wdf.ward_code,z=np.ones(len(wdf)),featureidkey='properties.ward_code',colorscale=[[0,'#7a9cb9'],[1,'#7a9cb9']],showscale=False,marker_opacity=.18,marker_line_width=1.8,name='Ranh giới',hoverinfo='skip'))
    else:
        fig.add_trace(go.Choroplethmap(geojson=g,locations=wdf.ward_code,z=wdf[z],featureidkey='properties.ward_code',colorscale='YlOrRd',marker_opacity=.57,marker_line_width=.7,colorbar=dict(title='%' if z.endswith('_pct') or '_pct_' in z else ('Người/km²' if z=='density_per_km2' else 'Người'),thickness=15,len=.88),customdata=wdf[['ward_name','population','store_count','outside','unknown']].to_numpy(),hovertemplate='%{customdata[0]}<br>Dân số: %{customdata[1]:,.0f}<br>BHX: %{customdata[2]:,.0f}<br>Ngoài 1 km: %{customdata[3]:,.0f}<br>Chưa xác định: %{customdata[4]:,.0f}<extra></extra>'))
if page=='raw':
    st.title('Khám phá dữ liệu gốc')
    st.caption('Kiểm tra cấu trúc, giá trị thiếu và các trường hợp bất thường trong dữ liệu thu thập.')
    st.write('Nhóm tự thu thập danh sách cửa hàng BHX trên toàn quốc và lưu thành 27 tệp JSON. Dữ liệu dân số lấy từ WorldPop, ranh giới hành chính từ HDX và mạng đường từ OpenStreetMap.')
    m1,m2,m3,m4=st.columns(4)
    m1.metric('Tệp JSON',a['raw_checkpoints']);m2.metric('Bản ghi BHX',f(a['raw_rows']));m3.metric('Số trường dữ liệu',a['raw_fields']);m4.metric('Ô thiếu hoặc rỗng',f(a['raw_null_cells']+a['raw_blank_cells']))
    st.subheader('Ý nghĩa các trường dữ liệu')
    dd=pd.read_csv(O/'data_dictionary.csv');show_table(dd[dd.source.isin(['BHX raw toàn quốc','Nguồn bổ trợ'])].rename(columns={'domain':'Phạm vi','missing':'Số giá trị thiếu','meaning':'Ý nghĩa'}))
    st.subheader('Cấu trúc và chất lượng dữ liệu BHX')
    show_table(D['fields'].query("source=='BHX checkpoint'"))
    with st.expander('Xem 10 bản ghi gốc'):
        show_table(raw.drop(columns='in_city').head(10))
    qa=pd.DataFrame({'Kiểm tra':['Mã cửa hàng trùng','Tọa độ trùng','Tọa độ không hợp lệ','Tọa độ ngoài vùng bao Việt Nam','Cửa hàng ảo','Chênh lệch so với số công bố trên website'],'Số lượng':[a['raw_duplicate_id_rows'],a['raw_duplicate_coordinates'],a['raw_invalid_coordinates'],a['raw_outside_vietnam_bbox'],a['raw_virtual'],a['raw_reported_sum']-a['footer_total']]})
    show_table(qa)
    st.caption('Website công bố ít hơn 6 cửa hàng so với số bản ghi thu thập được. Nhóm dùng danh sách đã thu thập và ghi nhận rằng chưa xác minh được tính đầy đủ của danh sách.')
    st.image(str(P/'figures/eda_raw_stores.png'),width='stretch')
    cp=pd.read_csv(O/'raw_checkpoint_counts.csv');show_table(cp[['province','reported_total','actual_rows','difference']])
    st.subheader('Phân phối dữ liệu và giá trị bất thường')
    show_table(D['num'].query("source=='BHX' and stage=='raw_national'"))
    c=raw.openHour.value_counts().rename_axis('Giờ mở cửa').reset_index(name='Số cửa hàng')
    st.plotly_chart(px.bar(c,x='Số cửa hàng',y='Giờ mở cửa',orientation='h',height=420),width='stretch')
    st.caption('Nhóm dùng khoảng tứ phân vị (IQR) để rà soát các tọa độ nằm dưới Q1 − 1,5 × IQR hoặc trên Q3 + 1,5 × IQR. Các điểm vẫn được giữ lại nếu tọa độ hợp lệ vì cửa hàng có thể phân bố thành nhiều cụm.')
    st.subheader('Dữ liệu dân số WorldPop')
    rm=a['raster']; st.write(f"Lưới dân số WorldPop năm 2026 có kích thước {rm['shape_full'][0]:,} × {rm['shape_full'][1]:,} pixel, sử dụng hệ tọa độ {rm['crs']}. Giá trị {rm['nodata']:g} đánh dấu ô không có dữ liệu (NoData).")
    show_table(pd.read_csv(O/'raster_raw_counts.csv'))
    st.image(str(P/'figures/eda_population.png'),width='stretch')
    show_table(D['num'].query("source=='WorldPop' and stage.str.startswith('raw')",engine='python'))
    st.subheader('Ranh giới hành chính và mạng đường')
    st.write(f"Dữ liệu HDX cấp xã có {f(a['ward_raw_national'])} đa giác trên cả nước. Nhóm không dùng các trường tên phụ và loại đơn vị để xác định địa giới vì các trường này có thể bị bỏ trống.")
    with st.expander('Xem các trường dữ liệu HDX'):show_table(D['fields'].query("source=='HDX admin2'"))
    osm=D['osm'];st.write(f"Tệp OpenStreetMap (PBF) của Việt Nam có {f(osm['raw_counts']['all_ways'])} đối tượng dạng đường hoặc đa giác (way), trong đó {f(osm['raw_counts']['highway_ways'])} đối tượng có thuộc tính highway.")
    tags=pd.read_csv(O/'osm_raw_tags.csv')
    st.plotly_chart(px.bar(tags.query("tag=='highway'").head(12),x='value',y='count',labels={'value':'Loại đường','count':'Số đối tượng way'}),width='stretch')
    show_table(tags[tags.value.eq('(absent)')])
elif page=='after':
    st.title('Khám phá dữ liệu sau xử lý')
    st.caption('Các bước lọc dữ liệu, số lượng giữ lại và lý do xử lý.')
    show_table(pd.read_csv(O/'data_flow.csv'))
    st.subheader('Quy trình phân tích')
    st.image(str(P/'figures/analysis_pipeline.png'),width='stretch')
    with st.expander('Ý nghĩa các trường sau xử lý'):
        dd=pd.read_csv(O/'data_dictionary.csv');show_table(dd[~dd.source.isin(['BHX raw toàn quốc','Nguồn bổ trợ'])].rename(columns={'domain':'Phạm vi','missing':'Số giá trị thiếu','meaning':'Ý nghĩa'}))
    st.subheader('Cửa hàng BHX trong TP.HCM')
    st.write(f"Website liệt kê {f(a['city_label_raw_rows'])} cửa hàng thuộc TP.HCM. Khi đối chiếu tọa độ với ranh giới hành chính, nhóm xác định {f(a['after_city_stores'])} cửa hàng nằm trong thành phố. Một cửa hàng có tọa độ nằm ngoài ranh giới được tách riêng để rà soát.")
    show_table(pd.read_csv(O/'label_boundary_review.csv'))
    show_table(pd.read_csv(O/'nearby_store_review.csv'))
    show_table(D['num'].query("source=='BHX' and stage in ['raw_city','after_city']"))
    st.subheader('Dân số và chất lượng mạng đường')
    mr=a['raster'];st.write(f"Trong TP.HCM có {f(mr['city_nodata'])} ô NoData, {f(mr['city_zero'])} ô có dân số bằng 0 và {f(mr['city_positive'])} ô có dân số lớn hơn 0. Nhóm giữ nguyên dân số ước tính của các ô hợp lệ và giữ riêng NoData để tránh nhầm với dân số bằng 0.")
    st.image(str(P/'figures/eda_population.png'),width='stretch')
    st.image(str(P/'figures/eda_network.png'),width='stretch')
    show_table(D['num'].query("stage=='after' or (source=='WorldPop' and stage=='after_city')"))
    show_table(pd.read_csv(O/'unknown_routes.csv'))
    with st.expander('Xem 20 ô đông dân nhất theo mật độ và 20 ô có khoảng cách đi bộ xa nhất'):
        show_table(pd.read_csv(O/'density_outlier_review.csv'))
        show_table(pd.read_csv(O/'route_outlier_review.csv'))
    ga=D['osm']['after'];st.write(f"Mạng đường đi bộ sau xử lý có {f(ga['graph_nodes'])} nút, {f(ga['undirected_edges'])} cạnh và {f(ga['components'])} thành phần liên thông. Tất cả các cạnh có độ dài hữu hạn, lớn hơn 0 và nối hai nút khác nhau.")
    st.subheader('Phân bố dân số và cửa hàng theo đơn vị cấp xã')
    st.write('Tất cả cửa hàng, ô dân số và vị trí ứng viên trong TP.HCM đều xác định được phường, xã hoặc đặc khu tương ứng theo ranh giới HDX.')
    e=W.copy();e['store_density']=e.store_count/e.area_km2
    st.plotly_chart(px.scatter(e,x='density_per_km2',y='store_density',hover_name='ward_name',size='population',labels={'density_per_km2':'Mật độ dân số (người/km²)','store_density':'Mật độ BHX (cửa hàng/km²)'},log_x=True,log_y=False,height=440),width='stretch')
    show_table(W[['ward_name','area_km2','population','density_per_km2','store_count','stores_per_10000']].sort_values('population',ascending=False))
    st.subheader('Phân tích tương quan các chỉ số')
    correlation_labels={
        'population':'Dân số','area_km2':'Diện tích (km²)',
        'density_per_km2':'Mật độ dân số','store_count':'Số cửa hàng BHX',
        'store_density':'Mật độ BHX','stores_per_10000':'BHX / 10.000 dân',
        'coverage_pct_routed':'Độ phủ 1 km (có tuyến)','unknown_pct':'Tỷ lệ chưa xác định tuyến',
    }
    correlation_data=e[list(correlation_labels)].replace([np.inf,-np.inf],np.nan)
    method=st.radio('Phương pháp tương quan',['Spearman','Pearson'],horizontal=True,key='correlation_method')
    correlation=correlation_data.corr(method=method.lower(),min_periods=2)
    valid=correlation_data.notna().astype(int)
    pair_counts=valid.T @ valid
    tick_labels=list(correlation_labels.values())
    matrix=go.Figure(go.Heatmap(
        z=correlation.to_numpy(),x=tick_labels,y=tick_labels,
        zmin=-1,zmax=1,zmid=0,colorscale=[[0,'#d77d72'],[.5,'#ffffff'],[1,'#70a6d3']],
        text=correlation.round(2).to_numpy(),texttemplate='%{text:.2f}',textfont=dict(color='#111111',size=13),
        customdata=pair_counts.to_numpy(),xgap=2,ygap=2,
        colorbar=dict(title='Hệ số',tickvals=[-1,-.5,0,.5,1]),
        hovertemplate='%{y} × %{x}<br>Hệ số: %{z:.3f}<br>Số địa giới: %{customdata}<extra></extra>',
    ))
    matrix.update_layout(template='plotly_white',height=560,margin=dict(l=10,r=10,t=20,b=10),font=dict(color='#111111'))
    matrix.update_yaxes(autorange='reversed',automargin=True)
    matrix.update_xaxes(tickangle=-35,automargin=True)
    st.plotly_chart(matrix,width='stretch')
    st.caption(f"Tính theo {len(e)} đơn vị cấp xã; mỗi cặp biến chỉ sử dụng các địa giới có đủ dữ liệu. Độ phủ 1 km tính trên dân số có tuyến.")
    pairs={
        'BHX / 10.000 dân và độ phủ 1 km':('stores_per_10000','coverage_pct_routed'),
        'Dân số và số cửa hàng BHX':('population','store_count'),
        'Mật độ cửa hàng và độ phủ 1 km':('store_density','coverage_pct_routed'),
        'Mật độ dân số và mật độ cửa hàng':('density_per_km2','store_density'),
    }
    selected_pair=st.selectbox('Mối tương quan cần xem',list(pairs),key='correlation_pair')
    x,y=pairs[selected_pair]
    points=e[['ward_name',x,y]].replace([np.inf,-np.inf],np.nan).dropna(subset=[x,y])
    stat=correlation.loc[x,y]
    st.write(f"**{method}: {stat:.2f}** · {len(points)} địa giới")
    scatter_labels={**correlation_labels,'population':'Dân số ước tính (người)',
                    'density_per_km2':'Mật độ dân số (người/km²)',
                    'store_density':'Mật độ BHX (cửa hàng/km²)',
                    'coverage_pct_routed':'Độ phủ 1 km trên dân số có tuyến (%)'}
    scatter=px.scatter(points,x=x,y=y,hover_name='ward_name',labels=scatter_labels,height=390)
    scatter.update_traces(marker=dict(size=8,opacity=.75))
    st.plotly_chart(scatter,width='stretch')
    st.write(f"Số cửa hàng trên 10.000 dân có tương quan {method} với độ phủ 1 km là {correlation.loc['stores_per_10000','coverage_pct_routed']:.2f}. Chỉ đếm cửa hàng trên đầu người chưa phản ánh đầy đủ khả năng tiếp cận.")
    st.caption('Hai biến mật độ cùng chia cho diện tích địa giới. Tương quan không đồng nghĩa với quan hệ nhân quả.')
    with st.expander('Xem cấu trúc dữ liệu và giá trị thiếu sau xử lý'):show_table(D['fields'][D['fields'].stage.eq('after')])
elif page=='access':
    st.title('RQ1 · Khả năng tiếp cận BHX')
    st.write('Khu vực nào ở TP.HCM có nhiều người dân ở cách cửa hàng BHX gần nhất hơn 1 km theo đường đi bộ?')
    a1,a2,a3=st.columns(3)
    a1.metric('Dân số trong 1 km',f(a['covered_population']));a2.metric('Dân số ngoài 1 km',f(a['outside_population']));a3.metric('Chưa xác định tuyến',f(a['unknown_population']))
    map_left,map_right=st.columns([3,1],vertical_alignment='bottom')
    metric=map_left.selectbox('Chỉ số hiển thị trên bản đồ',['Dân số ngoài 1 km','Tỷ lệ ngoài 1 km (có tuyến)','Dân số chưa xác định tuyến','Mật độ dân số'])
    z={'Dân số ngoài 1 km':'outside','Tỷ lệ ngoài 1 km (có tuyến)':'outside_pct_routed','Dân số chưa xác định tuyến':'unknown','Mật độ dân số':'density_per_km2'}[metric]
    fig=go.Figure()
    if z in ('outside','outside_pct_routed'):
        no_route=W[W.routed_population.eq(0)]
        if len(no_route):fig.add_trace(go.Choroplethmap(geojson=geo,locations=no_route.ward_code,z=np.ones(len(no_route)),featureidkey='properties.ward_code',colorscale=[[0,'#9ca3af'],[1,'#9ca3af']],showscale=False,marker_opacity=.65,name='Chưa có tuyến',text=no_route.ward_name,hovertemplate='%{text}: chưa xác định tuyến<extra></extra>'))
        ward_poly(fig,W[W.routed_population.gt(0)],z,metric)
    else:ward_poly(fig,W,z,metric)
    if map_right.checkbox('Hiện cửa hàng BHX',True):store_layer(fig)
    st.plotly_chart(streetmap(fig),width='stretch')
    if z in ('outside','outside_pct_routed'):st.caption('Các khu vực màu xám chưa xác định được tuyến đến BHX đối với toàn bộ dân số trong mô hình.')
    rank=(W[W.routed_population.gt(0)] if z in ('outside','outside_pct_routed') else W).sort_values(z,ascending=False)
    full_rank=W.sort_values(z,ascending=False)
    st.subheader('10 khu vực có giá trị cao nhất')
    st.plotly_chart(px.bar(rank.head(10).iloc[::-1],x=z,y='ward_name',orientation='h',labels={z:metric,'ward_name':'Đơn vị cấp xã'},color_discrete_sequence=['#d06b2c'],height=380),width='stretch')
    st.subheader('Kết quả theo 168 phường, xã và đặc khu')
    show_table(full_rank[['ward_name','population','density_per_km2','store_count','outside','outside_pct_routed','unknown','unknown_pct','coverage_pct_routed']])
    csv(full_rank,'rq1_kha_nang_tiep_can.csv','Tải kết quả RQ1 (CSV)')
    with st.expander('Kết quả thay đổi thế nào khi đổi ngưỡng?',expanded=False):
        t=pd.read_csv(O/'threshold_sensitivity.csv')
        st.plotly_chart(px.line(t,x='threshold_m',y='coverage_pct_routed',markers=True,labels={'threshold_m':'Ngưỡng tiếp cận (m)','coverage_pct_routed':'Độ phủ trong nhóm có tuyến (%)'}),width='stretch')
        show_table(pd.read_csv(O/'ranking_stability.csv').rename(columns={'threshold_m':'Ngưỡng (m)','spearman_vs_1000':'Tương quan thứ hạng Spearman','top10_overlap':'Số địa giới chung trong Top 10'}))
        snap=pd.read_csv(O/'snap_sensitivity.csv')
        st.plotly_chart(px.bar(snap[snap['sample'].eq('all')],x='snap_m',y='unknown_population',labels={'snap_m':'Ngưỡng ghép đường (m)','unknown_population':'Dân số chưa xác định'}),width='stretch')
        show_table(snap[['snap_m','sample','routed_population','covered_population','unknown_population','coverage_pct_routed','confirmed_pct_all']].replace({'sample':{'all':'Toàn bộ','matched':'Cùng tập có tuyến'}}).rename(columns={'snap_m':'Ngưỡng ghép đường (m)'}))
        st.caption('Bảng so sánh trên toàn bộ dân số và trên nhóm có tuyến ở cả ba ngưỡng ghép đường. Mô hình chính sử dụng ngưỡng đi bộ 1.000 m và ngưỡng ghép đường 150 m.')
        dist=pd.read_csv(O/'distance_comparison.csv').replace({'method':{'Haversine':'Đường chim bay (Haversine)','Network':'Theo mạng đường'}})
        st.plotly_chart(px.bar(dist,x='method',y='covered_population',labels={'method':'Phương pháp đo khoảng cách','covered_population':'Dân số trong 1 km (cùng mẫu)'}),width='stretch')
else:
    st.title('RQ2 · Đề xuất vị trí cửa hàng')
    st.write('Nếu mở thêm cửa hàng tại TP.HCM, nên chọn vị trí nào để phục vụ thêm nhiều người dân nhất trong phạm vi đi bộ 1 km?')
    # adm2 codes remain authoritative; labels not assumed unique across the country.
    rows=W.sort_values('ward_name');opts=['ALL']+rows.ward_code.tolist();labels={'ALL':'Toàn TP.HCM'}|dict(zip(rows.ward_code,rows.ward_name))
    default=W.sort_values('outside',ascending=False).ward_code.iloc[0]
    l,r=st.columns([2,1])
    scope=l.selectbox('Phường / xã / đặc khu',opts,index=opts.index(default),format_func=labels.get)
    k=r.slider('Số cửa hàng mở thêm (tối đa)',1,10,3)
    modeldata=model((O/'coverage_model.npz').stat().st_mtime_ns)
    wi=None if scope=='ALL' else int(rows.loc[rows.ward_code.eq(scope)].index[0])
    # Ward summary order corresponds to admin2 code sort; assert instead of assume index.
    if scope!='ALL':
        x=C.loc[C.ward_code.eq(scope),'ward_index']
        if len(x):wi=int(x.iloc[0])
        else:wi=int(W.index[W.ward_code.eq(scope)][0])
    sol=solve(modeldata,wi,k); seq=sol['choices'].merge(C,on='candidate_id')
    if scope=='ALL':
        total=a['population_total']; unknown=a['unknown_population'];ww=W; ss=S
    else:
        ww=W[W.ward_code.eq(scope)];total=float(ww.population.iloc[0]);unknown=float(ww.unknown.iloc[0]);ss=S[S.ward_code.eq(scope)]
        assert (seq.ward_code==scope).all()
    no_snap=max(0.,total-sol['eligible_population'])
    st.caption(f"Dân số ước tính của khu vực đã chọn là {f(total)} người. Trong đó, {f(sol['no_path_population'])} người đã ghép được vào mạng đường nhưng chưa tìm thấy tuyến đến BHX; {f(no_snap)} người không ghép được trong 150 m. Mô hình xem xét {f(sol['eligible'])} vị trí ứng viên.")
    m1,m2,m3,m4=st.columns(4)
    m1.metric('Dân số được phục vụ thêm',f(sol['newly_covered']))
    m2.metric('Độ phủ trước khi mở',pct(sol['before_pct']))
    m3.metric('Độ phủ sau khi mở',pct(sol['after_pct']))
    m4.metric('Số vị trí đề xuất',f"{sol['selected']}/{k}")
    st.caption(f"Trong số dân được phục vụ thêm, {f(sol['new_outside'])} người trước đây cách BHX hơn 1 km và {f(sol['new_no_path'])} người trước đây chưa tìm được tuyến đến BHX trong mô hình.")
    if sol['selected']<k:st.warning('Không còn đủ vị trí giúp tăng số dân tiếp cận BHX trong 1 km. Mô hình dừng ở số vị trí đang hiển thị.')
    st.subheader('Khả năng tiếp cận trước và sau khi mở thêm')
    outside=sol['routed_population']-sol['baseline_covered']; npop=sol['no_path_population']
    st.plotly_chart(px.bar(pd.DataFrame({'Giai đoạn':['Trước','Sau'],'Trong 1 km':[sol['baseline_covered'],sol['after_covered']],'Ngoài 1 km':[outside,outside-sol['new_outside']],'Chưa có tuyến':[npop,npop-sol['new_no_path']],'Không ghép đường':[no_snap,no_snap]}),x='Giai đoạn',y=['Trong 1 km','Ngoài 1 km','Chưa có tuyến','Không ghép đường'],color_discrete_map={'Trong 1 km':'#179b7d','Ngoài 1 km':'#df8532','Chưa có tuyến':'#9270c4','Không ghép đường':'#9aa2a9'},labels={'value':'Dân số ước tính','variable':'Nhóm dân số'},height=310),width='stretch')
    fig=go.Figure()
    if scope!='ALL':
        g=dict(type='FeatureCollection',features=[f for f in geo['features'] if f['properties']['ward_code']==scope]);ward_poly(fig,ww,g=g)
        sub=demand[(demand.ward_code.eq(scope)) & (demand.access_group.eq('outside') | demand.status.eq('no_path'))].copy()
        sub['new']=sub.cell_id.isin(sol['cells_newly_covered'])
        for hit,label,color,kind in [(False,'Vẫn ngoài 1 km','#e88936','outside'),(False,'Chưa có tuyến','#9270c4','no_path'),(True,'Tiếp cận thêm','#159880','all')]:
            v=sub[sub.new.eq(hit)]
            if kind=='outside': v=v[v.access_group.eq('outside')]
            if kind=='no_path': v=v[v.status.eq('no_path')]
            if len(v):fig.add_trace(go.Scattermap(name=label,lat=v.lat,lon=v.lng,mode='markers',marker=dict(size=4,color=color,opacity=.6),customdata=v.population,hovertemplate='Dân số ước tính của ô: %{customdata:,.0f}<extra></extra>'))
        suball=demand[demand.ward_code.eq(scope)]
        center=dict(lat=float(suball.lat.median()),lon=float(suball.lng.median())) if len(suball) else None
        # Fit selected polygon; include the whole ward, not just a fixed zoom.
        def points(v):
            if isinstance(v[0],(int,float)):return [v]
            return [p for q in v for p in points(q)]
        xy=np.asarray([p for feat in g['features'] for p in points(feat['geometry']['coordinates'])])
        if len(xy):
            center=dict(lon=float((xy[:,0].min()+xy[:,0].max())/2),lat=float((xy[:,1].min()+xy[:,1].max())/2))
            span=max(np.ptp(xy[:,0]),np.ptp(xy[:,1]),.005)
            zoom=float(np.clip(np.log2(360*.78*590/(512*span)),8,14))
        else:zoom=11.7
    else:
        scope_pop=pd.read_csv(O/'rq2_scope_population.csv')
        combined=W.merge(scope_pop[['ward_code','no_path']],on='ward_code',validate='one_to_one')
        combined['unconfirmed_eligible']=combined.outside+combined.no_path
        fig.add_trace(go.Choroplethmap(geojson=geo,locations=combined.ward_code,z=combined.unconfirmed_eligible,featureidkey='properties.ward_code',colorscale='YlOrRd',marker_opacity=.57,marker_line_width=.7,colorbar=dict(title='Người',thickness=15),customdata=combined[['ward_name','outside','no_path']].to_numpy(),hovertemplate='%{customdata[0]}<br>Ngoài 1 km: %{customdata[1]:,.0f}<br>Chưa có tuyến: %{customdata[2]:,.0f}<br>Dân số xét mở rộng: %{z:,.0f}<extra></extra>'))
        center=None;zoom=None
    store_layer(fig,ss)
    if len(seq):
        fig.add_trace(go.Scattermap(name='Vị trí đề xuất',lat=seq.lat,lon=seq.lng,mode='markers+text',text=seq.step.astype(str),textposition='top right',marker=dict(color='#d32380',size=15),customdata=seq[['step','marginal_population']].to_numpy(),hovertemplate='Điểm %{customdata[0]}<br>Thêm %{customdata[1]:,.0f} người trong 1 km<extra></extra>'))
    st.plotly_chart(streetmap(fig,center,zoom),width='stretch')
    if scope=='ALL':st.caption('Màu nền biểu thị dân số đang ở ngoài 1 km hoặc chưa tìm được tuyến đến BHX nhưng đã ghép được vào mạng đường. Các điểm màu hồng là vị trí đề xuất.')
    st.subheader('Danh sách vị trí đề xuất')
    show_table(seq[['step','lat','lng','marginal_population','cumulative_population','new_outside','new_no_path','ward_code']])
    csv(seq,'rq2_vi_tri_de_xuat.csv','Tải kết quả RQ2 (CSV)')
    st.subheader('So sánh phương pháp chọn vị trí')
    st.caption('Cả ba phương pháp dùng cùng tập vị trí ứng viên và dân số trong khu vực đã chọn. Random chọn ngẫu nhiên và lấy trung bình 100 lần thử; Top-K chọn các điểm có số dân phục vụ riêng lẻ cao nhất; Greedy lần lượt chọn điểm phục vụ thêm nhiều người nhất, không đếm trùng.')
    bench=pd.read_csv(O/'benchmark_results.csv'); bench=bench[bench.ward_code.eq(scope)]
    st.plotly_chart(px.line(bench,x='k',y='newly_covered',color='method',markers=True,labels={'k':'Số cửa hàng mở thêm (tối đa)','newly_covered':'Dân số được phục vụ thêm','method':'Phương pháp'},color_discrete_map={'Greedy':'#179b7d','Top-K':'#df8532','Random':'#879e93'}),width='stretch')
    show_table(bench.loc[bench.k.eq(k),['method','selected','newly_covered','gain_std','after_pct']].rename(columns={'method':'Phương pháp','selected':'Số vị trí','newly_covered':'Dân số được phục vụ thêm','gain_std':'Độ lệch chuẩn','after_pct':'Độ phủ sau (%)'}))
    st.plotly_chart(px.bar(bench[bench.method.eq('Greedy')],x='k',y='marginal_gain',labels={'k':'Thứ tự mở cửa hàng','marginal_gain':'Số dân được phục vụ thêm sau mỗi lần chọn'}),width='stretch')
    st.warning('Các vị trí đề xuất chỉ dùng để xác định khu vực cần khảo sát thêm. Cần kiểm tra mặt bằng, tình hình cạnh tranh và chi phí trước khi quyết định mở cửa hàng.')
st.sidebar.divider()
st.sidebar.caption('Nguồn dữ liệu: BHX (20/12/2026), HDX, WorldPop 2026 và © OpenStreetMap contributors.')
