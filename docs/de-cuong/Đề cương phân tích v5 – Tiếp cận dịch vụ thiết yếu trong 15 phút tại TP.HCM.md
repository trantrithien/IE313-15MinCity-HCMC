# Đề cương phân tích v5 – Tiếp cận dịch vụ thiết yếu trong 15 phút tại TP.HCM

*Soạn ngày 28/11/2026 trên cơ sở v4, kết quả kiểm tra dataset ngày 27/11 và nội dung Bài 1–7 của môn IE313.*

## 0. Thay đổi so với v4

| # | v4 | v5 | Lý do |
| :-- | :-- | :-- | :-- |
| 1 | Q2 "Ai chịu thiệt thòi?" (trẻ dưới 5 tuổi, người từ 65 tuổi) | **Bỏ** | Dữ liệu tuổi WorldPop 2020 là một tỷ lệ chung cho cả TP (0,1288 ở mọi ô), không phân tích được |
| 2 | Q3 phân rã cung ứng / mạng lưới, K-Means | **Q2 mới:** yếu tố nào liên quan đến thời gian đi bộ (tương quan, groupby, ANOVA – Bài 5) | Bám quy trình bài giảng: EDA chọn biến quan trọng rồi đưa vào mô hình (Bài 5 → Bài 6) |
| 3 | Q4A (LightGBM, tùy chọn) và Q4B (đặt thêm điểm) | **Q3 mới:** dự đoán thời gian đi bộ, so sánh hồi quy truyền thống (đơn biến, đa biến, đa thức + Ridge) với học máy (Random Forest) | Bài 6–7; Template cho phép dùng nhiều loại mô hình |
| 4 | Thêm nguồn tham chiếu (Sở Y tế, niên giám, …) | **Không thêm nguồn mới.** Biến mới chỉ tính từ chính bản OSM và WorldPop đã tải | Giữ phạm vi khả thi |
| 5 | Tiền đăng ký nhiều ngưỡng, bootstrap, spatial block | Tiêu chí kết luận đơn giản, ghi ở từng câu hỏi | Kết quả sơ bộ đã được in ra ngày 13/11, nên "đặt ngưỡng trước" không còn trung thực; thay bằng tiêu chí rõ ràng và báo cáo minh bạch |
| 6 | 43 cột | Khoảng 32 cột (bỏ 16, thêm 5–6) | Xem mục 2.3 |

**Không đổi:** ranh giới 22 quận/huyện trước 01/07/2025, ô lưới WorldPop (~92 m), H3 mức 9 để vẽ bản đồ, 3 dịch vụ lõi (y tế, giáo dục, không gian mở) + 1 nhóm đối chứng (chợ/siêu thị), 4 vành đai, tốc độ đi bộ 75 m/phút.

## 1. Tên đề tài và thông điệp

- **Tên đề tài** (theo mục "Hướng dẫn đặt tên" của Template: động từ + cơ sở + chủ đề):
  PHÂN TÍCH VÀ DỰ ĐOÁN KHẢ NĂNG TIẾP CẬN DỊCH VỤ THIẾT YẾU TRONG 15 PHÚT ĐI BỘ TẠI TP.HCM (RANH GIỚI TRƯỚC 01/07/2025)
- **Thông điệp định hướng (chưa phải kết quả):** khả năng đi bộ tới dịch vụ trong 15 phút có thể giảm mạnh từ lõi ra ngoại thành; thời gian đi bộ phụ thuộc chủ yếu vào khoảng cách chim bay tới điểm gần nhất, phần còn lại do mạng đường; câu hỏi là mô hình học máy có ước lượng tốt hơn hồi quy truyền thống hay không, nhất là khi dự đoán cho khu vực chưa từng thấy.

## 2. Dữ liệu

### 2.1. Nguồn (giữ nguyên, không thêm)

| Nguồn | Dùng cho |
| :-- | :-- |
| OpenStreetMap (Geofabrik, bản trích 13/11/2026) | Mạng đường đi bộ, POI 4 nhóm dịch vụ, **và các biến hình thái mới ở mục 2.3** |
| WorldPop 2020 Constrained UN-adjusted, 100 m | Dân số mỗi ô |
| GADM 4.1 cấp 2 | Ranh giới 22 quận/huyện |

