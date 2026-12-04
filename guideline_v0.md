# Guideline Road v0 · Team VPTT (`AI20K K5 · Lab Day 20`)

**Phiên bản:** `v0` (lập trước Round 1) · **Đội ngũ:** `Team VPTT` (Nguyễn Khánh Tùng, Võ Tiến Phát, Phạm Đức Thọ, Đinh Thành Vinh) · **Phạm vi:** 10 clip × 20 frame = 200 frame giao thông Việt Nam (`fps=5`, rộng `1280 px`).

## 1. Năm lớp nhãn chính & lý do lựa chọn (từ Road v2.0)

Nhóm chọn **5/9 lớp** cốt lõi của Road v2.0 (bỏ qua xe máy, ô tô, người đi bộ theo quy định không gán tác nhân chuyển động):

| Lớp (`label`) | Dạng CVAT | Thuộc tính bắt buộc | Lý do chọn cho 10 clip của Team VPTT |
| :--- | :--- | :--- | :--- |
| `lane` | `polyline` | `position` (`L1,R1,L2,R2,other`), `style` (`solid,dashed`), `color` (`white,yellow,other`), `kind` (`single,double`) | 6/10 clip có vạch làn rõ hoặc giao lộ có vạch (`c01,c03,c04,c05,c06,c07`); định vị tim đường và làn đang chạy |
| `drivable` | `polygon` | `area_type` (`direct,alternative`) | 2/10 clip là hẻm/đường nhỏ không vạch (`c02,c08`) và đường mưa (`c07`), buộc dùng vùng xe chạy để xác định hành lang an toàn |
| `road_curb` | `polyline` | *(không có)* | Phân tách mép đường/vỉa hè tại hẻm (`c02,c08`) và giao lộ đô thị (`c01,c04,c10`) nơi không có vạch sơn biên |
| `traffic_light` | `box` | `color` (`red,yellow,green,off,unknown`), `type` (`vehicle,pedestrian,beacon`), `facing` (`front,side,back`) | 3/10 clip là giao lộ có đèn ban ngày & ban đêm (`c01,c03,c04`); quyết định trực tiếp tín hiệu dừng/đi |
| `traffic_sign` | `box` | `group` (`prohibitory,mandatory,warning,information,supplementary,other`), `facing` (`front,side,back`) | 4/10 clip có nhiều biển báo hoặc biển giao lộ (`c09,c10,c01,c03`) theo QCVN 41:2024/BGTVT |

*Lưu ý:* Không gán `crosswalk`, `stop_line`, `road_arrow`, `road_text` trong bản `v0` để tập trung 100% thời gian Round 1 vào 5 lớp trên.

## 2. Năm quy tắc chuỗi frame cho video (Temporal Rules)

1. **Giữ một ID suốt clip (`QCV-21`):** Mỗi vật thể thực (vạch, bó vỉa, đèn, biển, vùng chạy) giữ duy nhất một `track id` từ frame đầu xuất hiện đến khi ra khỏi khung hình; không gộp 2 vật khác nhau vào 1 ID.
2. **Xử lý bị xe máy/ô tô che khuất (`occluded`):** Khi vạch làn hoặc mép đường bị xe máy/ô tô che một phần, nối liền polyline qua phần bị che và bật cờ `occluded="1"`. Nếu bị che khuất hoàn toàn lâu hơn vài frame mà không chắc vị trí cũ, tạm kết thúc hoặc mở track mới *(quy tắc số frame tối đa chưa chốt rõ ở v0 — cần theo dõi ở Task 3–5)*.
3. **Vòng đời track (`QCV-24`):** Mở track ngay khi biển/đèn đạt chiều cao `≥ 8 px` hoặc vạch vào nửa dưới khung hình; đặt `outside="1"` ở frame ngay sau khi vật rời khỏi khung hình.
4. **Keyframe & nội suy (`QCV-23`, `QC1-04`):** Đặt keyframe tại điểm đổi hướng/đổi góc nhìn và để CVAT nội suy tuyến tính phần giữa; chỉnh sửa frame lệch để độ giật giữa 2 frame liền nhau `≤ 10 px` và độ lệch tâm vạch `≤ 5 px`.
5. **Ổn định thuộc tính theo thời gian (`QCV-22`):** Chỉ đổi thuộc tính `traffic_light.color` tại đúng frame đèn chuyển màu ngoài thực tế; không để thuộc tính nhảy qua lại (`flicker`) giữa các frame liên tiếp.

## 3. Vùng không gán & ca còn chưa rõ ở v0

- **Vùng không gán:** Dòng chữ giờ, ngày, tốc độ, tọa độ GPS do dashcam in ở cạnh dưới/góc hình (`c01`); nắp ca-pô/bảng táp-lô phản chiếu trên kính lái; cần gạt nước và giọt mưa bám kính (`c07`); hình biển báo hoặc đèn phản chiếu trên kính/thùng xe.
- **Ca còn chưa rõ ở v0 (ghi nhận trước Round 1):**
  1. Ô số đếm ngược cạnh cụm đèn giao thông (`c01`, `c03`): gộp chung một hộp `traffic_light` hay tách hộp riêng?
  2. Vạch `lane` bị xe máy che kín nhiều frame liên tiếp (`c01`, `c02`): che tối đa bao nhiêu frame thì vẫn nối ID cũ?
  3. Biển ghép nhiều làn/biển chỉ dẫn tổng hợp và biển phụ chữ nhật bên dưới (`c09`, `c10`): xếp `group` nào và có tách hộp `supplementary` không?
  4. Hẻm có xe máy đỗ kín lề (`c02`, `c08`): `road_curb` vẽ sát mép tường/vỉa hè gốc hay vẽ lùi theo thân xe đang đỗ?
