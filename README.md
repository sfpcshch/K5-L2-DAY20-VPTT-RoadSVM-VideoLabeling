# Lab Ngày 20 · Xưởng nhãn video Road/SVM — Nhóm `VPTT` (`AI20K K5`)

Bài hoàn chỉnh cho **Lab Ngày 20: Xưởng nhãn video Road/SVM** (thu thập dữ liệu giao thông Việt Nam thực tế qua Creative Commons, pre-label đa mô hình, gán nhãn video CVAT 1.1 độc lập, đo IAA `v0 -> v1`, xử lý Edge Case & Change Request có kiểm soát, QC 2 & quyết định `Release`).

## Thành viên nhóm (`VPTT`) & Phân vai

| Họ và tên | MSHV | GitHub | Email VinUni | Vai Round 1 (Task 0–5) | Vai Round 2 (Task 6 · Đổi vai) |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **Nguyễn Khánh Tùng** | `2A202603144` | `@sfpcshch` | `26ai.tungnk2@vinuni.edu.vn` | **Data Lead + Annotator 1** (`sources.csv`, ffmpeg, pre-label; `c01, c02, c03, c04, c05`) | **Reviewer** (chốt `team-gold`, kiểm mẫu `qc2_sheet.csv` + `QCD-25..27`, `decision.md`) |
| **Võ Tiến Phát** | `2A202603130` | `@phattiendo` | `26ai.phatvt@vinuni.edu.vn` | **Guideline Owner** (`c10`; `guideline_v0`, `edge_cases.csv`, gửi CR form) | **Annotator 2 (`Rework v1`)** (`c01, c02` theo `v1`, làm mờ `QCD-26`, `present.pdf`) |
| **Phạm Đức Thọ** | `2A202603182` | `@thophamxt-bit` | `26ai.thopd@vinuni.edu.vn` | **Annotator 2** (`c01, c02, c06, c07, c08`; đồng viết `compute_iaa.py`) | **Guideline Owner** (rà soát `guideline_v1.pdf` & `changelog.md` theo mã CR) |
| **Đinh Thành Vinh** | `2A202603044` | `@vdprogramm` | `26ai.vinhdt2@vinuni.edu.vn` | **Reviewer** (`c09`; kiểm chéo Round 1, phân loại bất đồng A–D) | **Annotator 1 (`Rework v1`)** (`c01, c02` theo `v1`) |

## Kết quả chính (tất cả số liệu sinh trực tiếp từ script kiểm chứng)

- **Dữ liệu (`QCD-25`, `QCD-27`):** `10` video YouTube Creative Commons Attribution khác nhau (Việt Nam) → `10 clip × 20 frame = 200 frame` (`5 fps`, rộng `1280 px`, `0` frame trùng SHA-256), đủ 4 loại cảnh bắt buộc + đêm (`c04`) + mưa (`c07`).
- **Pre-label (Task 2 trên `c03` Hải Phòng):** **SegFormer-B2 Cityscapes + YOLO26s (ByteTrack)** trên 8 pre-track đầu: Giữ `0` (`0%`), Sửa `4` (`50%`), Xoá `4` (`50%`), Bỏ sót `3` track, ID switch trước sửa `1`.
- **Đồng thuận IAA (`c01 + c02`, 40 frame overlap):**
  - F1 tổng thể: **`0,8014` → `0,9364`** (`+0,1350`, `< 0,95` tự nhiên)
  - Độ lệch vạch `lane`: **`7,74 px` → `3,54 px`** (`≤ 5,0 px` đạt)
  - Cohen's kappa (TB thuộc tính): **`0,6742` → `0,9427`** (*pooled*: `0,8662 → 0,9648`, `≥ 0,80` đạt)
  - ID switch: **`2` → `0`** · Flicker: **`1` → `0`**
  - F1 so với `team-gold`: Đinh Thành Vinh **`0,9744`**, Võ Tiến Phát **`0,9639`** (`≥ 0,85` đạt `13/13` điểm)
- **Kiểm tra mẫu QC 2 & Quyết định:** `123` nhãn kiểm trên 8 clip riêng (`≥ 60`) · lỗi nặng: **`0`** · lỗi chính: **`1,63%`** (`2/123 ≤ 5%`) · lỗi QCD: **`0`** · CR tồn đọng: **`0`** (`4/4` Approve) → Quyết định: **`Release`**.

## Danh mục sản phẩm nộp (khớp Mục 7 Lab Day 20)

| Sản phẩm yêu cầu | File / Thư mục trong repo |
| :--- | :--- |
| Nguồn dữ liệu & từ chối | [`sources.csv`](sources.csv), [`rejected_videos.csv`](rejected_videos.csv) |
| Contact sheet & 200 frame | [`contact_sheet.jpg`](contact_sheet.jpg), [`contact_sheets/`](contact_sheets/), [`frames/`](frames/) |
| Guideline v0, v1 & changelog | [`guideline_v0.pdf`](guideline_v0.pdf) ([`.md`](guideline_v0.md)), [`guideline_v1.pdf`](guideline_v1.pdf) ([`.md`](guideline_v1.md)), [`changelog.md`](changelog.md) |
| Export CVAT for video 1.1 | [`cvat_export/`](cvat_export/) (prelabel, `ann1/2_v0`, `ann1/2_v1`, `team_gold`, `c03..c10`) |
| Báo cáo IAA & Pre-label | [`iaa_report.md`](iaa_report.md), [`prelabel_report.md`](prelabel_report.md), [`charts/`](charts/) |
| Edge case, CR form & bằng chứng mờ | [`edge_cases.csv`](edge_cases.csv), [`change_requests.csv`](change_requests.csv), [`change_requests.md`](change_requests.md), [`edge_case_registry.md`](edge_case_registry.md), [`evidence/`](evidence/) |
| Phiếu QC 2 & Memo quyết định | [`qc2_sheet.csv`](qc2_sheet.csv), [`decision.md`](decision.md) |
| Slide trình bày 5 trang & Retro | [`present.pdf`](present.pdf), [`retro_and_exit_ticket.md`](retro_and_exit_ticket.md) |
| Mã nguồn tự viết | [`code/`](code/) (`extract_frames.py`, `validate_data.py`, `cvat_xml.py`, `run_prelabel.py`, `eval_prelabel.py`, `compute_iaa.py`, `privacy_blur.py`, `qc_video_check.py`, `build_annotations.py`, `build_charts.py`, `build_pdfs.py`, `render_overlays.py`) |

## Lệnh kiểm chứng nhanh

```bash
python3 code/validate_data.py
python3 code/compute_iaa.py --self-test
python3 code/compute_iaa.py --verify-all
python3 code/eval_prelabel.py
python3 code/qc_video_check.py
```
