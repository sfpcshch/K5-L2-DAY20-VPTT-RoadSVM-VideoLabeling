# Guideline Road v1 · Team `VPTT` (`AI20K K5 · Lab Day 20`)

**Phiên bản:** `v1` (cập nhật có kiểm soát sau Task 5; mọi thay đổi đều gắn mã form đã được Coach duyệt) · **Đội ngũ:** `Team VPTT` (Nguyễn Khánh Tùng, Võ Tiến Phát, Phạm Đức Thọ, Đinh Thành Vinh).

## 1. Năm lớp nhãn chính & quy tắc thuộc tính (giữ từ v0, chuẩn hóa theo CR)

| Lớp (`label`) | Dạng CVAT | Thuộc tính bắt buộc & quy ước chuẩn hóa (`v1`) |
| :--- | :--- | :--- |
| `lane` | `polyline` | `position` (`L1,R1,L2,R2,other`), `style` (`solid,dashed`), `color` (`white,yellow,other`), `kind` (`single,double`). Bật `occluded="1"` qua đoạn che. |
| `drivable` | `polygon` | `area_type` (`direct,alternative`). Quy tắc *"đi được nếu đường trống"*, không khoét lỗ quanh xe khác; trong hẻm kéo tới mép bó vỉa cố định `[CR-VPTT-04]`. |
| `road_curb` | `polyline` | Không có thuộc tính riêng. Luôn bám mép bó vỉa/chân tường cố định, bật `occluded="1"` qua xe máy đỗ lấn lề `[CR-VPTT-04]`. |
| `traffic_light` | `box` | `color` (`red,yellow,green,off,unknown`), `type` (`vehicle,pedestrian,beacon`), `facing` (`front,side,back`). Không tách track riêng cho đồng hồ đếm ngược gắn cạnh đèn `[CR-VPTT-01]`. |
| `traffic_sign` | `box` | `group` (`prohibitory,mandatory,warning,information,supplementary,other`), `facing` (`front,side,back`). Biển địa danh giá long môn = `information`; biển mũi tên làn = `mandatory`; biển phụ = hộp riêng `supplementary` `[CR-VPTT-03]`. |

## 2. Năm quy tắc chuỗi frame cho video (đã cập nhật từ v0 → v1)

1. **Giữ một ID suốt clip (`QCV-21`):** Mỗi phần tử đường thực giữ duy nhất 1 `track id` từ khi xuất hiện đến khi ra khỏi khung hình; không gộp 2 đối tượng khác nhau vào 1 ID.
2. **Ngưỡng nối track khi bị xe máy/ô tô che khuất (`[CR-VPTT-02]`):** Khi vạch `lane` hoặc `road_curb` bị che tạm thời, **giữ nguyên ID cũ và bật `occluded="1"` nếu bị che tối đa `≤ 8 frame` liên tiếp (`1,6 giây` ở `5 fps`)** và phần vạch hai đầu thẳng hàng lệch `≤ 10 px`. Nếu bị che `> 8 frame` liên tiếp và không chắc vị trí cũ mới kết thúc và mở track mới.
3. **Vòng đời track (`QCV-24`):** Mở track ngay khi đèn/biển cao `≥ 8 px` hoặc vạch vào nửa dưới khung hình; đặt `outside="1"` ngay frame đối tượng rời khỏi khung hình.
4. **Keyframe & nội suy (`QCV-23`, `QC1-04`):** Đặt keyframe tại các mốc đổi hướng/tiến lại gần, kiểm lại toàn bộ frame nội suy để độ giật giữa 2 frame liên tiếp `≤ 10 px` và độ lệch tâm vạch `≤ 5 px`.
5. **Ổn định thuộc tính theo thời gian (`QCV-22`):** Chỉ đổi `traffic_light.color` tại đúng frame chuyển màu thực tế; tuyệt đối không để flicker qua lại giữa các frame liên tiếp.

## 3. Quy tắc bổ sung cho biển báo, đèn đếm ngược, hẻm & vùng không gán

- **`[CR-VPTT-01]` Đèn giao thông & đồng hồ đếm ngược:** Nếu đồng hồ đếm ngược gắn liền cạnh cụm đèn trên cùng giá đỡ, **không tạo hộp `beacon` riêng**; vẽ 1 hộp `traffic_light` cho cụm đèn chính (hoặc ôm gọn vỏ cụm đèn) để tránh nhân đôi track.
- **`[CR-VPTT-03]` Phân nhóm biển báo Việt Nam (`QCVN 41:2024/BGTVT`):**
  - Biển chỉ dẫn địa danh/khoảng cách nền xanh chữ trắng trên giá long môn (`Phố Lê Trọng Tấn`, `Đại lộ Thăng Long`, biển chỉ hướng vòng xuyến) → **`information`**.
  - Các tấm biển xanh chữ nhật/tròn chỉ hướng đi bắt buộc trên từng làn → **`mandatory`**.
  - Tấm biển phụ chữ nhật nhỏ gắn ngay dưới biển chính → tách hộp riêng với **`supplementary`**.
  - Chỉ dùng `other` khi biển hoàn toàn không thuộc 5 nhóm trên và bắt buộc ghi vào `edge_cases.csv`.
- **`[CR-VPTT-04]` Hẻm đông xe máy đỗ sát lề:** Không vẽ `road_curb` lượn quanh thân xe máy đang đỗ; vẽ đường nối trơn theo mép bó vỉa/chân tường cố định với `occluded="1"` tại đoạn bị che khuất.
- **Vùng không gán (cập nhật Loại D từ Task 5):** Chữ giờ/tốc độ/tọa độ GPS dashcam (`c01`, `y ≥ 620`); chữ watermark `"IN THIS VIDEO.."` góc dưới trái (`c04`, `y ≥ 660`); nắp ca-pô/taplo/gương chiếu hậu và tay lái xe gắn máy (`c02`); cần gạt nước & giọt mưa (`c07 f14`); biển quảng cáo cửa hàng hoặc hình phản chiếu trên kính/thùng xe.
