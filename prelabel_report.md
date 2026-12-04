# Báo cáo Đánh giá Pre-label (Task 2) — Team `VPTT`

**Nhóm:** `VPTT` · **Clip đánh giá chính:** `c03` (`Hải Phòng`, giao lộ có đèn, 20 frame) · **Clip đối chứng:** `c01`, `c02` · **Script kiểm chứng:** [`code/run_prelabel.py`](code/run_prelabel.py), [`code/eval_prelabel.py`](code/eval_prelabel.py).

## 1. Cấu hình mô hình theo từng lớp nhãn

| Lớp nhãn | Mô hình pre-label đã dùng | Vai trò & ghi chú kỹ thuật |
| :--- | :--- | :--- |
| `traffic_light` | **YOLO26s** (`yolo26s.pt`, COCO class `9`) + **ByteTrack** | Bắt khung cụm đèn trên giá long môn, chưa nhận được thuộc tính `color` (`unknown`) |
| `traffic_sign` | **YOLO26s** (COCO `11: stop sign`) + **SegFormer-B2 Cityscapes** (class `7`) | Kết hợp bắt biển báo; chưa phân loại 6 nhóm biển QCVN 41:2024 (`group="other"`) |
| `drivable`, `road_curb` | **SegFormer-B2 Cityscapes** (`nvidia/segformer-b2-finetuned-cityscapes-1024-1024`) | Lấy mask `road` (class `0`) làm polygon `drivable` và biên `road/sidewalk` làm `road_curb` |
| `lane` | **SegFormer-B2 road mask** + bộ tách vạch sơn HSV (trắng/vàng) | Lọc vạch sơn bên trong vùng đường chạy, gom theo tọa độ `y` thành polyline |

## 2. Kết quả đếm Giữ / Sửa / Xoá / Bỏ sót trên `c03` (8 track pre-label đầu tiên)

| Hạng mục | Số lượng | Tỉ lệ (trên 8 pre-track) | Chi tiết track cụ thể từ `eval_prelabel.py` |
| :--- | :---: | :---: | :--- |
| **Giữ (`Accept`)** | **0** | **0,0%** | Không có track nào đạt chuẩn ngay (các khung đúng vẫn thiếu `color`/`group` hoặc khoét lỗ quanh xe) |
| **Sửa (`Edit`)** | **4** | **50,0%** | `#1 drivable` (IoU `0,709`, bị khoét quanh ô tô); `#3 traffic_light` (`color: unknown -> green`); `#4 traffic_light` (`color: unknown -> yellow`); `#7 traffic_sign` (`group: other -> information`) |
| **Xoá (`Delete`)** | **4** | **50,0%** | `#2 road_curb` (bám nhầm mép xe máy giao hàng ở `f01–f10`); `#5 traffic_light` (track bị đứt ID từ `#3`); `#6 traffic_sign` (nhận nhầm thùng hàng/mũ bảo hiểm xe máy); `#8 traffic_sign` (biển hiệu nền) |
| **Bỏ sót (`Missed`)** | **3** | — | Người gán phải vẽ mới hoàn toàn: `#2 lane (L1)`, `#3 lane (L2)` bị ô tô trắng che phần lớn, `#4 road_curb` mép phải |
| **ID switch (trước khi sửa)** | **1** | — | Track `#3` (`f00–f01`) mất dấu tại `f02` rồi mở thành track mới `#5` (`f03–f19`) trên cùng một đèn xanh |

*Đối chứng thêm trên 2 overlap clip:*
- `c01` (`Hà Đông`, 23 pre-track): `0` giữ (`0,0%`), `4` sửa (`17,4%`), `19` xoá (`82,6%`), `9` bỏ sót, **`1` ID switch** — phần lớn các vạch/biển sinh thừa do phản quang taplo kính lái và chia nhỏ các tấm trên giá long môn.
- `c02` (`Quận 5`, 7 pre-track): `0` giữ (`0,0%`), `1` sửa (`14,3%`), `6` xoá (`85,7%`), `3` bỏ sót — bộ tách HSV nhận nhầm cụm đồng hồ tốc độ xe máy và vệt nắng thành 5 track `lane` giả.

## 3. Ba chỗ mô hình bỏ sót / sai điển hình trên cảnh Việt Nam (đưa vào `edge_cases.csv`)

1. **Bỏ sót hoàn toàn vạch làn trong bóng râm và đường ướt (`c03 f01–f20`, `c07 f01–f20`):** SegFormer-B2 + ngưỡng HSV bỏ sót toàn bộ vạch tim đường `L1` và vạch đứt `L2` ở `c03` khi ánh sáng chạng vạng và mật độ ô tô/xe máy che vạch cao, cũng như trên cao tốc mưa `c07`.
2. **Không đọc được màu đèn & đếm ngược trên đèn Việt Nam (`c03 f01–f20`, `c01 f01–f17`):** YOLO26s COCO trả về `color="unknown"`, thậm chí bỏ sót hoàn toàn cả 3 đèn tín hiệu trên giá long môn của `c01` vì đèn nhỏ ngang kiểu Việt Nam kèm hộp số đếm ngược.
3. **Khoét lỗ `drivable` quanh ô tô/xe máy và nhận nhầm phụ kiện xe máy thành biển báo (`c03 f01–f12`, `c02 f01–f20`):** Segmentation khoét lõm vùng xe đi được theo từng thân xe phía trước thay vì quy tắc *"đi được nếu đường trống"*; đồng thời SegFormer class `7` nhận nhầm thùng giao hàng trên xe máy (`c03 #6`) và nhãn dán kính góc phải (`c01 #17`) là `traffic_sign`.

## 4. Chốt phương án Pre-label cho Round 1

> **Quyết định:** Nhóm giữ tổ hợp **SegFormer-B2 Cityscapes + YOLO26s** làm pre-label nền cho Round 1 nhằm tận dụng khung `drivable`, `traffic_light` và biển lớn (`50%` track trên `c03` dùng lại được sau khi sửa), nhưng **tắt/xoá các track `lane` tự sinh trong hẻm (`c02`)** và bắt buộc người gán kiểm tra toàn bộ thuộc tính (`color`, `group`) cũng như gộp track bị đứt ID trước khi xuất XML.
