# Sơ Đồ Kiến Trúc Mô Hình Bi-LSTM
## Smart Parking Occupancy Prediction System

---

## Minh Họa Chi Tiết Kiến Trúc Bi-LSTM

![Kiến trúc chi tiết mô hình Bi-LSTM](diagrams/bilstm_architecture.png)

> **Hình 1**: Sơ đồ chi tiết kiến trúc mô hình Bi-LSTM gồm 2 layers với forward (màu xanh lá) và backward (màu cam) LSTM cells, xử lý chuỗi 6 timesteps để dự đoán trạng thái parking.

---

## 1. Tổng Quan Kiến Trúc Hệ Thống

```mermaid
graph TB
    subgraph "Data Collection Layer"
        A1["SUMO Traffic Simulation<br/>(parking_states.csv)"]
        A2["WSN Sensor Network<br/>(wsn_output_for_lstm.csv)"]
    end
    
    subgraph "Data Preprocessing"
        B1["Timestamp Conversion"]
        B2["Resampling (5s intervals)"]
        B3["Forward Fill Missing Values"]
        B4["Sliding Window Creation<br/>(Window Size = 6)"]
    end
    
    subgraph "Bi-LSTM Model"
        C1["Input Layer<br/>(6 timesteps × 1 feature)"]
        C2["Bidirectional LSTM Layer 1<br/>(64 units, return_sequences=True)"]
        C3["Dropout Layer 1 (20%)"]
        C4["Bidirectional LSTM Layer 2<br/>(32 units)"]
        C5["Dropout Layer 2 (20%)"]
        C6["Dense Output Layer<br/>(1 unit, sigmoid)"]
    end
    
    subgraph "Prediction & Evaluation"
        D1["Binary Classification<br/>(0 = Free, 1 = Occupied)"]
        D2["Performance Metrics<br/>(Accuracy, Precision, Recall, F1)"]
    end
    
    A1 --> B1
    A2 --> B1
    B1 --> B2
    B2 --> B3
    B3 --> B4
    B4 --> C1
    C1 --> C2
    C2 --> C3
    C3 --> C4
    C4 --> C5
    C5 --> C6
    C6 --> D1
    D1 --> D2
    
    style C1 fill:#e1f5ff
    style C2 fill:#bbdefb
    style C4 fill:#bbdefb
    style C6 fill:#90caf9
```

---

## 2. Kiến Trúc Chi Tiết Mô Hình Bi-LSTM

```mermaid
graph LR
    subgraph "Input Sequence (Window Size = 6)"
        I1["t-5"]
        I2["t-4"]
        I3["t-3"]
        I4["t-2"]
        I5["t-1"]
        I6["t"]
    end
    
    subgraph "Bidirectional LSTM Layer 1 (64 units)"
        F1["Forward LSTM<br/>32 units"]
        B1["Backward LSTM<br/>32 units"]
    end
    
    subgraph "Concatenation Layer"
        CONCAT1["Concat Forward + Backward<br/>(64 features)"]
    end
    
    subgraph "Dropout Layer 1"
        DROP1["Dropout p=0.2"]
    end
    
    subgraph "Bidirectional LSTM Layer 2 (32 units)"
        F2["Forward LSTM<br/>16 units"]
        B2["Backward LSTM<br/>16 units"]
    end
    
    subgraph "Concatenation Layer 2"
        CONCAT2["Concat Forward + Backward<br/>(32 features)"]
    end
    
    subgraph "Dropout Layer 2"
        DROP2["Dropout p=0.2"]
    end
    
    subgraph "Dense Output Layer"
        DENSE["Dense (1 unit)<br/>Sigmoid Activation"]
        OUTPUT["Prediction<br/>(0 or 1)"]
    end
    
    I1 & I2 & I3 & I4 & I5 & I6 --> F1
    I1 & I2 & I3 & I4 & I5 & I6 --> B1
    
    F1 --> CONCAT1
    B1 --> CONCAT1
    CONCAT1 --> DROP1
    
    DROP1 --> F2
    DROP1 --> B2
    
    F2 --> CONCAT2
    B2 --> CONCAT2
    CONCAT2 --> DROP2
    
    DROP2 --> DENSE
    DENSE --> OUTPUT
    
    style F1 fill:#c8e6c9
    style B1 fill:#ffccbc
    style F2 fill:#c8e6c9
    style B2 fill:#ffccbc
    style DENSE fill:#fff59d
    style OUTPUT fill:#a5d6a7
```

---

## 3. Luồng Dữ Liệu Qua Mạng

