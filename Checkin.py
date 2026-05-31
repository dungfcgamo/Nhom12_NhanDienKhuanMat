import os
import sys
import cv2
import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
from db_config import get_database
import csv
from datetime import datetime
from keras_facenet import FaceNet
from mtcnn import MTCNN
from scipy.spatial.distance import cosine
import faiss
try:
    from swin_model import SwinFaceExtractor
    USE_SWIN = True
except ImportError:
    USE_SWIN = False
import threading
import pygame
import time
import platform
import customtkinter as ctk

# Lấy đường dẫn thư mục chứa script hiện tại
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)

# Cấu hình theme
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

# Kết nối tới Database
db = get_database()
students = db['sinhvien']
events = db['sukien']

# Biến global
current_event = None
treeview = None
recognized_students = set()
attendance_data = []
display_timer = None
current_mssv = None
root = None
camera_label = None
info_frame = None
student_image_label = None
label_name = None
label_mssv = None
label_time = None
camera_running = False
cap = None

# Load embedding vectors
# Khởi tạo mô hình
try:
    if USE_SWIN:
        embedder = SwinFaceExtractor()
        embeddings_file = 'embeddings_swin.npy'
        print("Đã khởi tạo Swin Transformer và MTCNN thành công")
    else:
        embedder = FaceNet()
        embeddings_file = 'embeddings.npy'
        print("Đã khởi tạo FaceNet và MTCNN thành công")
    
    detector = MTCNN()
except Exception as e:
    print(f"Lỗi khởi tạo model: {e}")
    embedder = None
    detector = None

# Load embedding vectors
try:
    if not os.path.exists(embeddings_file) and USE_SWIN:
        print(f"Cảnh báo: Không tìm thấy {embeddings_file}, chuyển về dùng embeddings.npy")
        embeddings_file = 'embeddings.npy'
        
    student_embeddings = np.load(embeddings_file, allow_pickle=True).item()
    if not isinstance(student_embeddings, dict):
        student_embeddings = {}
    print(f"Đã load embeddings cho {len(student_embeddings)} sinh viên từ {embeddings_file}")
except Exception as e:
    print(f"Lỗi load embeddings: {e}")
    student_embeddings = {}

# Khởi tạo FAISS Index
embed_dim = 768 if USE_SWIN else 512
index = faiss.IndexFlatL2(embed_dim)
mssv_list = []
if student_embeddings:
    vectors = np.array(list(student_embeddings.values()), dtype=np.float32)
    faiss.normalize_L2(vectors)
    index.add(vectors)
    mssv_list = list(student_embeddings.keys())
    print(f"Đã đưa {len(mssv_list)} vector vào FAISS Index")

def is_blur(face_img, threshold=80.0):
    gray = cv2.cvtColor(face_img, cv2.COLOR_BGR2GRAY)
    variance = cv2.Laplacian(gray, cv2.CV_64F).var()
    return variance < threshold

def is_spoofing(face_img):
    gray = cv2.cvtColor(face_img, cv2.COLOR_BGR2GRAY)
    f = np.fft.fft2(gray)
    fshift = np.fft.fftshift(f)
    rows, cols = gray.shape
    crow, ccol = rows//2, cols//2
    # Mask out low frequencies
    fshift[max(0, crow-15):min(rows, crow+15), max(0, ccol-15):min(cols, ccol+15)] = 0
    f_ishift = np.fft.ifftshift(fshift)
    img_back = np.fft.ifft2(f_ishift)
    img_back = np.abs(img_back)
    score = np.mean(img_back)
    # Ảnh giả mạo (in/màn hình) thường mất chi tiết tần số cao, điểm số sẽ thấp
    return score < 5.0

def create_embedding(face_img):
    if embedder is None:
        raise RuntimeError("Embedder model is not initialized")
    if USE_SWIN:
        return embedder.create_embedding(face_img)
    else:
        face_img_resized = cv2.resize(face_img, (160, 160))
        return embedder.embeddings([face_img_resized])[0]

