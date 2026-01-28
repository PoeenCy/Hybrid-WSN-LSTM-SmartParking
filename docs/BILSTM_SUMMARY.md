# Tóm Tắt Mô Hình Bi-LSTM - Smart Parking System

## 📋 Giới Thiệu Chung

Mô hình **Bidirectional LSTM (Bi-LSTM)** được sử dụng trong đồ án để dự đoán trạng thái bãi đỗ xe (trống/đầy) từ dữ liệu cảm biến WSN (Wireless Sensor Network).

---

## 🎯 Mục Đích

Dự đoán trạng thái parking spot dựa trên chuỗi thời gian 6 timesteps (mỗi timestep cách nhau 5 giây), xử lý được dữ liệu bị thiếu do mất gói tin trong mạng WSN.

---

## 🏗️ Kiến Trúc Mô Hình

### Input (Đầu vào)
- **Dạng dữ liệu**: Chuỗi 6 timesteps (sliding window)
- **Mỗi timestep**: 1 giá trị (0 = trống, 1 = có xe)
- **Shape**: `(batch_size, 6, 1)`

### Layer 1: Bi-LSTM (64 units)
- **Forward LSTM** (32 units): Xử lý từ quá khứ → hiện tại
- **Backward LSTM** (32 units): Xử lý từ hiện tại → quá khứ
- **Output**: Kết hợp 2 hướng → 64 features
- **Return sequences**: True (giữ lại tất cả timesteps)

### Layer 2: Dropout (20%)
- Tắt ngẫu nhiên 20% neurons để tránh overfitting

### Layer 3: Bi-LSTM (32 units)
- **Forward LSTM** (16 units)
- **Backward LSTM** (16 units)
- **Output**: Kết hợp 2 hướng → 32 features
- **Return sequences**: False (chỉ lấy timestep cuối)

### Layer 4: Dropout (20%)
- Regularization thêm một lớp nữa

### Layer 5: Dense Output (1 unit)
- **Activation**: Sigmoid (cho ra xác suất từ 0-1)
- **Ngưỡng quyết định**: 0.5
  - < 0.5 → Dự đoán "Trống" (0)
  - ≥ 0.5 → Dự đoán "Có xe" (1)

---

## 🔧 Thông Số Kỹ Thuật

| Tham số | Giá trị |
|---------|---------|
| Window size | 6 timesteps |
| Resampling interval | 5 giây |
| LSTM units (layer 1) | 64 |
| LSTM units (layer 2) | 32 |
| Dropout rate | 0.2 (20%) |
| Optimizer | Adam (lr=0.001) |
| Loss function | Binary crossentropy |
| Batch size | 32 |
| Max epochs | 50 (có Early Stopping) |

---

## ⚙️ Tiền Xử Lý Dữ Liệu

1. **Lọc data** theo parking ID (P1, P2, P3, ...)
2. **Chuyển đổi** timestamp sang datetime
3. **Resampling** về khoảng đều 5 giây
4. **Forward fill** để lấp đầy các giá trị bị thiếu (do packet loss)
5. **Tạo sliding window** (mỗi window gồm 6 timesteps)
6. **Chia train/test**: 80% train, 20% test

---

## ✅ Tại Sao Dùng Bi-LSTM?

### So với LSTM thường:

| | LSTM | Bi-LSTM |
|---|------|---------|
| **Hướng xử lý** | Chỉ quá khứ → hiện tại | Cả 2 hướng ⟷ |
| **Độ chính xác** | Tốt | Tốt hơn |
| **Chi phí tính toán** | Thấp | Cao hơn ~2 lần |

### Lý do phù hợp với Smart Parking:

1. ✅ **Context đầy đủ hơn**: Trạng thái parking phụ thuộc cả xu hướng quá khứ và tương lai
2. ✅ **Xử lý missing data tốt**: Forward + Backward pass giúp "đoán" các giá trị thiếu chính xác hơn
3. ✅ **Độ chính xác cao hơn**: Khi có đủ data để train, Bi-LSTM luôn cho kết quả tốt hơn LSTM thường

---

## 📊 Đánh Giá Mô Hình

Các metrics được sử dụng:
- **Accuracy**: Tỷ lệ dự đoán đúng tổng thể
- **Precision**: Trong số dự đoán "có xe", bao nhiêu % đúng?
- **Recall**: Trong số thực tế "có xe", bao nhiêu % được phát hiện?
- **F1-Score**: Trung bình điều hòa của Precision và Recall

---

## 📁 Files Liên Quan

- **Code training**: `scripts/analysis/train_lstm.py`
- **Input data**: 
  - `data/predictions/wsn_output_for_lstm.csv` (dữ liệu WSN)
  - `data/predictions/parking_states.csv` (ground truth từ SUMO)
- **Output**:
  - `results/lstm_model.h5` (model đã train)
  - `results/confusion_matrix.png`
  - `results/training_history.png`

---

## 🎓 Công Thức Toán Học

### LSTM Cell Gates:
- **Forget Gate**: f_t = σ(W_f · [h_{t-1}, x_t] + b_f)
- **Input Gate**: i_t = σ(W_i · [h_{t-1}, x_t] + b_i)
- **Output Gate**: o_t = σ(W_o · [h_{t-1}, x_t] + b_o)
- **Cell State**: C_t = f_t ⊙ C_{t-1} + i_t ⊙ tanh(...)

### Bidirectional:
- **Forward**: h⃗_t = LSTM_forward(x_{t-5:t})
- **Backward**: h⃖_t = LSTM_backward(x_{t:t-5})
- **Concatenate**: h_t = [h⃗_t; h⃖_t]

---

## 📌 Kết Luận

Mô hình Bi-LSTM với 2 layers và dropout regularization được thiết kế tối ưu cho:
- Dự đoán trạng thái parking từ dữ liệu WSN có nhiễu
- Xử lý missing data do packet loss
- Đạt độ chính xác cao nhờ học được pattern từ cả 2 hướng thời gian

**Kết quả**: Model phù hợp cho hệ thống Smart Parking thực tế với WSN sensor network.
