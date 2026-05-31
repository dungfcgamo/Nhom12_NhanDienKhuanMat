import os
# Chuyển đến thư mục chứa file script
os.chdir(os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from keras_facenet import FaceNet
from mtcnn import MTCNN
import cv2
try:
    from swin_model import SwinFaceExtractor
    swin_embedder = SwinFaceExtractor()
    USE_SWIN = True
except ImportError as e:
    print(f"Không thể load SwinFaceExtractor: {e}")
    USE_SWIN = False

import customtkinter as ctk
from tkinter import messagebox
import threading
import tkinter as tk

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

dataset_path = "../dataset"

# Kiểm tra dataset trước khi chạy
if not os.path.exists(dataset_path):
    print(f"LỖI: Không tìm thấy thư mục {dataset_path}")
    print(f"Đang ở thư mục: {os.getcwd()}")
    input("Nhấn Enter để thoát...")
    exit()

folders = [f for f in os.listdir(dataset_path) if os.path.isdir(os.path.join(dataset_path, f))]
print(f"Tìm thấy {len(folders)} sinh viên: {folders}")

if len(folders) == 0:
    print("LỖI: Không có dữ liệu trong thư mục dataset!")
    input("Nhấn Enter để thoát...")
    exit()

embedder = FaceNet()
detector = MTCNN()

def create_embedding(face_img):
    if USE_SWIN:
        return swin_embedder.create_embedding(face_img)
    else:
        face_img_resized = cv2.resize(face_img, (160, 160))
        return embedder.embeddings([face_img_resized])[0]

student_embeddings = {}

def update_progress(progress, processed_folders, total_folders):
    progressbar.set(progress / 100)
    progress_text.configure(text=f"{processed_folders}/{total_folders}")
    root.update_idletasks()

def update_progress_detail(progress, processed_images, total_images):
    progressbar_detail.set(progress / 100)
    progress_text_detail.configure(text=f"{processed_images}/{total_images}")
    root.update_idletasks()

def create_embeddings():
    total_folders = len(os.listdir(dataset_path))
    processed_folders = 0
    
    progress_label.configure(text="ĐANG TẠO EMBEDDING...")
    progressbar.set(0)
    progressbar_detail.set(0)

    for mssv in os.listdir(dataset_path):
        student_folder = os.path.join(dataset_path, mssv)

        if os.path.isdir(student_folder):
            embeddings = []
            total_images = len(os.listdir(student_folder))
            processed_images = 0

            for img_file in os.listdir(student_folder):
                img_path = os.path.join(student_folder, img_file)
                img = cv2.imread(img_path)

                if img is not None:
                    rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                    faces = detector.detect_faces(rgb_img)

                    if faces:
                        x, y, w, h = faces[0]['box']
                        if w > 0 and h > 0:
                            face_img = rgb_img[y:y+h, x:x+w]
                            embedding = create_embedding(face_img)
                            embeddings.append(embedding)

                processed_images += 1
                progress_detail = int((processed_images / total_images) * 100) if total_images > 0 else 0
                update_progress_detail(progress_detail, processed_images, total_images)

            if embeddings:
                mean_embedding = np.mean(embeddings, axis=0)
                student_embeddings[mssv] = mean_embedding
                student_label = ctk.CTkLabel(status_canvas, text=f"✓ {mssv}: {len(embeddings)} ảnh", 
                                            font=("Segoe UI", 11), text_color="#4CAF50")
                student_label.pack(anchor="w", padx=15)

        processed_folders += 1
        progress = int((processed_folders / total_folders) * 100) if total_folders > 0 else 0
        update_progress(progress, processed_folders, total_folders)

    save_file = 'embeddings_swin.npy' if USE_SWIN else 'embeddings.npy'
    np.save(save_file, student_embeddings)
    
    model_name = "Swin Transformer" if USE_SWIN else "FaceNet"
    messagebox.showinfo("Hoàn tất", f"Đã tạo embedding bằng {model_name} cho {len(student_embeddings)} sinh viên.\nĐã lưu vào file {save_file}")
    
    progress_label.configure(text="HOÀN THÀNH!")
    start_button.configure(state="normal")

def start_training():
    start_button.configure(state="disabled")
    for widget in status_canvas.winfo_children():
        widget.destroy()
    ctk.CTkLabel(status_canvas, text="Đang xử lý...", font=("Segoe UI", 11), text_color="#FF9800").pack(anchor="w", padx=15)
    threading.Thread(target=create_embeddings, daemon=True).start()

# Tạo giao diện
root = ctk.CTk()
root.title("HUẤN LUYỆN MÔ HÌNH NHẬN DIỆN")
root.geometry("700x650")
root.resizable(True, True)  

# Header
header_frame = ctk.CTkFrame(root, height=80, fg_color="#4CAF50", corner_radius=0)
header_frame.pack(fill="x")
header_frame.pack_propagate(False)

ctk.CTkLabel(header_frame, text="HUẤN LUYỆN MÔ HÌNH NHẬN DIỆN KHUÔN MẶT", 
             font=("Segoe UI", 20, "bold"), text_color="white").pack(expand=True)

# Main content
main_frame = ctk.CTkFrame(root, fg_color="#1A1A2A")
main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=30)

