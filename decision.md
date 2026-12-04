# Memo Quyết định Bàn giao Lô Dữ liệu (Task 6) — Team `VPTT`

## Memo 5 dòng (theo đúng mẫu Lab Day 20)

Nhóm: **Vinh, Phát, Thọ, Tùng** · Guideline: **v1** · Ngày: **2026-12-04** · Dữ liệu: **10 clip / 200 frame** (`0` tự quay, `10` Creative Commons Attribution; `1280 px` rộng, `0` frame trùng)
Mẫu kiểm: **123 nhãn** (`≥ 60`) · lỗi nặng: **0** · lỗi chính: **1,63%** (`2/123 ≤ 5%`) · lỗi nhẹ: **0** · lỗi dữ liệu (`QCD-25..27`): **0**
Đồng thuận (2 overlap clip `c01, c02`): F1 **0,8014 → 0,9364** · kappa TB **0,6742 → 0,9427** *(pooled `0,8662 → 0,9648`)* · ID switch **2 → 0** · lane dev **7,74 → 3,54 px** · vs `team-gold` **0,9639–0,9744**
Quyết định: **Release** — lý do: đạt đồng thời `0` lỗi nặng, tỉ lệ lỗi chính `1,63% ≤ 5%`, `0` lỗi dữ liệu QCD-25..27, `0` form CR tồn đọng (`4/4` form đã Approve), và F1 so với `team-gold` vượt ngưỡng `0,85`.
Rủi ro còn lại: cần rà nhẹ 2 lỗi chính đã khoanh vùng trong `qc2_sheet.csv` (`QC1-04` lệch vạch `~6 px` dưới cần gạt mưa tại `c07 f14` và `QC1-09` lề hộp biển cấm nhỏ `c09 f10`), đồng thời lưu ý độ giật tối đa `30,6 px/frame` trên cột đèn bên phải `c01 #8` (`f10–f20`) là do xe tăng tốc `7 → 15 km/h` đi ngang qua trụ đèn (không phải lỗi `QCV-23`).

---

## Chi tiết kiểm chứng quy tắc quyết định (`qc_video_check.py`)

| Tiêu chí theo thứ tự xét (Section 7) | Kết quả đo thực tế | Ngưỡng quy định | Đạt? |
| :--- | :---: | :---: | :---: |
| 1. Cỡ mẫu kiểm (`qc2_sheet.csv`) | **123 nhãn** (trên 8 clip riêng `c03–c10`) | `≥ 60` nhãn | Đạt |
| 2. Lỗi mức **nặng** (gồm `QCD-25`) | **0** | `= 0` (≥ 1 → Rework/Hold) | Đạt |
| 3. Tỉ lệ lỗi mức **chính** | **1,63%** (`2/123`: `c07 f14` `QC1-04`, `c09 f10` `QC1-09`) | `≤ 5,0%` | Đạt |
| 4. Ca chờ duyệt (`pending CR`) | **0** (`CR-VPTT-01..04` đều Approve) | `= 0` | Đạt |
| 5. Lỗi dữ liệu (`QCD-25, QCD-26, QCD-27`) | **0** (đủ CC-BY, đã làm mờ ảnh slide/EC, 200 frame 1280px) | `= 0` | Đạt |
| 6. Chất lượng nhãn vs `team-gold` | `ann1_v1`: **0,9744** · `ann2_v1`: **0,9639** | `≥ 0,85` | Đạt |
