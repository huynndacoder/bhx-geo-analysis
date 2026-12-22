# PHÂN TÍCH KHẢ NĂNG TIẾP CẬN BÁCH HÓA XANH VÀ LỰA CHỌN KHU VỰC MỞ RỘNG TẠI TP.HCM
Bản thảo nội dung phiên bản 22/12/2026. Giữ mục tiêu báo cáo 5–10 trang phần chính theo mẫu giảng viên. Thông tin nhóm/MSSV/phân công và khai báo AI bổ sung theo thực tế. Kết quả raw và after được tách riêng; chưa xuất Word hoặc PDF.

## 1. Giới thiệu
Đề tài xây dựng bộ dữ liệu phân tích không gian về mạng lưới Bách Hóa Xanh tại TP.HCM sau sáp nhập từ dữ liệu cửa hàng tự thu thập, dữ liệu dân số, địa giới và đường giao thông. Quy trình bắt đầu bằng khám phá dữ liệu gốc, đánh giá chất lượng, lọc không gian, kết hợp dữ liệu và đánh giá dữ liệu sau xử lý. Chỉ sau khi kiểm tra chất lượng mới phân tích khả năng tiếp cận và mô phỏng mở rộng mạng lưới.

Nguồn BHX tự thu thập từ danh sách cửa hàng công khai ngày 20/12/2026; nguồn bổ trợ WorldPop, HDX và OpenStreetMap được ghi nhận với phiên bản, ngày và mã băm. Phương pháp mạng đường và chọn vị trí phủ tối đa tham khảo Boeing (2017) và Church & ReVelle (1974). Không đặt vấn đề cải tiến thuật toán học máy hoặc dự báo doanh số. Trợ giúp AI dùng trong hỗ trợ viết mã, kiểm tra và soạn bản thảo; nhóm cần xác nhận đóng góp và khai báo theo mẫu.

## 2. Dữ liệu raw và quá trình thu thập
| Nguồn | Dữ liệu gốc | Đơn vị quan sát/phạm vi |
|---|---|---|
| BHX | 27 checkpoint JSON, 4.805 bản ghi, snapshot 20/12/2026 | Điểm cửa hàng, toàn quốc |
| WorldPop | GeoTIFF 2026 R2025A v1, 100 m danh định, EPSG:4326; 17.977 × 8.791 pixel | Dân số ước tính trên pixel |
| HDX | ZIP GeoJSON admin1/admin2, cập nhật 18/12/2026 | Đa giác hành chính, admin2 3.319 đối tượng |
| OSM/Geofabrik | PBF Việt Nam (335.981.928 byte) | Các đối tượng OSM và quan hệ mạng |

Raw BHX lưu 10 trường từ từng bản ghi cửa hàng: storeId (định danh), storeLocation/storeAddress (văn bản), lat/lng (tọa độ float), provinceId/districtId/wardId (mã nguồn), isStoreVirtual (boolean), openHour (văn bản). Thêm province_website, observed_at, checkpoint_file từ ngữ cảnh checkpoint. CSV chuẩn hóa thay checkpoint_file bằng source_url. Dữ liệu thu thập hoàn thành 27/27 danh mục của website, ghi số báo cáo và thời điểm, lưu từng checkpoint, phục hồi sau gián đoạn. 12 trường chung của CSV và checkpoint khớp giá trị theo storeId, bao gồm tọa độ (sai số biểu diễn dưới 1e-10 độ). Chi tiết kiểu dữ liệu, số giá trị riêng, mẫu giá trị, null và rỗng theo trường ở outputs/field_profile.csv. EDA raw sử dụng toàn bộ snapshot; hai câu hỏi nghiên cứu, mô phỏng và demo chỉ xét TP.HCM.

