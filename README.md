# bhx-geo-analysis

Phân tích khả năng tiếp cận và mô phỏng mở rộng mạng lưới cửa hàng Bách Hóa Xanh tại TP.HCM bằng dữ liệu dân số và khoảng cách theo mạng đường đi bộ.

Đồ án Phân tích dữ liệu • Snapshot 20–22/12/2026 • TP.HCM theo địa giới hiện hành (168 phường/xã/đặc khu).

## Câu hỏi nghiên cứu

- **RQ1 – Khả năng tiếp cận:** Khu vực nào tập trung nhiều người dân ước tính phải đi hơn 1 km theo mạng đường đến BHX gần nhất?
- **RQ2 – Đề xuất vị trí:** Trong địa giới người dùng chọn, nếu mô phỏng thêm 1–10 cửa hàng, những điểm trên mạng đường nào có thể giúp nhiều người dân trong khu vực nhất tiếp cận BHX trong phạm vi 1 km?

Dashboard gồm hai câu hỏi nghiên cứu và hai phần EDA (dữ liệu gốc, sau xử lý). EDA khảo sát kiểu dữ liệu, dữ liệu thiếu, trùng lặp, giá trị bất thường, phân bố, chất lượng ghép ranh và mạng đường. Cửa hàng và vùng độ phủ có màu riêng; bản đồ sử dụng nền đường phố. Không đánh đồng nhóm chưa xác định tuyến với nhóm ngoài 1 km.

## Kết quả chính

| Chỉ tiêu | Kết quả snapshot |
|---|---:|
| Bản ghi cửa hàng thu thập toàn quốc | 4.805 |
| Cửa hàng trong TP.HCM | 1.205 |
| Phường/xã/đặc khu | 168 |
| Dân số ước tính trong TP.HCM | 13.313.323 |
| Dân số có tuyến mô hình | 12.857.946 |
| Dân số có tuyến nhưng ngoài 1 km | 2.784.366 |
| Dân số chưa xác định tuyến | 455.376 |
| Điểm ứng viên | 19.083 |

Các số dân là trọng số WorldPop, không phải số người điều tra thực tế. Xem [báo cáo nghiên cứu](hcmc_accessibility/revised/REPORT_DRAFT.md) và [kết quả tổng hợp](results/README.md).

## Chạy trên máy đã có dữ liệu

Python 3.13 và g++ (C++17 cho bước tạo ma trận); có thể dùng một môi trường Python chung:
```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash run_project.sh dashboard
```
Mở http://localhost:8507. Có thể đổi cổng bằng `PORT=8508 bash run_project.sh dashboard`.

## Dữ liệu và tái lập

Repo public **không chứa danh sách tọa độ/địa chỉ cửa hàng BHX, checkpoint gốc, raster/PBF, graph hoặc dữ liệu trung gian chi tiết**. Dữ liệu cửa hàng thu từ giao diện công khai nhưng giấy phép tái phân phối chưa được xác minh. Nhóm giữ snapshot cục bộ. Vì vậy clone repo chưa đủ để chạy dashboard có dữ liệu; cần khôi phục các đầu vào đã lưu trên máy nhóm hoặc thu thập dữ liệu được phép sử dụng. Không tự động tải lại bản mới rồi gọi là snapshot cũ.

- `data/checkpoints/province_*.json`, `data/bhx_stores.csv`, `data/bhx_stores.geojson`, `data/crawl_audit.json`: dữ liệu thu thập bằng `crawl_bhx.py` và đối chiếu bằng `validate_bhx.py`. Crawler sử dụng giao diện công khai, không vượt qua chặn truy cập; thu thập mới sẽ là một snapshot khác.
- `data/external/vnm_admin_boundaries.geojson.zip`, `vnm_admin1.geojson`, `vnm_pop_2026_cn_100m.tif`: kiểm tra nguồn và hash trong [source_manifest.json](data/external/source_manifest.json).
- `data/external/vietnam-latest.osm.pbf`: khôi phục chính xác PBF đã lưu; xem [osm_source.json](data/external/osm_source.json). URL latest thay đổi theo thời gian.
- `hcmc_accessibility/revised/outputs/`: các file phục vụ dashboard được tạo lại từ pipeline. Nhóm giữ chúng cục bộ.

```bash
# Nếu bắt đầu từ snapshot dữ liệu gốc (có thể tốn nhiều thời gian/RAM):
bash run_project.sh rebuild
# Nếu đã có graph, khoảng cách mạng và ma trận ứng viên:
bash run_project.sh prepare
# Kiểm chứng snapshot hiện tại và mô hình:
bash run_project.sh verify
# Chạy giao diện:
bash run_project.sh dashboard
```

Script `scripts/download_external.py` xác minh SHA-256 dữ liệu công khai được ghim phiên bản; không ghi đè snapshot khác hash. Khi dùng BHX/PBF/ranh khác thời điểm, cần đánh giá lại toàn bộ pipeline và các giả định snapshot thay vì coi kết quả cũ là đúng.

## Cấu trúc

```text
crawl_bhx.py / validate_bhx.py   # Thu thập và kiểm tra BHX
data/external/                   # Manifest dữ liệu; snapshot local (gitignored)
scripts/                         # Chuẩn bị nguồn và spatial join
hcmc_accessibility/
  scripts/                       # Tạo graph, khoảng cách đường, ma trận ứng viên
  revised/                       # Phiên bản nghiên cứu duy nhất
    dashboard.py                 # Streamlit
    prepare.py / eda_osm.py      # EDA và xử lý
    model.py / verify.py         # Mô hình và kiểm chứng
    .streamlit/config.toml       # Giao diện trắng/đen
    REPORT_DRAFT.md              # Báo cáo
results/                         # Kết quả tổng hợp snapshot, không có tọa độ cửa hàng
run_project.sh
```

## Nguồn và giới hạn

- [BHX locator](https://www.bachhoaxanh.com/he-thong-sieu-thi): snapshot thu thập ngày 20/12/2026; 27/27 danh mục website, bộ đếm footer 4.799 khác tổng 4.805.
- [HDX](https://data.humdata.org/dataset/cod-ab-vnm): ranh hành chính, CC BY-IGO.
- [WorldPop](https://data.humdata.org/dataset/worldpop-population-counts-2015-2030-vnm): dân số mô hình 2026, R2025A, nominal 100 m, CC BY.
- © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL; PBF từ Geofabrik. Mạng đường là xấp xỉ đi bộ, không xác minh hạ tầng/điều kiện tiếp cận thực địa. Độ phủ 1 km là quãng đường mô hình gồm đoạn ghép điểm, không phải khoảng cách chim bay hoặc thời gian giao thông thực tế.

Không dự báo doanh số, khẳng định tính khả thi mặt bằng hay tối ưu toàn cục. Kết quả đề xuất là điểm đại diện để khảo sát. Báo cáo là bản thảo, hình EDA chi tiết được sinh khi chạy pipeline cục bộ.