### 2.2. Lỗi phải sửa trong notebook thu thập (trước khi phân tích)

1. **Cần Giờ bị tách khỏi mạng đường** (chỉ nối với đất liền qua phà, nên bị loại khỏi thành phần liên thông lớn nhất): bỏ bước lọc LCC, chạy Dijkstra trên toàn đồ thị. Ô nằm trong thành phần không có POI nhận T = ∞.
2. **137 ô trùng** ở ranh giới Bình Chánh / Hóc Môn: thêm `drop_duplicates(subset=['lon','lat'])` sau `sjoin`.
3. **Sửa Bảng 1 trong báo cáo** theo khoảng giá trị thật: population 9,4–828,6; snap_dist_m 0,1–29.105; dist_CBD_km 0,04–50,36; 4 biến chuỗi, 37 float, 2 int (sẽ đổi sau khi gọn cột).
4. **Khớp báo cáo với code:** công viên cũng dùng tâm hình học (hoặc đổi code sang điểm trên đường biên, mỗi 50 m một điểm).
5. **Chuẩn hóa tên quận** (Bài 2 – định dạng dữ liệu): "BìnhChánh" → "Bình Chánh", "Quận1" → "Quận 1".
6. **Ghi rõ vào Giới hạn:** 289 POI y tế có thể thiếu so với thực tế (không có tham chiếu để kiểm), nên độ phủ y tế là cận dưới.

### 2.3. Cột: bỏ, giữ, thêm

**Bỏ (16 cột):**
- 11 cột tuổi: `pct_under5_pixel`, `pct_over65_pixel`, `vulnerable_ratio_pixel`, `district_vulnerable_ratio`, `pct_under5`, `pct_over65`, `vulnerable_ratio`, `pop_under5`, `pop_over65`, `vulnerable_pop`, `vulnerable_density_km2`. Lý do: là hằng số hoặc tỉ lệ thuận với `population`.
- 4 cột `T_slow_{cat}_min`: bằng `T × 1,286`, tính lại khi cần.
- `far_from_network`: bằng `snap_dist_m > 500`.

**Giữ (27 cột):** `lon`, `lat`, `district_name`, `urban_ring`, `h3_res9`, `h3_res8`, `dist_CBD_km`, `snap_dist_m`, `population`; 4 dịch vụ × (`d_euc`, `d_net`, `T`, `NI`); `T_hospital_only_min`; `is_service_desert`.

**Thêm (tính từ chính đồ thị OSM ở cell 2 và raster WorldPop, không cần nguồn mới):**

| Cột mới | Cách tính | Dùng cho |
| :-- | :-- | :-- |
| `pop_density_km2` | `population / diện tích ô` | Q1, Q2 |
| `road_density_km_km2` | Tổng chiều dài cạnh đồ thị trong bán kính 500 m / diện tích vòng tròn | Q2, Q3 |
| `intersection_density_km2` | Số nút có bậc ≥ 3 trong bán kính 500 m / diện tích | Q2, Q3 |
| `deadend_ratio` | Số nút bậc 1 / tổng số nút trong bán kính 500 m | Q2, Q3 |
| `n_poi_1km_{cat}` (3 dịch vụ lõi) | Số POI trong bán kính 1 km | Q2, Q3 |
| *(tùy chọn)* `n_water_cross_{cat}` | Số lần đoạn thẳng từ ô tới POI gần nhất cắt kênh/sông (`waterway` trong cùng file PBF) | Q2, Q3 |

Tất cả tính bằng `cKDTree.query_ball_point` trên tọa độ nút đã có, nên không tốn thêm nhiều thời gian chạy.

### 2.4. Sắp xếp dữ liệu (Bài 2) – ghi thành một mục trong báo cáo