```mermaid
sequenceDiagram
    participant Input as Input Sequence<br/>[t-5, t-4, ..., t]
    participant BiLSTM1 as Bi-LSTM Layer 1<br/>(64 units)
    participant Drop1 as Dropout 1<br/>(p=0.2)
    participant BiLSTM2 as Bi-LSTM Layer 2<br/>(32 units)
    participant Drop2 as Dropout 2<br/>(p=0.2)
    participant Dense as Dense Layer<br/>(sigmoid)
    participant Output as Output<br/>(Probability)
    
    Input->>BiLSTM1: Shape: (batch, 6, 1)
    BiLSTM1->>BiLSTM1: Forward Pass →<br/>Backward Pass ←
    BiLSTM1->>Drop1: Shape: (batch, 6, 64)
    Drop1->>BiLSTM2: Shape: (batch, 6, 64)
    BiLSTM2->>BiLSTM2: Forward Pass →<br/>Backward Pass ←
    BiLSTM2->>Drop2: Shape: (batch, 32)
    Drop2->>Dense: Shape: (batch, 32)
    Dense->>Output: Shape: (batch, 1)
    Output-->>Output: Threshold (0.5)<br/>0 = Free<br/>1 = Occupied
```

---

## 4. Thông Số Kỹ Thuật Mô Hình

### Hyperparameters

| Tham số | Giá trị | Mô tả |
|---------|---------|-------|
| **Window Size** | 6 | Số timesteps trong mỗi chuỗi đầu vào |
| **Resampling Interval** | 5 giây | Khoảng thời gian resampling |
| **LSTM Units (Layer 1)** | 64 | Số units trong Bi-LSTM layer 1 |
| **LSTM Units (Layer 2)** | 32 | Số units trong Bi-LSTM layer 2 |
| **Dropout Rate** | 0.2 (20%) | Tỷ lệ dropout để tránh overfitting |
| **Activation (Output)** | sigmoid | Hàm kích hoạt output layer |
| **Loss Function** | binary_crossentropy | Hàm loss cho binary classification |
| **Optimizer** | Adam (lr=0.001) | Thuật toán optimization |
| **Batch Size** | 32 | Số samples mỗi gradient update |
| **Epochs** | 50 | Số epochs tối đa (Early Stopping) |
| **Early Stopping Patience** | 10 | Số epochs không cải thiện trước khi dừng |

---

## 5. Chi Tiết Từng Layer

### Cấu Trúc Bên Trong LSTM Cell

![LSTM Cell Structure and Bidirectional Processing](diagrams/lstm_cell_structure.png)

> **Hình 2**: (Trái) Cấu trúc bên trong LSTM cell với 3 gates chính: Forget Gate (đỏ), Input Gate (xanh dương), Output Gate (xanh lá). (Phải) Cơ chế xử lý Bidirectional với Forward và Backward LSTM kết hợp.

### 5.1 Input Layer
```
Shape: (batch_size, 6, 1)
- 6 timesteps (sliding window)
- 1 feature (parking state: 0 or 1)
```

### 5.2 Bidirectional LSTM Layer 1
```
Configuration:
- Units: 64 (32 forward + 32 backward)
- Return sequences: True (output cho mọi timestep)
- Activation: tanh (internal)
- Recurrent activation: sigmoid (gates)

Forward LSTM:  Xử lý dữ liệu từ t-5 → t
Backward LSTM: Xử lý dữ liệu từ t → t-5

Output shape: (batch_size, 6, 64)
```

### 5.3 Dropout Layer 1
```
Rate: 0.2 (randomly drop 20% of neurons)
Purpose: Regularization, prevent overfitting
```

### 5.4 Bidirectional LSTM Layer 2
```
Configuration:
- Units: 32 (16 forward + 16 backward)
- Return sequences: False (chỉ output timestep cuối)
- Activation: tanh (internal)
- Recurrent activation: sigmoid (gates)

Output shape: (batch_size, 32)
```

### 5.5 Dropout Layer 2
```
Rate: 0.2
Purpose: Additional regularization
```

### 5.6 Dense Output Layer
```
Units: 1
Activation: sigmoid (output probability 0-1)
Threshold: 0.5
  - < 0.5 → Class 0 (Parking Free)
  - ≥ 0.5 → Class 1 (Parking Occupied)

Output shape: (batch_size, 1)
```

---

## 6. Quá Trình Tiền Xử Lý Dữ Liệu

