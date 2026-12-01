# Đề cương phân tích – Tiếp cận dịch vụ thiết yếu trong 15 phút tại TP.HCM

**Phạm vi:** ranh giới 22 quận/huyện TP.HCM trước 01/07/2025; đơn vị phân tích là ô lưới WorldPop (~92 m), gộp lên H3 mức 9 để vẽ bản đồ; 3 dịch vụ lõi (y tế, giáo dục, không gian mở) + 1 nhóm đối chứng (chợ/siêu thị); 4 vành đai đô thị; tốc độ đi bộ 75 m/phút.

## 1. Tên đề tài và thông điệp

- **Tên đề tài** (theo mục "Hướng dẫn đặt tên" của Template: động từ + cơ sở + chủ đề):
  PHÂN TÍCH VÀ DỰ ĐOÁN KHẢ NĂNG TIẾP CẬN DỊCH VỤ THIẾT YẾU TRONG 15 PHÚT ĐI BỘ TẠI TP.HCM (RANH GIỚI TRƯỚC 01/07/2025)
- **Thông điệp định hướng (chưa phải kết quả):** khả năng đi bộ tới dịch vụ trong 15 phút có thể giảm mạnh từ lõi ra ngoại thành; thời gian đi bộ phụ thuộc chủ yếu vào khoảng cách chim bay tới điểm gần nhất, phần còn lại do mạng đường; câu hỏi là mô hình học máy có ước lượng tốt hơn hồi quy truyền thống hay không, nhất là khi dự đoán cho khu vực chưa từng thấy.

## 2. Dữ liệu

### 2.1. Nguồn

| Nguồn | Dùng cho |
| :-- | :-- |
| OpenStreetMap (Geofabrik, bản tải tại thời điểm chạy notebook; mốc dữ liệu ghi trong nhật ký) | Mạng đường đi bộ, POI 4 nhóm dịch vụ, các biến hình thái đô thị |
| Quyết định 3416/QĐ-UBND TP.HCM (2025), Phụ lục 04 | 290 trạm/điểm y tế trong 22 quận/huyện cũ, geocode từ địa chỉ |
| WorldPop 2020 Constrained UN-adjusted, 100 m | Dân số mỗi ô |
| GADM 4.1 cấp 2 | Ranh giới 22 quận/huyện |

### 2.2. Quy trình thu thập và kiểm soát chất lượng

1. **Mạng đường:** dùng toàn bộ đồ thị đi bộ OSM (kể cả các thành phần không nối với đất liền như Cần Giờ), Dijkstra đa nguồn từ tất cả POI cùng loại. Ô không tới được POI nào nhận T = ∞.
2. **Ô dân số:** mỗi toạ độ một ô (`drop_duplicates(subset=['lon','lat'])` sau `sjoin`, có `assert`).
3. **POI:**
   - Y tế: 290 trạm/điểm y tế chính thức (QĐ 3416) + bệnh viện, phòng khám đa khoa và phòng mạch OSM (bỏ phòng khám chuyên khoa: mắt, sản, da liễu, xét nghiệm, đông y, … theo tên và tag `healthcare:speciality`); gộp các điểm cách nhau < 50 m, ưu tiên điểm chính thức.
   - Giáo dục: trường học OSM, lọc bỏ trung tâm ngoại ngữ, đại học theo tên.
   - Không gian mở: công viên ≥ 1.000 m², biểu diễn bằng các điểm trên đường biên, mỗi 50 m một điểm.
   - Đối chứng: chợ, siêu thị.
4. **Gắn vào mạng:** ô và POI cùng ngưỡng snap 500 m; d_net không nhỏ hơn d_euc.
5. **Định dạng** (Bài 2): tên quận có dấu cách ("Bình Chánh", "Quận 1"); kiểm tra tổng diện tích 22 quận/huyện ≈ 2.095 km².
6. **Nhật ký:** mỗi lần chạy ghi một file `logs/run_<thời điểm>.md` (mốc dữ liệu OSM, số POI, số ô, độ phủ).

### 2.3. Các cột của bộ dữ liệu (31 cột)

