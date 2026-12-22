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

Raw BHX lưu 10 trường từ từng bản ghi cửa hàng: storeId (định danh), storeLocation/storeAddress (văn bản), lat/lng (tọa độ float), provinceId/districtId/wardId (mã nguồn), isStoreVirtual (boolean), openHour (văn bản). Thêm province_website, observed_at, checkpoint_file từ ngữ cảnh checkpoint. CSV chuẩn hóa thay checkpoint_file bằng source_url. Dữ liệu thu thập hoàn thành 27/27 danh mục của website, ghi số báo cáo và thời điểm, lưu từng checkpoint, phục hồi sau gián đoạn. 12 trường chung của CSV và checkpoint khớp giá trị theo storeId, bao gồm tọa độ (sai số biểu diễn dưới 1e-10 độ). Chi tiết kiểu dữ liệu, số giá trị riêng, mẫu giá trị, null và rỗng theo trường ở outputs/field_profile.csv.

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

Raster: giữ nguyên 469.707 pixel dân số dương, 13.313.323 người ước tính; nodata không impute, 146 pixel 0 không tạo điểm nhu cầu. Diện tích ô tính theo geodesic; mật độ = dân số/diện tích km². Spatial join theo ranh cấp xã: toàn bộ 1.205 cửa hàng, 469.707 ô và 19.083 ứng viên đều khớp đúng một trong 168 đa giác, không điểm chưa gán hay đa gán. Không có geometry cấp xã TP.HCM invalid. Ranh hiển thị đơn giản hóa không dùng để join.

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

## 6. Câu hỏi 2 (RQ2): Đề xuất vị trí cửa hàng trong khu vực được chọn
Người dùng chọn cấp xã hiện hành (hoặc toàn thành phố) và K từ 1 đến 10. Chỉ xét ứng viên bên trong địa giới đã chọn, tối đa dân số cư trú bên trong địa giới đó chuyển từ quãng đường >1 km xuống ≤1 km. Không giới hạn tuyến hiện tại phải nằm trong địa giới hay BHX đích phải trong địa giới; toàn bộ 1.205 BHX trong thành phố vẫn là nguồn cung. Mẫu số cố định là phần dân số có tuyến của địa giới chọn. Phần unknown không tính là lợi ích mới.

Ứng viên là 19.083 nút đại diện trên đường (lưới 500 m, trong TP.HCM, cách BHX hiện hữu ít nhất 100 m). Ma trận thưa chứa các cặp từ ứng viên đến ô đã có tuyến ngoài 1 km và có thể được phủ trong 1 km. Greedy maximum coverage: mỗi bước chọn điểm có tổng trọng số chưa phủ lớn nhất, bỏ các ô vừa phủ khỏi các bước sau. Dừng nếu không còn lợi ích dương; không ép đủ K. Độ phủ trước = dân số có tuyến ≤1 km / dân số có tuyến; độ phủ sau = (dân số có tuyến ≤1 km + dân số mới được phủ)/cùng mẫu số. Greedy là xấp xỉ; đây không phải tối ưu doanh thu hay thẩm định mặt bằng.

| Khu vực chọn K=3 | Ứng viên | Dân số mới trong 1 km | Độ phủ trước | Độ phủ sau |
|---|---:|---:|---:|---:|
| Củ Chi | 244 | 16.277 | 46,58% | 60,40% |
| Lái Thiêu | 61 | 26.656 | 59,43% | 78,56% |
| Long Hải | 109 | 32.609 | 42,26% | 78,64% |

Kiểm chứng: chạy lại Dijkstra toàn đồ thị cho ba danh sách K=3 trên, đúng bằng số dân tính từ ma trận thưa, không có ô khác phân loại. Kiểm tra toàn bộ 168 lựa chọn K=3 bảo đảm không đề xuất điểm ngoài địa giới, không chọn trùng, không vượt dân số có tuyến; lựa chọn toàn TP.HCM khớp cấu hình 1km đã kiểm tra trước đó. Dữ liệu chưa đủ để đề xuất tại Côn Đảo/Thạnh An (không xác định tuyến trong mô hình), dashboard trả không xác định thay vì 0% độ phủ. Hiển thị các lựa chọn trên bản đồ đường phố và ranh giới, vị trí BHX, ô được phủ thêm; tải danh sách tọa độ và lợi ích.

## 7. Kết luận và giới hạn
Thay vì phân tích nhiều kịch bản khác nhau, dự án tập trung vào việc kiểm tra bốn nguồn raw, lý giải chất lượng dữ liệu và tạo bộ phân tích TP.HCM nhất quán. EDA nhận diện sai khác bộ đếm BHX, các cặp tọa độ gần nhau, thiếu tag tùy chọn OSM và nhóm thiếu tuyến; không tự loại các điểm thống kê bất thường khi hợp lệ. Hai ứng dụng chính là nhận diện khu vực đông dân ở xa BHX và mô phỏng thêm cửa hàng trong địa giới dự kiến. Các kết quả chỉ hỗ trợ khảo sát vì dân số là ước tính, đồ thị chưa xác minh thực địa, dữ liệu mặt bằng, sức chứa, đối thủ và hành vi mua chưa có. Cần xác minh các trường hợp gần trùng tọa độ và vị trí ngoài ranh trước khi dùng để quyết định mở cửa hàng thực tế.

## Nguồn
- BHX: https://www.bachhoaxanh.com/he-thong-sieu-thi (thu thập 20/12/2026).
- HDX: https://data.humdata.org/dataset/cod-ab-vnm (tải 20/12/2026, ZIP lưu cục bộ).
- WorldPop: https://hub.worldpop.org/geodata/listing?id=135, DOI 10.5258/SOTON/WP00839; phiên bản R2025A alpha.
- © OpenStreetMap contributors: https://www.openstreetmap.org/copyright ; https://download.geofabrik.de/asia/vietnam.html.
- TP.HCM 168 đơn vị hành chính cấp xã: https://hdnd.hochiminhcity.gov.vn/tin-tuc/tin-tong-hop/tp-hcm-de-xuat-thi-diem-mo-hinh-thanh-pho-trong-thanh-pho.
- G. Boeing (2017), OSMnx, DOI 10.1016/j.compenvurbsys.2017.05.004.
- Church & ReVelle (1974), The maximal covering location problem, DOI 10.1111/j.1435-5597.1974.tb00902.x.
