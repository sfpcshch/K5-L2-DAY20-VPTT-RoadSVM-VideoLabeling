# Báo cáo Đo đồng thuận giữa người gán nhãn (IAA `v0 -> v1`) — Team `VPTT`

**Dữ liệu đo:** 2 overlap clip khó nhất (`c01` Hà Đông: giao lộ có đèn, ngày; `c02` Quận 5: hẻm-vạch mờ, ngày) · **Tổng số frame overlap:** `40 frame` · **Script kiểm chứng:** [`code/compute_iaa.py`](code/compute_iaa.py) (`--self-test` PASS, `--verify-all` tái lập 100%).

## 1. Bảng tổng hợp chỉ số đồng thuận `v0 -> v1` (cộng gộp `c01 + c02`)

| Chỉ số | Ngưỡng đạt | Round 1 (`v0`) | Round 2 (`v1`) | Chênh lệch (`Δ`) | Ý nghĩa & đánh giá |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **F1 tổng thể (`IoU ≥ 0,5`)** | Càng cao càng tốt (`< 0,95` tránh ảo) | **0,8014** | **0,9364** | **+0,1350** | Tăng từ `TP=226, FP=92, FN=20` lên `TP=265, FP=21, FN=15` |
| **Precision / Recall** | — | `0,7107 / 0,9187` | `0,9266 / 0,9464` | `+0,2159 / +0,0277` | Giảm mạnh nhãn dư/vẽ tách ở Round 2 |
| **Độ lệch đường vạch `lane` (px)** | `≤ 5,0 px` | **7,74 px** | **3,54 px** | **−4,20 px** | Round 1 không đạt (`> 5 px`); Round 2 đạt chuẩn Day 11 |
| **Độ lệch mép `road_curb` (px)** | Tham khảo | `3,93 px` | `3,84 px` | `−0,09 px` | Ổn định sau khi thống nhất mép vỉa hè gốc (`CR-VPTT-04`) |
| **Cohen's kappa (TB thuộc tính)** | `≥ 0,80` | **0,6742** | **0,9427** | **+0,2685** | Vượt ngưỡng tốt (`≥ 0,80`); *pooled kappa*: `0,8662 -> 0,9648` |
| **ID switch (`c01 + c02`)** | `0` | **2** | **0** | **−2** | Hết lỗi tách ID khi vạch `lane` bị xe che (`CR-VPTT-02`) |
| **Flicker thuộc tính** | `0` | **1** | **0** | **−1** | Hết lỗi nhấp nháy `color` trên đèn giao thông `c01` |

## 2. Phân rã F1 theo từng lớp nhãn (`v0 -> v1`)

| Lớp nhãn | `v0` Precision | `v0` Recall | **`v0` F1** | `v1` Precision | `v1` Recall | **`v1` F1** | Biến động |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `drivable` | 1,0000 | 1,0000 | **1,0000** | 1,0000 | 1,0000 | **1,0000** | `0,0000` |
| `lane` | 0,6833 | 1,0000 | **0,8119** | 1,0000 | 0,8500 | **0,9189** | `+0,1070` |
| `road_curb` | 0,5000 | 0,6667 | **0,5714** | 0,9324 | 0,9200 | **0,9262** | **`+0,3548`** |
| `traffic_light` | 0,7571 | 1,0000 | **0,8618** | 0,8679 | 1,0000 | **0,9293** | `+0,0675` |
| `traffic_sign` | 0,7647 | 1,0000 | **0,8667** | 0,8676 | 1,0000 | **0,9291** | `+0,0624` |

## 3. Phân rã theo từng overlap clip

| Clip & loại cảnh | `v0` F1 | `v1` F1 | `v0 -> v1` Lane dev (px) | `v0 -> v1` Kappa TB | `v0 -> v1` ID switch | `v0 -> v1` Flicker |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `c01` (giao lộ có đèn, ngày) | 0,8879 | **0,9501** | `6,94 -> 3,28 px` | `0,7742 -> 0,9427` | `1 -> 0` | `1 -> 0` |
| `c02` (hẻm-vạch mờ, ngày) | 0,5294 | **0,8966** | `9,00 -> 4,12 px` | `0,8000 -> 1,0000` | `1 -> 0` | `0 -> 0` |

## 4. Top 3 điểm đồng thuận thấp nhất ở `v0` (đầu vào cho Task 5)

1. **`traffic_sign.group` trên biển ghép giá long môn (`c01`): Cohen's kappa = `−0,2581` (tỉ lệ trùng `7,7%`, 52 cặp).** Một người gán biển chỉ dẫn/phân làn theo nhóm `information`/`mandatory` (QCVN 41), người kia xếp vào `other` → dẫn tới **`CR-VPTT-03`**.
2. **`road_curb` ở hẻm đông xe máy đỗ lề (`c02`): F1 = `0,5714` (riêng `c02` `road_curb` bị lệch `> 40 px` và bỏ sót vỉa hè phải).** Một người bám mép bó vỉa gốc, người còn lại vẽ vòng theo thân xe máy đỗ sát lề hoặc bỏ qua đoạn khuất → dẫn tới **`CR-VPTT-04`**.
3. **Độ lệch vạch `lane` (`7,74 px > 5,0 px`) + 2 ID switch khi bị xe máy/xe tải che (`c01, c02`) + `traffic_light.color` flicker (`1` lần ở `c01`).** Chưa có ngưỡng nối track theo số frame che khuất (`CR-VPTT-02`) và chưa thống nhất có tách hộp đồng hồ đếm ngược hay không (`CR-VPTT-01`, làm `traffic_light` `v0` F1 chỉ đạt `0,8618`).

## 5. So sánh Round 2 (`v1`) với `team-gold` (chấm điểm Chất lượng nhãn)

| Người gán nhãn (Round 2) | F1 vs `team-gold` | Precision / Recall | Lane dev (px) | Kappa TB | ID switch | Flicker |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Đinh Thành Vinh** (`ann1_v1`) | **0,9744** | `1,0000 / 0,9502` | `1,98 px` | `1,0000` | `0` | `0` |
| **Võ Tiến Phát** (`ann2_v1`) | **0,9639** | `1,0000 / 0,9302` | `1,89 px` | `0,9427` | `0` | `0` |

> Cả hai bản `v1` đều vượt xa ngưỡng **`0,85`** (đạt điểm tối đa `13/13` tiêu chí chất lượng nhãn so với `team-gold`) mà vẫn giữ khoảng cách biến thiên tự nhiên giữa hai người (`IAA v1 F1 = 0,9364 < 0,95`). Riêng thuộc tính `traffic_sign.group` cải thiện `+0,6853` (từ `−0,2581` lên `+0,4272`, trùng `72,9%` trên `59` cặp) vì ở Round 2 vẫn còn `1` track mũi tên làn trên giá long môn (`c01 #11`) của `ann2_v1` gán `information` thay vì `mandatory`; Reviewer đã chốt chuẩn `mandatory` trong `team-gold`.