| Nhóm | Cột | Cách tính |
| :-- | :-- | :-- |
| Định danh, vị trí | `cell_id`, `lon`, `lat`, `district_name`, `urban_ring`, `h3_res9`, `dist_CBD_km` | Toạ độ tâm ô; quận và vành đai theo ranh giới GADM; khoảng cách chim bay tới trung tâm |
| Dân số | `population`, `pop_density_km2` | WorldPop; `population / diện tích ô` |
| Mạng đường | `snap_dist_m` | Khoảng cách từ ô tới nút mạng gần nhất |
| Hình thái đô thị | `road_density_km_km2` | Tổng chiều dài đường trong bán kính 500 m / diện tích |
| | `intersection_density_km2` | Số nút bậc ≥ 3 trong bán kính 500 m / diện tích |
| | `deadend_ratio` | Số nút bậc 1 / (số nút bậc 1 + số nút bậc ≥ 3) trong bán kính 500 m |
| Tiếp cận (4 nhóm dịch vụ) | `d_euc_{cat}_m`, `d_net_{cat}_m`, `T_{cat}_min` | Khoảng cách chim bay, khoảng cách theo mạng tới POI gần nhất; T = d_net / 75 |
| | `T_hospital_only_min` | T tới bệnh viện (phân tích độ nhạy) |
| | `T_health_station_only_min` | T tới trạm/điểm y tế chính thức QĐ 3416 (phân tích độ nhạy) |
| | `is_service_desert` | T > 20 phút ở ít nhất 2/3 dịch vụ lõi |
| Mật độ dịch vụ | `n_poi_1km_{healthcare, education, greenspace}` | Số POI trong bán kính 1 km |

`{cat}` ∈ {`healthcare`, `education`, `greenspace`, `food_control`}.

### 2.4. Sắp xếp dữ liệu (Bài 2) – ghi thành một mục trong báo cáo

| Bước (Bài 2) | Áp dụng |
| :-- | :-- |
| Giá trị khuyết | T = ∞ khi ô xa mạng hoặc không tới được POI; `deadend_ratio` = NaN khi bán kính 500 m không có nút bậc 1 hay bậc ≥ 3. Trong Q1 giữ ô T = ∞ ở mẫu số tỷ lệ phủ; trong Q3 loại khỏi tập huấn luyện và báo cáo % dân số bị loại. Chạy ngày 01/12/2026: 147 ô thiếu `deadend_ratio`; trong file H3 có 52–60 ô lục giác thiếu `T_*_pw_min` vì mọi ô con đều T = ∞, coi là không tiếp cận được |
| Định dạng | Tên quận, kiểu dữ liệu (`astype`) |
| Chuẩn hóa | `StandardScaler` (z-score) trước hồi quy đa biến, đa thức, Ridge |
| Số → phân loại | `pd.cut` T thành 0–5, 5–10, 10–15, 15–20, > 20 phút |
| Phân loại → số | One-hot `urban_ring` (`pd.get_dummies`, `drop_first=True`) |
| Ngoại lệ | Boxplot / IQR cho T; Q3 giới hạn T ≤ 60 phút (vùng có ý nghĩa quanh ngưỡng 15 phút), báo cáo số ô bị cắt |

## 3. Ba câu hỏi nghiên cứu

### Q1 – Hiện trạng: bao nhiêu dân đi bộ tới được dịch vụ trong 15 phút, và khác nhau thế nào giữa các vành đai?

- **Thước đo:** tỷ lệ dân số có T ≤ 10, 15, 20 phút (có trọng số dân số); trung bình, trung vị, IQR, CV, skewness, kurtosis của T theo vành đai (Bài 5 – thống kê mô tả); tỷ lệ dân số trong vùng trũng dịch vụ (T > 20 phút ở ít nhất 2/3 dịch vụ lõi).
- **Kiểm định:** ANOVA một chiều (`scipy.stats.f_oneway`) cho T giữa 4 vành đai. Với ~90.000 ô, p-value gần như luôn rất nhỏ, nên báo cáo thêm độ lớn hiệu ứng η² = SS_between / SS_total.
- **Kiểm tra chéo:** so vùng trũng của 3 dịch vụ lõi với vùng T > 20 phút của nhóm đối chứng (chợ/siêu thị). Nếu trùng nhiều thì ghi rõ khả năng là OSM vẽ thiếu ở vùng ven.
- **Hình:**
  - Hình 2: bản đồ H3 mức 9, small multiples 2 × 2 cho 4 nhóm dịch vụ, 5 lớp màu theo `pd.cut` (Bài 3 – bản đồ).
  - Hình 3: cột chồng 100% tỷ lệ dân số theo lớp thời gian, mỗi vành đai một cột (Bài 4 – bar chart), kèm boxplot T theo vành đai (Bài 4 – box plot).
- **Tiêu chí kết luận:** nếu η² của vành đai ≥ 0,14 (mức "lớn" theo quy ước thông dụng) ở cả 3 dịch vụ lõi thì kết luận "khác biệt giữa các vành đai là lớn"; nếu < 0,06 thì kết luận khác biệt chủ yếu nằm trong từng vành đai.

### Q2 – Những yếu tố nào liên quan đến thời gian đi bộ tới dịch vụ?

