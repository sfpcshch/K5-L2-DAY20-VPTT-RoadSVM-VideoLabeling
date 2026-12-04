# Sign-off & Local Verification — Phạm Đức Thọ (`@thophamxt-bit`)

- **Họ và tên:** Phạm Đức Thọ
- **MSHV:** `2A202603182`
- **GitHub:** `@thophamxt-bit`
- **Email VinUni:** `26ai.thopd@vinuni.edu.vn`
- **Nhóm:** `VPTT` (`AI20K K5`)
- **Ngày sign-off:** `2026-12-04`

---

## 1. Tóm tắt phần việc Round 1 & Round 2

- **Round 1 (Task 0–5 · Annotator 2 & đồng viết `code/compute_iaa.py`):**
  - Gán nhãn độc lập 2 overlap clip `c01` (`cvat_export/vptt_c01_ann2_v0.xml`, 13 track) và `c02` (`cvat_export/vptt_c02_ann2_v0.xml`, 4 track) theo `guideline_v0` để đo đồng thuận IAA Round 1.
  - Gán nhãn độc lập 3 clip riêng theo phân công:
    - `c06` (`cvat_export/vptt_c06_ann2.xml`): 4 track (`1 drivable`, `3 lane`), `0` ID switch, `0` flicker, độ giật tối đa `0,60 px`.
    - `c07` (`cvat_export/vptt_c07_ann2.xml`, cảnh mưa có cần gạt nước `EC-07`): 4 track (`1 drivable`, `2 lane`, `1 road_curb`), `0` ID switch, `0` flicker, độ giật tối đa `0,56 px`.
    - `c08` (`cvat_export/vptt_c08_ann2.xml`, hẻm-vạch mờ): 4 track (`1 drivable`, `2 road_curb`, `1 traffic_sign`), `0` ID switch, `0` flicker, độ giật tối đa `2,36 px`.
  - Đề xuất **`CR-VPTT-02`** trong `change_requests.csv`: chốt ngưỡng định lượng giữ nguyên ID + `occluded="1"` khi vạch bị xe che tối đa `≤ 8 frame` (`1,6 s` ở `5 fps`) và lệch nối `≤ 10 px`, giúp xoá sạch `2` ID switch và giảm độ lệch vạch `lane` từ `7,74 px` xuống `3,54 px`.
  - Đồng xây dựng và kiểm thử script `code/compute_iaa.py` (`--self-test` & `--verify-all`).
- **Round 2 (Task 6 · Đổi vai → Guideline Owner):**
  - Đối chiếu chéo toàn bộ 4 mã CR đã được Coach duyệt (`CR-VPTT-01`, `CR-VPTT-02`, `CR-VPTT-03`, `CR-VPTT-04`) cùng ghi nhận vùng không gán Loại D giữa `change_requests.csv`, `changelog.md`, `guideline_v1.md` và `guideline_v1.pdf`: xác nhận 100% mã CR được ánh xạ đúng mục, không còn CR tồn đọng (`pending_crs = []`).

---

## 2. Kết quả chạy kiểm chứng trên máy cá nhân

Toàn bộ 5 script kiểm chứng trong `README.md` đã được chạy lại nguyên trạng trên máy cá nhân (Python 3.12.10, không chỉnh sửa bất kỳ file dữ liệu, XML, báo cáo hay PDF gốc nào):

