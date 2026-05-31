import customtkinter as ctk
import tkinter as tk
from QuanLySinhVien import QuanLySinhVien
try:
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    import matplotlib.pyplot as plt
except Exception:
    FigureCanvasTkAgg = None
    plt = None
from db_config import get_database
import subprocess
import os
import sys
from PIL import Image

# Lấy đường dẫn thư mục chứa script hiện tại
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Cấu hình theme
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

def connect_to_db():
    return get_database()

def fetch_event_data():
    db = connect_to_db()
    collection = db['sukien']
    data = {}
    for event in collection.find():
        tensk = event.get("tensk", "Không rõ")
        sl_thamgia = event.get("slthamgia", 0)
        try:
            sl_comat = int(event.get("slcomat", 0))
        except (TypeError, ValueError):
            sl_comat = 0
        sl_vang = sl_thamgia - sl_comat
        data[tensk] = {"thamgia": sl_thamgia, "comat": sl_comat, "vang": sl_vang}
    return data

def manage_students(parent):
    student_window = tk.Toplevel(parent)
    app = QuanLySinhVien(student_window)

def display_chart(chart_type="thamgia"):
    global content_frame
    data = fetch_event_data()
    events = list(data.keys())
    
    if not events:
        for widget in content_frame.winfo_children():
            widget.destroy()
        no_data_label = ctk.CTkLabel(
            content_frame, 
            text="Chưa có dữ liệu sự kiện để hiển thị", 
            font=("Segoe UI", 18),
            text_color="gray"
        )
        no_data_label.pack(expand=True)
        return
    
    if chart_type == "thamgia":
        values = [event["thamgia"] for event in data.values()]
        title = "Số lượng tham gia các sự kiện"
        ylabel = "Số lượng tham gia"
    elif chart_type == "comat_vang":
        values_comat = [event["comat"] for event in data.values()]
        values_vang = [event["vang"] for event in data.values()]
        title = "Số lượng có mặt và vắng"
        ylabel = "Số lượng người"
    elif chart_type == "percent":
        values = [
            (event["comat"] / event["thamgia"] * 100 if event["thamgia"] > 0 else 0)
            for event in data.values()
        ]
        title = "Tỉ lệ phần trăm có mặt"
        ylabel = "Phần trăm (%)"
    else:
        values = [event["thamgia"] for event in data.values()]
        title = "Số lượng tham gia các sự kiện"
        ylabel = "Số lượng tham gia"

    if plt is None or FigureCanvasTkAgg is None:
        return {"events": events, "chart_type": chart_type, "data": data}

    for widget in content_frame.winfo_children():
        widget.destroy()

    chart_container = ctk.CTkFrame(content_frame, fg_color="transparent")
    chart_container.pack(fill=ctk.BOTH, expand=True, padx=20, pady=20)
    
    fig, ax = plt.subplots(figsize=(8, 5))
    fig.patch.set_facecolor('#1E1E1E')
    ax.set_facecolor('#2D2D2D')
    
    if chart_type == "comat_vang":
        bars1 = ax.bar(events, values_comat, label="Có mặt", color="#4CAF50")
        bars2 = ax.bar(events, values_vang, bottom=values_comat, label="Vắng", color="#F44336")
        ax.legend(facecolor='#2D2D2D', labelcolor='white')
    else:
        colors = ['#4CAF50' if v > 0 else '#F44336' for v in values]
        bars = ax.bar(events, values, color=colors)
    
    ax.set_title(title, color='white', fontsize=14, fontweight='bold')
    ax.set_ylabel(ylabel, color='white', fontsize=12)
    ax.set_xlabel("Tên sự kiện", color='white', fontsize=12)
    ax.tick_params(axis="x", rotation=45, colors='white')
    ax.tick_params(axis="y", colors='white')
    
    for spine in ax.spines.values():
        spine.set_color('#555555')
    
    canvas = FigureCanvasTkAgg(fig, master=chart_container)
    canvas_widget = canvas.get_tk_widget()
    canvas_widget.configure(bg='#1E1E1E')
    canvas_widget.pack(fill=ctk.BOTH, expand=True)
    canvas.draw()