- **Biến mục tiêu:** `T_{cat}_min` của 3 dịch vụ lõi.
- **Biến số ứng viên:** `d_euc_{cat}`, `snap_dist_m`, `dist_CBD_km`, `pop_density_km2`, `road_density_km_km2`, `intersection_density_km2`, `deadend_ratio`, `n_poi_1km_{cat}`.
- **Biến phân loại ứng viên:** `urban_ring`, `district_name`.
- **Phân tích (Bài 5):**
  - Tương quan Pearson + p-value giữa T và từng biến số; bản đồ nhiệt tương quan (gồm cả tương quan giữa các biến độc lập để phát hiện đa cộng tuyến).
  - Scatter / `regplot` T theo `d_euc`, tô màu theo vành đai: thấy được phần "đường đi vòng" (độ dốc lớn hơn 1/75).
  - `groupby` + `pivot` trung vị T theo vành đai × dịch vụ, vẽ heatmap.
  - ANOVA cho `urban_ring` và `district_name`.
- **Quy tắc chọn biến cho Q3 (đúng hướng dẫn Bài 5):** biến số có |r| ≥ 0,3; biến phân loại có p-value ANOVA < 0,05. Nếu hai biến độc lập có |r| ≥ 0,8 với nhau thì giữ một biến, hoặc giữ cả hai và dùng Ridge ở Q3.
- **Hình:**
  - Hình 4: heatmap tương quan + 2–3 `regplot` của các biến mạnh nhất.
- **Kết quả đầu ra:** danh sách biến cho Q3 (Bảng 2).

### Q3 – Dự đoán thời gian đi bộ: hồi quy truyền thống hay học máy?

- **Câu hỏi:** dùng các biến chọn ở Q2, mô hình học máy có dự đoán thời gian đi bộ tới dịch vụ tốt hơn các mô hình hồi quy truyền thống không, và có còn tốt hơn khi dự đoán cho một quận chưa có trong dữ liệu huấn luyện không?
- **Vì sao câu hỏi có ý nghĩa:** tính T theo mạng đường cần dựng đồ thị và chạy Dijkstra; nhiều nghiên cứu "đô thị 15 phút" thay bằng khoảng cách chim bay (vòng tròn bán kính 1.125 m). Mô hình cho biết cách ước lượng nhanh nào đủ tốt và yếu tố nào làm đường đi dài hơn.
- **Mẫu:** ô có T hữu hạn và T ≤ 60 phút; làm chính cho y tế, lặp cùng quy trình cho giáo dục và không gian mở, kết quả đưa vào bảng.
- **Các mô hình (Bài 6–7):**

| Mã | Mô hình | Vai trò |
| :-- | :-- | :-- |
| M0 | Hồi quy tuyến tính đơn biến: T ~ d_euc | "Công thức hệ số đi vòng": độ dốc × 75 chính là hệ số k |
| M1 | Hồi quy tuyến tính đa biến (biến từ Q2) | Mô hình truyền thống chính |
| M2 | Pipeline: StandardScaler → PolynomialFeatures (bậc 2, 3) → Ridge; chọn bậc và α bằng `GridSearchCV` (α trong `np.logspace(-3, 4, …)`) | Hồi quy đa thức có điều chuẩn |
| M3 | Random Forest | Học máy; chọn `max_depth`, `min_samples_leaf` bằng `GridSearchCV` |

- **Đánh giá (Bài 7):**
  - `train_test_split(test_size=0.3, random_state=0)`: R², MSE, RMSE, MAE trên train và test; so khoảng cách train–test để nhận diện overfitting / underfitting.
  - `cross_val_score(cv=5)`: trung bình ± độ lệch chuẩn R².
  - **Kiểm định chéo theo quận** (`GroupKFold(5)`, nhóm = `district_name`): các ô gần nhau rất giống nhau, nên chia ngẫu nhiên cho kết quả lạc quan; chia theo quận cho biết mô hình dùng được cho khu vực mới hay không.
  - Trực quan (Bài 6): `regplot` thực tế – dự đoán, `residplot`, distribution plot thực tế so với dự đoán.
  - Ứng dụng: từ T dự đoán, tính lại tỷ lệ phủ 15 phút theo vành đai và so với tỷ lệ thật từ Q1; độ chính xác phân loại "≤ 15 phút".
- **Tiêu chí kết luận:** M3 được coi là tốt hơn nếu R² chia theo quận cao hơn M1 ít nhất 0,02 **và** MAE thấp hơn M1 ít nhất 0,5 phút. Nếu không, kết luận "hồi quy đa biến là đủ; ưu thế của học máy chỉ có khi dự đoán trong vùng đã thấy".
- **Hình:**
  - Hình 5: cột R² (hoặc MAE) theo mô hình, hai nhóm cột cho chia ngẫu nhiên và chia theo quận.
  - Hình 6: `regplot` thực tế – dự đoán và `residplot` của mô hình tốt nhất; độ quan trọng biến của Random Forest (chỉ để mô tả, không phải nhân quả).
- **Bảng 3:** R², RMSE, MAE (train, test, CV ngẫu nhiên, CV theo quận) cho 4 mô hình × 3 dịch vụ.

