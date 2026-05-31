import tkinter as tk
from tkinter import ttk, messagebox
from db_config import get_database
import json
import os
from datetime import datetime

class QuanLySinhVien:
    def __init__(self, root):
        self.root = root
        self.root.title("Quản Lý Sinh Viên")
        self.root.geometry("1000x600")
        
        # Kết nối database
        self.db = get_database()
        self.sinhvien = self.db['sinhvien']  # Collection sinhvien (lưu trong data/nhandienkhuonmat/sinhvien.json)
        self.sukien = self.db['sukien']      # Collection sukien (lưu trong data/nhandienkhuonmat/sukien.json)
        
        # Biến lưu mã sự kiện hiện tại
        self.current_event_mask = None
        
        # Tạo notebook để chứa các tab
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Tab quản lý sinh viên
        self.tab_sinhvien = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_sinhvien, text="Quản lý sinh viên")
        
        # Tab quản lý sự kiện
        self.tab_sukien = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_sukien, text="Thêm sinh viên vào sự kiện")
        
        self.setup_tab_sinhvien()
        self.setup_tab_sukien()
        
        # Hiển thị đường dẫn file
        self.hien_thi_duong_dan()
    
    def hien_thi_duong_dan(self):
        """Hiển thị đường dẫn file JSON"""
        base_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "nhandienkhuonmat")
        sv_path = os.path.join(base_path, "sinhvien.json")
        sk_path = os.path.join(base_path, "sukien.json")
        
        frame = ttk.LabelFrame(self.root, text="Đường dẫn file", padding=5)
        frame.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=5)
        
        ttk.Label(frame, text=f"Sinh viên: {sv_path}", font=('Arial', 8)).pack(anchor=tk.W)
        ttk.Label(frame, text=f"Sự kiện: {sk_path}", font=('Arial', 8)).pack(anchor=tk.W)
        
    def setup_tab_sinhvien(self):
        """Tab quản lý sinh viên"""
        # Frame nhập liệu
        input_frame = ttk.LabelFrame(self.tab_sinhvien, text="Thông tin sinh viên", padding=10)
        input_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # Các trường nhập
        ttk.Label(input_frame, text="MSSV:").grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)
        self.entry_mssv = ttk.Entry(input_frame, width=20)
        self.entry_mssv.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(input_frame, text="Họ tên:").grid(row=0, column=2, padx=5, pady=5, sticky=tk.W)
        self.entry_hoten = ttk.Entry(input_frame, width=30)
        self.entry_hoten.grid(row=0, column=3, padx=5, pady=5)
        
        ttk.Label(input_frame, text="Lớp:").grid(row=1, column=0, padx=5, pady=5, sticky=tk.W)
        self.entry_lop = ttk.Entry(input_frame, width=20)
        self.entry_lop.grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(input_frame, text="Ngành:").grid(row=1, column=2, padx=5, pady=5, sticky=tk.W)
        self.entry_nganh = ttk.Entry(input_frame, width=30)
        self.entry_nganh.grid(row=1, column=3, padx=5, pady=5)
        
        ttk.Label(input_frame, text="Khoa:").grid(row=2, column=0, padx=5, pady=5, sticky=tk.W)
        self.entry_khoa = ttk.Entry(input_frame, width=20)
        self.entry_khoa.grid(row=2, column=1, padx=5, pady=5)
        self.entry_khoa.insert(0, "Khoa Công nghệ Thông tin")
        
        # Frame buttons
        btn_frame = ttk.Frame(input_frame)
        btn_frame.grid(row=3, column=0, columnspan=4, pady=10)
        
        ttk.Button(btn_frame, text="Thêm sinh viên", command=self.them_sinhvien).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Sửa sinh viên", command=self.sua_sinhvien).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Xóa sinh viên", command=self.xoa_sinhvien).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Xuất JSON", command=self.xuat_json).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Nhập JSON", command=self.nhap_json).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Làm mới", command=self.load_sinhvien).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Xem file", command=self.xem_file_sinhvien).pack(side=tk.LEFT, padx=5)
        
        # Treeview hiển thị danh sách sinh viên
        tree_frame = ttk.Frame(self.tab_sinhvien)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        columns = ("MSSV", "Họ tên", "Lớp", "Ngành", "Khoa")
        self.tree_sinhvien = ttk.Treeview(tree_frame, columns=columns, show="headings")
        
        # Đặt tiêu đề cột
        for col in columns:
            self.tree_sinhvien.heading(col, text=col)
            self.tree_sinhvien.column(col, width=150)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree_sinhvien.yview)
        self.tree_sinhvien.configure(yscrollcommand=scrollbar.set)
        
        self.tree_sinhvien.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Bind sự kiện click
        self.tree_sinhvien.bind('<<TreeviewSelect>>', self.on_select_sinhvien)
        
        # Load dữ liệu
        self.load_sinhvien()
    
    def xem_file_sinhvien(self):
        """Xem nội dung file sinhvien.json"""
        try:
            base_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "nhandienkhuonmat")
            file_path = os.path.join(base_path, "sinhvien.json")
            
            if os.path.exists(file_path):
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Tạo cửa sổ xem
                view_window = tk.Toplevel(self.root)
                view_window.title("Nội dung file sinhvien.json")
                view_window.geometry("600x400")
                
                text_widget = tk.Text(view_window, wrap=tk.WORD)
                text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
                
                # Hiển thị nội dung
                text_widget.insert(tk.END, json.dumps(data, ensure_ascii=False, indent=2))
                text_widget.config(state=tk.DISABLED)
                
                # Nút đóng
                ttk.Button(view_window, text="Đóng", command=view_window.destroy).pack(pady=5)
            else:
                messagebox.showinfo("Thông báo", "File chưa tồn tại!")
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể đọc file: {e}")
    
    def setup_tab_sukien(self):
        """Tab thêm sinh viên vào sự kiện"""
        # Frame chọn sự kiện
        event_frame = ttk.LabelFrame(self.tab_sukien, text="Chọn sự kiện", padding=10)
        event_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(event_frame, text="Chọn sự kiện:").pack(side=tk.LEFT, padx=5)
        self.combo_sukien = ttk.Combobox(event_frame, state="readonly", width=50)
        self.combo_sukien.pack(side=tk.LEFT, padx=5)
        self.combo_sukien.bind('<<ComboboxSelected>>', self.on_select_sukien)
        
        ttk.Button(event_frame, text="Làm mới", command=self.load_danh_sach_sukien).pack(side=tk.LEFT, padx=5)
        ttk.Button(event_frame, text="Xem file SK", command=self.xem_file_sukien).pack(side=tk.LEFT, padx=5)
        
        # Frame thông tin sự kiện
        info_frame = ttk.LabelFrame(self.tab_sukien, text="Thông tin sự kiện", padding=10)
        info_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.lbl_event_info = ttk.Label(info_frame, text="Chưa chọn sự kiện", font=('Arial', 10))
        self.lbl_event_info.pack()
        
        # Frame chọn sinh viên
        select_frame = ttk.LabelFrame(self.tab_sukien, text="Thêm sinh viên vào sự kiện", padding=10)
        select_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Danh sách sinh viên chưa tham gia
        left_frame = ttk.Frame(select_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        ttk.Label(left_frame, text="Danh sách sinh viên có thể thêm:", font=('Arial', 10, 'bold')).pack()
        
        # Treeview sinh viên có thể thêm
        self.tree_sv_chua = ttk.Treeview(left_frame, columns=("MSSV", "Họ tên", "Lớp"), show="headings", height=15)
        self.tree_sv_chua.heading("MSSV", text="MSSV")
        self.tree_sv_chua.heading("Họ tên", text="Họ tên")
        self.tree_sv_chua.heading("Lớp", text="Lớp")
        self.tree_sv_chua.column("MSSV", width=100)
        self.tree_sv_chua.column("Họ tên", width=200)
        self.tree_sv_chua.column("Lớp", width=100)
        self.tree_sv_chua.pack(fill=tk.BOTH, expand=True)
        
        # Nút chuyển
        mid_frame = ttk.Frame(select_frame)
        mid_frame.pack(side=tk.LEFT, padx=10)
        
        ttk.Button(mid_frame, text=">>>", command=self.di_chuyen_sang_phai, width=5).pack(pady=5)
        ttk.Button(mid_frame, text="<<<", command=self.di_chuyen_sang_trai, width=5).pack(pady=5)
        ttk.Button(mid_frame, text=">>", command=self.di_chuyen_tat_ca_sang_phai, width=5).pack(pady=5)
        ttk.Button(mid_frame, text="<<", command=self.di_chuyen_tat_ca_sang_trai, width=5).pack(pady=5)
        
        # Danh sách sinh viên đã tham gia
        right_frame = ttk.Frame(select_frame)
        right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        ttk.Label(right_frame, text="Danh sách sinh viên trong sự kiện:", font=('Arial', 10, 'bold')).pack()
        
        # Treeview sinh viên đã tham gia
        self.tree_sv_da = ttk.Treeview(right_frame, columns=("MSSV", "Họ tên", "Lớp"), show="headings", height=15)
        self.tree_sv_da.heading("MSSV", text="MSSV")
        self.tree_sv_da.heading("Họ tên", text="Họ tên")
        self.tree_sv_da.heading("Lớp", text="Lớp")
        self.tree_sv_da.column("MSSV", width=100)
        self.tree_sv_da.column("Họ tên", width=200)
        self.tree_sv_da.column("Lớp", width=100)
        self.tree_sv_da.pack(fill=tk.BOTH, expand=True)
        
        # Frame nút chức năng
        action_frame = ttk.Frame(self.tab_sukien)
        action_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(action_frame, text="Lưu vào sự kiện", command=self.luu_vao_sukien, width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Cập nhật trạng thái", command=self.cap_nhat_trang_thai, width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Xem DS trong SK", command=self.xem_danh_sach_sukien, width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Làm mới", command=self.refresh_tab_sukien, width=15).pack(side=tk.LEFT, padx=5)
        
        # Load danh sách sự kiện
        self.load_danh_sach_sukien()
    
    def xem_file_sukien(self):
        """Xem nội dung file sukien.json"""
        try:
            base_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "nhandienkhuonmat")
            file_path = os.path.join(base_path, "sukien.json")
            
            if os.path.exists(file_path):
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Tạo cửa sổ xem
                view_window = tk.Toplevel(self.root)
                view_window.title("Nội dung file sukien.json")
                view_window.geometry("600x400")
                
                text_widget = tk.Text(view_window, wrap=tk.WORD)
                text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
                
                # Hiển thị nội dung
                text_widget.insert(tk.END, json.dumps(data, ensure_ascii=False, indent=2))
                text_widget.config(state=tk.DISABLED)
                
                # Nút đóng
                ttk.Button(view_window, text="Đóng", command=view_window.destroy).pack(pady=5)
            else:
                messagebox.showinfo("Thông báo", "File chưa tồn tại!")
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể đọc file: {e}")
    
    def them_sinhvien(self):
        """Thêm sinh viên mới"""
        mssv = self.entry_mssv.get().strip()
        hoten = self.entry_hoten.get().strip()
        lop = self.entry_lop.get().strip()
        nganh = self.entry_nganh.get().strip()
        khoa = self.entry_khoa.get().strip()
        
        if not all([mssv, hoten, lop, nganh, khoa]):
            messagebox.showerror("Lỗi", "Vui lòng nhập đầy đủ thông tin!")
            return
        
        # Kiểm tra MSSV đã tồn tại chưa
        if self.sinhvien.find_one({"mssv": mssv}):
            messagebox.showerror("Lỗi", f"MSSV {mssv} đã tồn tại!")
            return
        
        # Thêm vào database
        self.sinhvien.insert_one({
            "mssv": mssv,
            "hoten": hoten,
            "lop": lop,
            "nganh": nganh,
            "khoa": khoa
        })
        
        messagebox.showinfo("Thành công", f"Đã thêm sinh viên {hoten}")
        self.clear_input()
        self.load_sinhvien()
    
    def sua_sinhvien(self):
        """Sửa thông tin sinh viên"""
        selected = self.tree_sinhvien.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn sinh viên cần sửa!")
            return
        
        mssv = self.entry_mssv.get().strip()
        hoten = self.entry_hoten.get().strip()
        lop = self.entry_lop.get().strip()
        nganh = self.entry_nganh.get().strip()
        khoa = self.entry_khoa.get().strip()
        
        if not all([mssv, hoten, lop, nganh, khoa]):
            messagebox.showerror("Lỗi", "Vui lòng nhập đầy đủ thông tin!")
            return
        
        # Cập nhật
        self.sinhvien.update_one(
            {"mssv": mssv},
            {"$set": {
                "hoten": hoten,
                "lop": lop,
                "nganh": nganh,
                "khoa": khoa
            }}
        )
        
        messagebox.showinfo("Thành công", f"Đã sửa thông tin sinh viên {hoten}")
        self.load_sinhvien()
    
    def xoa_sinhvien(self):
        """Xóa sinh viên"""
        selected = self.tree_sinhvien.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn sinh viên cần xóa!")
            return
        
        mssv = self.tree_sinhvien.item(selected[0])['values'][0]
        hoten = self.tree_sinhvien.item(selected[0])['values'][1]
        
        if messagebox.askyesno("Xác nhận", f"Bạn có chắc muốn xóa sinh viên {hoten}?"):
            self.sinhvien.delete_one({"mssv": mssv})
            messagebox.showinfo("Thành công", f"Đã xóa sinh viên {hoten}")
            self.load_sinhvien()
            self.clear_input()
    
    def xuat_json(self):
        """Xuất danh sách sinh viên ra file JSON"""
        try:
            students = list(self.sinhvien.find())
            data = {"sinhvien": students}
            
            filename = f"sinhvien_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            messagebox.showinfo("Thành công", f"Đã xuất file {filename}")
        except Exception as e:
            messagebox.showerror("Lỗi", f"Lỗi xuất file: {e}")
    
    def nhap_json(self):
        """Nhập sinh viên từ file JSON"""
        from tkinter import filedialog
        
        filename = filedialog.askopenfilename(
            title="Chọn file JSON",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filename:
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                students = data.get('sinhvien', [])
                count = 0
                
                for sv in students:
                    # Kiểm tra đã tồn tại chưa
                    if not self.sinhvien.find_one({"mssv": sv['mssv']}):
                        self.sinhvien.insert_one(sv)
                        count += 1
                
                messagebox.showinfo("Thành công", f"Đã thêm {count} sinh viên mới")
                self.load_sinhvien()
                
            except Exception as e:
                messagebox.showerror("Lỗi", f"Lỗi đọc file: {e}")
    
    def load_sinhvien(self):
        """Load danh sách sinh viên"""
        for item in self.tree_sinhvien.get_children():
            self.tree_sinhvien.delete(item)
        
        for sv in self.sinhvien.find():
            self.tree_sinhvien.insert("", tk.END, values=(
                sv['mssv'], sv['hoten'], sv['lop'], sv['nganh'], sv['khoa']
            ))
    
    def on_select_sinhvien(self, event):
        """Xử lý khi chọn sinh viên trong treeview"""
        selected = self.tree_sinhvien.selection()
        if selected:
            values = self.tree_sinhvien.item(selected[0])['values']
            self.entry_mssv.delete(0, tk.END)
            self.entry_mssv.insert(0, values[0])
            self.entry_hoten.delete(0, tk.END)
            self.entry_hoten.insert(0, values[1])
            self.entry_lop.delete(0, tk.END)
            self.entry_lop.insert(0, values[2])
            self.entry_nganh.delete(0, tk.END)
            self.entry_nganh.insert(0, values[3])
            self.entry_khoa.delete(0, tk.END)
            self.entry_khoa.insert(0, values[4])
    
    def clear_input(self):
        """Xóa các trường nhập"""
        self.entry_mssv.delete(0, tk.END)
        self.entry_hoten.delete(0, tk.END)
        self.entry_lop.delete(0, tk.END)
        self.entry_nganh.delete(0, tk.END)
        self.entry_khoa.delete(0, tk.END)
        self.entry_khoa.insert(0, "Khoa Công nghệ Thông tin")
    
    def load_danh_sach_sukien(self):
        """Load danh sách sự kiện vào combobox"""
        events = list(self.sukien.find())
        event_list = [f"{e['mask']} - {e['tensk']}" for e in events]
        self.combo_sukien['values'] = event_list
        if event_list:
            self.combo_sukien.set('')
        
        # Reset treeviews
        for tree in [self.tree_sv_chua, self.tree_sv_da]:
            for item in tree.get_children():
                tree.delete(item)
        
        self.lbl_event_info.config(text="Chưa chọn sự kiện")
        self.current_event_mask = None
    
    def on_select_sukien(self, event):
        """Xử lý khi chọn sự kiện"""
        selection = self.combo_sukien.get()
        if selection:
            mask = selection.split(' - ')[0]
            self.current_event_mask = mask
            self.load_sinhvien_chua_tham_gia()
            self.load_sinhvien_da_tham_gia()
            
            # Hiển thị thông tin sự kiện
            event = self.sukien.find_one({"mask": mask})
            if event:
                info = f"Mã: {event['mask']} | Tên: {event['tensk']} | "
                info += f"Số lượng: {len(event.get('dssinhvien_thamgia', []))} | "
                info += f"Trạng thái: {event.get('trangthai', 'N/A')}"
                self.lbl_event_info.config(text=info)
    
    def load_sinhvien_chua_tham_gia(self):
        """Load danh sách sinh viên chưa tham gia sự kiện"""
        for item in self.tree_sv_chua.get_children():
            self.tree_sv_chua.delete(item)
        
        if not self.current_event_mask:
            return
        
        # Lấy danh sách sinh viên đã tham gia
        event = self.sukien.find_one({"mask": self.current_event_mask})
        if not event:
            return
        
        da_tham_gia = [sv['mssv'] for sv in event.get('dssinhvien_thamgia', [])]
        
        # Hiển thị sinh viên chưa tham gia
        for sv in self.sinhvien.find():
            if sv['mssv'] not in da_tham_gia:
                self.tree_sv_chua.insert("", tk.END, values=(sv['mssv'], sv['hoten'], sv['lop']))
    
    def load_sinhvien_da_tham_gia(self):
        """Load danh sách sinh viên đã tham gia sự kiện"""
        for item in self.tree_sv_da.get_children():
            self.tree_sv_da.delete(item)
        
        if not self.current_event_mask:
            return
        
        event = self.sukien.find_one({"mask": self.current_event_mask})
        if event:
            for sv in event.get('dssinhvien_thamgia', []):
                self.tree_sv_da.insert("", tk.END, values=(sv['mssv'], sv['hoten'], sv['lop']))
    
    def di_chuyen_sang_phai(self):
        """Di chuyển sinh viên được chọn từ trái sang phải"""
        if not self.current_event_mask:
            messagebox.showerror("Lỗi", "Vui lòng chọn sự kiện trước!")
            return
        
        selected = self.tree_sv_chua.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn sinh viên cần thêm!")
            return
        
        for item in selected:
            values = self.tree_sv_chua.item(item)['values']
            # Di chuyển sang tree bên phải
            self.tree_sv_da.insert("", tk.END, values=values)
            self.tree_sv_chua.delete(item)
    
    def di_chuyen_sang_trai(self):
        """Di chuyển sinh viên được chọn từ phải sang trái"""
        if not self.current_event_mask:
            messagebox.showerror("Lỗi", "Vui lòng chọn sự kiện trước!")
            return
        
        selected = self.tree_sv_da.selection()
        if not selected:
            messagebox.showerror("Lỗi", "Vui lòng chọn sinh viên cần xóa!")
            return
        
        for item in selected:
            values = self.tree_sv_da.item(item)['values']
            # Di chuyển sang tree bên trái
            self.tree_sv_chua.insert("", tk.END, values=values)
            self.tree_sv_da.delete(item)
    
    def di_chuyen_tat_ca_sang_phai(self):
        """Di chuyển tất cả sinh viên từ trái sang phải"""
        if not self.current_event_mask:
            messagebox.showerror("Lỗi", "Vui lòng chọn sự kiện trước!")
            return
        
        # Di chuyển tất cả từ trái sang phải
        for item in self.tree_sv_chua.get_children():
            values = self.tree_sv_chua.item(item)['values']
            self.tree_sv_da.insert("", tk.END, values=values)
        
        self.tree_sv_chua.delete(*self.tree_sv_chua.get_children())
    
    def di_chuyen_tat_ca_sang_trai(self):
        """Di chuyển tất cả sinh viên từ phải sang trái"""
        if not self.current_event_mask:
            messagebox.showerror("Lỗi", "Vui lòng chọn sự kiện trước!")
            return
        
        # Di chuyển tất cả từ phải sang trái
        for item in self.tree_sv_da.get_children():
            values = self.tree_sv_da.item(item)['values']
            self.tree_sv_chua.insert("", tk.END, values=values)
        
        self.tree_sv_da.delete(*self.tree_sv_da.get_children())
    
    def luu_vao_sukien(self):
        """Lưu danh sách sinh viên vào sự kiện"""
        if not self.current_event_mask:
            messagebox.showerror("Lỗi", "Vui lòng chọn sự kiện trước!")
            return
        
        # Lấy danh sách sinh viên từ tree bên phải
        student_list = []
        for item in self.tree_sv_da.get_children():
            values = self.tree_sv_da.item(item)['values']
            mssv = values[0]
            hoten = values[1]
            lop = values[2]
            
            # Lấy thông tin đầy đủ từ sinh viên
            sv_info = self.sinhvien.find_one({"mssv": mssv})
            if sv_info:
                student_list.append({
                    "mssv": sv_info['mssv'],
                    "hoten": sv_info['hoten'],
                    "lop": sv_info['lop'],
                    "nganh": sv_info['nganh'],
                    "tgiancheck_in": None,
                    "tgiancheck_out": None,
                    "trangthai": "Chưa điểm danh",
                    "trangthai_chkin": None
                })
            else:
                # Trường hợp không tìm thấy trong sinhvien (hiếm khi xảy ra)
                student_list.append({
                    "mssv": mssv,
                    "hoten": hoten,
                    "lop": lop,
                    "nganh": "",
                    "tgiancheck_in": None,
                    "tgiancheck_out": None,
                    "trangthai": "Chưa điểm danh",
                    "trangthai_chkin": None
                })
        
        try:
            # Cập nhật vào database
            result = self.sukien.update_one(
                {"mask": self.current_event_mask},
                {"$set": {
                    "dssinhvien_thamgia": student_list,
                    "slthamgia": len(student_list)
                }}
            )
            
            # Kiểm tra lại sau khi lưu
            event_sau_khi_luu = self.sukien.find_one({"mask": self.current_event_mask})
            so_sv_sau_khi_luu = len(event_sau_khi_luu.get('dssinhvien_thamgia', []))
            
            if so_sv_sau_khi_luu == len(student_list):
                messagebox.showinfo("Thành công", f"Đã lưu {len(student_list)} sinh viên vào sự kiện")
                
                # Refresh lại
                self.load_sinhvien_da_tham_gia()
                self.load_sinhvien_chua_tham_gia()
                
                # Cập nhật thông tin
                event = self.sukien.find_one({"mask": self.current_event_mask})
                if event:
                    info = f"Mã: {event['mask']} | Tên: {event['tensk']} | "
                    info += f"Số lượng: {len(event.get('dssinhvien_thamgia', []))} | "
                    info += f"Trạng thái: {event.get('trangthai', 'N/A')}"
                    self.lbl_event_info.config(text=info)
            else:
                messagebox.showerror("Lỗi", f"Lưu không thành công! Số SV trong DB: {so_sv_sau_khi_luu}")
                
        except Exception as e:
            messagebox.showerror("Lỗi", f"Lỗi khi lưu: {str(e)}")
            import traceback
            traceback.print_exc()
    
    def refresh_tab_sukien(self):
        """Làm mới tab sự kiện"""
        self.load_danh_sach_sukien()
        if self.current_event_mask:
            self.load_sinhvien_chua_tham_gia()
            self.load_sinhvien_da_tham_gia()
    
    def cap_nhat_trang_thai(self):
        """Cập nhật trạng thái sự kiện"""
        if not self.current_event_mask:
            messagebox.showerror("Lỗi", "Vui lòng chọn sự kiện trước!")
            return
        
        # Tạo dialog chọn trạng thái
        status_window = tk.Toplevel(self.root)
        status_window.title("Cập nhật trạng thái")
        status_window.geometry("300x150")
        status_window.transient(self.root)
        status_window.grab_set()
        
        ttk.Label(status_window, text="Chọn trạng thái mới:").pack(pady=10)
        
        status_var = tk.StringVar()
        status_combo = ttk.Combobox(status_window, textvariable=status_var, 
                                    values=["Chưa diễn ra", "Đang diễn ra", "Đã kết thúc"],
                                    state="readonly")
        status_combo.pack(pady=5)
        status_combo.set("Đang diễn ra")
        
        def save_status():
            new_status = status_var.get()
            if new_status:
                try:
                    self.sukien.update_one(
                        {"mask": self.current_event_mask},
                        {"$set": {"trangthai": new_status}}
                    )
                    messagebox.showinfo("Thành công", f"Đã cập nhật trạng thái thành: {new_status}")
                    self.on_select_sukien(None)  # Refresh info
                    status_window.destroy()
                except Exception as e:
                    messagebox.showerror("Lỗi", f"Lỗi cập nhật: {e}")
        
        ttk.Button(status_window, text="Cập nhật", command=save_status).pack(pady=10)
    
    def xem_danh_sach_sukien(self):
        """Xem danh sách sinh viên trong sự kiện"""
        if not self.current_event_mask:
            messagebox.showerror("Lỗi", "Vui lòng chọn sự kiện trước!")
            return
        
        event = self.sukien.find_one({"mask": self.current_event_mask})
        if not event:
            return
        
        # Tạo cửa sổ xem chi tiết
        view_window = tk.Toplevel(self.root)
        view_window.title(f"Danh sách sự kiện {event['mask']}")
        view_window.geometry("800x400")
        
        # Tạo treeview
        tree = ttk.Treeview(view_window, columns=("MSSV", "Họ tên", "Lớp", "Check-in", "Trạng thái"),
                           show="headings")
        
        for col in ("MSSV", "Họ tên", "Lớp", "Check-in", "Trạng thái"):
            tree.heading(col, text=col)
            tree.column(col, width=150)
        
        tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Hiển thị dữ liệu
        for sv in event.get('dssinhvien_thamgia', []):
            check_in = sv.get('tgiancheck_in', 'Chưa check-in')
            if check_in is None:
                check_in = 'Chưa check-in'
            
            tree.insert("", tk.END, values=(
                sv['mssv'],
                sv['hoten'],
                sv['lop'],
                check_in,
                sv.get('trangthai', 'Chưa điểm danh')
            ))

if __name__ == "__main__":
    root = tk.Tk()
    app = QuanLySinhVien(root)
    root.mainloop()