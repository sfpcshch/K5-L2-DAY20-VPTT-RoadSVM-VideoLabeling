# Retro Nhóm & Ôn tập Exit Ticket (Mục 10) — Team `VPTT`

## 1. Ba câu Retro của nhóm `VPTT`

1. **Chỉ số nào làm nhóm bất ngờ nhất, vì sao?**
   - **Cohen's kappa trên thuộc tính `traffic_sign.group` ở Round 1 (`−0,2581` trên `c01`, chỉ khớp `7,7%` trong 52 cặp frame)**, dù F1 phát hiện khung `traffic_sign` đạt `0,8667`. Bài học là đồng thuận khung bao (`F1`) không đảm bảo đồng thuận ngữ nghĩa thuộc tính; nếu không tách Cohen's kappa cho từng thuộc tính, lỗi hiểu sai nhóm biển địa danh/phân làn Việt Nam sẽ lọt qua vòng kiểm tra.
2. **Quy tắc nào trong guideline thay đổi nhiều nhất từ `v0` sang `v1`?**
   - Quy tắc **xử lý vạch bị che khuất (`CR-VPTT-02`)** và **phân nhóm biển giá long môn & bó vỉa hẻm (`CR-VPTT-03`, `CR-VPTT-04`)**. Ở `v0`, nhóm chỉ viết định tính *"che ngắn thì nối liền"*; sang `v1`, nhóm chốt định lượng **ngưỡng tối đa `≤ 8 frame` (`1,6 s` ở `5 fps`) và độ lệch nối `≤ 10 px`** cùng quy ước bám bó vỉa cố định trong hẻm, giúp xoá sạch `2` ID switch và nâng `road_curb F1` từ `0,5714` lên `0,9262`.
3. **Nếu thu thập lại dữ liệu, nhóm sẽ thay đổi gì?**
   - Sẽ lọc trước độ cao camera và góc máy ở hẻm hẹp (`c02` gắn camera hơi thấp nên đồng hồ và gương chiếu hậu xe máy chiếm ~35% cạnh dưới khung hình, che một phần vạch gần xe và cần làm mờ phản chiếu trong gương), đồng thời rà nhanh video 4s quanh giao lộ trước khi cắt để chắc chắn mọi clip giao lộ đều có đèn tín hiệu rõ ngay từ `f01` (như lần chỉnh `c01` từ `00:00:30` sang `00:01:31`).

---

## 2. Kiểm chứng tính tay 3 nội dung Exit Ticket (Mục 10 & 11)

1. **Tính `F1` từ số nhãn khớp (`compute_iaa.py --self-test`):**
   - Ví dụ kiểm thử trong `self_test()`: `TP = 5`, `FP = 1`, `FN = 1` → `Precision = 5/6 = 0,8333`, `Recall = 5/6 = 0,8333`, `F1 = 2·P·R/(P+R) = 0,8333` (khớp tuyệt đối kết quả script).
2. **Đếm `flicker` trên chuỗi frame (`QCV-22`):**
   - Chuỗi màu đèn của 1 track qua 5 frame là `red -> green -> red -> red -> red`: xuất hiện 1 lần nhảy qua lại phi vật lý (`red -> green -> red` tại `f02`), nên `flicker = 1` (script trả về `flicker_total = 1`). Ngược lại, chuyển màu thật `green -> yellow -> red` không tạo dao động `A -> B -> A` nên `flicker = 0`.
3. **Chọn nguồn video hợp lệ (`QCD-25`):**
   - Hợp lệ: video tự quay bởi **người ngồi sau/hành khách** (không phải người lái), camera hành trình có đồng ý của chủ xe, hoặc video YouTube có ghi rõ **Creative Commons Attribution license (reuse allowed)**.
   - Bị loại: video quay khi người quay đang lái xe (`0/10` điểm thu thập), video YouTube mang giấy phép **Standard YouTube License**, hoặc video TikTok/Facebook đăng lại không rõ chủ sở hữu.