## 4. Bố cục báo cáo theo Template (5–10 trang)

| Phần Template | Nội dung | Hình / Bảng | Trang |
| :-- | :-- | :-- | --: |
| 1. Giới thiệu | 2 đoạn, không gạch đầu dòng. Đoạn 1: làm gì, làm thế nào, tóm tắt kết quả. Đoạn 2: cam kết minh bạch (dữ liệu tự thu thập từ OSM, WorldPop, GADM; đề tài do nhóm tự thiết kế) | – | 0,5 |
| 2. Mô tả bộ dữ liệu | Nguồn, các bước thu thập, Bảng 1 (cột, kiểu, phạm vi, giải thích), số dòng/cột, số biến phân loại/số, giá trị khuyết | Bảng 1 | 1,5 |
| 3. Phương pháp phân tích | Quy trình: thu thập → sắp xếp dữ liệu → EDA → mô hình → đánh giá | Hình 1 (sơ đồ quy trình tự vẽ) | 1,0 |
| 4. Phân tích thăm dò | Q1, Q2 | Hình 2–4, Bảng 2 | 3,0 |
| 5. Kết quả phân tích | Q3 | Hình 5–6, Bảng 3 | 1,5 |
| 6. Kết luận | Trả lời 3 câu hỏi, giới hạn, hướng mở rộng | – | 0,5 |
| Tổng | | 6 hình, 3 bảng | ~8 |

Phụ lục (không tính trang): phân công nhiệm vụ, bảng kết quả chi tiết cho giáo dục và không gian mở, mã nguồn. Không đưa code vào thân báo cáo.

## 5. Kế hoạch

| Bước | Nội dung | Ngày công |
| :-- | :-- | --: |
| 1 | Chạy notebook thu thập trên Colab, kiểm tra nhật ký | 1 |
| 2 | Notebook sắp xếp dữ liệu + Q1 (thống kê mô tả, ANOVA, Hình 2–3) | 2–3 |
| 3 | Q2 (tương quan, groupby, ANOVA, Hình 4, Bảng 2) | 1–2 |
| 4 | Q3 (4 mô hình, GridSearch, CV, Hình 5–6, Bảng 3) | 3–4 |
| 5 | Viết báo cáo theo Template, vẽ Hình 1, làm slide | 3–4 |
| | **Tổng** | **10–14** |

Hạn nộp: **[XÁC MINH]**. Nếu thiếu thời gian: chỉ làm Q3 cho y tế, bỏ M2 bậc 3.

## 6. Giới hạn cần ghi trong báo cáo

- Thời gian đi bộ là lý thuyết (75 m/phút), không xét vỉa hè, an toàn, thời tiết; chưa xét xe máy.
- Trạm/điểm y tế được geocode từ địa chỉ: 56/290 điểm tra tay trên Google Maps, phần còn lại phần lớn khớp tới mức tên đường nên vị trí có thể lệch vài trăm mét.
- Gộp điểm trong 50 m giữ toạ độ trạm y tế thay cho bệnh viện ở gần, nên 167 ô (~20,6 nghìn dân, chủ yếu TP. Thủ Đức và Quận 4) có `T_healthcare_min` lớn hơn `T_hospital_only_min` 0,02–0,86 phút; chỉ 3 ô đổi kết quả ngưỡng 15 phút, ảnh hưởng không đáng kể.
- OSM có thể thiếu trường học, công viên, chợ và hẻm ở vùng ven, nên độ phủ các nhóm này là cận dưới.
- WorldPop 2020 lệch 6 năm so với OSM 2026; tổng dân số WorldPop (~10,3 triệu) chưa đối chiếu với số liệu chính thức.
- Không phân tích theo nhóm tuổi vì dữ liệu tuổi không đủ chi tiết.
- Phân tích theo ranh giới trước 01/07/2025.
- Tương quan, ANOVA và độ quan trọng biến chỉ mô tả mối liên hệ, không chứng minh nhân quả.
- Mô hình ở Q3 học lại kết quả tính trên mạng OSM, nên chỉ tốt bằng dữ liệu OSM.

## 7. Danh mục kiểm tra

- [ ] Chạy notebook thu thập, kiểm tra nhật ký
- [ ] Bảng 1 (mô tả 31 cột) theo dữ liệu thật
- [ ] Q1: Hình 2–3, ANOVA + η²
- [ ] Q2: Hình 4, Bảng 2 (danh sách biến)
- [ ] Q3: 4 mô hình, chia ngẫu nhiên + chia theo quận, Hình 5–6, Bảng 3
- [ ] Báo cáo đúng Template (Giới thiệu 2 đoạn, không mục lục, không lời cảm ơn), slide
- [ ] Đối chiếu mọi con số trong báo cáo với output notebook trước khi nộp