### 2.1. Mô tả các biến chính
| Tên biến | Kiểu | Phạm vi | Ý nghĩa |
|---|---|---|---|
| storeId | Int | 4.805 ID duy nhất | Mã cửa hàng |
| storeAddress, storeLocation | String | Văn bản | Địa chỉ và tên |
| lat / lng | Float | 8,60–21,91 / 104,48–109,38 | Tọa độ BHX toàn quốc (độ) |
| openHour | String | 12 giá trị riêng | Giờ mở cửa |
| isStoreVirtual | Bool | False trong snapshot | Trạng thái cửa hàng ảo |
| population (WorldPop) | Float | 0–706,55 người/ô hợp lệ TP.HCM | Dân số ước tính; nodata khác 0 |
| adm2_pcode (HDX) | String | 168 mã TP.HCM | Khóa địa giới |
| geometry (HDX) | Polygon/MultiPolygon | Ranh hành chính | Ghép tọa độ theo không gian |
| highway, foot, access, sidewalk (OSM) | Tag | Có thể thiếu tùy trường | Loại đường và quy tắc tiếp cận |
| snap_m | Float | ≥ 0 m hoặc null | Đoạn nối từ điểm vào đường |
| network_city150_m | Float | ≥ 0 m hoặc null | Khoảng cách mạng tới BHX hiện hữu trong TP.HCM |
| status | Category | routed, no_path, no_snap | Trạng thái định tuyến |
| access_group | Category | covered, outside, unknown | Nhóm RQ1 |
| new_outside / new_no_path | Float | ≥ 0 người | Dân số được phục vụ thêm từ từng nhóm |

Bảng chi tiết từng trường được sinh tự động trong `results/data_dictionary.csv`.

![Quy trình phân tích](../../results/analysis_pipeline.png)

## 3. EDA raw — mô tả trước mọi mục tiêu phân tích
### 3.1 BHX: tổng quan, missing, bất thường
| Kiểm tra raw | Kết quả |
|---|---:|
| Bản ghi / ID duy nhất | 4.805 / 4.805 |
| Số trường raw trích xuất (gồm metadata) | 13 |
| Ô null / chuỗi rỗng | 0 / 0 |
| ID trùng / cặp tọa độ trùng | 0 / 0 |
| Tọa độ không hợp lệ / ngoài bbox Việt Nam gần đúng | 0 / 0 |
| Điểm ảo | 0 |
| Tổng checkpoint / bộ đếm footer | 4.805 / 4.799 |

Raw có độ phân bố địa lý không đồng đều. Vĩ độ [8,6002104; 21,9076647], kinh độ [104,484775; 109,383842]; 417 giá trị kinh độ nằm ngoài ngưỡng IQR 1,5 nhưng không phải tọa độ lỗi. Địa lý theo tỉnh có cụm, nên không xóa theo IQR. provinceId và districtId đều có 27 giá trị duy nhất, vì vậy không diễn giải districtId là mã quận. Có 12 chuỗi giờ mở cửa khác nhau (thống kê categorical trong dashboard). Bộ đếm footer lệch 6 với tổng hoàn thành của các checkpoint; giữ số ID độc nhất và ghi rõ không xác nhận đầy đủ tuyệt đối.

Biểu đồ raw theo checkpoint và tọa độ: `figures/eda_raw_stores.png` (sinh cục bộ khi chạy prepare.py).

### 3.2 Dân số raw
Cắt cửa sổ bao quanh TP.HCM trên raster gốc 5.159.704 pixel. Dùng tâm pixel để phân biệt trong/ngoài ranh. Có 803.359 pixel trong ranh, 4.356.345 pixel ngoài phạm vi; trong ranh có 333.506 nodata (-99999), 146 pixel 0 dân, 469.707 dương, không có giá trị âm khác nodata. Nodata khác 0 và phần lớn ranh có diện tích nước/không có trọng số raster; không suy ra không có người từ nodata.

| Phân phối pixel hợp lệ trong ranh | Giá trị (người/pixel) |
|---|---:|
| Số pixel hợp lệ (gồm 0) | 469.853 |
| Trung bình | 28,34 |
| Trung vị | 2,52 |
| Q3 | 16,63 |
| P95 | 162,80 |
| Max | 706,55 |
| IQR flag | 76.614 pixel |

Phân phối lệch phải rất mạnh do khác nhau về mức đô thị hóa; không xóa các pixel đông dân. Dùng log10(population+1) để hiển thị, không biến đổi trọng số trong tính toán. WorldPop là ước tính mô hình R2025A alpha, không phải điều tra hộ chính xác.

