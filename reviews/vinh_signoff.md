# Sign-off & Local Verification — Đinh Thành Vinh (`@vdprogramm`)

- **Họ và tên:** Đinh Thành Vinh
- **MSHV:** `2A202603044`
- **GitHub:** `@vdprogramm` (`dinhthanhvinhnb205@gmail.com`)
- **Email VinUni:** `26ai.vinhdt2@vinuni.edu.vn`
- **Nhóm:** `VPTT` (`AI20K K5`)
- **Ngày sign-off:** `2026-12-04`

---

## 1. Tóm tắt phần việc Round 1 & Round 2

- **Round 1 (Task 0–5 · Reviewer):**
  - Gán nhãn độc lập clip `c09` (`cvat_export/vptt_c09_rev.xml`, 7 track, `0` ID switch, `0` flicker).
  - Kiểm chéo Round 1 trên 2 overlap clip `c01` & `c02` (`40 frame`), rà soát bất đồng và phân loại theo nhóm **A–D** (`EC-01`..`EC-08` trong `edge_cases.csv`), hỗ trợ khoanh vùng các điểm bất đồng trọng yếu (`traffic_sign.group`, `road_curb` trong hẻm, che khuất vạch `lane`, flicker đèn xanh).
  - Ghi nhận và rà soát phiếu kiểm trên các clip riêng (`qc2_sheet.csv`).
- **Round 2 (Task 6 · Đổi vai → Annotator 1 Rework `v1`):**
  - Thực hiện Rework theo `guideline_v1` trên cả 2 overlap clip `c01` & `c02` (`vptt_c01_ann1_v1.xml`, `vptt_c02_ann1_v1.xml`).
  - Kết quả đối chiếu với `team-gold`: **F1 = `0,9744`** (`Precision = 1,0000`, `Recall = 0,9502`, độ lệch vạch `lane = 1,98 px`, `mean_attr_kappa = 1,0000`, `0` ID switch, `0` flicker) — vượt ngưỡng `≥ 0,85`.

---

## 2. Kết quả chạy kiểm chứng trên máy cá nhân

Toàn bộ các script trong `README.md` đã được chạy lại nguyên trạng (không chỉnh sửa file dữ liệu, XML, báo cáo hay mã nguồn gốc):

| Script kiểm chứng | Trạng thái | Kết quả chính ghi nhận |
| :--- | :---: | :--- |
| `python code/validate_data.py` | **PASS** (`exit 0`) | `10` clip, `200` frame, `200` unique SHA-256 (`0` trùng), đủ 4 loại cảnh + `2` clip đêm/mưa, `0` lỗi, `0` cảnh báo. |
| `python code/compute_iaa.py --self-test` | **PASS** (`exit 0`) | `SELF-TEST PASS: F1=0.8333 (5/6), flicker=1, Cohen's kappa=0.5000`. |
| `python code/compute_iaa.py --verify-all` | **PASS** (`exit 0`) | IAA `v0 -> v1`: F1 `0,8014 -> 0,9364` (`+0,1350`), lane dev `7,74 -> 3,54 px`, kappa TB `0,6742 -> 0,9427` (pooled `0,8662 -> 0,9648`), ID switch `2 -> 0`, flicker `1 -> 0`; `ann1_v1` vs `team-gold` F1 = `0,9744`, `ann2_v1` vs `team-gold` F1 = `0,9639`. |
| `python code/eval_prelabel.py` | **PASS** (`exit 0`) | `c03`: 8 pre-track (Giữ `0`, Sửa `4`, Xoá `4`, Bỏ sót `3`, pre ID switch `1`); `c01`: 23 pre-track; `c02`: 7 pre-track. |
| `python code/qc_video_check.py` | **PASS** (`exit 0`) | `123` nhãn kiểm, `0` lỗi nặng, `2` lỗi chính (`1,63% ≤ 5%`), `0` lỗi QCD, `0` CR tồn đọng, `0` flicker/ID switch trên toàn bộ XML; Quyết định: **`Release`**. |

- **Kiểm đếm sản phẩm bàn giao Mục 7 (`README.md`):**
  - Đủ toàn bộ 24 mục file/thư mục yêu cầu.
  - `frames/`: **`200` ảnh** (`10 clip × 20 frame`).
  - `cvat_export/`: **`28` file `.xml`**.

---

## 3. Ba câu trả lời Retro cá nhân

1. **Chỉ số nào làm mình bất ngờ nhất, vì sao?**
   - Bất ngờ nhất là `traffic_sign.group` có **Cohen's kappa = `−0,2581`** ở Round 1 (`c01`) dù F1 khung `traffic_sign` đạt `0,8667`. Khi làm Reviewer rồi đổi sang Annotator `v1`, mình thấy rõ rằng chỉ đo IoU/F1 hình học sẽ che giấu hoàn toàn sự lệch pha về ngữ nghĩa thuộc tính (đặc biệt với biển ghép giá long môn và biển phân làn Việt Nam).
2. **Quy tắc nào trong guideline thay đổi nhiều nhất từ `v0` sang `v1`?**
   - Hai quy tắc thay đổi mạnh và mang lại hiệu quả rõ nhất khi Rework `v1` là **ngưỡng nối track bị che khuất (`CR-VPTT-02`: `≤ 8 frame` / `1,6 s` và lệch nối `≤ 10 px`)** cùng quy ước **bám bó vỉa cố định trong hẻm (`CR-VPTT-04`)**. Việc chuyển từ mô tả định tính sang ngưỡng số cụ thể giúp loại bỏ hoàn toàn `2` ID switch và kéo `road_curb` F1 từ `0,5714` lên `0,9262` (`v1`).
3. **Nếu thu thập lại dữ liệu, mình sẽ thay đổi gì?**
   - Khi lọc clip đầu vào, nên loại sớm các video quay góc thấp bị đồng hồ/gương xe máy che phần dưới khung hình như `c02` (vừa giảm diện tích phải làm mờ, vừa tránh mất mép vạch gần xe), đồng thời kiểm tra nhanh 4 giây quanh ngã tư để đảm bảo tín hiệu đèn và biển báo rõ ngay từ `f01`.

---

## 4. Xác nhận Sign-off

- Đã đối chiếu toàn bộ sản phẩm trong repo với bảng Mục 7 (`README.md`) và chạy lại script kiểm chứng trên máy cá nhân: mọi chỉ số khớp `100%` với báo cáo nhóm, không có sai lệch dữ liệu.
- Đồng ý chốt **Approve `Release`** cho lô dữ liệu Lab Day 20 của nhóm `VPTT`.