def select_event():
    events_list = list(events.find({"trangthai": "Đang diễn ra"}))
    
    if not events_list:
        messagebox.showerror("Lỗi", "Không có sự kiện đang diễn ra!\nVui lòng tạo sự kiện mới trong QLSK.py")
        return None
    
    select_window = ctk.CTkToplevel(root)
    select_window.title("Chọn sự kiện")
    select_window.geometry("500x400")
    select_window.transient(root)
    select_window.grab_set()
    
    selected_event = tk.StringVar()
    
    ctk.CTkLabel(select_window, text="CHỌN SỰ KIỆN", font=("Segoe UI", 18, "bold")).pack(pady=20)
    
    listbox_frame = ctk.CTkFrame(select_window)
    listbox_frame.pack(padx=20, pady=10, fill=tk.BOTH, expand=True)
    
    listbox = tk.Listbox(listbox_frame, font=("Segoe UI", 12), bg="#2B2B2B", fg="white", 
                          selectbackground="#4CAF50", selectforeground="white", height=8)
    listbox.pack(fill=tk.BOTH, expand=True)
    
    for event in events_list:
        listbox.insert(tk.END, f"{event['mask']} - {event['tensk']}")
    
    def on_select():
        if listbox.curselection():
            index = listbox.curselection()[0]
            selected_event.set(events_list[index]['mask'])
            select_window.destroy()
    
    ctk.CTkButton(select_window, text="XÁC NHẬN", command=on_select, 
                  height=40, font=("Segoe UI", 14, "bold"),
                  fg_color="#4CAF50", hover_color="#45A049").pack(pady=20)
    
    root.wait_window(select_window)
    
    if selected_event.get():
        return selected_event.get()
    return None

def update_attendance(mssv, time_check_in, trang_thai):
    global current_event
    if not current_event:
        return
        
    result = events.update_one(
        {'mask': current_event},
        {
            '$set': {
                f'dssinhvien_thamgia.$[elem].tgiancheck_in': time_check_in,
                f'dssinhvien_thamgia.$[elem].trangthai_chkin': trang_thai,
                f'dssinhvien_thamgia.$[elem].trangthai': 'Đã điểm danh'
            }
        },
        array_filters=[{'elem.mssv': mssv}]
    )
    
    if getattr(result, 'modified_count', 0) > 0:
        update_slcomat()
        print(f"Đã cập nhật điểm danh cho MSSV: {mssv}")
        
def update_slcomat():
    if not current_event:
        return
        
    event = events.find_one({'mask': current_event})
    if event and 'dssinhvien_thamgia' in event:
        comat = sum(1 for sv in event['dssinhvien_thamgia'] 
                   if sv.get('tgiancheck_in') is not None)
        events.update_one(
            {'mask': current_event},
            {'$set': {'slcomat': comat}}
        )

def update_time():
    if label_time and label_time.winfo_exists():
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        try:
            label_time.configure(text=current_time)
            root.after(1000, update_time)
        except Exception:
            pass