### 3.3 HDX và OSM raw
Admin2 quốc gia có 3.319 mã riêng, tên không duy nhất toàn quốc, tên phụ và adm2_type toàn null; valid_from thiếu 2 dòng (toàn bộ layer). Các trường không cần cho spatial join không được impute. Chọn theo adm1_pcode VNM.032. Ranh giới hiện hành TP.HCM gồm 168 đơn vị cấp xã; không sử dụng quận cũ.

OSM PBF có 4.826.819 way, trong đó 3.172.992 có highway tag; không có highway way dưới hai tham chiếu nút. Trong highway way, 3.162.872 thiếu tag foot, 3.152.561 thiếu access, 3.159.162 thiếu sidewalk. Tag tùy chọn vắng không tự suy ra đường cấm hoặc có vỉa hè. Phân bố highway/foot/access/sidewalk được xuất theo từng giá trị trong osm_raw_tags.csv. Đây là raw quốc gia, khác phạm vi graph TP.HCM có vùng đệm, không dùng số way quốc gia và số cạnh thành phố để tính tỷ lệ loại đường.

## 4. Xử lý dữ liệu và EDA after
### 4.1 Quy trình và lý do
Chuẩn hóa bản ghi BHX, kiểm tra khóa, tọa độ, và so với checkpoint. Point-in-polygon theo HDX (EPSG:4326) giữ 1.205 điểm trong TP.HCM, 3.600 điểm ngoài phạm vi không được đưa vào phân tích. Nhãn website có 1.206: cửa hàng 9952 tại địa chỉ ghi xã Trừ Văn Thố có tọa độ ngoài đa giác TP.HCM; chưa xác minh vị trí, loại theo quy tắc geometry và giữ trong bảng rà xét. Hai cặp BHX 2115/36695 cách khoảng 4,35 m và 36205/36412 cách 0,93 m, ID/địa chỉ khác; không tự gộp khi chưa xác minh.

Raster: giữ nguyên 469.707 pixel dân số dương, 13.313.323 người ước tính; nodata không impute, 146 pixel 0 không tạo điểm nhu cầu. Diện tích ô tính theo geodesic; mật độ = dân số/diện tích km². Spatial join theo ranh cấp xã: toàn bộ 1.205 cửa hàng, 469.707 ô và 19.347 ứng viên đều khớp đúng một trong 168 đa giác, không điểm chưa gán hay đa gán. Không có geometry cấp xã TP.HCM invalid. Ranh hiển thị đơn giản hóa không dùng để join.

### 4.2 EDA after — đối chiếu raw/clean
| Đối tượng | Raw | After |
|---|---:|---:|
| BHX bản ghi | 4.805 | 1.205 trong TP.HCM |
| BHX null/ID trùng/tọa độ trùng | 0/0/0 | 0/0/0 đối với trường nguồn |
| Raster hợp lệ trong ranh | 469.853 | 469.707 dương |
| Dân số dương IQR flag | 76.573 | 76.573 (giữ nguyên) |
| Ranh admin2 | 3.319 | 168 |

![Phân phối dân số raw/after](../../results/eda_population.png)

Phân phối dân số sau loại 0: trung bình 28,34 người/ô, trung vị 2,52, max 706,55; điểm cao không bị xóa. Mật độ ô tối đa 84.098 người/km² là giá trị mô hình ở ô nhỏ chứ không phải điều tra cấp hộ; giữ trong top20 rà soát. Phân phối mật độ dân số và mật độ cửa hàng cấp xã có tương quan thứ hạng Spearman khoảng 0,954; mang tính mô tả, có chung mẫu số diện tích, không kết luận nhân quả hay dự báo.

### 4.3 EDA after — mạng đi bộ và missing do định tuyến
Đồ thị OSM giữ các loại đường phù hợp đi bộ, lọc quyền truy cập rõ ràng, loại motorway, phà và một số trunk không có thông tin đi bộ. Có 531.134 way được chấp nhận trong hình chữ nhật có vùng đệm; sau deduplicate cạnh, đồ thị có 3.170.411 nút, 3.303.679 cạnh vô hướng, 8.068 thành phần. Không cạnh không dương, không cạnh không hữu hạn, không self-loop, không bất đối xứng; chiều dài cạnh trung vị 16,02 m, P99 213,86 m, max 3.538,79 m. Cạnh dài được giữ nếu topology hợp lệ; chưa xác minh từng đoạn.