```mermaid
flowchart TD
    A["Raw WSN Data<br/>(wsn_output_for_lstm.csv)"] --> B["Filter by Parking ID<br/>(e.g., P1, P2, P3, ...)"]
    B --> C["Convert Timestamp to Datetime"]
    C --> D["Set Datetime as Index"]
    D --> E["Sort by Time"]
    E --> F["Resample to 5s Intervals<br/>(uniform timesteps)"]
    F --> G["Forward Fill Missing Values<br/>(handle packet loss)"]
    G --> H["Fill Initial NaN with 0"]
    H --> I["Create Sliding Windows<br/>(window_size = 6)"]
    I --> J["Reshape for LSTM<br/>(samples, 6, 1)"]
    J --> K["Train/Test Split<br/>(80% / 20%)"]
    K --> L["Ready for Training"]
    
    style A fill:#ffebee
    style F fill:#fff3e0
    style G fill:#e8f5e9
    style I fill:#e3f2fd
    style L fill:#c8e6c9
```

---

## 7. Evaluation Metrics

Model được đánh giá dựa trên các metrics sau:

| Metric | Công thức | Ý nghĩa |
|--------|-----------|---------|
| **Accuracy** | (TP + TN) / (TP + TN + FP + FN) | Tỷ lệ dự đoán đúng tổng thể |
| **Precision** | TP / (TP + FP) | Tỷ lệ dự đoán "Occupied" đúng |
| **Recall** | TP / (TP + FN) | Tỷ lệ phát hiện được "Occupied" thực tế |
| **F1-Score** | 2 × (Precision × Recall) / (Precision + Recall) | Trung bình điều hòa của Precision và Recall |

**Confusion Matrix:**
```
                Predicted
              Free  Occupied
Actual Free    TN      FP
     Occupied  FN      TP
```

---

## 8. Ưu Điểm của Bi-LSTM So Với LSTM Thường

| Đặc điểm | LSTM | Bi-LSTM |
|----------|------|---------|
| **Hướng xử lý** | Chỉ từ quá khứ → hiện tại | Cả quá khứ ⟷ tương lai |
| **Context** | Unidirectional | Bidirectional |
| **Accuracy** | Tốt | Tốt hơn (vì có thêm context từ tương lai) |
| **Computational Cost** | Thấp hơn | Cao hơn (~2x) |
| **Use Case** | Dự đoán real-time | Phân tích chuỗi hoàn chỉnh |

### Tại sao sử dụng Bi-LSTM cho Smart Parking?

1. **Context từ cả 2 phía**: Trạng thái parking không chỉ phụ thuộc vào quá khứ mà còn có thể được suy ra từ xu hướng tương lai
2. **Tăng độ chính xác**: Bi-LSTM có khả năng học pattern tốt hơn trong chuỗi thời gian
3. **Xử lý missing data tốt hơn**: Forward + Backward pass giúp interpolate gaps hiệu quả hơn

---

## 9. Training Process

### Pipeline Tổng Quan

![Smart Parking Data Flow Pipeline](diagrams/data_flow_pipeline.png)

> **Hình 3**: Pipeline hoàn chỉnh từ thu thập dữ liệu (SUMO + WSN) đến training và evaluation mô hình Bi-LSTM.

### Chi Tiết Workflow

```mermaid
graph TD
    A["Load WSN Data"] --> B["Preprocessing<br/>(Resample + Forward Fill)"]
    B --> C["Create Sliding Windows<br/>(window_size=6)"]
    C --> D["Train/Test Split<br/>(80/20)"]
    D --> E["Build Bi-LSTM Model"]
    E --> F["Training Loop<br/>(Max 50 Epochs)"]
    F --> G{"Early Stopping<br/>Triggered?"}
    G -->|Yes| H["Restore Best Weights"]
    G -->|No| F
    H --> I["Save Model<br/>(lstm_model.h5)"]
    I --> J["Evaluation<br/>(Test Set)"]
    J --> K["Calculate Metrics<br/>(Acc, Prec, Recall, F1)"]
    K --> L["Plot Results<br/>(Confusion Matrix, History)"]
    L --> M["Compare with Ground Truth"]
    
    style F fill:#bbdefb
    style G fill:#fff59d
    style I fill:#c8e6c9
    style K fill:#ffccbc
```

---

## 10. Kết Luận

Mô hình **Bi-LSTM** được thiết kế để:
- Dự đoán trạng thái parking (Free/Occupied) từ dữ liệu WSN có nhiễu và mất gói tin
- Xử lý chuỗi thời gian với sliding window (6 timesteps)
- Tận dụng context forward và backward để cải thiện độ chính xác
- Ngăn overfitting bằng Dropout layers và Early Stopping

**Kết quả**: Model đạt độ chính xác cao trong việc dự đoán trạng thái parking từ dữ liệu WSN với packet loss, phù hợp cho hệ thống Smart Parking thực tế.