def load_data_by_mssv(mssv):
    global recognized_students, label_name, label_mssv, student_image_label, display_timer, current_mssv

    # Kiểm tra nếu đã điểm danh rồi thì không xử lý lại
    if mssv in recognized_students:
        print(f"MSSV {mssv} đã được điểm danh trước đó")
        return
    
    print(f"Đang xử lý MSSV: {mssv}")
    current_mssv = mssv
    student = students.find_one({"mssv": mssv})
    
    if student:
        print(f"Tìm thấy sinh viên: {student['hoten']}")
        
        # Cập nhật tên và MSSV lên giao diện
        try:
            if label_name and label_name.winfo_exists():
                label_name.configure(text=student['hoten'])
                print(f"Đã cập nhật tên: {student['hoten']}")
            if label_mssv and label_mssv.winfo_exists():
                label_mssv.configure(text=student['mssv'])
                print(f"Đã cập nhật MSSV: {student['mssv']}")
        except Exception as e:
            print(f"Lỗi cập nhật label: {e}")
        
        # Hiển thị ảnh sinh viên (tìm bất kỳ ảnh nào trong thư mục)
        try:
            student_folder = os.path.join("dataset", mssv)
            if os.path.exists(student_folder):
                # Tìm file ảnh đầu tiên trong thư mục
                img_files = [f for f in os.listdir(student_folder) if f.endswith(('.jpg', '.png', '.jpeg'))]
                if img_files:
                    image_path = os.path.join(student_folder, img_files[0])
                    print(f"Tìm thấy ảnh: {image_path}")
                    img = Image.open(image_path).resize((150, 150))
                    imgtk = ImageTk.PhotoImage(img)
                    if student_image_label and student_image_label.winfo_exists():
                        student_image_label.imgtk = imgtk
                        student_image_label.configure(image=imgtk)
                else:
                    print(f"Không tìm thấy ảnh trong thư mục {student_folder}")
        except Exception as e:
            print(f"Lỗi hiển thị ảnh: {e}")
        
        # Hiển thị khung thông tin
        try:
            if info_frame and info_frame.winfo_exists():
                info_frame.pack(side=tk.RIGHT, padx=30, pady=10, fill=tk.Y)
                info_frame.lift()  # Đưa lên trước
                root.update_idletasks()
                
                # Tự động ẩn sau 5 giây
                if display_timer:
                    root.after_cancel(display_timer)
                display_timer = root.after(5000, lambda: info_frame.pack_forget())
        except Exception as e:
            print(f"Lỗi hiển thị info_frame: {e}")
        
        # Cập nhật database
        check_in_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        update_attendance(mssv, check_in_time, 'Đã điểm danh vào')

        date, time_val = check_in_time.split()
        save_attendance(student.get('hoten', ''), student.get('lop', ''), 
                       student.get('mssv', ''), date, time_val, "Đã điểm danh vào")

        recognized_students.add(mssv)
        
        # Phát âm thanh
        try:
            play_sound(moivao_sound)
        except Exception as e:
            print(f"Lỗi phát âm thanh: {e}")
    else:
        print(f"Không tìm thấy sinh viên với MSSV: {mssv}")

def save_attendance(hoten, lop, mssv, date, time_val, status):
    global attendance_data
    for i, data in enumerate(attendance_data):
        if data[2] == mssv:
            attendance_data[i] = (hoten, lop, mssv, date, time_val, status)
            break
    else:
        attendance_data.append((hoten, lop, mssv, date, time_val, status))

def open_attendance_window():
    if not root:
        return
        
    attendance_window = ctk.CTkToplevel(root)
    attendance_window.title("Danh sách điểm danh")
    attendance_window.geometry("1100x500")
    
    ctk.CTkLabel(attendance_window, text="DANH SÁCH SINH VIÊN ĐÃ ĐIỂM DANH", 
                 font=("Segoe UI", 18, "bold")).pack(pady=15)
    
    frame_tree = ctk.CTkFrame(attendance_window)
    frame_tree.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
    
    global treeview
    treeview = ttk.Treeview(frame_tree, 
                           columns=("Họ tên", "Lớp", "MSSV", "Ngày vào", "Giờ vào", "Trạng thái"),
                           show="headings", height=15)
    
    for col in ("Họ tên", "Lớp", "MSSV", "Ngày vào", "Giờ vào", "Trạng thái"):
        treeview.heading(col, text=col)
        treeview.column(col, width=150)
    
    treeview.pack(fill=tk.BOTH, expand=True)
    
    scrollbar = ttk.Scrollbar(frame_tree, orient=tk.VERTICAL, command=treeview.yview)
    treeview.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    for data in attendance_data:
        treeview.insert("", "end", values=data)
    
    btn_frame = ctk.CTkFrame(attendance_window)
    btn_frame.pack(pady=15)
    
    ctk.CTkButton(btn_frame, text="XUẤT FILE CSV", command=export_attendance_to_csv,
                  font=("Segoe UI", 13), fg_color="#4CAF50", hover_color="#45A049",
                  width=150, height=40).pack(side=tk.LEFT, padx=10)
    
    ctk.CTkButton(btn_frame, text="ĐÓNG", command=attendance_window.destroy,
                  font=("Segoe UI", 13), fg_color="#F44336", hover_color="#D32F2F",
                  width=150, height=40).pack(side=tk.LEFT, padx=10)

