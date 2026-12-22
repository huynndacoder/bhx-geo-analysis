# Phiên bản hiện tại: EDA và khả năng tiếp cận BHX tại TP.HCM

Đây là phiên bản dashboard và báo cáo duy nhất. Xem [README chính](../../README.md) để biết cách cài, tái lập, phạm vi và nguồn dữ liệu.

- Raw: thống kê checkpoint, null/rỗng, giá trị bất thường BHX; raster; ranh; tag OSM.
- After: gán đúng phạm vi TP.HCM, giữ riêng dân số chưa xác định tuyến, kiểm tra phân bố và outlier (không tự động loại theo IQR).
- RQ1: dân số ngoài 1 km theo đường đi bộ theo 168 địa giới; `ward_summary.csv`.
- RQ2: chọn 1–10 điểm ứng viên trong địa giới người dùng chọn, tối đa dân số chưa được xác nhận phủ, gồm outside và no_path; `coverage_model.npz`, `model.py`. Tất cả BHX hiện hữu trong TP.HCM vẫn là nguồn cung. Greedy không bảo đảm tối ưu toàn cục.
- Benchmark: Greedy, Top-K và Random (100 lần); sensitivity: ngưỡng tiếp cận, ghép đường và khoảng cách chim bay trên cùng mẫu.
- Verify: kiểm tra toàn bộ 168 phạm vi K=3, tính lại Dijkstra độc lập cho 3 địa giới, đối chiếu toàn TP.HCM K=10.

Dashboard đặt RQ1 và RQ2 trước hai trang EDA. Báo cáo trình bày EDA trước phân tích. Dữ liệu chi tiết lưu cục bộ; xem kết quả tổng hợp tại [results](../../results/README.md).