def manage_events():
    subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "QLSK.py")])

def statistics_events():
    subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "ThongKeSuKien.py")])

def get_face_data():
    subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "LayDuLieuKhuonMat.py")])

def train_model():
    """
    Launch the training script in a visible console (Windows) or background process (POSIX).
    If the script is missing, print a clear message to the main console.
    """
    script = os.path.join(BASE_DIR, "HuanLuyenMoHinh.py")
    if not os.path.exists(script):
        print(f"[train_model] Script not found: {script}")
        return

    try:
        # On Windows open a new console window so user can see output/errors
        if os.name == "nt":
            CREATE_NEW_CONSOLE = 0x00000010
            subprocess.Popen(
                [sys.executable, script],
                cwd=BASE_DIR,
                creationflags=CREATE_NEW_CONSOLE
            )
        else:
            # On macOS/Linux spawn normally (use terminal to inspect output)
            subprocess.Popen([sys.executable, script], cwd=BASE_DIR)
    except Exception as e:
        print(f"[train_model] Failed to launch training script: {e}")

def check_in():
    subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "Checkin.py")])

def check_out():
    subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "Checkout.py")])

def main():
    global content_frame, root
    
    root = ctk.CTk()
    root.geometry("1200x750")
    root.title("Hệ Thống Điểm Danh Sự Kiện Bằng Khuôn Mặt")
    root.minsize(1000, 650)
    
    # Thiết lập icon
    try:
        icon_path = os.path.join(BASE_DIR, "static", "logo-byme.ico")
        if os.path.exists(icon_path):
            root.iconbitmap(icon_path)
    except:
        pass
    
    # Sidebar bên trái
    sidebar = ctk.CTkFrame(
        root, 
        width=260, 
        corner_radius=0,
        fg_color="#0A0F1A"
    )
    sidebar.pack(side=ctk.LEFT, fill=ctk.Y)
    sidebar.pack_propagate(False)
    
    # Logo
    logo_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
    logo_frame.pack(pady=30, padx=20)
    
    try:
        logo_path = os.path.join(BASE_DIR, "static", "LogoFinal.png")
        if os.path.exists(logo_path):
            logo_img = Image.open(logo_path)
            logo_img = logo_img.resize((220, 70), Image.LANCZOS)
            logo_ctk = ctk.CTkImage(light_image=logo_img, dark_image=logo_img, size=(220, 70))
            logo_label = ctk.CTkLabel(logo_frame, image=logo_ctk, text="")
            logo_label.pack()
    except:
        title_label = ctk.CTkLabel(
            logo_frame, 
            text="SMART ATTENDANCE", 
            font=("Segoe UI", 18, "bold"),
            text_color="#4CAF50"
        )
        title_label.pack()
        subtitle_label = ctk.CTkLabel(
            logo_frame, 
            text="Face Recognition System", 
            font=("Segoe UI", 11),
            text_color="#888888"
        )
        subtitle_label.pack()
    
    # Đường kẻ phân cách
    separator = ctk.CTkFrame(sidebar, height=2, fg_color="#2A2A3A")
    separator.pack(fill=ctk.X, padx=20, pady=15)
    
    # Menu chính
    menu_label = ctk.CTkLabel(
        sidebar, 
        text="MENU CHÍNH", 
        font=("Segoe UI", 12, "bold"),
        text_color="#888888"
    )
    menu_label.pack(anchor="w", padx=20, pady=(0, 10))
    
    # Danh sách các nút menu
    menu_buttons = [
        {"text": "THỐNG KÊ", "command": lambda: display_chart(chart_type_var.get())},
        {"text": "QUẢN LÝ SỰ KIỆN", "command": manage_events},
        {"text": "THỐNG KÊ CHI TIẾT", "command": statistics_events},
        {"text": "THU THẬP KHUÔN MẶT", "command": get_face_data},
        {"text": "HUẤN LUYỆN MÔ HÌNH", "command": train_model},
        {"text": "CHECK-IN", "command": check_in},
        {"text": "CHECK-OUT", "command": check_out},
        {"text": "QUẢN LÝ SINH VIÊN", "command": lambda: manage_students(root)},
    ]
    
    for btn in menu_buttons:
        button = ctk.CTkButton(
            sidebar,
            text=btn["text"],
            command=btn["command"],
            corner_radius=8,
            height=45,
            font=("Segoe UI", 13),
            fg_color="transparent",
            hover_color="#1E2A3A",
            text_color="#FFFFFF",
            anchor="w"
        )
        button.pack(padx=15, pady=4, fill=ctk.X)
    
    # Đường kẻ phân cách
    separator2 = ctk.CTkFrame(sidebar, height=2, fg_color="#2A2A3A")
    separator2.pack(fill=ctk.X, padx=20, pady=15)
    
    # Phần chọn biểu đồ
    chart_label = ctk.CTkLabel(
        sidebar, 
        text="LOẠI BIỂU ĐỒ", 
        font=("Segoe UI", 12, "bold"),
        text_color="#888888"
    )
    chart_label.pack(anchor="w", padx=20, pady=(0, 10))
    
    chart_type_var = ctk.StringVar(value="thamgia")
    
    radio_thamgia = ctk.CTkRadioButton(
        sidebar,
        text="Số lượng tham gia",
        variable=chart_type_var,
        value="thamgia",
        command=lambda: display_chart(chart_type_var.get()),
        font=("Segoe UI", 13),
        fg_color="#4CAF50",
        hover_color="#45A049"
    )
    radio_thamgia.pack(anchor="w", padx=20, pady=5)
    
    radio_comat = ctk.CTkRadioButton(
        sidebar,
        text="Có mặt và vắng",
        variable=chart_type_var,
        value="comat_vang",
        command=lambda: display_chart(chart_type_var.get()),
        font=("Segoe UI", 13),
        fg_color="#4CAF50",
        hover_color="#45A049"
    )
    radio_comat.pack(anchor="w", padx=20, pady=5)
    
    radio_percent = ctk.CTkRadioButton(
        sidebar,
        text="Tỉ lệ phần trăm",
        variable=chart_type_var,
        value="percent",
        command=lambda: display_chart(chart_type_var.get()),
        font=("Segoe UI", 13),
        fg_color="#4CAF50",
        hover_color="#45A049"
    )
    radio_percent.pack(anchor="w", padx=20, pady=5)
    
    # Thông tin hệ thống ở cuối sidebar
    info_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
    info_frame.pack(side=ctk.BOTTOM, pady=20, padx=15, fill=ctk.X)
    
    separator3 = ctk.CTkFrame(info_frame, height=1, fg_color="#2A2A3A")
    separator3.pack(fill=ctk.X, pady=10)
    
    ctk.CTkLabel(
        info_frame,
        text="Face Recognition System",
        font=("Segoe UI", 10),
        text_color="#666666"
    ).pack()
    
    ctk.CTkLabel(
        info_frame,
        text="Version 1.0",
        font=("Segoe UI", 9),
        text_color="#666666"
    ).pack()
    
    # Main content area
    main_content = ctk.CTkFrame(root, fg_color="#1A1A2A")
    main_content.pack(side=ctk.RIGHT, fill=ctk.BOTH, expand=True)
    
    # Header
    header_frame = ctk.CTkFrame(main_content, height=80, fg_color="#252540", corner_radius=0)
    header_frame.pack(fill=ctk.X)
    header_frame.pack_propagate(False)
    
    header_label = ctk.CTkLabel(
        header_frame,
        text="HỆ THỐNG ĐIỂM DANH",
        font=("Segoe UI", 20, "bold"),
        text_color="#FFFFFF"
    )
    header_label.pack(expand=True)
    
    # Content frame
    content_frame = ctk.CTkFrame(main_content, fg_color="#1A1A2A")
    content_frame.pack(fill=ctk.BOTH, expand=True, padx=10, pady=10)
    
    # Hiển thị biểu đồ mặc định
    display_chart("thamgia")
    
    root.mainloop()

if __name__ == "__main__":
    main()