def export_attendance_to_csv():
    if not attendance_data:
        messagebox.showwarning("Cảnh báo", "Chưa có thông tin điểm danh!")
        return

    try:
        filename = f"diemdanh_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        with open(filename, "w", newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["Họ tên", "Lớp", "MSSV", "Ngày vào", "Giờ vào", "Trạng thái"])
            for data in attendance_data:
                writer.writerow(data)
        messagebox.showinfo("Thông báo", f"Xuất file thành công: {filename}")
    except Exception as e:
        messagebox.showerror("Lỗi", f"Lỗi xuất file: {e}")

def release_camera():
    global cap, camera_running
    camera_running = False
    if cap is not None:
        cap.release()
        cap = None

def recognize_face():
    global cap, camera_running, current_event
    
    if not current_event:
        messagebox.showwarning("Cảnh báo", "Vui lòng chọn sự kiện trước!")
        return
    
    release_camera()
    
    cam_source = 0
    if os.path.exists('camera_config.txt'):
        with open('camera_config.txt', 'r') as f:
            url = f.read().strip()
            if url: cam_source = url
            
    cap = cv2.VideoCapture(cam_source)
    if not cap.isOpened():
        messagebox.showerror("Lỗi", "Không thể mở camera!")
        return
    
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 30)
    
    camera_running = True
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    last_unknown_sound_time = time.time()
    
    print("Camera đã mở, bắt đầu nhận diện...")

    def update_frame():
        nonlocal last_unknown_sound_time
        
        if not hasattr(update_frame, "frame_count"):
            update_frame.frame_count = 0
            update_frame.cached_faces = []
            
        if not camera_running or cap is None:
            return
            
        try:
            ret, frame = cap.read()
            if not ret:
                root.after(10, update_frame)
                return

            # Xoay dọc nếu dùng Camera điện thoại
            if isinstance(cam_source, str):
                frame = cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)

            display_frame = frame.copy()
            update_frame.frame_count += 1
            
            # Tối ưu tốc độ: Chỉ nhận diện khuôn mặt mỗi 3 frame
            if update_frame.frame_count % 3 == 0:
                update_frame.cached_faces = []
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = face_cascade.detectMultiScale(gray, 1.3, 5)

                for (x, y, w, h) in faces:
                    face_roi = frame[y:y+h, x:x+w]
                    
                    if face_roi.size == 0:
                        continue
                        
                    # 1. Kiểm tra ảnh mờ
                    if is_blur(face_roi):
                        cv2.putText(display_frame, "ANH MO", (x, y-10), 
                                  cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 165, 255), 2)
                        cv2.rectangle(display_frame, (x, y), (x+w, y+h), (0, 165, 255), 2)
                        continue
                        
                    # 2. Kiểm tra giả mạo (Anti-Spoofing)
                    if is_spoofing(face_roi):
                        cv2.putText(display_frame, "GIA MAO", (x, y-10), 
                                  cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                        cv2.rectangle(display_frame, (x, y), (x+w, y+h), (0, 0, 255), 2)
                        continue
                        
                    try:
                        face_embedding = create_embedding(face_roi)
                    except Exception as e:
                        continue

                    # 3. Tìm kiếm bằng FAISS
                    best_match = None
                    is_valid = False
                    
                    if len(mssv_list) > 0:
                        face_embedding_np = np.array([face_embedding], dtype=np.float32)
                        faiss.normalize_L2(face_embedding_np)
                        D, I = index.search(face_embedding_np, 1)
                        
                        if I[0][0] != -1:
                            # FAISS L2 khoảng cách vector chuẩn hoá = 2 * (1 - cosine_similarity)
                            cosine_dist = D[0][0] / 2
                            threshold = 0.4 if USE_SWIN else 0.2
                            if cosine_dist < threshold:
                                best_match = mssv_list[I[0][0]]
                                is_valid = True
                    
                    update_frame.cached_faces.append({
                        'box': (x, y, w, h),
                        'match': best_match,
                        'is_valid': is_valid
                    })

            # Vẽ bounding box từ cache (giúp camera mượt mà không bị giật)
            for face_data in update_frame.cached_faces:
                x, y, w, h = face_data['box']
                best_match = face_data['match']
                
                if face_data['is_valid']:
                    # Kiểm tra đã điểm danh chưa
                    event = events.find_one({'mask': current_event})
                    already_checked = False
                    
                    if event:
                        for sv in event.get('dssinhvien_thamgia', []):
                            if sv.get('mssv') == best_match and sv.get('tgiancheck_in'):
                                already_checked = True
                                break
                    
                    if already_checked:
                        cv2.putText(display_frame, f"{best_match} - DA DIEM DANH", (x, y-10), 
                                  cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
                        cv2.rectangle(display_frame, (x, y), (x+w, y+h), (0, 255, 255), 2)
                    else:
                        if best_match not in recognized_students:
                            print(f"Nhận diện thành công: {best_match}")
                            # Cập nhật giao diện trên luồng chính
                            root.after(0, lambda m=best_match: load_data_by_mssv(m))
                        
                        cv2.putText(display_frame, best_match, (x, y-10), 
                                  cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                        cv2.rectangle(display_frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                else:
                    current_time = time.time()
                    if current_time - last_unknown_sound_time >= 3:
                        play_sound(khongxacdinh_sound)
                        last_unknown_sound_time = current_time
                    
                    cv2.putText(display_frame, "KHONG XAC DINH", (x, y-10), 
                              cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                    cv2.rectangle(display_frame, (x, y), (x+w, y+h), (0, 0, 255), 2)

            # Hiển thị frame lên giao diện
            display_frame_rgb = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
            height, width = display_frame_rgb.shape[:2]
            max_width = 540
            max_height = 580
            
            scale = min(max_width/width, max_height/height)
            new_width = int(width * scale)
            new_height = int(height * scale)
            
            display_frame_rgb = cv2.resize(display_frame_rgb, (new_width, new_height))
            
            background = np.zeros((max_height, max_width, 3), dtype=np.uint8)
            y_offset = (max_height - new_height) // 2
            x_offset = (max_width - new_width) // 2
            background[y_offset:y_offset+new_height, x_offset:x_offset+new_width] = display_frame_rgb
            
            img_pil = Image.fromarray(background)
            imgtk = ImageTk.PhotoImage(image=img_pil)
            
            if camera_label and camera_label.winfo_exists():
                camera_label.imgtk = imgtk
                camera_label.config(image=imgtk)
                
        except Exception as e:
            print(f"Lỗi trong update_frame: {e}")
        
        if camera_running:
            root.after(30, update_frame)

    update_frame()

def stop_camera():
    global camera_running
    camera_running = False
    release_camera()
    if camera_label and camera_label.winfo_exists():
        camera_label.config(image='')
    print("Đã dừng camera")

def close_app():
    stop_camera()
    try:
        root.quit()
        root.destroy()
    except Exception:
        pass

# Khởi tạo pygame
try:
    pygame.mixer.init()
except Exception:
    pass

moivao_sound = os.path.join("Audio", "moivao.mp3")
khongxacdinh_sound = os.path.join("Audio", "khongxacdinh.mp3")

def play_sound(sound_file):
    try:
        if os.path.exists(sound_file):
            sound = pygame.mixer.Sound(sound_file)
            sound.play()
    except Exception as e:
        print(f"Lỗi phát âm thanh: {e}")

def start_checkin():
    global current_event
    
    stop_camera()
    
    current_event = select_event()
    if current_event:
        messagebox.showinfo("Thông báo", f"Đã chọn sự kiện: {current_event}\nCamera sẽ khởi động...")
        root.after(1000, recognize_face)
    else:
        messagebox.showwarning("Cảnh báo", "Chưa chọn sự kiện!")

def main():
    global root, camera_label, info_frame, student_image_label, label_name, label_mssv, label_time

    root = ctk.CTk()
    root.title("HỆ THỐNG ĐIỂM DANH - CHECK-IN")
    root.geometry("1100x750")
    root.protocol("WM_DELETE_WINDOW", close_app)
    
    # Header
    header_frame = ctk.CTkFrame(root, height=70, fg_color="#2E7D32", corner_radius=0)
    header_frame.pack(fill=tk.X)
    header_frame.pack_propagate(False)
    
    ctk.CTkLabel(header_frame, text="ĐIỂM DANH VÀO SỰ KIỆN", 
                 font=("Segoe UI", 24, "bold"), text_color="white").pack(expand=True)
    
    # Main container
    main_container = ctk.CTkFrame(root, fg_color="#1A1A2A")
    main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
    
    # Left frame - Camera
    left_frame = ctk.CTkFrame(main_container, fg_color="#0F0F1A", corner_radius=15)
    left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
    
    ctk.CTkLabel(left_frame, text="CAMERA", font=("Segoe UI", 16, "bold"),
                 text_color="#4CAF50").pack(pady=10)
    
    camera_frame = ctk.CTkFrame(left_frame, width=540, height=580, fg_color="black", corner_radius=10)
    camera_frame.pack(padx=15, pady=10)
    camera_frame.pack_propagate(False)
    
    camera_label = tk.Label(camera_frame, bg='black')
    camera_label.pack(fill=tk.BOTH, expand=True)
    
    # Right frame - Info
    right_frame = ctk.CTkFrame(main_container, width=320, fg_color="#0F0F1A", corner_radius=15)
    right_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
    right_frame.pack_propagate(False)
    
    ctk.CTkLabel(right_frame, text="THÔNG TIN SINH VIÊN", 
                 font=("Segoe UI", 16, "bold"), text_color="#4CAF50").pack(pady=15)
    
    # Info frame (ẩn ban đầu)
    info_frame = ctk.CTkFrame(right_frame, fg_color="#252540", corner_radius=10)
    info_frame.pack(padx=15, pady=10, fill=tk.X)
    info_frame.pack_forget()
    
    student_image_label = tk.Label(info_frame, bg="#252540")
    student_image_label.pack(pady=10)
    
    ctk.CTkLabel(info_frame, text="HỌ VÀ TÊN", font=("Segoe UI", 12), text_color="#888888").pack()
    label_name = ctk.CTkLabel(info_frame, text="", font=("Segoe UI", 16, "bold"), text_color="white")
    label_name.pack(pady=5)
    
    ctk.CTkLabel(info_frame, text="MÃ SỐ SINH VIÊN", font=("Segoe UI", 12), text_color="#888888").pack()
    label_mssv = ctk.CTkLabel(info_frame, text="", font=("Segoe UI", 16, "bold"), text_color="#4CAF50")
    label_mssv.pack(pady=5)
    
    # Buttons frame
    btn_frame = ctk.CTkFrame(root, fg_color="transparent")
    btn_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=20)
    
    ctk.CTkButton(btn_frame, text="BẮT ĐẦU CHECK-IN", command=start_checkin,
                  font=("Segoe UI", 16, "bold"), fg_color="#4CAF50", hover_color="#45A049",
                  height=50, width=200).pack(side=tk.LEFT, padx=20)
    
    ctk.CTkButton(btn_frame, text="DANH SÁCH ĐÃ CHECK-IN", command=open_attendance_window,
                  font=("Segoe UI", 14), fg_color="#2196F3", hover_color="#1976D2",
                  height=50, width=200).pack(side=tk.LEFT, padx=20)
    
    ctk.CTkButton(btn_frame, text="THOÁT", command=close_app,
                  font=("Segoe UI", 14), fg_color="#F44336", hover_color="#D32F2F",
                  height=50, width=150).pack(side=tk.RIGHT, padx=20)
    
    # Time display
    label_time = ctk.CTkLabel(root, text="", font=("Segoe UI", 14), text_color="#888888")
    label_time.pack(side=tk.TOP, pady=10)
    update_time()
    
    print("Ứng dụng đã sẵn sàng. Nhấn 'BẮT ĐẦU CHECK-IN' để chọn sự kiện và mở camera.")
    root.mainloop()

if __name__ == "__main__":
    main()