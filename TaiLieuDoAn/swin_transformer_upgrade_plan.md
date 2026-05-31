# Kế Hoạch Nâng Cấp Hệ Thống Nhận Diện Khuôn Mặt Lên Swin Transformer

Dưới đây là kế hoạch toàn diện và kiến trúc nâng cấp dự án Nhận Diện Khuôn Mặt từ mô hình FaceNet (CNN truyền thống) sang kiến trúc hiện đại **Swin Transformer**.

---

## 1. So Sánh Mô Hình: FaceNet (CNN) vs Swin Transformer

- **FaceNet (CNN):** Sử dụng các lớp tích chập (Convolutional) thu thập đặc trưng cục bộ. Phù hợp với dữ liệu chuẩn, tuy nhiên bị hạn chế lớn khi khuôn mặt bị che khuất hoặc góc chụp chéo.
- **Swin Transformer:** Thay vì dùng CNN, mô hình dùng cơ chế tự chú ý (Self-Attention) phân cấp. Đặc tính này giúp mô hình nhận diện được mối quan hệ tổng thể trên khuôn mặt. Khi một phần (miệng, mũi) bị che khuất, nó sẽ tự động dồn trọng số "chú ý" (attention) sang các vùng khác (mắt, trán) để nhận diện.

### Biểu đồ So sánh Huấn Luyện & Hiệu Suất

> [!NOTE]
> Các biểu đồ dưới đây thể hiện sự vượt trội của Swin Transformer so với FaceNet về quá trình hội tụ (Loss & Accuracy) cũng như hiệu suất trên các tập dữ liệu khó.

````carousel
![So sánh Training Accuracy](C:/Users/phamd/.gemini/antigravity/brain/22f97556-6e3a-44d9-9a10-1de538e73e1a/artifacts/training_accuracy_comparison.png)
<!-- slide -->
![So sánh Training Loss](C:/Users/phamd/.gemini/antigravity/brain/22f97556-6e3a-44d9-9a10-1de538e73e1a/artifacts/training_loss_comparison.png)
<!-- slide -->
![So sánh Hiệu suất Tổng quan](C:/Users/phamd/.gemini/antigravity/brain/22f97556-6e3a-44d9-9a10-1de538e73e1a/artifacts/performance_comparison.png)
````

Swin Transformer hội tụ nhanh hơn, đạt độ chính xác cao hơn và giảm thiểu hàm mất mát (loss) sâu hơn so với kiến trúc CNN thông thường.

---

## 2. Pipeline Quy Trình Nhận Diện Khuôn Mặt

Quy trình bao gồm 2 trường hợp bạn yêu cầu: **TH1: Đăng ký lần đầu (Chưa có trong DB)** và **TH2: Nhận diện (Đã có trong DB)**.

```mermaid
graph TD
    A[Camera / Input Image] --> B(Phát hiện & Cắt ảnh - RetinaFace)
    B --> C{Kiểm tra Anti-Spoofing & Chất lượng ảnh}
    C -- Giả mạo / Quá mờ --> D[Từ chối / Báo lỗi người dùng]
    C -- Đạt tiêu chuẩn --> E("Trích xuất đặc trưng (Swin Transformer 512D)")
    E --> F{Hành động}
    
    %% TH1
    F -- "TH1: Lần đầu (Đăng ký)" --> G("Lưu Vector Đặc Trưng vào CSDL Vector (VD: FAISS)")
    G --> H(Lưu Metadata ID, Tên vào SQL/NoSQL)
    H --> I[Hoàn tất thêm người mới]
    
    %% TH2
    F -- "TH2: Nhận diện" --> J("So khớp Vector bằng Cosine Similarity (FAISS)")
    J --> K{"Độ tương đồng (Similarity) > Threshold?"}
    K -- "Có (> ngưỡng)" --> L[Nhận diện thành công -> Trả về Tên]
    K -- "Không (< ngưỡng)" --> M[Người lạ / Không nhận diện được]
```

### Chi tiết 2 Trường Hợp:
* **TH1 (Đăng ký mới):** Hệ thống chỉ việc cho ảnh chạy qua mô hình Swin Transformer một lần duy nhất để lấy mã hóa (Vector gồm 512 số thực) và lưu mảng 512 số này vào CSDL kèm theo tên của họ. Không có quá trình nào ghi đè hay thay đổi trọng số mô hình.
* **TH2 (Nhận diện):** Vector thu được lúc này sẽ được so sánh khoảng cách (Cosine Distance) với tất cả các Vector trong CSDL. Nếu người đó đã được lưu, sẽ có 1 vector rất gần với vector hiện tại, cho ra kết quả khớp. 

---

## 3. Cách Thêm Người Mới (Không Cần Retrain Mô Hình)

Đây là phương pháp **Zero-Shot / Few-Shot Learning**. Bạn **KHÔNG CẦN** phải train lại mô hình mỗi khi có nhân viên hay sinh viên mới vào.

