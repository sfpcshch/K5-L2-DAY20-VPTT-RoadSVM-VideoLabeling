# Nhật ký thay đổi Guideline (`v0 -> v1`) — Team `VPTT`

Mọi chỉnh sửa quy tắc từ `guideline_v0` sang `guideline_v1` đều đi qua Google Form của lớp và có bằng chứng kèm mã duyệt của Coach.

| Phiên bản | Mã Form | Mục chỉnh sửa | Tóm tắt thay đổi | Lý do / Bằng chứng số liệu | Trạng thái |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `v0 -> v1` | **`CR-VPTT-01`** | Lớp `traffic_light` | Cấm tách hộp đồng hồ đếm ngược gắn cạnh cụm đèn thành track `beacon` riêng; giữ 1 track cho cụm đèn chính | Khắc phục khác biệt gộp/tách ở `c01 f01–f16` khiến `F1` đèn `v0` chỉ đạt `0,8618` | **Approve** |
| `v0 -> v1` | **`CR-VPTT-02`** | Quy tắc chuỗi #2 (`lane`, `road_curb`) | Bổ sung ngưỡng định lượng: giữ ID cũ + `occluded="1"` khi bị xe che tối đa **`≤ 8 frame` (`1,6 s`)** và lệch nối `≤ 10 px` | Loại bỏ `2` ID switch trên `c01, c02` và giảm độ lệch vạch từ `7,74 px` xuống `3,54 px` | **Approve** |
| `v0 -> v1` | **`CR-VPTT-03`** | Lớp `traffic_sign.group` | Quy định rõ: bảng chỉ hướng địa danh trên giá long môn = `information`; tấm mũi tên phân làn = `mandatory`; biển phụ = hộp riêng `supplementary` | Xử lý bất đồng nặng nhất `v0`: `traffic_sign.group kappa = −0,2581` trên `c01` | **Approve** *(sau bổ sung `Need info`)* |
| `v0 -> v1` | **`CR-VPTT-04`** | Lớp `road_curb` & `drivable` trong hẻm | Quy định vẽ `road_curb` bám mép bó vỉa/chân tường cố định với `occluded="1"`, không vòng quanh xe máy đỗ | Khắc phục lớp yếu nhất `v0`: `road_curb F1 = 0,5714` tăng lên `0,9032` | **Approve** |
| `v0 -> v1` | *Loại D (`sources.csv`)* | Vùng không gán | Bổ sung cụ thể watermark `"IN THIS VIDEO.."` (`c04`), HUD `VIETMAP G39` (`c01`), cần gạt nước (`c07 f14`) vào vùng không gán *(không đổi quy tắc gán nhãn)* | Ghi nhận lỗi dữ liệu loại D tại Task 5; giữ nguyên 10 clip sau mốc 10:05 | Ghi nhận |
