# scripts/infer_all.py
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from tensorflow.keras.models import load_model

# === 1️ Đường dẫn ===
MODEL_PATH = "models/lstm_parking.h5"
DATA_PATH = "data/parking_states.csv"
OUT_CSV = "data/predicted_states.csv"

# === 2️ Load model ===
if not os.path.exists(MODEL_PATH):
    raise SystemExit(f"❌ Không tìm thấy model: {MODEL_PATH}")
model = load_model(MODEL_PATH)

# === 3️ Đọc dữ liệu ===
if not os.path.exists(DATA_PATH):
    raise SystemExit(f"❌ Không tìm thấy dữ liệu: {DATA_PATH}")
df = pd.read_csv(DATA_PATH, dtype={'parking_id': str})

SEQ_LEN = 6  # số bước dùng làm đầu vào

def predict_for(pid, df, seq_len=SEQ_LEN):
    """Dự đoán xác suất có xe đỗ cho 1 bãi"""
    s = df[df['parking_id'] == pid].sort_values('timestamp')
    states = s['state'].values
    if len(states) < seq_len:
        return None
    x = states[-seq_len:].reshape(1, seq_len, 1)
    p = model.predict(x, verbose=0)[0, 0]
    return float(p)

# === 4️ Dự đoán tất cả các bãi ===
predictions = []
for pid in sorted(df['parking_id'].unique()):
    prob = predict_for(pid, df)
    if prob is not None:
        status = "Occupied" if prob > 0.5 else "Empty"
        predictions.append({"parking_id": pid, "probability": prob, "predicted_state": status})
    else:
        predictions.append({"parking_id": pid, "probability": None, "predicted_state": "N/A"})

# === 5️ Xuất kết quả ===
pred_df = pd.DataFrame(predictions)
pred_df.to_csv(OUT_CSV, index=False)
print(f"Saved predictions to: {OUT_CSV}")

# === 6️ Tính toán mức độ chiếm chỗ trung bình ===
valid_probs = [p for p in pred_df['probability'] if p is not None]
if len(valid_probs) > 0:
    avg_occupancy = np.mean(valid_probs) * 100
    print(f"Average Predicted Occupancy: {avg_occupancy:.2f}%")

# === 7️ Vẽ biểu đồ mức độ chiếm chỗ ===
plt.figure(figsize=(7, 4))
plt.bar(pred_df['parking_id'], pred_df['probability'] * 100, color='skyblue', edgecolor='black')
plt.title("Mức độ chiếm chỗ dự đoán (%) cho từng bãi đỗ")
plt.xlabel("Parking ID")
plt.ylabel("Xác suất có xe (%)")
plt.ylim(0, 100)

# Ghi giá trị trên từng cột
for i, v in enumerate(pred_df['probability'] * 100):
    plt.text(i, v + 1, f"{v:.1f}%", ha='center', fontsize=9)

plt.tight_layout()
plt.savefig("data/predicted_occupancy.png", dpi=200)
plt.show()

print("Saved chart to: data/predicted_occupancy.png")
