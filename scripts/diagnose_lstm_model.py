#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Diagnose LSTM Model - Phân tích chi tiết model đã train
Kiểm tra vấn đề với metrics (Accuracy=1.0 nhưng Precision/Recall/F1=0.0)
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
    print("Please install: pip install tensorflow")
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
    print("LSTM MODEL DIAGNOSIS - Phân tích chi tiết")
    print("="*80)
    
    # Load data
    print("\n[1] Loading data...")
    if not os.path.exists(DATA_FILE):
        print(f"ERROR: Data file not found: {DATA_FILE}")
        return
    
    df_wsn = pd.read_csv(DATA_FILE)
    data = preprocess_wsn_data(df_wsn, PARKING_ID, RESAMPLE_INTERVAL)
    print(f"  Data length: {len(data)}")
    print(f"  State distribution:")
    state_counts = data.value_counts()
    for state, count in state_counts.items():
        print(f"    {int(state)}: {count} ({count/len(data)*100:.1f}%)")
    
    # Create dataset
    print("\n[2] Creating dataset...")
    X, y_true = create_lstm_dataset(data.values, WINDOW_SIZE)
    X = X.reshape((X.shape[0], X.shape[1], 1))
    print(f"  Samples: {len(X)}")
    print(f"  True labels distribution:")
    unique_true, counts_true = np.unique(y_true, return_counts=True)
    for label, count in zip(unique_true, counts_true):
        print(f"    Class {int(label)}: {count} ({count/len(y_true)*100:.1f}%)")
    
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
    
    print(f"\n  Prediction Probability Statistics:")
    print(f"    Min: {y_pred_prob.min():.4f}")
    print(f"    Max: {y_pred_prob.max():.4f}")
    print(f"    Mean: {y_pred_prob.mean():.4f}")
    print(f"    Std: {y_pred_prob.std():.4f}")
    print(f"    Median: {np.median(y_pred_prob):.4f}")
    print(f"    Percentiles:")
    print(f"      25%: {np.percentile(y_pred_prob, 25):.4f}")
    print(f"      50%: {np.percentile(y_pred_prob, 50):.4f}")
    print(f"      75%: {np.percentile(y_pred_prob, 75):.4f}")
    
    # Test different thresholds
    print("\n[5] Testing different thresholds...")
    thresholds = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
    best_metrics = None
    best_threshold = 0.5
    best_f1 = 0
    
    print(f"\n{'Threshold':<12} {'Accuracy':<12} {'Precision':<12} {'Recall':<12} {'F1':<12} {'Pred 0':<10} {'Pred 1':<10}")
    print("-" * 80)
    
    for threshold in thresholds:
        y_pred_t = (y_pred_prob > threshold).astype(int).flatten()
        
        # Count predictions
        unique_pred, counts_pred = np.unique(y_pred_t, return_counts=True)
        pred_counts = {int(k): int(v) for k, v in zip(unique_pred, counts_pred)}
        pred_0 = pred_counts.get(0, 0)
        pred_1 = pred_counts.get(1, 0)
        
        # Calculate metrics
        acc = accuracy_score(y_true, y_pred_t)
        prec = precision_score(y_true, y_pred_t, labels=[0, 1], zero_division=0)
        rec = recall_score(y_true, y_pred_t, labels=[0, 1], zero_division=0)
        f1 = f1_score(y_true, y_pred_t, labels=[0, 1], zero_division=0)
        
        print(f"{threshold:<12.1f} {acc:<12.4f} {prec:<12.4f} {rec:<12.4f} {f1:<12.4f} {pred_0:<10} {pred_1:<10}")
        
        if f1 > best_f1:
            best_f1 = f1
            best_threshold = threshold
            best_metrics = {
                'threshold': threshold,
                'accuracy': acc,
                'precision': prec,
                'recall': rec,
                'f1': f1,
                'y_pred': y_pred_t
            }
    
    # Best threshold results
    print("\n" + "="*80)
    print(f"BEST THRESHOLD: {best_threshold}")
    print("="*80)
    if best_metrics:
        print(f"  Accuracy:  {best_metrics['accuracy']:.4f}")
        print(f"  Precision: {best_metrics['precision']:.4f}")
        print(f"  Recall:    {best_metrics['recall']:.4f}")
        print(f"  F1-Score:  {best_metrics['f1']:.4f}")
        
        # Confusion matrix
        cm = confusion_matrix(y_true, best_metrics['y_pred'], labels=[0, 1])
        print(f"\n  Confusion Matrix:")
        print(f"    [[TN={cm[0,0]:4d}, FP={cm[0,1]:4d}],")
        print(f"     [FN={cm[1,0]:4d}, TP={cm[1,1]:4d}]]")
        
        # Prediction distribution
        unique_pred, counts_pred = np.unique(best_metrics['y_pred'], return_counts=True)
        print(f"\n  Prediction Distribution:")
        for label, count in zip(unique_pred, counts_pred):
            print(f"    Class {int(label)}: {count} ({count/len(best_metrics['y_pred'])*100:.1f}%)")
    
    # Analysis
    print("\n" + "="*80)
    print("ANALYSIS")
    print("="*80)
    
    y_pred_05 = (y_pred_prob > 0.5).astype(int).flatten()
    unique_pred_05, counts_pred_05 = np.unique(y_pred_05, return_counts=True)
    
    if len(unique_pred_05) == 1:
        print("⚠️  PROBLEM DETECTED: Model predicts only ONE class!")
        print(f"   All predictions are: {int(unique_pred_05[0])}")
        print("\n   Possible causes:")
        print("   1. Class imbalance in training data")
        print("   2. Model overfitting to majority class")
        print("   3. Threshold (0.5) not suitable for this dataset")
        print("\n   Solutions:")
        print(f"   1. Use threshold = {best_threshold:.2f} (best F1)")
        print("   2. Use class weights during training")
        print("   3. Use different loss function (e.g., focal loss)")
        print("   4. Balance the dataset")
    else:
        print("✅ Model predicts both classes")
    
    print("\n" + "="*80)
    print("DIAGNOSIS COMPLETED!")
    print("="*80)
    print(f"\nRecommendation: Use threshold = {best_threshold:.2f} for evaluation")
    print(f"Update PREDICTION_THRESHOLD in evaluate_ai_performance.py to {best_threshold:.2f}")

if __name__ == "__main__":
    main()