| Bước (Bài 2) | Áp dụng |
| :-- | :-- |
| Giá trị khuyết | `NI` = NaN khi d_euc < 50 m (có chủ đích); T = ∞ khi ô xa mạng. Trong Q1 giữ ô T = ∞ ở mẫu số tỷ lệ phủ; trong Q3 loại khỏi tập huấn luyện và báo cáo % dân số bị loại |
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
- **Biến số ứng viên:** `d_euc_{cat}`, `snap_dist_m`, `dist_CBD_km`, `pop_density_km2`, `road_density_km_km2`, `intersection_density_km2`, `deadend_ratio`, `n_poi_1km_{cat}` (và `n_water_cross_{cat}` nếu làm).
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
- **Mẫu:** ô có T hữu hạn và T ≤ 60 phút; làm chính cho y tế (dịch vụ có độ phủ thấp nhất), lặp cùng quy trình cho giáo dục và không gian mở, kết quả đưa vào bảng.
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
- **Kết quả thử ngày 28/11** (y tế, chỉ dùng các cột hiện có, chưa có biến hình thái; chỉ để kiểm tính khả thi):

| Mô hình | R² test (chia ngẫu nhiên 70/30) | R² (chia theo quận) |
| :-- | --: | --: |
| M0 đơn biến | 0,854 | 0,852 |
| M1 đa biến | 0,869 | 0,862 |
| M2 đa thức bậc 2 + Ridge | 0,884 | 0,649 |
| M3 Random Forest | 0,937 (train 0,972) | 0,842 |

  Ghi nhận: chia ngẫu nhiên thì học máy thắng rõ; chia theo quận thì đa thức sụp (overfitting) và Random Forest thấp hơn đa biến. Q3 phải trả lời liệu các biến hình thái mới có thay đổi được điều này không.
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
| 1 | Sửa notebook thu thập (mục 2.2), thêm cột (mục 2.3), chạy lại trên Colab | 2–3 |
| 2 | Notebook sắp xếp dữ liệu + Q1 (thống kê mô tả, ANOVA, Hình 2–3) | 2–3 |
| 3 | Q2 (tương quan, groupby, ANOVA, Hình 4, Bảng 2) | 1–2 |
| 4 | Q3 (4 mô hình, GridSearch, CV, Hình 5–6, Bảng 3) | 3–4 |
| 5 | Viết báo cáo theo Template, vẽ Hình 1, làm slide | 3–4 |
| | **Tổng** | **11–16** |

Hạn nộp: **[XÁC MINH]**. Nếu thiếu thời gian: bỏ biến `n_water_cross`, chỉ làm Q3 cho y tế, bỏ M2 bậc 3.

## 6. Giới hạn cần ghi trong báo cáo

- Thời gian đi bộ là lý thuyết (75 m/phút), không xét vỉa hè, an toàn, thời tiết; chưa xét xe máy.
- OSM có thể thiếu POI (nhất là y tế) và hẻm ở vùng ven; không có nguồn tham chiếu để kiểm, nên độ phủ là cận dưới.
- WorldPop 2020 lệch 6 năm so với OSM 2026; tổng dân số WorldPop (~10,3 triệu) chưa đối chiếu với số liệu chính thức.
- Không phân tích theo nhóm tuổi vì dữ liệu tuổi không đủ chi tiết.
- Phân tích theo ranh giới trước 01/07/2025.
- Tương quan, ANOVA và độ quan trọng biến chỉ mô tả mối liên hệ, không chứng minh nhân quả.
- Mô hình ở Q3 học lại kết quả tính trên mạng OSM, nên chỉ tốt bằng dữ liệu OSM.

## 7. Danh mục kiểm tra

- [ ] Sửa 2 lỗi dữ liệu (Cần Giờ, ô trùng) và gọn cột
- [ ] Tính các biến hình thái mới
- [ ] Cập nhật Bảng 1 và các con số trong báo cáo thu thập
- [ ] Q1: Hình 2–3, ANOVA + η²
- [ ] Q2: Hình 4, Bảng 2 (danh sách biến)
- [ ] Q3: 4 mô hình, chia ngẫu nhiên + chia theo quận, Hình 5–6, Bảng 3
- [ ] Báo cáo đúng Template (Giới thiệu 2 đoạn, không mục lục, không lời cảm ơn), slide
- [ ] Đối chiếu mọi con số trong báo cáo với output notebook trước khi nộp
