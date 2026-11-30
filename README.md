# IE313 – Tiếp cận dịch vụ thiết yếu trong 15 phút đi bộ tại TP.HCM

Đồ án môn **IE313 – Phân tích và Trực quan dữ liệu** (UIT), Nhóm 28.

Đề tài: phân tích và dự đoán khả năng đi bộ tới dịch vụ thiết yếu (y tế, giáo dục, không gian mở; chợ/siêu thị làm nhóm đối chứng) trong 15 phút tại TP.HCM, theo ranh giới 22 quận/huyện trước 01/07/2025. Đề cương hiện hành: [docs/de-cuong](docs/de-cuong) (bản v5).

## Cấu trúc thư mục

| Thư mục | Nội dung |
| :-- | :-- |
| `docs/de-cuong/` | Đề cương phân tích v5 |
| `docs/template/` | Template báo cáo của môn học |
| `notebooks/` | Notebook thu thập dữ liệu v5 (chạy trên Google Colab). Các bản v1–v4, dataset và báo cáo v4 đã xoá; xem lại qua lịch sử git (commit đầu tiên) |
| `data/osm-checks/` | Kiểm tra trạm y tế trên OSM (xuất từ Overpass Turbo) |
| `data/raw/qd3416_tram_y_te.csv` | Phụ lục 04 QĐ 3416: 38 TTYT khu vực, 168 trạm y tế, 296 điểm y tế kèm địa chỉ (toàn TP.HCM mới; 22 TTYT đầu, nhóm A I–XXII, là TP.HCM cũ). Tạo bằng `scripts/parse_qd3416.py` |
| `scripts/` | Script xử lý dữ liệu chạy local |
| `references/` | Tài liệu tham khảo (PDF không đưa lên repo, xem link bên dưới) |

## Nguồn dữ liệu

- OpenStreetMap qua Geofabrik: <https://download.geofabrik.de/asia/vietnam.html> (file `vietnam-latest.osm.pbf` tại thời điểm chạy notebook)
- WorldPop 2020, 100 m, constrained, UN-adjusted: <https://hub.worldpop.org/>
- GADM 4.1, ranh giới cấp quận/huyện: <https://gadm.org/>
- Quyết định 3416/QĐ-UBND TP.HCM (2025), danh sách trạm và điểm y tế: <https://luatvietnam.vn/y-te/quyet-dinh-3416-qd-ubnd-tp-hcm-2025-sap-xep-38-trung-tam-y-te-thanh-168-tram-y-te-422602-d2.html>

## Tài liệu tham khảo chính

- Bruno, M., Melo, H. P. M., Campanelli, B., Loreto, V. (2024). *A universal framework for inclusive 15-minute cities*. Nature Cities. arXiv: <https://arxiv.org/abs/2408.03794>
- *Compact 15-minute cities exhibit lower carbon intensity in urban transport*. arXiv: <https://arxiv.org/abs/2409.01817>
- Le, K. H. và cộng sự (2022). *Service quality and accessibility of healthcare facilities: digital healthcare potential in Ho Chi Minh City*. BMC Health Services Research. <https://doi.org/10.1186/s12913-022-08758-w>
- Hoang, A. T., Apparicio, P., Pham, T.-T.-H. (2019). *The Provision and Accessibility to Parks in Ho Chi Minh City*. Urban Science. <https://doi.org/10.3390/urbansci3010037>

## Thu thập dữ liệu v5 (Colab)

1. Tải `data/raw/tram_y_te_hcm_cu.csv` lên Drive: `MyDrive/IE313_15MinCity_Nhom28/`.
2. Mở `notebooks/IE313_CollectingData_v5.ipynb` trên Colab, Run all (lần đầu ~30–45 phút).
3. Kết quả nằm ở `MyDrive/IE313_15MinCity_Nhom28/v5/`: dataset 30 cột (csv, parquet), `Nhom28_POI_v5.csv`, `Nhom28_H3_Res9_v5.csv`, ranh giới geojson, nhật ký `logs/run_<thời điểm>.md`.

Danh sách trạm y tế: `scripts/parse_qd3416.py` (PDF → `qd3416_tram_y_te.csv`), `scripts/geocode_tram_y_te.py` (→ `tram_y_te_hcm_cu.csv`; toạ độ sửa tay trong `geocode_manual.csv`).

## Trạng thái

- [x] Thu thập dataset v4 (đã thay bằng v5; lỗi đã biết: Cần Giờ bị tách khỏi mạng đường, 137 ô trùng, các cột tuổi không dùng được)
- [x] Danh sách 102 trạm + 188 điểm y tế TP.HCM cũ từ QĐ 3416, đã geocode
- [ ] Chạy notebook thu thập v5 trên Colab (đã viết, chưa chạy với dữ liệu thật)
- [ ] Phân tích Q1–Q3
- [ ] Báo cáo cuối và slide
