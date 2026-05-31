import torch
from transformers import AutoImageProcessor, SwinModel
import numpy as np
import cv2

class SwinFaceExtractor:
    """
    Swin Transformer để trích xuất đặc trưng khuôn mặt.
    Sử dụng mô hình Swin-Tiny được pre-trained trên ImageNet.
    """
    def __init__(self, model_name="microsoft/swin-tiny-patch4-window7-224"):
        print(f"Đang tải mô hình Swin Transformer: {model_name}...")
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.processor = AutoImageProcessor.from_pretrained(model_name)
        self.model = SwinModel.from_pretrained(model_name).to(self.device)
        
        # Load trọng số đã huấn luyện (nếu có)
        import os
        weight_path = 'weights/swin_face_model.pth'
        if os.path.exists(weight_path):
            print(f"Đang nạp trọng số tự huấn luyện từ {weight_path}...")
            state_dict = torch.load(weight_path, map_location=self.device)
            # Loại bỏ tiền tố 'swin.' do được lưu từ class SwinFaceModel
            new_state_dict = {k.replace('swin.', ''): v for k, v in state_dict.items() if k.startswith('swin.')}
            self.model.load_state_dict(new_state_dict, strict=False)
            print("Nạp trọng số thành công!")
            
        self.model.eval()
        print(f"Khởi tạo Swin Transformer thành công trên {self.device}!")

    def create_embedding(self, face_img):
        """
        Trích xuất vector đặc trưng từ ảnh khuôn mặt
        Input: numpy array (RGB image crop)
        Output: 1D numpy array (embedding vector)
        """
        # Resize ảnh về kích thước chuẩn của Swin
        face_img_resized = cv2.resize(face_img, (224, 224))
        
        # Tiền xử lý
        inputs = self.processor(images=face_img_resized, return_tensors="pt").to(self.device)
        
        # Trích xuất đặc trưng
        with torch.no_grad():
            outputs = self.model(**inputs)
            
        # Lấy pooled output (vector đặc trưng toàn cục)
        # SwinModel outputs pooler_output có kích thước (1, 768)
        embedding = outputs.pooler_output.cpu().numpy().flatten()
        
        return embedding

    def embeddings(self, face_imgs):
        """
        Hỗ trợ trích xuất cho batch (giống hàm của FaceNet)
        """
        results = []
        for img in face_imgs:
            results.append(self.create_embedding(img))
        return np.array(results)

# Khởi tạo instance mặc định (giống cách gọi của FaceNet)
# swin_embedder = SwinFaceExtractor()
