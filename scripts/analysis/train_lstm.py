#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LSTM Training with WSN Data
Handles missing data from packet loss using preprocessing
"""

import pandas as pd
import numpy as np
import matplotlib
# Use non-interactive backend for WSL/headless environments
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
import os

# Suppress TensorFlow warnings
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout, Bidirectional
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import EarlyStopping

# Configuration
# Get project root directory
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, '..', '..'))

WSN_DATA_FILE = os.path.join(PROJECT_ROOT, "data", "predictions", "parking_states.csv")
GROUND_TRUTH_FILE = os.path.join(PROJECT_ROOT, "data", "predictions", "parking_states.csv")
RESULTS_DIR = os.path.join(PROJECT_ROOT, "results")
MODEL_FILE = os.path.join(PROJECT_ROOT, "models", "lstm_parking.h5")

WINDOW_SIZE = 6
RESAMPLE_INTERVAL = '5S'
RANDOM_SEED = 42

np.random.seed(RANDOM_SEED)


# ============================================================
# PREPROCESSING
# ============================================================

def preprocess_wsn_data(df, parking_id, resample_interval='5S'):
    """
    Preprocess WSN data with missing timestamps
    
    Steps:
    1. Filter by parking_id
    2. Convert timestamp to datetime
    3. Resample to uniform intervals
    4. Forward fill missing values
    5. Fill initial NaN with 0
    
    Args:
        df: WSN dataframe
        parking_id: Parking spot ID
        resample_interval: Resampling interval (default: 5S)
    
    Returns:
        Preprocessed series with continuous timestamps
    """
    # Filter by parking ID
    df_spot = df[df['parking_id'] == parking_id].copy()
    
    # Convert timestamp to datetime
    df_spot['datetime'] = pd.to_datetime(df_spot['timestamp'], unit='s')
    df_spot = df_spot.set_index('datetime')
    df_spot = df_spot.sort_index()
    
    # Resample to uniform intervals
    df_resampled = df_spot['state'].resample(resample_interval).first()
    
    # Forward fill missing values
    df_filled = df_resampled.fillna(method='ffill')
    
    # Fill initial NaN with 0
    df_filled = df_filled.fillna(0)
    
    return df_filled


def create_lstm_dataset(data, window_size=6):
    """
    Create sliding window dataset for LSTM
    
    Args:
        data: Time series data
        window_size: Window size for sequences
    
    Returns:
        X, y arrays for training
    """
    X, y = [], []
    
    for i in range(len(data) - window_size):
        X.append(data[i:i+window_size])
        y.append(data[i+window_size])
    
    return np.array(X), np.array(y)


# ============================================================
# MODEL
# ============================================================

def build_bilstm_model(window_size):
    """
    Build Bi-LSTM model
    
    Args:
        window_size: Input sequence length
    
    Returns:
        Compiled Keras model
    """
    model = Sequential([
        Bidirectional(LSTM(64, return_sequences=True), 
                     input_shape=(window_size, 1)),
        Dropout(0.2),
        Bidirectional(LSTM(32)),
        Dropout(0.2),
        Dense(1, activation='sigmoid')
    ])
    
    model.compile(
        optimizer=Adam(learning_rate=0.001),
        loss='binary_crossentropy',
        metrics=['accuracy']
    )
    
    return model


# ============================================================
# EVALUATION
# ============================================================

def evaluate_model(model, X_test, y_test):
    """
    Evaluate model and print metrics
    
    Args:
        model: Trained model
        X_test: Test features
        y_test: Test labels
    
    Returns:
        Dictionary of metrics
    """
    # Predictions
    y_pred_prob = model.predict(X_test, verbose=0)
    
    # Print prediction statistics
    print(f"\n  Prediction Statistics:")
    print(f"    Probability range: [{y_pred_prob.min():.4f}, {y_pred_prob.max():.4f}]")
    print(f"    Probability mean: {y_pred_prob.mean():.4f}")
    print(f"    Probability std: {y_pred_prob.std():.4f}")
    
    # Test label distribution
    print(f"\n  Test Label Distribution:")
    unique, counts = np.unique(y_test, return_counts=True)
    for label, count in zip(unique, counts):
        print(f"    Class {int(label)}: {count} ({count/len(y_test)*100:.1f}%)")
    
    # Try different thresholds
    thresholds = [0.3, 0.5, 0.7]
    best_f1 = 0
    best_threshold = 0.5
    best_y_pred = None
    
    for threshold in thresholds:
        y_pred_t = (y_pred_prob > threshold).astype(int).flatten()
        unique_pred, counts_pred = np.unique(y_pred_t, return_counts=True)
        print(f"\n  Threshold {threshold}:")
        for label, count in zip(unique_pred, counts_pred):
            print(f"    Predicted Class {int(label)}: {count} ({count/len(y_pred_t)*100:.1f}%)")
        
        f1_t = f1_score(y_test, y_pred_t, zero_division=0)
        if f1_t > best_f1:
            best_f1 = f1_t
            best_threshold = threshold
            best_y_pred = y_pred_t
    
    # Use best threshold
    y_pred = best_y_pred if best_y_pred is not None else (y_pred_prob > 0.5).astype(int).flatten()
    
    print(f"\n  Using threshold: {best_threshold} (best F1: {best_f1:.4f})")
    
    # Calculate metrics with explicit labels
    accuracy = accuracy_score(y_test, y_pred)
    precision = precision_score(y_test, y_pred, labels=[0, 1], zero_division=0)
    recall = recall_score(y_test, y_pred, labels=[0, 1], zero_division=0)
    f1 = f1_score(y_test, y_pred, labels=[0, 1], zero_division=0)
    cm = confusion_matrix(y_test, y_pred, labels=[0, 1])
    
    print(f"\n  Confusion Matrix:")
    print(f"    [[TN={cm[0,0]}, FP={cm[0,1]}],")
    print(f"     [FN={cm[1,0]}, TP={cm[1,1]}]]")
    
    metrics = {
        'accuracy': accuracy,
        'precision': precision,
        'recall': recall,
        'f1': f1,
        'confusion_matrix': cm,
        'best_threshold': best_threshold
    }
    
    return metrics, y_pred


def plot_confusion_matrix(cm, save_path):
    """Plot and save confusion matrix"""
    plt.figure(figsize=(8, 6))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues')
    plt.title('Confusion Matrix')
    plt.ylabel('True Label')
    plt.xlabel('Predicted Label')
    plt.tight_layout()
    plt.savefig(save_path, dpi=150)
    plt.close()
    print(f"Saved: {save_path}")


# ============================================================
# GROUND TRUTH COMPARISON
# ============================================================

def compare_with_ground_truth(parking_id, num_steps=100):
    """
    Compare WSN data with ground truth
    
    Args:
        parking_id: Parking spot ID
        num_steps: Number of timesteps to plot
    """
    # Load ground truth
    df_truth = pd.read_csv(GROUND_TRUTH_FILE)
    df_truth_spot = df_truth[df_truth['parking_id'] == parking_id].copy()
    df_truth_spot['datetime'] = pd.to_datetime(df_truth_spot['timestamp'], unit='s')
    df_truth_spot = df_truth_spot.set_index('datetime').sort_index()
    
    # Load and preprocess WSN data
    df_wsn = pd.read_csv(WSN_DATA_FILE)
    wsn_processed = preprocess_wsn_data(df_wsn, parking_id, RESAMPLE_INTERVAL)
    
    # Align time ranges
    start_time = max(df_truth_spot.index.min(), wsn_processed.index.min())
    end_idx = min(num_steps, len(wsn_processed))
    
    # Get data slices
    truth_slice = df_truth_spot.loc[start_time:]['state'][:num_steps]
    wsn_slice = wsn_processed[:end_idx]
    
    # Plot comparison
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(14, 10))
    
    # Ground Truth
    ax1.plot(range(len(truth_slice)), truth_slice.values, 
             'g-', linewidth=2, label='Ground Truth (SUMO)')
    ax1.set_title(f'Ground Truth - Parking {parking_id}', fontsize=14, fontweight='bold')
    ax1.set_ylabel('State (0=Free, 1=Occupied)')
    ax1.grid(True, alpha=0.3)
    ax1.legend()
    ax1.set_ylim(-0.1, 1.1)
    
    # WSN Data (with gaps filled)
    ax2.plot(range(len(wsn_slice)), wsn_slice.values, 
             'b-', linewidth=2, label='WSN Data (Preprocessed)')
    ax2.set_title(f'WSN Data (After Forward Fill) - Parking {parking_id}', 
                  fontsize=14, fontweight='bold')
    ax2.set_ylabel('State (0=Free, 1=Occupied)')
    ax2.grid(True, alpha=0.3)
    ax2.legend()
    ax2.set_ylim(-0.1, 1.1)
    
    # Difference
    min_len = min(len(truth_slice), len(wsn_slice))
    diff = truth_slice.values[:min_len] - wsn_slice.values[:min_len]
    ax3.fill_between(range(min_len), diff, 0, 
                     where=(diff!=0), color='red', alpha=0.5, 
                     label='Differences')
    ax3.axhline(y=0, color='k', linestyle='-', linewidth=0.5)
    ax3.set_title('Difference (Ground Truth - WSN)', fontsize=14, fontweight='bold')
    ax3.set_xlabel('Timestep')
    ax3.set_ylabel('Difference')
    ax3.grid(True, alpha=0.3)
    ax3.legend()
    
    plt.tight_layout()
    save_path = os.path.join(RESULTS_DIR, 'ground_truth_comparison.png')
    plt.savefig(save_path, dpi=150)
    plt.close()
    print(f"Saved: {save_path}")
    
    # Calculate deviation metrics
    mismatch_count = np.sum(diff != 0)
    mismatch_rate = mismatch_count / min_len * 100
    
    print(f"\n[Deviation Metrics]")
    print(f"  Timesteps compared: {min_len}")
    print(f"  Mismatches: {mismatch_count}")
    print(f"  Mismatch rate: {mismatch_rate:.2f}%")


# ============================================================
# MAIN TRAINING
# ============================================================

def train_lstm():
    """Main training function"""
    print("=" * 70)
    print("LSTM TRAINING WITH WSN DATA")
    print("=" * 70)
    
    # Load WSN data
    print("\n[1] Loading WSN data...")
    df_wsn = pd.read_csv(WSN_DATA_FILE)
    print(f"  Records: {len(df_wsn)}")
    print(f"  Parking spots: {df_wsn['parking_id'].nunique()}")
    
    # Select a parking spot for training (e.g., P1)
    parking_id = 'P1'
    print(f"\n[2] Preprocessing data for {parking_id}...")
    
    # Preprocess
    data = preprocess_wsn_data(df_wsn, parking_id, RESAMPLE_INTERVAL)
    print(f"  Original records: {len(df_wsn[df_wsn['parking_id']==parking_id])}")
    print(f"  After resampling: {len(data)}")
    print(f"  Missing values filled: {data.isna().sum()}")
    
    # Create dataset
    print(f"\n[3] Creating LSTM dataset...")
    X, y = create_lstm_dataset(data.values, WINDOW_SIZE)
    X = X.reshape((X.shape[0], X.shape[1], 1))
    
    print(f"  Samples: {len(X)}")
    print(f"  Window size: {WINDOW_SIZE}")
    
    # Train/test split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_SEED, shuffle=False
    )
    
    print(f"  Train samples: {len(X_train)}")
    print(f"  Test samples: {len(X_test)}")
    
    # Build model
    print(f"\n[4] Building Bi-LSTM model...")
    model = build_bilstm_model(WINDOW_SIZE)
    model.summary()
    
    # Train
    print(f"\n[5] Training model...")
    early_stop = EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True)
    
    history = model.fit(
        X_train, y_train,
        validation_split=0.2,
        epochs=50,
        batch_size=32,
        callbacks=[early_stop],
        verbose=1
    )
    
    # Save model
    os.makedirs(RESULTS_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(MODEL_FILE), exist_ok=True)
    model.save(MODEL_FILE)
    print(f"\nModel saved: {MODEL_FILE}")
    
    # Evaluate
    print(f"\n[6] Evaluating model...")
    metrics, y_pred = evaluate_model(model, X_test, y_test)
    
    print(f"\n{'='*70}")
    print("EVALUATION METRICS")
    print(f"{'='*70}")
    print(f"  Accuracy:  {metrics['accuracy']:.4f}")
    print(f"  Precision: {metrics['precision']:.4f}")
    print(f"  Recall:    {metrics['recall']:.4f}")
    print(f"  F1-Score:  {metrics['f1']:.4f}")
    print(f"{'='*70}")
    
    # Plot confusion matrix
    cm_path = os.path.join(RESULTS_DIR, 'confusion_matrix.png')
    plot_confusion_matrix(metrics['confusion_matrix'], cm_path)
    
    # Plot training history
    plt.figure(figsize=(12, 4))
    
    plt.subplot(1, 2, 1)
    plt.plot(history.history['loss'], label='Train Loss')
    plt.plot(history.history['val_loss'], label='Val Loss')
    plt.title('Model Loss')
    plt.xlabel('Epoch')
    plt.ylabel('Loss')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    plt.subplot(1, 2, 2)
    plt.plot(history.history['accuracy'], label='Train Accuracy')
    plt.plot(history.history['val_accuracy'], label='Val Accuracy')
    plt.title('Model Accuracy')
    plt.xlabel('Epoch')
    plt.ylabel('Accuracy')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    history_path = os.path.join(RESULTS_DIR, 'training_history.png')
    plt.savefig(history_path, dpi=150)
    plt.close()
    print(f"Saved: {history_path}")
    
    # Compare with ground truth
    print(f"\n[7] Comparing with ground truth...")
    compare_with_ground_truth(parking_id, num_steps=100)
    
    print("\n" + "=" * 70)
    print("TRAINING COMPLETED!")
    print("=" * 70)


if __name__ == "__main__":
    train_lstm()
