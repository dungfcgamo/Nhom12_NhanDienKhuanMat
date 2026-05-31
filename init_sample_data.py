"""
Script tạo dữ liệu mẫu cho TinyMongo database
Chạy một lần để khởi tạo dữ liệu test
"""
from db_config import get_database
from datetime import datetime, timedelta

def create_sample_data():
    db = get_database()
    
    # Collection sự kiện
    sukien = db['sukien']
    
    # Collection sinh viên
    sinhvien = db['sinhvien']
    
    # Xóa dữ liệu cũ (nếu có)
    for doc in sukien.find():
        sukien.delete_one({"_id": doc["_id"]})
    for doc in sinhvien.find():
        sinhvien.delete_one({"_id": doc["_id"]})
    
    # Tạo dữ liệu sinh viên mẫu
    students_data = [
        {
            "mssv": "2051012001",
            "hoten": "Nguyễn Văn An",
            "lop": "20DHTH01",
            "nganh": "Công nghệ thông tin",
            "khoa": "Khoa Công nghệ Thông tin"
        },
        {
            "mssv": "2051012002",
            "hoten": "Trần Thị Bình",
            "lop": "20DHTH01",
            "nganh": "Công nghệ thông tin",
            "khoa": "Khoa Công nghệ Thông tin"
        },
        {
            "mssv": "2051012003",
            "hoten": "Lê Hoàng Cường",
            "lop": "20DHTH02",
            "nganh": "Công nghệ thông tin",
            "khoa": "Khoa Công nghệ Thông tin"
        },
        {
            "mssv": "2051012004",
            "hoten": "Phạm Minh Đức",
            "lop": "20DHTH02",
            "nganh": "An toàn thông tin",
            "khoa": "Khoa Công nghệ Thông tin"
        },
        {
            "mssv": "2051012005",
            "hoten": "Võ Thị Em",
            "lop": "20DHTH03",
            "nganh": "An toàn thông tin",
            "khoa": "Khoa Công nghệ Thông tin"
        }
    ]
    
    for student in students_data:
        sinhvien.insert_one(student)
    
    print(f"✓ Đã tạo {len(students_data)} sinh viên mẫu")
    
    # Tạo dữ liệu sự kiện mẫu
    events_data = [
        {
            "mask": "SK001",
            "tensk": "Hội thảo AI và Machine Learning",
            "ngaytochuc": (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d"),
            "ngayketthuc": (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d"),
            "tgianbatdau": "08:00",
            "tgianketthuc": "11:30",
            "vitri": "Tòa A",
            "hocki": "Học kì I",
            "namhoc": "2024-2025",
            "slthamgia": 5,
            "slcomat": 0,
            "trangthai": "Chưa diễn ra",
            "dssinhvien_thamgia": [
                {
                    "mssv": s["mssv"],
                    "hoten": s["hoten"],
                    "lop": s["lop"],
                    "nganh": s["nganh"],
                    "tgiancheck_in": None,
                    "tgiancheck_out": None,
                    "trangthai": "Chưa điểm danh",
                    "trangthai_chkin": None
                } for s in students_data
            ]
        },
        {
            "mask": "SK002",
            "tensk": "Workshop Thiết kế Web",
            "ngaytochuc": (datetime.now() + timedelta(days=14)).strftime("%Y-%m-%d"),
            "ngayketthuc": (datetime.now() + timedelta(days=14)).strftime("%Y-%m-%d"),
            "tgianbatdau": "13:30",
            "tgianketthuc": "17:00",
            "vitri": "Tòa B",
            "hocki": "Học kì I",
            "namhoc": "2024-2025",
            "slthamgia": 3,
            "slcomat": 0,
            "trangthai": "Chưa diễn ra",
            "dssinhvien_thamgia": [
                {
                    "mssv": s["mssv"],
                    "hoten": s["hoten"],
                    "lop": s["lop"],
                    "nganh": s["nganh"],
                    "tgiancheck_in": None,
                    "tgiancheck_out": None,
                    "trangthai": "Chưa điểm danh",
                    "trangthai_chkin": None
                } for s in students_data[:3]
            ]
        },
        {
            "mask": "12DHTH13",
            "tensk": "Seminar Khoa học Dữ liệu",
            "ngaytochuc": datetime.now().strftime("%Y-%m-%d"),
            "ngayketthuc": datetime.now().strftime("%Y-%m-%d"),
            "tgianbatdau": "09:00",
            "tgianketthuc": "12:00",
            "vitri": "Thư viện",
            "hocki": "Học kì I",
            "namhoc": "2024-2025",
            "slthamgia": 5,
            "slcomat": 2,
            "trangthai": "Đang diễn ra",
            "dssinhvien_thamgia": [
                {
                    "mssv": students_data[0]["mssv"],
                    "hoten": students_data[0]["hoten"],
                    "lop": students_data[0]["lop"],
                    "nganh": students_data[0]["nganh"],
                    "tgiancheck_in": "2024-01-16 09:05:00",
                    "tgiancheck_out": None,
                    "trangthai": "Đã điểm danh",
                    "trangthai_chkin": "Đã điểm danh vào"
                },
                {
                    "mssv": students_data[1]["mssv"],
                    "hoten": students_data[1]["hoten"],
                    "lop": students_data[1]["lop"],
                    "nganh": students_data[1]["nganh"],
                    "tgiancheck_in": "2024-01-16 09:10:00",
                    "tgiancheck_out": None,
                    "trangthai": "Đã điểm danh",
                    "trangthai_chkin": "Đã điểm danh vào"
                },
                {
                    "mssv": students_data[2]["mssv"],
                    "hoten": students_data[2]["hoten"],
                    "lop": students_data[2]["lop"],
                    "nganh": students_data[2]["nganh"],
                    "tgiancheck_in": None,
                    "tgiancheck_out": None,
                    "trangthai": "Chưa điểm danh",
                    "trangthai_chkin": None
                }
            ]
        }
    ]
    
    for event in events_data:
        sukien.insert_one(event)
    
    print(f"✓ Đã tạo {len(events_data)} sự kiện mẫu")
    print("\n✅ Khởi tạo dữ liệu mẫu thành công!")
    print("📁 Dữ liệu được lưu tại: ./data/nhandienkhuonmat/")

if __name__ == "__main__":
    create_sample_data()
