# Quỹ chuyển nhượng Kiều Thương

- `/` : app cộng tác viên (mã định danh, không có mã căn thật, không có SĐT chủ nhà)
- `/noibo` : app nội bộ (đủ mã thật + SĐT chủ nhà), dữ liệu mã hóa, cần mật khẩu

## Quy tắc cố định (không thay đổi)
1. Căn có ngày cập nhật trong 45 ngày LUÔN nằm đầu danh sách, ở mọi bộ lọc và mọi kiểu sắp xếp; căn cũ hơn nằm dưới.
2. Mặc định trong mỗi nhóm xếp giá rẻ → đắt.
3. Mọi thay đổi phải áp dụng đồng thời cho cả 2 app (`index.html` và `noibo/index.html`).
4. App cộng tác viên không bao giờ chứa mã căn thật hay SĐT chủ nhà.
5. App nội bộ có công cụ "Tính giao nhận": đọc ảnh phiếu giá ngay trên máy (không gửi ảnh đi), tiền giao nhận = giá bán − tiền còn phải đóng CĐT.
6. Phiếu dòng vốn (App nội bộ): đọc phiếu tính giá → số chủ đã đóng (các đợt đến hạn tới hôm nay), tiền giao nhận, thuế phí (2% số đã đóng + 1,5tr thủ tục + 1% phí sale), tải ảnh phiếu gửi khách. Phiếu giá lưu sẵn cho căn: noibo/pg/<mã CTV>.enc (mã hóa).
