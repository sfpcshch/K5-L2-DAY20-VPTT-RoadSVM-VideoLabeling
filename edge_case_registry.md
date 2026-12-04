# Edge Case Registry (Trích mục các ca đã duyệt cho lớp tham khảo) — Team `VPTT`

| Mã ca | Mã form gốc | Mô tả ca khó | Quyết định cuối cùng | Ví dụ (nhóm + clip + frame) | Loại cảnh | Người duyệt | Ngày |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `EC-REG-01` | `CR-VPTT-01` | Đồng hồ đếm ngược gắn sát cụm đèn tín hiệu giao thông Việt Nam | Gộp chung vào hộp `traffic_light` chính nếu gắn liền cùng khung vỏ; không tạo track `beacon` riêng cho ô số | `VPTT · c01 f01–f16` | Giao lộ có đèn (ngày) | Lab Coach Day 20 | `2026-12-04` |
| `EC-REG-02` | `CR-VPTT-02` | Vạch kẻ làn bị xe máy hoặc xe tải che khuất tạm thời nhiều frame | Giữ nguyên ID cũ và bật `occluded="1"` nếu bị che `≤ 8 frame` liên tiếp (`1,6 s`) và lệch nối `≤ 10 px`; che `> 8 frame` mới mở ID mới | `VPTT · c01 f01–f10`, `c02 f06–f11` | Giao lộ / hẻm đông xe | Lab Coach Day 20 | `2026-12-04` |
| `EC-REG-03` | `CR-VPTT-03` | Biển chỉ dẫn địa danh ghép và biển mũi tên phân làn trên giá long môn | Biển chỉ dẫn địa danh nền xanh → `information`; biển mũi tên làn → `mandatory`; biển phụ chữ nhật bên dưới tách hộp `supplementary` | `VPTT · c01 f01–f16` | Giao lộ nhiều biển báo | Lab Coach Day 20 | `2026-12-04` |
| `EC-REG-04` | `CR-VPTT-04` | Xác định `road_curb` và biên `drivable` trong hẻm có xe máy đỗ sát lề | Vẽ `road_curb` bám mép bó vỉa/chân tường cố định và bật `occluded="1"` qua đoạn bị xe đỗ che; không vẽ vòng quanh thân xe | `VPTT · c02 f01–f20` | Hẻm - vạch mờ | Lab Coach Day 20 | `2026-12-04` |
