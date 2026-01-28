#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Diagnose LSTM Model - Kiểm tra và phân tích model đã train
"""

import os
import sys
import pandas as pd
import numpy as np
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
import warnings
warnings.filterwarnings('ignore')

os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

try:
    from tensorflow.keras.models import load_model
    TENSORFLOW_AVAILABLE = True
except ImportError:
    print("ERROR: TensorFlow not available!")
    sys.exit(1)

# Configuration
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, '..'))

DATA_FILE = os.path.join(PROJECT_ROOT, 'data', 'predictions', 'wsn_output_for_lstm.csv')
MODEL_FILE = os.path.join(PROJECT_ROOT, 'models', 'lstm_parking.h5')

WINDOW_SIZE = 6
RESAMPLE_INTERVAL = '5S'
PARKING_ID = 'P1'

def preprocess_wsn_data(df, parking_id, resample_interval='5S'):
    df_spot = df[df['parking_id'] == parking_id].copy()
    df_spot['datetime'] = pd.to_datetime(df_spot['timestamp'], unit='s')
    df_spot = df_spot.set_index('datetime')
    df_spot = df_spot.sort_index()
    df_resampled = df_spot['state'].resample(resample_interval).first()
    df_filled = df_resampled.ffill()
    df_filled = df_filled.fillna(0)
    return df_filled

def create_lstm_dataset(data, window_size=6):
    X, y = [], []
    for i in range(len(data) - window_size):
        X.append(data[i:i+window_size])
        y.append(data[i+window_size])
    return np.array(X), np.array(y)

def main():
    print("="*80)
    print("LSTM MODEL DIAGNOSIS")
    print("="*80)
    
    # Load data
    print("\n[1] Loading data...")
    df_wsn = pd.read_csv(DATA_FILE)
    data = preprocess_wsn_data(df_wsn, PARKING_ID, RESAMPLE_INTERVAL)
    print(f"  Data length: {len(data)}")
    print(f"  State distribution:")
    print(f"    0: {len(data[data == 0])} ({len(data[data == 0])/len(data)*100:.1f}%)")
    print(f"    1: {len(data[data == 1])} ({len(data[data == 1])/len(data)*100:.1f}%)")
    
    # Create dataset
    print("\n[2] Creating dataset...")
    X, y_true = create_lstm_dataset(data.values, WINDOW_SIZE)
    X = X.reshape((X.shape[0], X.shape[1], 1))
    print(f"  Samples: {len(X)}")
    print(f"  True labels distribution:")
    print(f"    0: {len(y_true[y_true == 0])} ({len(y_true[y_true == 0])/len(y_true)*100:.1f}%)")
    print(f"    1: {len(y_true[y_true == 1])} ({len(y_true[y_true == 1])/len(y_true)*100:.1f}%)")
    
    # Load model
    print("\n[3] Loading model...")
    if not os.path.exists(MODEL_FILE):
        print(f"ERROR: Model file not found: {MODEL_FILE}")
        return
    
    model = load_model(MODEL_FILE)
    print(f"  ✅ Model loaded")
    
    # Predict
    print("\n[4] Making predictions...")
    y_pred_prob = model.predict(X, verbose=0)
    y_pred_05 = (y_pred_prob > 0.5).astype(int).flatten()
    y_pred_03 = (y_pred_prob > 0.3).astype(int).flatten()
    y_pred_07 = (y_pred_prob > 0.7).astype(int).flatten()
    
    print(f"\n  Prediction probability statistics:")
    print(f"    Min: {y_pred_prob.min():.4f}")
    print(f"    Max: {y_pred_prob.max():.4f}")
    print(f"    Mean: {y_pred_prob.mean():.4f}")
    print(f"    Std: {y_pred_prob.std():.4f}")
    print(f"    Median: {np.median(y_pred_prob):.4f}")
    
    print(f"\n  Predictions with threshold 0.5:")
    print(f"    0: {len(y_pred_05[y_pred_05 == 0])} ({len(y_pred_05[y_pred_05 == 0])/len(y_pred_05)*100:.1f}%)")
    print(f"    1: {len(y_pred_05[y_pred_05 == 1])} ({len(y_pred_05[y_pred_05 == 1])/len(y_pred_05)*100:.1f}%)")
    
    print(f"\n  Predictions with threshold 0.3:")
    print(f"    0: {len(y_pred_03[y_pred_03 == 0])} ({len(y_pred_03[y_pred_03 == 0])/len(y_pred_03)*100:.1f}%)")
    print(f"    1: {len(y_pred_03[y_pred_03 == 1])} ({len(y_pred_03[y_pred_03 == 1])/len(y_pred_03)*100:.1f}%)")
    
    print(f"\n  Predictions with threshold 0.7:")
    print(f"    0: {len(y_pred_07[y_pred_07 == 0])} ({len(y_pred_07[y_pred_07 == 0])/len(y_pred_07)*100:.1f}%)")
    print(f"    1: {len(y_pred_07[y_pred_07 == 1])} ({len(y_pred_07[y_pred_07 == 1])/len(y_pred_07)*100:.1f}%)")
    
    # Calculate metrics with different thresholds
    print("\n[5] Metrics with different thresholds:")
    print(f"\n  Threshold 0.5:")
    print(f"    Accuracy: {accuracy_score(y_true, y_pred_05):.4f}")
    print(f"    Precision: {precision_score(y_true, y_pred_05, zero_division=0):.4f}")
    print(f"    Recall: {recall_score(y_true, y_pred_05, zero_division=0):.4f}")
    print(f"    F1: {f1_score(y_true, y_pred_05, zero_division=0):.4f}")
    try:
        cm = confusion_matrix(y_true, y_pred_05, labels=[0, 1])
        print(f"    Confusion Matrix:")
        print(f"      [[TN={cm[0,0]}, FP={cm[0,1]}],")
        print(f"       [FN={cm[1,0]}, TP={cm[1,1]}]]")
    except:
        print(f"    Confusion Matrix: Cannot compute (single class)")
    
    print(f"\n  Threshold 0.3:")
    print(f"    Accuracy: {accuracy_score(y_true, y_pred_03):.4f}")
    print(f"    Precision: {precision_score(y_true, y_pred_03, zero_division=0):.4f}")
    print(f"    Recall: {recall_score(y_true, y_pred_03, zero_division=0):.4f}")
    print(f"    F1: {f1_score(y_true, y_pred_03, zero_division=0):.4f}")
    
    print(f"\n  Threshold 0.7:")
    print(f"    Accuracy: {accuracy_score(y_true, y_pred_07):.4f}")
    print(f"    Precision: {precision_score(y_true, y_pred_07, zero_division=0):.4f}")
    print(f"    Recall: {recall_score(y_true, y_pred_07, zero_division=0):.4f}")
    print(f"    F1: {f1_score(y_true, y_pred_07, zero_division=0):.4f}")
    
    # Find optimal threshold
    print("\n[6] Finding optimal threshold...")
    best_threshold = 0.5
    best_f1 = 0
    for threshold in np.arange(0.1, 1.0, 0.05):
        y_pred_t = (y_pred_prob > threshold).astype(int).flatten()
        f1 = f1_score(y_true, y_pred_t, zero_division=0)
        if f1 > best_f1:
            best_f1 = f1
            best_threshold = threshold
    
    y_pred_best = (y_pred_prob > best_threshold).astype(int).flatten()
    print(f"  Best threshold: {best_threshold:.2f}")
    print(f"  Best F1: {best_f1:.4f}")
    print(f"  Accuracy at best threshold: {accuracy_score(y_true, y_pred_best):.4f}")
    print(f"  Precision: {precision_score(y_true, y_pred_best, zero_division=0):.4f}")
    print(f"  Recall: {recall_score(y_true, y_pred_best, zero_division=0):.4f}")
    
    print("\n" + "="*80)
    print("DIAGNOSIS COMPLETED!")
    print("="*80)

if __name__ == "__main__":
    main()