# Tiến trình tổng thể
ctk.CTkLabel(main_frame, text="TIẾN TRÌNH TỔNG THỂ", font=("Segoe UI", 14, "bold")).pack(anchor="w")
progress_label = ctk.CTkLabel(main_frame, text="Sẵn sàng", font=("Segoe UI", 12), text_color="#AAAAAA")
progress_label.pack(anchor="w", pady=(5, 10))

progressbar = ctk.CTkProgressBar(main_frame, height=20, corner_radius=10)
progressbar.pack(fill="x", pady=(0,5))
progressbar.set(0)

progress_text = ctk.CTkLabel(main_frame, text="0/0", font=("Segoe UI", 11), text_color="#AAAAAA")
progress_text.pack(anchor="e")

# Separator
ctk.CTkFrame(main_frame, height=2, fg_color="#2A2A3A").pack(fill=tk.X, pady=15)

# Tiến trình chi tiết
ctk.CTkLabel(main_frame, text="TIẾN TRÌNH CHI TIẾT", font=("Segoe UI", 14, "bold")).pack(anchor="w")
progressbar_detail = ctk.CTkProgressBar(main_frame, height=20, corner_radius=10)
progressbar_detail.pack(fill=tk.X, pady=(5, 5))
progressbar_detail.set(0)

progress_text_detail = ctk.CTkLabel(main_frame, text="0/0", font=("Segoe UI", 11), text_color="#AAAAAA")
progress_text_detail.pack(anchor="e")

# Separator
ctk.CTkFrame(main_frame, height=2, fg_color="#2A2A3A").pack(fill=tk.X, pady=15)

# Status frame
ctk.CTkLabel(main_frame, text="KẾT QUẢ XỬ LÝ", font=("Segoe UI", 14, "bold")).pack(anchor="w")
status_frame = ctk.CTkFrame(main_frame, fg_color="#0F0F1A", corner_radius=10, height=200)
status_frame.pack(fill=tk.BOTH, expand=True, pady=10)
status_frame.pack_propagate(False)

# Scrollable frame cho status
status_canvas = ctk.CTkScrollableFrame(status_frame, fg_color="transparent")
status_canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

# Button
start_button = ctk.CTkButton(main_frame, text="BẮT ĐẦU HUẤN LUYỆN", command=start_training,
                             font=("Segoe UI", 16, "bold"), fg_color="#4CAF50", hover_color="#45A049",
                             height=55)
start_button.pack(fill=tk.X, pady=15)

# Thông tin
info_frame = ctk.CTkFrame(main_frame, fg_color="#0F0F1A", corner_radius=10)
info_frame.pack(fill=tk.X)

ctk.CTkLabel(info_frame, text="THÔNG TIN", font=("Segoe UI", 12, "bold"),
             text_color="#FF9800").pack(anchor="w", padx=15, pady=(10, 5))
model_display = "Swin Transformer + MTCNN" if USE_SWIN else "FaceNet + MTCNN"
dim_display = "768 chiều" if USE_SWIN else "512 chiều"

ctk.CTkLabel(info_frame, text=f"• Mô hình sử dụng: {model_display}", 
             font=("Segoe UI", 10), text_color="#AAAAAA").pack(anchor="w", padx=15)
ctk.CTkLabel(info_frame, text=f"• Embedding vector: {dim_display}", 
             font=("Segoe UI", 10), text_color="#AAAAAA").pack(anchor="w", padx=15)
ctk.CTkLabel(info_frame, text="• Dữ liệu đầu vào: ảnh trong thư mục dataset/", 
             font=("Segoe UI", 10), text_color="#AAAAAA").pack(anchor="w", padx=15, pady=(0, 10))

root.mainloop()