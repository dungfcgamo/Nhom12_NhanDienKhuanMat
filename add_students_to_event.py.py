from db_config import get_database

# Kết nối database
db = get_database()
students = db['sinhvien']
events = db['sukien']

# Lấy tất cả sinh viên
all_students = list(students.find())
print(f"Tổng số sinh viên: {len(all_students)}")

# Tạo danh sách sinh viên cho sự kiện
student_list = []
for sv in all_students:
    student_list.append({
        "mssv": sv["mssv"],
        "hoten": sv["hoten"],
        "lop": sv["lop"],
        "nganh": sv["nganh"],
        "tgiancheck_in": None,
        "tgiancheck_out": None,
        "trangthai": "Chưa điểm danh",
        "trangthai_chkin": None
    })

# Cập nhật vào sự kiện (thay MASK_EVENT bằng mã sự kiện của bạn)
MASK_EVENT = "12DHTH13"  # hoặc mã sự kiện mới

result = events.update_one(
    {"mask": MASK_EVENT},
    {"$set": {
        "dssinhvien_thamgia": student_list,
        "slthamgia": len(student_list),
        "trangthai": "Đang diễn ra"
    }}
)

if result.modified_count > 0:
    print(f"Đã thêm {len(student_list)} sinh viên vào sự kiện {MASK_EVENT}")
else:
    print("Cập nhật thất bại")