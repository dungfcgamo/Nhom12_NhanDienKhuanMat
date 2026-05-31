# Hướng Dẫn Cài Đặt và Chạy Project

## Yêu Cầu Hệ Thống
- Python 3.8 trở lên
- Webcam (cho chức năng nhận diện khuôn mặt)
- Kết nối Internet (để kết nối MongoDB Atlas)

## Cài Đặt

### 1. Tạo Virtual Environment (khuyến nghị)

```bash
# Linux/macOS
python3 -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

### 2. Cài Đặt Dependencies

```bash
pip install -r requirements.txt
```

### 3. Chạy Ứng Dụng

```bash
python run.py
```

## Cấu Trúc Project

```
NhanDienKhuonMat/
├── run.py                    # Main entry point - Dashboard chính
├── Checkin.py               # Điểm danh vào bằng khuôn mặt
├── Checkout.py              # Điểm danh ra bằng khuôn mặt
├── QLSK.py                  # Quản lý sự kiện
├── ThongKeSuKien.py         # Thống kê sự kiện
├── ThongKeSinhVienSuKien.py # Thống kê sinh viên tham gia sự kiện
├── LayDuLieuKhuonMat.py     # Thu thập dữ liệu khuôn mặt
├── HuanLuyenMoHinh.py       # Huấn luyện mô hình nhận diện
├── ThamGia.py               # Xem danh sách tham gia
├── embeddings.npy           # File lưu embedding vectors
├── requirements.txt         # Dependencies
├── dataset/                 # Thư mục chứa ảnh khuôn mặt sinh viên
├── Audio/                   # Thư mục chứa file âm thanh
└── static/                  # Thư mục chứa hình ảnh, icon
```

## Lưu Ý

1. **MongoDB Atlas**: Project sử dụng MongoDB Atlas (cloud), không cần cài MongoDB local
2. **Cross-Platform**: Code đã được sửa để chạy trên Windows, Linux và macOS
3. **Camera**: Đảm bảo webcam hoạt động trước khi sử dụng chức năng Checkin/Checkout

## Các Chức Năng Chính

| Chức năng | Mô tả |
|-----------|-------|
| Quản lý Sự Kiện | Thêm, sửa, xóa sự kiện |
| Thống kê Sự Kiện | Xem thống kê các sự kiện |
| Lấy dữ liệu khuôn mặt | Chụp ảnh khuôn mặt sinh viên |
| Huấn luyện mô hình | Tạo embedding vectors từ ảnh |
| Check-in | Điểm danh vào bằng nhận diện khuôn mặt |
| Check-out | Điểm danh ra bằng nhận diện khuôn mặt |
