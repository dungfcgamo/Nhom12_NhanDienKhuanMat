import torch
import torch.nn as nn
import torch.optim as optim
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset
from transformers import SwinModel, AutoImageProcessor
import math
import numpy as np
import os
import cv2

# ==========================================
# 1. ArcFace Loss Implementation
# ==========================================
class ArcFaceLoss(nn.Module):
    def __init__(self, in_features, out_features, s=30.0, m=0.50, easy_margin=False):
        super(ArcFaceLoss, self).__init__()
        self.in_features = in_features
        self.out_features = out_features
        self.s = s
        self.m = m
        self.weight = nn.Parameter(torch.FloatTensor(out_features, in_features))
        nn.init.xavier_uniform_(self.weight)
        
        self.easy_margin = easy_margin
        self.cos_m = math.cos(m)
        self.sin_m = math.sin(m)
        self.th = math.cos(math.pi - m)
        self.mm = math.sin(math.pi - m) * m

    def forward(self, input, label):
        # normalize features
        cosine = F.linear(F.normalize(input), F.normalize(self.weight))
        sine = torch.sqrt(1.0 - torch.pow(cosine, 2))
        
        phi = cosine * self.cos_m - sine * self.sin_m
        if self.easy_margin:
            phi = torch.where(cosine > 0, phi, cosine)
        else:
            phi = torch.where(cosine > self.th, phi, cosine - self.mm)
            
        one_hot = torch.zeros(cosine.size(), device=input.device)
        one_hot.scatter_(1, label.view(-1, 1).long(), 1)
        
        output = (one_hot * phi) + ((1.0 - one_hot) * cosine)
        output *= self.s
        
        loss = F.cross_entropy(output, label)
        return loss, output

# ==========================================
# 2. Swin Transformer Face Model
# ==========================================
class SwinFaceModel(nn.Module):
    def __init__(self, model_name="microsoft/swin-tiny-patch4-window7-224"):
        super(SwinFaceModel, self).__init__()
        self.swin = SwinModel.from_pretrained(model_name)
        # Swin-Tiny pooler output is 768
        self.embed_dim = 768
        
    def forward(self, pixel_values):
        outputs = self.swin(pixel_values=pixel_values)
        return outputs.pooler_output

# ==========================================
# 3. Dummy Dataset for Testing
# ==========================================
class DummyFaceDataset(Dataset):
    def __init__(self, num_samples=100, num_classes=10):
        self.num_samples = num_samples
        self.num_classes = num_classes
        self.processor = AutoImageProcessor.from_pretrained("microsoft/swin-tiny-patch4-window7-224")

    def __len__(self):
        return self.num_samples

    def __getitem__(self, idx):
        # Create a random dummy image (simulating a face crop)
        img = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
        inputs = self.processor(images=img, return_tensors="pt")
        label = torch.tensor(idx % self.num_classes, dtype=torch.long)
        return inputs['pixel_values'].squeeze(0), label

# ==========================================
# 4. Training Loop
# ==========================================
def train_swin_arcface(epochs=2):
    print("Khởi tạo mô hình SwinFaceModel...")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = SwinFaceModel().to(device)
    
    num_classes = 10  # Ví dụ 10 người
    print(f"Khởi tạo ArcFace Loss (num_classes={num_classes})...")
    arcface = ArcFaceLoss(in_features=model.embed_dim, out_features=num_classes).to(device)
    
    optimizer = optim.Adam([
        {'params': model.parameters(), 'lr': 1e-4},
        {'params': arcface.parameters(), 'lr': 1e-3}
    ])
    
    dataset = DummyFaceDataset(num_samples=32, num_classes=num_classes)
    dataloader = DataLoader(dataset, batch_size=8, shuffle=True)
    
    print("Bắt đầu huấn luyện...")
    for epoch in range(epochs):
        model.train()
        arcface.train()
        total_loss = 0
        
        for batch_idx, (images, labels) in enumerate(dataloader):
            images, labels = images.to(device), labels.to(device)
            
            optimizer.zero_grad()
            embeddings = model(images)
            loss, _ = arcface(embeddings, labels)
            
            loss.backward()
            optimizer.step()
            
            total_loss += loss.item()
            
        print(f"Epoch [{epoch+1}/{epochs}], Loss: {total_loss/len(dataloader):.4f}")
        
    print("Huấn luyện hoàn tất!")
    # Lưu trọng số mô hình
    os.makedirs('weights', exist_ok=True)
    torch.save(model.state_dict(), 'weights/swin_face_model.pth')
    print("Đã lưu trọng số tại 'weights/swin_face_model.pth'")

if __name__ == "__main__":
    train_swin_arcface()