Ghép tọa độ cửa hàng và tâm ô vào đoạn đường gần nhất, ngưỡng 150 m. Khoảng cách ghép BHX trung vị 8,30 m, P99 40,11 m, max 101,25 m. Dijkstra đa nguồn tính khoảng cách đến BHX gần nhất, xét thêm đoạn nối ước tính. Có 387.118 ô với 12.857.946 người xác định tuyến (96,58% dân số ước tính). 70.078 ô, 74.995 người không ghép được trong ngưỡng; 12.511 ô, 380.381 người ghép được nhưng không có lộ trình đến BHX theo đồ thị. Giữ cả 82.589 ô chưa xác định; network distance null là trạng thái mô hình, không điền 0/vô hạn hoặc loại khỏi tổng dân số. Khoảng cách trên các ô có tuyến lệch phải (trung vị không trọng số 2.207 m, P99 12.729 m, max 42.018 m), phản ánh nhiều ô thưa người ở xa. Lưu các ô tuyến dài để rà soát, không xóa vì IQR.

![EDA mạng đường](../../results/eda_network.png)

## 5. Câu hỏi 1 (RQ1): Khả năng tiếp cận BHX
Chỉ sử dụng ngưỡng cố định 1.000 m đi bộ mô hình (tương đương 15 phút nếu giả định 4 km/h). Không đo ETA thời gian thực. Mỗi ô có một trong ba trạng thái: trong 1 km, ngoài 1 km xác định, chưa xác định tuyến. Tổng hợp theo địa giới cấp xã, trọng số là số người ước tính, không nhân mật độ lần nữa.

Toàn TP.HCM ước tính 10.073.580 người có tuyến trong 1 km, 2.784.366 người có tuyến ngoài 1 km, 455.376 người chưa xác định. Tỷ lệ độ phủ trong tập có tuyến 78,35%; trên toàn dân số, phần xác nhận trong ngưỡng 75,67%. Xếp hạng chính theo số dân ngoài ngưỡng, kèm tổng dân số, số cửa hàng, tỷ lệ chưa xác định và tỷ lệ ngoài ngưỡng trong tập có tuyến. Không suy từ số cửa hàng trong phường đơn thuần, vì cửa hàng phường bên cạnh cũng phục vụ được người dân.

| Đơn vị cấp xã | Dân số ước tính | BHX | Dân số ngoài 1 km | Dân số chưa xác định | Độ phủ có tuyến |
|---|---:|---:|---:|---:|---:|
| Củ Chi | 121.068 | 10 | 62.953 | 3.212 | 46,58% |
| Lái Thiêu | 149.189 | 7 | 56.524 | 9.858 | 59,43% |
| Long Hải | 89.730 | 4 | 51.755 | 88 | 42,26% |
| Tân Khánh | 138.043 | 12 | 49.652 | 945 | 63,78% |
| Tân An Hội | 80.947 | 6 | 49.260 | 1.366 | 38,10% |

Thạnh An và Côn Đảo không xác định được tuyến đến BHX trong mô hình; không đánh đồng với ngoài 1km hay xếp như vùng có dữ liệu đầy đủ. Bản đồ choropleth cấp xã có thang màu dân số ngoài ngưỡng, cửa hàng màu riêng, tooltip thông tin và lớp chưa xác định. Bảng đầy đủ trong ward_summary.csv.

### 5.1. Phân tích độ nhạy
Giữ ngưỡng ghép đường 150 m, độ phủ trong nhóm có tuyến ở ngưỡng 750/1.000/1.250 m lần lượt là 67,41%/78,35%/84,16%. Tương quan thứ hạng Spearman trên 166 địa giới có tuyến so với 1 km lần lượt là 0,933 và 0,960 ở hai ngưỡng thay thế; số địa giới chung trong Top 10 là 7 và 6. Kết quả ưu tiên phụ thuộc ngưỡng giả định, dù có độ tương quan cao.

