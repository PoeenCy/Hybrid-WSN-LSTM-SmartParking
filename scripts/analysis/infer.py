import numpy as np
import pandas as pd
from tensorflow.keras.models import load_model

# === 1️ Load model đã huấn luyện ===
model = load_model("models/lstm_parking.h5")

# === 2️ Hàm dự đoán cho 1 bãi đỗ cụ thể ===
def predict_for(pid, df, seq_len=6):
    s = df[df['parking_id']==pid].sort_values('timestamp')
    states = s['state'].values
    if len(states) < seq_len:
        return None
    x = states[-seq_len:].reshape(1, seq_len, 1)   # lấy 6 trạng thái gần nhất
    p = model.predict(x)[0,0]
    return float(p)  # xác suất có xe

# === 3️ Đọc dữ liệu hiện tại ===
df = pd.read_csv("data/parking_states.csv", dtype={'parking_id':str})

# === 4️ Gọi dự đoán ===
print(predict_for("P5", df))
