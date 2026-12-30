# Khung game đào tạo

Khung game dựng sẵn để biến quy định, quy trình của một đơn vị thành game chơi trên máy tính và điện thoại. Chỉ cần viết nội dung vào `du-lieu.json`, không phải sửa code. Muốn đổi giao diện thì đặt `giao-dien.css` và logo cạnh `du-lieu.json`.

| File | Việc |
|---|---|
| `khung/*.html` | 5 game lớn (`hanh-trinh`, `dieu-tra`, `dieu-hanh`, `dau-tri`, `duong-dai`) và 8 trò nhỏ |
| `mau/*/du-lieu.json` | Nội dung mẫu của từng game |
| `mau/dieu-hanh/giao-dien.css` | Mẫu giao diện riêng: màu, font, kiểu khối |
| `dong-goi.py` | Kiểm tra nội dung (với `duong-dai` còn tự chơi thử hàng nghìn ván để bắt game lệch) rồi ghép thành một file `game.html`. Nếu `du-lieu.json` có mục `kienThuc` (các ý trong tài liệu, xếp hạng bắt buộc / nền / tra cứu) thì đối chiếu thêm: ý bắt buộc nào chưa có trong game là báo lỗi, và ghi bảng tổng hợp vào `do-phu.md` |
| `anh.py` | Liệt kê ảnh cần tạo, rồi gắn ảnh vào đúng chỗ |

## Dùng

```bash
python dong-goi.py mau/dieu-tra     # tạo mau/dieu-tra/game.html
python anh.py ke mau/dieu-tra       # liệt kê ảnh cần tạo
python anh.py gan mau/dieu-tra      # gắn ảnh đã đặt vào thư mục
```

Chỉ cần Python 3, không cài thêm gì. Quy định trong các mẫu là tự soạn để minh họa, không phải của công ty nào. Font Chakra Petch trong mẫu theo giấy phép SIL Open Font License 1.1.
