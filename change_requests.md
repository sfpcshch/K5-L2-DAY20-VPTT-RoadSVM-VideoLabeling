# Nhật ký Form Đề xuất Sửa Guideline (Task 5) — Team `VPTT`

Nhóm gửi **4 form đề xuất** lên biểu mẫu của lớp (tương ứng các bất đồng loại B và C từ Task 4; tuyệt đối không sửa quy tắc bằng miệng).

## Danh sách Form & Kết quả duyệt của Coach

| Mã Form | Người đề xuất | Bằng chứng (đã che biển số/mặt/GPS) | Quy tắc v0 | Vấn đề ghi nhận | Quy tắc đề xuất (`v1`) | Ảnh hưởng nhãn đã gán | Trạng thái |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`CR-VPTT-01`** | Võ Tiến Phát | `c01 f01–f16` ([ec_c01_f10_blurred.jpg](evidence/ec_c01_f10_blurred.jpg)) | Vẽ box `traffic_light` sát vỏ đèn; chưa nhắc đồng hồ đếm ngược | `ann1` tách hộp đếm ngược `47` thành `beacon`, `ann2` gộp chung → `F1 = 0,8618` | Không tách track riêng cho ô đếm ngược gắn cạnh đèn; gộp chung khung cụm đèn (hoặc bỏ qua ô số rời nếu tách trụ hoàn toàn) | `traffic_light`: xoá 1 track thừa (`17` frame) ở `c01`, căn lại box `c01, c03` | **Approve** |
| **`CR-VPTT-02`** | Phạm Đức Thọ | `c01 f01–f10`, `c02 f06–f11` ([ec_c01_f10_blurred.jpg](evidence/ec_c01_f10_blurred.jpg), [ec_c02_f10_blurred.jpg](evidence/ec_c02_f10_blurred.jpg)) | Che ngắn thì nối ID + `occluded=1`, chưa có ngưỡng số frame | `ann1` nối qua đoạn xe che, `ann2` tách track gây **2 ID switch** & lệch `7,74 px` | Giữ ID cũ + `occluded=1` khi bị che `≤ 8 frame` liên tiếp (`1,6 s` ở `5 fps`) và hai đầu thẳng hàng `≤ 10 px`; che `> 8 frame` mới mở track mới | `lane`: gộp lại 2 track bị tách ở `c01, c02` (`4` track tổng cộng) | **Approve** |
| **`CR-VPTT-03`** | Nguyễn Khánh Tùng | `c01 f01–f16`, `c09, c10` ([ec_c01_f10_blurred.jpg](evidence/ec_c01_f10_blurred.jpg)) | Chia nhóm theo QCVN 41:2024; chưa minh họa biển ghép & biển làn trên giá long môn | `ann1` gán `information`/`mandatory`, `ann2` gán `other` → **`kappa = −0,2581`** | Biển chỉ dẫn địa danh nền xanh = `information`; biển mũi tên làn trên long môn = `mandatory`; biển phụ dưới = hộp riêng `supplementary` | `traffic_sign`: sửa `group` cho `3` track (`52` cặp frame) ở `c01`, rà `c09, c10` | **Need info → Revised → Approve** |
| **`CR-VPTT-04`** | Đinh Thành Vinh | `c02 f01–f20` ([ec_c02_f10_blurred.jpg](evidence/ec_c02_f10_blurred.jpg)) | Vẽ `road_curb` theo mép đường | Trong hẻm xe máy đỗ lề, `ann2` vẽ vòng theo xe đỗ hoặc bỏ qua → **`F1 = 0,5714`** | Luôn vẽ `road_curb` theo bó vỉa/chân tường cố định, bật `occluded=1` qua xe đỗ; `drivable` kéo tới mép bó vỉa đó | `road_curb` & `drivable`: sửa `2` track ở `c02` và kiểm tra lại `c08` | **Approve** |

### Ghi nhận vòng phản hồi `Need info` cho `CR-VPTT-03`
- **Lần gửi 1:** Coach trả trạng thái **`Need info`** với nhận xét: *"Đã có ảnh bằng chứng nhưng chưa ước lượng số track và lớp nhãn bị ảnh hưởng nếu đổi quy tắc."*
- **Lần bổ sung:** Nhóm bổ sung định lượng cụ thể (`3 track` biển giá long môn ở `c01`, tương ứng `52 cặp frame` có `kappa = -0,2581`, kèm rà soát `c09/c10`) → Coach chuyển trạng thái sang **`Approve`**.
