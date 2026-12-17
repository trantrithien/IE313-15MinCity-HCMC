# Hướng dẫn chạy notebook Q3 – `notebooks/03_Q3_Modeling.ipynb`

Notebook trả lời Q3 trong đề cương: *dùng các biến chọn ở Q2, mô hình học máy có dự đoán thời gian đi bộ tốt hơn hồi quy truyền thống không, và có còn tốt hơn khi dự đoán cho một quận chưa có trong dữ liệu huấn luyện không?*

## 1. Cần có trước khi chạy

- File `output/Nhom28_Dataset_HCMC_15MinCity.csv` (bộ dữ liệu 31 cột từ notebook thu thập).
- Python 3.10 trở lên với các thư viện: `pandas`, `numpy`, `scipy`, `scikit-learn`, `matplotlib`, `seaborn`.
  Không cần `geopandas`, `h3` hay `statsmodels`.
- Không bắt buộc chạy lại notebook `01`, `02`. Notebook Q3 tự chọn biến theo **đúng quy tắc của Bảng 2**: cùng mẫu `q3_sample`, |r| ≥ 0,3, đa cộng tuyến khi |r| ≥ 0,8.

## 2. Cách chạy

### Cách A – Trên máy (VS Code hoặc Jupyter)

1. Cài thư viện (một lần):

   ```powershell
   py -m pip install pandas numpy scipy scikit-learn matplotlib seaborn notebook
   ```

2. Mở `notebooks/03_Q3_Modeling.ipynb` bằng VS Code (có extension Jupyter), hoặc chạy:

   ```powershell
   cd D:\IE313-15MinCity-HCMC\notebooks
   ```
   ```powershell
   py -m notebook 03_Q3_Modeling.ipynb
   ```

3. Bấm **Restart & Run All**. Thư mục làm việc phải là `notebooks/`, vì đường dẫn trong notebook là `../output/...`. VS Code và Jupyter mặc định đã như vậy.

**Thời gian:** khoảng 3 phút trên máy 12 nhân. Cell `#Q3.3` chiếm gần hết thời gian và in tiến độ từng mô hình.

### Cách B – Trên Google Colab

Colab dùng Drive làm thư mục. Notebook thu thập đã ghi dữ liệu vào `MyDrive/IE313_15MinCity_Nhom28/output/`, nên chỉ cần để notebook Q3 "đứng" trong thư mục `notebooks` cạnh đó.

1. Upload `03_Q3_Modeling.ipynb` lên Colab (File → Upload notebook).
2. **Thêm một cell ở đầu** và chạy cell này trước:

   ```python
   from google.colab import drive
   import os
   drive.mount('/content/drive')
   BASE = '/content/drive/MyDrive/IE313_15MinCity_Nhom28'
   os.makedirs(f'{BASE}/notebooks', exist_ok=True)
   os.chdir(f'{BASE}/notebooks')          # để '../output/...' trỏ đúng vào Drive
   print(os.path.exists('../output/Nhom28_Dataset_HCMC_15MinCity.csv'))   # phải in True
   ```

3. Runtime → **Run all**.

**Thời gian:** khoảng 20–40 phút, vì Colab miễn phí chỉ có 2 nhân CPU. Không cần GPU.

Hình và bảng được ghi vào `MyDrive/IE313_15MinCity_Nhom28/output/`. Tải chúng về, chép vào `output/` của repo rồi commit.

## 3. Notebook làm gì (theo cell)

| Cell | Nội dung |
| :-- | :-- |
| `#Q3.0` | Đọc dữ liệu, định nghĩa mẫu `q3_sample`: T hữu hạn, T ≤ 60 phút, có `deadend_ratio` |
| `#Q3.1` | Chọn biến cho từng dịch vụ. M2 và M3 dùng mọi biến đạt \|r\| ≥ 0,3. M1 bỏ biến đa cộng tuyến: trong mỗi cặp \|r\| ≥ 0,8, giữ biến tương quan với T mạnh hơn. `urban_ring` được mã hoá one-hot cho M1–M3 |
| `#Q3.2` | Định nghĩa 4 mô hình M0–M3 và lưới tham số cho GridSearchCV |
| `#Q3.3` | Chia train/test 70/30; chọn siêu tham số bằng GridSearchCV với `GroupKFold(3)` theo quận trên tập train. Chạy CV ngẫu nhiên 5-fold với tham số đó, và CV theo quận (`GroupKFold(5)`) có chọn lại tham số trong từng fold (CV lồng nhau). Lưu dự đoán ngoài fold |
| `#Q3.4` | **Bảng 3**: R², RMSE, MAE (train, test, CV ngẫu nhiên, CV theo quận) cho 4 mô hình × 3 dịch vụ |
| `#Q3.5` | **Hình 5**: R² và MAE theo mô hình, hai nhóm cột (chia ngẫu nhiên, chia theo quận) |
| `#Q3.6` | Kết luận theo tiêu chí đề cương; hệ số đi vòng k = trung vị d_net / d_euc; hệ số chuẩn hoá của M1 |
| `#Q3.7` | Ứng dụng: tính lại tỷ lệ phủ 15 phút theo vành đai từ T dự đoán, so với Q1; độ chính xác phân loại "≤ 15 phút" |
| `#Q3.8` | **Hình 6** (y tế): thực tế – dự đoán, phần dư, phân phối, độ quan trọng biến của Random Forest |

