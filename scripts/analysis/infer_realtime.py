# scripts/infer_realtime.py
import time
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from tensorflow.keras.models import load_model
from IPython.display import clear_output

SEQ_LEN = 6
model = load_model("models/lstm_parking.h5")

def predict_for(pid, df):
    s = df[df['parking_id']==pid].sort_values('timestamp')
    states = s['state'].values
    if len(states) < SEQ_LEN:
        return None
    x = states[-SEQ_LEN:].reshape(1, SEQ_LEN, 1)
    p = model.predict(x, verbose=0)[0,0]
    return float(p)

while True:
    df = pd.read_csv("data/parking_states.csv", dtype={'parking_id':str})
    predictions = {}
    for pid in df['parking_id'].unique():
        p = predict_for(pid, df)
        if p is not None:
            predictions[pid] = p * 100

    clear_output(wait=True)
    plt.figure(figsize=(8,5))
    plt.bar(predictions.keys(), predictions.values(), color="skyblue", edgecolor="black")
    plt.ylim(0,100)
    plt.title("Dự đoán mức chiếm chỗ theo thời gian thực (%)")
    plt.ylabel("Xác suất có xe (%)")
    plt.xlabel("Bãi đỗ")
    for i, (pid, val) in enumerate(predictions.items()):
        plt.text(i, val + 2, f"{val:.1f}%", ha='center')
    plt.show()

    time.sleep(10)