| Script kiểm chứng | Trạng thái | Kết quả chính ghi nhận |
| :--- | :---: | :--- |
| `python code/validate_data.py` | **PASS** (`exit 0`) | `10` clip, `200` frame, `200` unique SHA-256 (`0` trùng), đủ 4 loại cảnh (`giao_lo_den: 3`, `vach_ro: 3`, `hem_vach_mo: 2`, `nhieu_bien: 2`) + `2` clip đêm/mưa, `0` lỗi, `0` cảnh báo. |
| `python code/compute_iaa.py --self-test` | **PASS** (`exit 0`) | `SELF-TEST PASS: F1=0.8333 (5/6), flicker=1, Cohen's kappa=0.5000`. |
| `python code/compute_iaa.py --verify-all` | **PASS** (`exit 0`) | Khớp 100% `iaa_report.md`: F1 `0,8014 -> 0,9364` (`+0,1350`), lane dev `7,74 -> 3,54 px`, kappa TB `0,6742 -> 0,9427` (pooled `0,8662 -> 0,9648`), ID switch `2 -> 0`, flicker `1 -> 0`; vs `team-gold`: `ann1_v1 = 0,9744`, `ann2_v1 = 0,9639`. |
| `python code/eval_prelabel.py` | **PASS** (`exit 0`) | Khớp 100% `prelabel_report.md` trên `c03` (`8` pre-track: Giữ `0`, Sửa `4`, Xoá `4`, Bỏ sót `3`, pre ID switch `1`), `c01` (`23` pre-track) và `c02` (`7` pre-track). |
| `python code/qc_video_check.py` | **PASS** (`exit 0`) | `123` nhãn kiểm, `0` lỗi nặng, `2` lỗi chính (`1,63% ≤ 5%`), `0` lỗi nhẹ, `0` lỗi QCD, `0` CR tồn đọng, `0` flicker / `0` ID switch / `0` box `< 8 px` trên cả 14 file XML cuối; Quyết định: **`Release`**. |

---

## 3. Ba câu trả lời Retro cá nhân

1. **Chỉ số nào làm mình bất ngờ nhất, vì sao?**
   - Bất ngờ nhất là độ lệch giữa F1 khung bao (`0,8667`) và **Cohen's kappa của thuộc tính `traffic_sign.group` (`−0,2581`)** ở Round 1 (`c01`). Điều này cho thấy hai người có thể khoanh đúng cùng một biển báo nhưng phân nhóm ngữ nghĩa hoàn toàn trái ngược nếu guideline chưa chỉ rõ quy ước cho biển chỉ dẫn ghép trên giá long môn (`information`) và biển mũi tên phân làn (`mandatory`).
2. **Quy tắc nào trong guideline thay đổi nhiều nhất từ `v0` sang `v1`?**
   - Quy tắc **ngưỡng che khuất chuỗi frame (`CR-VPTT-02`: `≤ 8 frame` / `1,6 s` và lệch nối `≤ 10 px`)** và **bám mép bó vỉa cố định trong hẻm (`CR-VPTT-04`)**. Khi đóng vai Guideline Owner ở Round 2, mình thấy việc lượng hoá ngưỡng số cụ thể thay cho mô tả cảm tính là yếu tố quyết định giúp xoá sạch `2` ID switch và nâng `road_curb F1` từ `0,5714` lên `0,9262`.
3. **Nếu thu thập lại dữ liệu, mình sẽ thay đổi gì?**
   - Sẽ kiểm tra kỹ góc máy trước khi cắt clip để tránh vùng taplo/gương xe chiếm quá nhiều đáy khung hình như `c02` và tránh tình huống cần gạt nước quét ngang vạch làn như `c07 f14` (gây ra 1 trong 2 lỗi chính `QC1-04` trên phiếu `qc2_sheet.csv`), đồng thời ưu tiên clip giao lộ có đầy đủ cụm đèn và biển báo rõ ngay từ khung đầu tiên.

---

## 4. Xác nhận Sign-off (Guideline Owner · Round 2)

- Đã rà soát đối chiếu đầy đủ `guideline_v1.md`, `guideline_v1.pdf`, `changelog.md`, `change_requests.csv` và chạy lại toàn bộ 5 script kiểm chứng trên máy cá nhân: mọi kết quả đạt `PASS` và khớp `100%` với báo cáo của nhóm.
- Xác nhận **Approve `Release`** cho lô dữ liệu Lab Day 20 của nhóm `VPTT`.