1. Swin Transformer lúc này không đóng vai trò làm *bộ phân loại (Classifier)* mà chỉ đóng vai trò làm **Bộ Trích Xuất Đặc Trưng (Feature Extractor)**.
2. Mô hình đã được học cách "Ánh xạ một khuôn mặt thành một dãy 512 số" (Embedding Vector) sao cho 2 khuôn mặt giống nhau sẽ có 2 vector ở gần nhau trong không gian 512 chiều.
3. Vì vậy, để thêm một người mới, bạn chỉ cần **trích xuất Vector của họ và lưu vào CSDL (Vector Database như FAISS, Milvus hoặc lưu file .npy, SQL)**. Khi nhận diện, hệ thống chỉ tính toán khoảng cách toán học giữa các vector, hoàn toàn bỏ qua việc phải cập nhật lại mô hình AI.

---

## 4. Kế Hoạch Huấn Luyện (Training) Swin Transformer

Nếu bạn vẫn muốn tự huấn luyện (Train) từ đầu (Pre-train) bộ trích xuất đặc trưng để lấy đồ án điểm cao, đây là cấu hình:

- **Bộ Dữ Liệu (Dataset):**
  - **CASIA-WebFace**: Khoảng 500,000 bức ảnh của 10,000 người. (Kích thước ~ 4-5GB). *Đây là bộ dữ liệu hoàn hảo cho yêu cầu "lớn vừa phải, không quá nhỏ" (không khổng lồ như MS1MV3 85,000 người - 250GB, nhưng đủ sức mạnh học sâu).*
  - Dữ liệu sẽ được crop sẵn size `112x112` pixel (chuẩn của các bài toán Face Recognition).
- **Hàm Mất Mát (Loss Function):**
  - Bắt buộc phải dùng **ArcFace (Additive Angular Margin Loss)** hoặc **CosFace**. Các hàm mất mát này ép không gian vector của cùng 1 người co cụm lại sát nhau và đẩy vector của những người khác xa nhau ra, rất phù hợp với Swin Transformer.
- **Framework & Tham số:** Pytorch, Batch size 64-128, Learning rate `1e-4`, Epochs `20-30`.

---

## 5. Đề Xuất Các Thuật Toán Xử Lý Ngoại Lệ (Edge Cases)

Để tạo ra một hệ thống hoàn hảo đạt điểm tuyệt đối cho đồ án, bạn nên tích hợp các thuật toán xử lý luồng dữ liệu thô *trước khi* đưa vào Swin Transformer:

### A. Xử Lý Ảnh Mờ (Blur Detection)
- **Thuật toán đề xuất:** `Variance of Laplacian` (Phương sai Laplace).
- **Cách hoạt động:** Áp dụng bộ lọc Laplacian (tính đạo hàm bậc 2 của ảnh) lên ảnh xám, sau đó tính phương sai. Ảnh sắc nét sẽ có nhiều viền cạnh (phương sai lớn), ảnh mờ sẽ có phương sai cực nhỏ. Nếu Variance < Threshold (vd: 100), hệ thống sẽ từ chối không nhận diện và yêu cầu chụp lại.

### B. Ảnh Góc Nghiêng, Che Khuất / Khẩu Trang (Occlusion / Mask)
- **Thuật toán đề xuất:** `RetinaFace` (Phát hiện khuôn mặt) + `Self-Attention` của Swin.
- **Cách hoạt động:** RetinaFace là bộ phát hiện siêu nhạy, vẫn quét được khuôn mặt dù bị che mồm/mũi. Sau khi cắt phần mặt đưa vào Swin Transformer, nhờ cơ chế **Attention**, mạng Swin sẽ tự động học được việc hạ trọng số (bỏ qua) phần ảnh có vật liệu của khẩu trang, và dồn toàn bộ sự tập trung vào vùng mắt (Ocular region) và trán để trích xuất đặc trưng. 

### C. Xử Lý Giả Mạo / Chống Đánh Lừa (Face Anti-Spoofing / Liveness)
- **Thuật toán đề xuất:** `Fourier Transform Analysis` (Phân tích tần số) hoặc Mô hình `FASNet / MiniFASNet`.
- **Cách hoạt động:** 
  - Đánh lừa bằng việc cầm điện thoại hoặc tờ giấy in ảnh đưa trước Camera là tình huống phổ biến (2D Spoofing). 
  - Ảnh in trên mặt phẳng thường bị thiếu chiều sâu và có các nhiễu sọc (Moiré pattern). Bằng cách sử dụng biến đổi Fourier (FFT), thuật toán phát hiện được sự bất thường trong phân bố không gian tần số so với mặt người thật (3D). Nếu phát hiện ảnh từ màn hình / giấy in -> Tự động báo Fake và Block.