## 4. File đầu ra

| File | Dùng trong báo cáo |
| :-- | :-- |
| `output/tables/Bang3_SoSanhMoHinh.csv` | **Bảng 3** |
| `output/figures/Hinh5_SoSanhMoHinh.png` | **Hình 5** |
| `output/figures/Hinh6_MoHinhTotNhat_YTe.png` | **Hình 6** |
| `output/tables/Q3_KetLuan.csv` | Câu trả lời Q3 theo tiêu chí |
| `output/tables/Q3_HeSoDiVong.csv` | Hệ số đi vòng k (trung vị, Q1, Q3) cho 3 dịch vụ |
| `output/tables/Q3_HeSo_M1.csv` | Yếu tố nào làm thời gian đi bộ dài hơn (hệ số chuẩn hoá) |
| `output/tables/Q3_DoPhu_DuDoan.csv` | Phần ứng dụng: độ phủ dự đoán so với thật |
| `output/tables/Q3_MauVaBien.csv` | Mô tả mẫu và biến đầu vào |
| `output/tables/Q3_SieuThamSo.csv` | Phụ lục: tham số tốt nhất của M2, M3 (chọn trên tập train) |
| `output/tables/Q3_CVTheoQuan_TungFold.csv` | Phụ lục: kết quả từng fold, kèm quận dùng để kiểm tra và tham số chọn trong fold |

## 5. Kết quả lần chạy (dữ liệu ngày 01/12/2026, chọn tham số bằng CV theo quận)

Khi chạy lại, các số phải giống hệt hoặc lệch ở chữ số thứ ba, vì Random Forest phụ thuộc số luồng.

| Dịch vụ | Mô hình | R² test | R² CV ngẫu nhiên | R² CV theo quận | MAE CV theo quận (phút) |
| :-- | :-- | --: | --: | --: | --: |
| Y tế | M0 | 0,837 | 0,836 | 0,807 | 3,70 |
| | M1 | 0,854 | 0,853 | **0,824** | 3,53 |
| | M2 | 0,864 | 0,862 | 0,818 | 3,61 |
| | M3 | 0,881 | 0,881 | 0,823 | **3,52** |
| Giáo dục | M0 | 0,870 | 0,871 | 0,808 | 3,31 |
| | M1 | 0,886 | 0,886 | 0,831 | 3,09 |
| | M2 | 0,892 | 0,892 | 0,828 | 3,14 |
| | M3 | 0,912 | 0,913 | **0,834** | **3,08** |
| Không gian mở | M0 | 0,872 | 0,872 | 0,844 | 3,86 |
| | M1 | 0,890 | 0,889 | **0,863** | 3,63 |
| | M2 | 0,898 | 0,898 | −1,75 | 9,40 |
| | M3 | 0,916 | 0,918 | 0,862 | **3,61** |

**Cách đọc để viết báo cáo:**

1. **Câu trả lời Q3.**
   - Khi chia ngẫu nhiên, Random Forest (M3) tốt nhất: R² cao hơn M1 khoảng 0,03, MAE thấp hơn khoảng 0,4–0,6 phút.
   - Khi chia theo quận (dự đoán cho khu vực chưa thấy), **M3 và M1 ngang nhau**: chênh R² chỉ −0,002 đến +0,002, chênh MAE 0,01–0,02 phút. M3 nhỉnh hơn ở giáo dục, M1 nhỉnh hơn ở y tế và không gian mở, nhưng đều nằm trong sai số giữa các fold (± 0,03–0,06).
   - Cột "Mô hình chọn" trong `Q3_KetLuan.csv` chỉ chọn mô hình khác M1 khi nó hơn M1 ≥ 0,02 R²; nếu không, ghi M1 và nêu lý do ở cột "Ghi chú".
   - Tiêu chí đề cương (ΔR² ≥ 0,02 **và** ΔMAE ≥ 0,5 phút) không đạt ở cả 3 dịch vụ. Kết luận: *"hồi quy đa biến là đủ; ưu thế của học máy chỉ có khi dự đoán trong vùng đã thấy"*.