| Ngưỡng ghép đường | Dân số chưa xác định | Độ phủ có tuyến | Độ phủ xác nhận/tổng dân số |
|---|---:|---:|---:|
| 50 m | 1.079.371 | 80,75% | 74,21% |
| 150 m | 455.376 | 78,35% | 75,67% |
| 300 m | 406.626 | 78,06% | 75,68% |

Trên cùng tập dân số có tuyến ở cả ba ngưỡng, độ phủ tương ứng là 80,75%, 80,79% và 80,79%. Ngưỡng 150 m làm giảm đáng kể nhóm chưa xác định so với 50 m, trong khi mở rộng đến 300 m chỉ cải thiện nhẹ độ phủ xác nhận toàn TP.HCM. Đây là lựa chọn thực nghiệm, không phải ngưỡng đi bộ chuẩn. Với cùng nhóm có tuyến ở cấu hình chính, khoảng cách Haversine cho 11.248.480 người trong 1 km, còn mạng đường cho 10.073.580, chênh khoảng 1,175 triệu người. Vì vậy khoảng cách chim bay có thể đánh giá cao khả năng tiếp cận.

## 6. Câu hỏi 2 (RQ2): Đề xuất vị trí cửa hàng trong TP.HCM
Người dùng chọn một trong 168 địa giới hoặc toàn TP.HCM và K từ 1 đến 10. Ứng viên và dân số hưởng lợi đều nằm trong địa giới đã chọn; toàn bộ BHX hiện hữu trong TP.HCM vẫn là nguồn cung. RQ1 giữ nguyên ba nhóm hiện trạng. RQ2 xem xét thêm nhóm no_path (380.381 người) đã ghép được vào đồ thị nhưng chưa tìm thấy tuyến tới cửa hàng hiện hữu. Nhóm no_snap (74.995 người) không được tính lợi ích. Đây là mô phỏng có điều kiện trên đồ thị, không khẳng định nhóm no_path thực tế không có dịch vụ.

Tập ứng viên gồm 19.347 nút đường đại diện theo lưới 500 m, cách BHX hiện hữu ít nhất 100 m. Ma trận thưa gồm 1.197.210 cặp ứng viên–ô dân số chưa được xác nhận phủ trong 1 km. Greedy chọn tuần tự điểm có dân số chưa phủ lớn nhất, dừng khi không còn lợi ích dương. Mẫu số RQ2 cố định là dân số đã ghép đường (routed + no_path), tổng cộng 13.238.328 người. Độ phủ trước mô phỏng là 76,09%; độ phủ sau = (dân số hiện trạng trong ngưỡng + dân số được phủ thêm)/mẫu số. Mẫu số khác RQ1, không so tỷ lệ trực tiếp.

| Khu vực | K | Dân số mới | Gồm no_path | Độ phủ trước | Độ phủ sau |
|---|---:|---:|---:|---:|---:|
| Củ Chi | 3 | 16.277 | 0 | 45,42% | 58,88% |
| Lái Thiêu | 3 | 26.656 | 0 | 55,50% | 73,37% |
| Long Hải | 3 | 32.609 | 0 | 42,25% | 78,62% |
| Hiệp Bình | 3 | 18.704 | 7.369 | 65,70% | 75,18% |
| Côn Đảo | 3 | 5.848 | 5.848 | 0% | 65,68% |
| Thạnh An | 3 | 1.548 | 1.548 | 0% | 99,78% |
| Toàn TP.HCM | 10 | 138.977 | 0 | 76,09% | 77,14% |

Các tỷ lệ 0% tại hai địa giới biệt lập là độ phủ xác nhận trong mô hình trên tập ghép đường, không phải kết luận thực địa. Kiểm chứng 7 kịch bản bằng Dijkstra độc lập, không có ô sai phân loại; 168 địa giới × 10 ngân sách đều đạt kiểm tra tính hợp lệ và đơn điệu. Tập ứng viên mở rộng không làm đổi mục tiêu tối đa hóa tổng dân số: ở K=10 toàn thành phố, Greedy vẫn ưu tiên những điểm có lợi ích lớn nhất thuộc nhóm có tuyến ngoài ngưỡng.

