# Kết quả tổng hợp — snapshot 20–22/12/2026

Các bảng số liệu được trích từ pipeline hiện tại, không chứa danh sách ID, địa chỉ hoặc tọa độ riêng lẻ của cửa hàng.

- `audit.json`, `data_flow.csv`, `numeric_profile.csv`, `raw_checkpoint_counts.csv`, `raster_raw_counts.csv`: EDA/luồng xử lý và thống kê.
- `osm_eda.json`, `osm_raw_tags.csv`: thống kê chất lượng raw OSM và đồ thị.
- `ward_summary.csv`, `unknown_routes.csv`: RQ1 và nhóm chưa xác định tuyến.
- `example_scenarios.csv`, `scenario_verification.csv`, `citywide_regression.csv`: RQ2 và kiểm chứng Dijkstra.
- `input_manifest.json`: kích thước, checksum và thông tin phiên bản của input tại lần phân tích (không phải dữ liệu gốc).
- Hình `eda_population.png`, `eda_network.png`: phân bố tổng hợp.

Nguồn và ghi nhận dữ liệu: xem [README chính](../README.md); © OpenStreetMap contributors; WorldPop, HDX. Bảng đầu ra chi tiết và hình phân bố tọa độ BHX giữ cục bộ.

- RQ2 mở rộng no_path: rq2_scope_population.csv, benchmark_results.csv, benchmark_summary.csv, benchmark_all_wards.csv, marginal_gain.csv. Mẫu số là dân số ghép được vào mạng đường.
- RQ1 TP.HCM: threshold_sensitivity.csv, snap_sensitivity.csv, ranking_stability.csv, threshold_ward_ranks.csv, distance_comparison.csv.
- data_dictionary.csv, analysis_pipeline.png: mô tả biến và quy trình.

Bảng benchmark_all_wards.csv tổng hợp 168 bài toán độc lập (mỗi địa giới có ngân sách K); không diễn giải tổng đó như kịch bản chỉ mở K cửa hàng cho toàn TP.HCM. Seed trong bảng benchmark là seed thực tế của từng phạm vi.