2. **Chọn tham số theo quận làm Random Forest "hiền" hơn.** Tham số được chọn là cây nông hơn và lá lớn hơn (`max_depth` 12–20, `min_samples_leaf` 20–50). Chênh R² train–test của M3 chỉ còn 0,007–0,013. Đổi lại, ưu thế của M3 khi chia ngẫu nhiên giảm từ khoảng 0,05 xuống 0,03.
3. **M2 vẫn hỏng khi gặp Cần Giờ.**
   - Fold 3 của không gian mở (gồm Cần Giờ, Củ Chi, Quận 10, 6, 7, 8) có R² = −12,2, dù tham số đã được chọn bằng CV theo quận (bậc 3, α = 10 000).
   - Đa thức ngoại suy rất sai cho vùng có đặc điểm khác hẳn phần còn lại. Đây là ví dụ tốt về rủi ro của mô hình đa thức.
   - Bảng 3 ghi giá trị trung bình −1,75 ± 5,82. Hình 5 ghi số này trong khung đỏ thay vì vẽ cột.
4. **Hệ số đi vòng k = d_net / d_euc** (bảng `Q3_HeSoDiVong.csv`, ô có d_euc ≥ 200 m).
   - Trung vị k = 1,45 với y tế, 1,54 với giáo dục, 1,42 với không gian mở; một nửa số ô có k trong khoảng 1,3–1,9.
   - Nghĩa là quãng đường đi bộ thực thường dài hơn đường chim bay khoảng 42–54%.
   - Không dùng độ dốc M0 × 75 (1,23–1,28) làm k: hồi quy M0 có hệ số chặn 3,3–4,1 phút đã hấp thụ một phần quãng đường, và mẫu bị cắt ở T ≤ 60 phút.
5. **Yếu tố ảnh hưởng (hệ số chuẩn hoá M1, phút / 1 độ lệch chuẩn).**
   - Khoảng cách chim bay chiếm áp đảo: +11,7 đến +13,2.
   - Mật độ đường làm T giảm: −1,3 đến −1,9.
   - `snap_dist_m` làm T tăng: +0,8, vì ô xa đường phải đi thêm.
   - Đây là mô tả mối liên hệ, không phải quan hệ nhân quả.
6. **Ứng dụng.**
   - Tỷ lệ phủ 15 phút tính từ T dự đoán của M1 lệch tỷ lệ thật tối đa khoảng 2,4 điểm % ở mỗi vành đai.
   - Phân loại đúng "≤ 15 phút" khoảng 91% số ô (91–94% dân số).

## 6. Lưu ý phương pháp (ghi vào phần giới hạn)

- **Siêu tham số** được chọn bằng GridSearchCV với CV theo quận (`GroupKFold(3)`), để ưu tiên tham số ngoại suy tốt sang quận chưa thấy. Với CV theo quận, tham số được chọn lại trong từng fold chỉ bằng các quận train (CV lồng nhau), nên quận kiểm tra không góp vào việc chọn tham số.
- **Biến đầu vào** chọn theo Bảng 2 (EDA trên toàn bộ mẫu Q3) và áp dụng như nhau cho mọi mô hình.
- **GridSearch của Random Forest** chạy trên 20.000 ô ngẫu nhiên của tập train để tiết kiệm thời gian (`RF_TUNE_N` trong cell `#Q3.2`). Mô hình cuối vẫn huấn luyện trên toàn bộ tập train.
- **CV theo quận** chia 22 quận thành 5 nhóm, mỗi fold giữ lại 4–5 quận làm tập kiểm tra. Danh sách quận từng fold nằm trong `Q3_CVTheoQuan_TungFold.csv`.
- **Mẫu Q3** bỏ các ô T > 60 phút hoặc không tới được dịch vụ. Với không gian mở, mẫu chỉ còn 78% số ô (94% dân số), nên kết quả nghiêng về nội thành.

## 7. Lỗi thường gặp

| Lỗi | Cách xử lý |
| :-- | :-- |
| `FileNotFoundError: ../output/Nhom28_Dataset_HCMC_15MinCity.csv` | Thư mục làm việc sai. Trên máy: mở notebook từ thư mục `notebooks/`. Trên Colab: chạy cell mount Drive ở mục 2B, kiểm tra dòng in `True` |
| `ModuleNotFoundError: sklearn` | `py -m pip install scikit-learn` (trên Colab đã có sẵn) |
| Colab báo hết RAM ở cell `#Q3.3` | Trong cell `#Q3.0`, sửa `N_JOBS = 1` rồi chạy lại |
| Chạy quá lâu trên Colab | Trong cell `#Q3.2`, giảm `RF_TUNE_N` xuống `10_000` hoặc `n_estimators` xuống `50`; ghi lại thay đổi trong báo cáo |