### 6.1. So sánh phương pháp
Ba cách dùng chung ma trận và ngân sách tối đa K: Random lấy mẫu không hoàn lại (100 lần, seed gốc 20261222 cho toàn thành phố, cộng chỉ số địa giới + 1 cho từng địa giới), Top-K xếp theo lợi ích riêng của mỗi điểm, Greedy cập nhật lợi ích chưa phủ. Tất cả tính dân số hợp duy nhất, không cộng trùng. Thời gian đo cho cả đường cong K=1–10 trên ma trận đã chuẩn bị, trung bình mỗi lượt đối với Random. Tổng lợi ích của 168 bài toán cấp xã ứng với 168 ngân sách riêng biệt, khác kịch bản ngân sách chung toàn TP.HCM.

| Khu vực | K | Random (TB) | Top-K | Greedy |
|---|---:|---:|---:|---:|
| Toàn TP.HCM | 10 | 5.938 | 65.245 | 138.977 |
| Củ Chi | 3 | 3.195 | 8.540 | 16.277 |
| Lái Thiêu | 3 | 9.829 | 26.231 | 26.656 |
| Long Hải | 3 | 7.518 | 25.145 | 32.609 |
| Hiệp Bình | 3 | 4.215 | 18.704 | 18.704 |
| Côn Đảo | 3 | 1.844 | 4.989 | 5.848 |
| Thạnh An | 3 | 938 | 1.282 | 1.548 |

Trong kịch bản toàn thành phố K=10, Greedy tăng 113,01% so với Top-K. Với K=3 ở 168 địa giới, Greedy thắng 123, hòa 45 và thua 0 trường hợp so với Top-K. Kết quả không đảm bảo Greedy tối ưu toàn cục; bảng đầy đủ gồm cả trường hợp hòa và độ lệch chuẩn Random được lưu trong results. Dashboard trình bày đường cong lợi ích tích lũy và lợi ích biên để đánh giá việc mở thêm cửa hàng.

## 7. Kết luận và giới hạn
Đề tài tích hợp dữ liệu tự thu thập và nguồn bổ trợ để phân tích khả năng tiếp cận BHX tại TP.HCM. Khoảng 2,78 triệu người có tuyến nhưng ngoài ngưỡng 1 km, 455 nghìn người chưa xác định tuyến. Mô phỏng mở rộng tính thêm nhóm no_path, giúp xem xét các khu vực như Côn Đảo và Thạnh An. So sánh Greedy với Top-K cho thấy lợi ích của việc tránh chồng lấn vùng phủ. Kết quả còn phụ thuộc ngưỡng ghép đường, ngưỡng tiếp cận và chất lượng dữ liệu. Dân số là ước tính, chưa xác minh thực địa, mặt bằng, sức chứa, đối thủ hay hành vi mua; chỉ dùng để khoanh vùng khảo sát.

## Nguồn
- BHX: https://www.bachhoaxanh.com/he-thong-sieu-thi (thu thập 20/12/2026).
- HDX: https://data.humdata.org/dataset/cod-ab-vnm (tải 20/12/2026, ZIP lưu cục bộ).
- WorldPop: https://hub.worldpop.org/geodata/listing?id=135, DOI 10.5258/SOTON/WP00839; phiên bản R2025A alpha.
- © OpenStreetMap contributors: https://www.openstreetmap.org/copyright ; https://download.geofabrik.de/asia/vietnam.html.
- TP.HCM 168 đơn vị hành chính cấp xã: https://hdnd.hochiminhcity.gov.vn/tin-tuc/tin-tong-hop/tp-hcm-de-xuat-thi-diem-mo-hinh-thanh-pho-trong-thanh-pho.
- G. Boeing (2017), OSMnx, DOI 10.1016/j.compenvurbsys.2017.05.004.
- Church & ReVelle (1974), The maximal covering location problem, DOI 10.1111/j.1435-5597.1974.tb00902.x.
