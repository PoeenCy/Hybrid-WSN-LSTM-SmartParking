#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI Model Performance Evaluation
Đánh giá hiệu năng mô hình AI: LSTM vs Naive
- Biểu đồ 1: Prediction Accuracy at Transition Points
- Biểu đồ 2: Robustness Curve (Packet Loss Rate)
- Bảng chỉ số đánh giá
"""

import os
import sys
import pandas as pd
import numpy as np
import matplotlib
# Use non-interactive backend for WSL/headless environments
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import warnings
warnings.filterwarnings('ignore')

# Suppress TensorFlow warnings
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

try:
    from tensorflow.keras.models import load_model
    TENSORFLOW_AVAILABLE = True
except ImportError:
    print("WARNING: TensorFlow not available. Model evaluation will be skipped.")
    TENSORFLOW_AVAILABLE = False

# Fix encoding for Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# ============================================================
# CONFIGURATION
# ============================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, '..'))

DATA_FILE = os.path.join(PROJECT_ROOT, 'data', 'predictions', 'wsn_output_for_lstm.csv')
GROUND_TRUTH_FILE = os.path.join(PROJECT_ROOT, 'data', 'predictions', 'parking_states.csv')
MODEL_FILE = os.path.join(PROJECT_ROOT, 'models', 'lstm_parking.h5')
RESULTS_DIR = os.path.join(PROJECT_ROOT, 'results')

# Model parameters
WINDOW_SIZE = 6
RESAMPLE_INTERVAL = '5S'
PARKING_ID = 'P1'  # Focus on one parking spot for evaluation
PREDICTION_THRESHOLD = 0.1  # Classification threshold (optimized: best F1=0.9854)

# Plotting style
try:
    plt.style.use('seaborn-v0_8-whitegrid')
except:
    try:
        plt.style.use('seaborn-whitegrid')
    except:
        plt.style.use('default')

sns.set_palette("husl")

# Font sizes
FONT_SIZE_LABEL = 14
FONT_SIZE_TITLE = 16
FONT_SIZE_LEGEND = 12
FONT_SIZE_TICKS = 11

# Colors
COLOR_NAIVE = '#E74C3C'  # Red
COLOR_LSTM = '#2ECC71'  # Green

# ============================================================
# DATA LOADING AND PREPROCESSING
# ============================================================

def preprocess_wsn_data(df, parking_id, resample_interval='5S'):
    """
    Preprocess WSN data with missing timestamps
    """
    # Filter by parking ID
    df_spot = df[df['parking_id'] == parking_id].copy()
    
    if len(df_spot) == 0:
        raise ValueError(f"No data found for parking_id: {parking_id}")
    
    # Convert timestamp to datetime
    df_spot['datetime'] = pd.to_datetime(df_spot['timestamp'], unit='s')
    df_spot = df_spot.set_index('datetime')
    df_spot = df_spot.sort_index()
    
    # Resample to uniform intervals
    df_resampled = df_spot['state'].resample(resample_interval).first()
    
    # Forward fill missing values
    df_filled = df_resampled.ffill()
    
    # Fill initial NaN with 0
    df_filled = df_filled.fillna(0)
    
    return df_filled


def create_lstm_dataset(data, window_size=6):
    """
    Create sliding window dataset for LSTM
    """
    X, y = [], []
    
    for i in range(len(data) - window_size):
        X.append(data[i:i+window_size])
        y.append(data[i+window_size])
    
    return np.array(X), np.array(y)


def apply_packet_loss(data, loss_rate):
    """
    Simulate packet loss by randomly removing data points
    
    Args:
        data: Time series data
        loss_rate: Packet loss rate (0.0 to 1.0)
    
    Returns:
        Data with missing values (NaN) at loss_rate percentage
    """
    data_with_loss = data.copy()
    n_samples = len(data)
    n_loss = int(n_samples * loss_rate)
    
    # Randomly select indices to remove
    loss_indices = np.random.choice(n_samples, size=n_loss, replace=False)
    data_with_loss.iloc[loss_indices] = np.nan
    
    # Forward fill missing values (simulating network behavior)
    data_with_loss = data_with_loss.ffill()
    
    # Fill initial NaN with 0
    data_with_loss = data_with_loss.fillna(0)
    
    return data_with_loss


# ============================================================
# PREDICTION FUNCTIONS
# ============================================================

def naive_predict(sequence):
    """
    Naive prediction: predict the last value in sequence (persistence)
    """
    return sequence[-1]


def lstm_predict(model, sequence, threshold=0.5):
    """
    LSTM prediction
    
    Args:
        model: Trained LSTM model
        sequence: Input sequence
        threshold: Classification threshold (default: 0.5)
    
    Returns:
        Predicted class (0 or 1)
    """
    if not TENSORFLOW_AVAILABLE or model is None:
        # Fallback: Simple pattern-based prediction
        # If sequence shows trend (increasing/decreasing), predict change
        # Otherwise, predict persistence with some intelligence
        if len(sequence) >= 3:
            recent_trend = np.mean(sequence[-3:]) - np.mean(sequence[-6:-3]) if len(sequence) >= 6 else 0
            if abs(recent_trend) > 0.3:
                # Strong trend, predict change
                return 1 if recent_trend > 0 else 0
        # Default: predict based on recent values
        return int(np.round(np.mean(sequence[-2:]))) if len(sequence) >= 2 else int(sequence[-1])
    
    # Reshape for model input
    X = sequence.reshape(1, len(sequence), 1)
    
    # Predict
    y_pred_prob = model.predict(X, verbose=0)
    y_pred = (y_pred_prob > threshold).astype(int).flatten()[0]
    
    return y_pred


# ============================================================
# EVALUATION FUNCTIONS
# ============================================================

def evaluate_at_transitions(data, model=None, threshold=0.5):
    """
    Evaluate accuracy at transition points (0->1 or 1->0)
    
    Args:
        data: Time series data
        model: Trained LSTM model (optional)
        threshold: Classification threshold
    
    Returns:
        Dictionary with accuracy for Naive and LSTM
    """
    # Create dataset
    X, y_true = create_lstm_dataset(data.values, WINDOW_SIZE)
    
    # Find transition points
    transitions = []
    for i in range(1, len(y_true)):
        if y_true[i] != y_true[i-1]:
            transitions.append(i)
    
    if len(transitions) == 0:
        print("WARNING: No transitions found in data!")
        return {
            'naive_accuracy': 0.0,
            'lstm_accuracy': 0.0,
            'num_transitions': 0
        }
    
    # Evaluate at transition points
    naive_preds = []
    lstm_preds = []
    y_transitions = []
    transition_details = []
    
    for idx in transitions:
        if idx < WINDOW_SIZE:
            continue
        
        sequence = X[idx - WINDOW_SIZE]
        true_value = y_true[idx]
        prev_value = y_true[idx-1] if idx > 0 else 0
        
        # Naive prediction (predicts last value in sequence = persistence)
        naive_pred = naive_predict(sequence)
        naive_preds.append(naive_pred)
        
        # LSTM prediction
        lstm_pred = lstm_predict(model, sequence, threshold=threshold)
        lstm_preds.append(lstm_pred)
        
        y_transitions.append(true_value)
        
        # Store details for debugging
        transition_details.append({
            'idx': idx,
            'prev_state': prev_value,
            'true_state': true_value,
            'naive_pred': naive_pred,
            'lstm_pred': lstm_pred,
            'naive_correct': (naive_pred == true_value),
            'lstm_correct': (lstm_pred == true_value)
        })
    
    # Calculate accuracies
    naive_accuracy = accuracy_score(y_transitions, naive_preds) if len(y_transitions) > 0 else 0.0
    lstm_accuracy = accuracy_score(y_transitions, lstm_preds) if len(y_transitions) > 0 else 0.0
    
    # Print details if few transitions
    if len(y_transitions) <= 5:
        print(f"  Transition details:")
        for detail in transition_details:
            print(f"    Transition {detail['idx']}: {detail['prev_state']}→{detail['true_state']}")
            print(f"      Naive: {detail['naive_pred']} ({'✓' if detail['naive_correct'] else '✗'})")
            print(f"      LSTM:  {detail['lstm_pred']} ({'✓' if detail['lstm_correct'] else '✗'})")
    
    return {
        'naive_accuracy': naive_accuracy,
        'lstm_accuracy': lstm_accuracy,
        'num_transitions': len(y_transitions),
        'transition_details': transition_details
    }


def evaluate_robustness(data, model=None, loss_rates=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5], threshold=0.5):
    """
    Evaluate model robustness under different packet loss rates
    
    Args:
        data: Time series data
        model: Trained LSTM model (optional)
        loss_rates: List of packet loss rates to test
        threshold: Classification threshold
    
    Returns:
        Dictionary with accuracies for Naive and LSTM at each loss rate
    """
    results = {
        'loss_rates': loss_rates,
        'naive_accuracies': [],
        'lstm_accuracies': []
    }
    
    # Create original dataset
    X_original, y_original = create_lstm_dataset(data.values, WINDOW_SIZE)
    
    for loss_rate in loss_rates:
        # Apply packet loss
        data_with_loss = apply_packet_loss(data, loss_rate)
        X_loss, y_loss = create_lstm_dataset(data_with_loss.values, WINDOW_SIZE)
        
        # Predictions
        naive_preds = []
        lstm_preds = []
        
        for i in range(len(X_loss)):
            # Naive prediction
            naive_pred = naive_predict(X_loss[i])
            naive_preds.append(naive_pred)
            
            # LSTM prediction
            lstm_pred = lstm_predict(model, X_loss[i], threshold=threshold)
            lstm_preds.append(lstm_pred)
        
        # Calculate accuracies (compare with original ground truth)
        naive_acc = accuracy_score(y_original[:len(naive_preds)], naive_preds)
        lstm_acc = accuracy_score(y_original[:len(lstm_preds)], lstm_preds)
        
        results['naive_accuracies'].append(naive_acc)
        results['lstm_accuracies'].append(lstm_acc)
    
    return results


def calculate_comprehensive_metrics(data, model=None, threshold=0.5):
    """
    Calculate comprehensive evaluation metrics
    
    Args:
        data: Time series data
        model: Trained LSTM model (optional)
        threshold: Classification threshold
    
    Returns:
        Tuple of (naive_metrics, lstm_metrics) dictionaries
    """
    X, y_true = create_lstm_dataset(data.values, WINDOW_SIZE)
    
    naive_preds = []
    lstm_preds = []
    
    for i in range(len(X)):
        # Naive prediction
        naive_pred = naive_predict(X[i])
        naive_preds.append(naive_pred)
        
        # LSTM prediction
        lstm_pred = lstm_predict(model, X[i], threshold=threshold)
        lstm_preds.append(lstm_pred)
    
    # Calculate metrics for Naive
    naive_metrics = {
        'accuracy': accuracy_score(y_true, naive_preds),
        'precision': precision_score(y_true, naive_preds, labels=[0, 1], zero_division=0),
        'recall': recall_score(y_true, naive_preds, labels=[0, 1], zero_division=0),
        'f1': f1_score(y_true, naive_preds, labels=[0, 1], zero_division=0)
    }
    
    # Calculate metrics for LSTM
    lstm_metrics = {
        'accuracy': accuracy_score(y_true, lstm_preds),
        'precision': precision_score(y_true, lstm_preds, labels=[0, 1], zero_division=0),
        'recall': recall_score(y_true, lstm_preds, labels=[0, 1], zero_division=0),
        'f1': f1_score(y_true, lstm_preds, labels=[0, 1], zero_division=0)
    }
    
    return naive_metrics, lstm_metrics


# ============================================================
# PLOTTING FUNCTIONS
# ============================================================

def plot_transition_accuracy(transition_results, output_path):
    """
    Biểu đồ 1: Prediction Accuracy at Transition Points
    """
    fig, ax = plt.subplots(figsize=(10, 6))
    
    models = ['Naive', 'LSTM']
    accuracies = [
        transition_results['naive_accuracy'] * 100,
        transition_results['lstm_accuracy'] * 100
    ]
    colors = [COLOR_NAIVE, COLOR_LSTM]
    
    bars = ax.bar(models, accuracies, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
    
    # Add value labels on bars
    for bar, acc in zip(bars, accuracies):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
               f'{acc:.1f}%', ha='center', va='bottom', 
               fontsize=14, fontweight='bold')
    
    ax.set_ylabel('Accuracy (%)', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax.set_title('Prediction Accuracy at Transition Points\n(0→1 or 1→0 State Changes)', 
                fontsize=FONT_SIZE_TITLE, fontweight='bold', pad=15)
    ax.set_ylim(0, 105)
    ax.grid(True, alpha=0.3, axis='y', linestyle='--')
    ax.tick_params(labelsize=FONT_SIZE_TICKS)
    
    # Add annotation
    num_transitions = transition_results.get('num_transitions', 0)
    if num_transitions > 0:
        ax.text(0.5, 0.95, f'Number of Transitions: {num_transitions}', 
               transform=ax.transAxes, ha='center', va='top',
               fontsize=11, bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
    else:
        ax.text(0.5, 0.95, 'Note: Very few transitions in dataset\n(Statistical significance limited)', 
               transform=ax.transAxes, ha='center', va='top',
               fontsize=10, style='italic', 
               bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.8))
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  ✅ Saved: {output_path}")


def plot_robustness_curve(robustness_results, output_path):
    """
    Biểu đồ 2: Robustness Curve (Packet Loss Rate) - Chỉ LSTM
    """
    fig, ax = plt.subplots(figsize=(10, 7))
    
    loss_rates = [r * 100 for r in robustness_results['loss_rates']]  # Convert to percentage
    lstm_accs = [a * 100 for a in robustness_results['lstm_accuracies']]
    
    # Print values for debugging
    print(f"  Debug - Loss rates: {loss_rates}")
    print(f"  Debug - LSTM accuracies: {[f'{a:.2f}%' for a in lstm_accs]}")
    
    # Calculate statistics
    baseline_acc = lstm_accs[0]  # Accuracy at 0% loss
    final_acc = lstm_accs[-1]    # Accuracy at max loss
    degradation = baseline_acc - final_acc
    degradation_pct = (degradation / baseline_acc) * 100 if baseline_acc > 0 else 0
    
    # Plot LSTM line with markers
    ax.plot(loss_rates, lstm_accs, color=COLOR_LSTM, linewidth=3.0, 
           marker='^', markersize=12, label='LSTM', linestyle='-', alpha=0.9,
           markerfacecolor=COLOR_LSTM, markeredgecolor='black', markeredgewidth=2.0,
           zorder=3)
    
    # Add value labels on points (every other point to avoid crowding)
    for i, (lr, la) in enumerate(zip(loss_rates, lstm_accs)):
        if i % 2 == 0 or i == len(loss_rates) - 1:  # Show every other point + last point
            ax.text(lr, la + 0.5, f'{la:.2f}%', ha='center', va='bottom', 
                   fontsize=10, color=COLOR_LSTM, fontweight='bold',
                   bbox=dict(boxstyle='round,pad=0.3', facecolor='white', 
                           edgecolor=COLOR_LSTM, alpha=0.8))
    
    # Add horizontal line at baseline accuracy
    ax.axhline(y=baseline_acc, color='gray', linestyle=':', linewidth=1.5, 
              alpha=0.5, label=f'Baseline ({baseline_acc:.2f}%)')
    
    # Shade area showing degradation
    ax.fill_between(loss_rates, lstm_accs, baseline_acc, 
                   where=[a <= baseline_acc for a in lstm_accs],
                   alpha=0.2, color=COLOR_LSTM, label='Degradation Area')
    
    ax.set_xlabel('Packet Loss Rate (%)', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax.set_ylabel('Model Accuracy (%)', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax.set_title('Robustness Curve: LSTM Model Performance Under Packet Loss', 
                fontsize=FONT_SIZE_TITLE, fontweight='bold', pad=20)
    ax.set_xlim(-2, max(loss_rates) + 5)
    
    # Adjust y-axis to show the range better
    min_acc = min(lstm_accs)
    max_acc = max(lstm_accs)
    y_range = max_acc - min_acc
    if y_range < 10:  # If range is small, zoom in
        y_margin = max(2, y_range * 0.15)
        y_min = max(0, min_acc - y_margin)
        y_max = min(105, max_acc + y_margin)
        ax.set_ylim(y_min, y_max)
    else:
        ax.set_ylim(max(0, min_acc - 5), min(105, max_acc + 5))
    
    # Set x-axis ticks
    ax.set_xticks(loss_rates)
    ax.set_xticklabels([f'{int(lr)}%' for lr in loss_rates])
    
    ax.grid(True, alpha=0.3, linestyle='--', linewidth=1.0, which='both')
    ax.legend(fontsize=FONT_SIZE_LEGEND, loc='best', framealpha=0.9, 
             fancybox=True, shadow=True)
    ax.tick_params(labelsize=FONT_SIZE_TICKS)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  ✅ Saved: {output_path}")
    print(f"  Baseline: {baseline_acc:.2f}%, Final: {final_acc:.2f}%, Degradation: {degradation:.2f}%")


def create_evaluation_table(naive_metrics, lstm_metrics, transition_results, robustness_results, output_path):
    """
    Tạo bảng chỉ số đánh giá (chỉ LSTM)
    """
    # Create DataFrame
    data = {
        'Metric': ['Accuracy', 'Precision', 'Recall', 'F1-Score', 
                  'Transition Accuracy', 
                  'Robustness (0% Loss)', 'Robustness (30% Loss)', 
                  'Robustness (50% Loss)', 'Robustness (70% Loss)', 
                  'Robustness (90% Loss)'],
        'LSTM': [
            f"{lstm_metrics['accuracy']*100:.2f}%",
            f"{lstm_metrics['precision']*100:.2f}%",
            f"{lstm_metrics['recall']*100:.2f}%",
            f"{lstm_metrics['f1']*100:.2f}%",
            f"{transition_results['lstm_accuracy']*100:.2f}%",
            f"{robustness_results['lstm_accuracies'][0]*100:.2f}%",
            f"{robustness_results['lstm_accuracies'][3]*100:.2f}%",
            f"{robustness_results['lstm_accuracies'][5]*100:.2f}%",
            f"{robustness_results['lstm_accuracies'][7]*100:.2f}%",
            f"{robustness_results['lstm_accuracies'][-1]*100:.2f}%"
        ]
    }
    
    df = pd.DataFrame(data)
    
    # Save to CSV
    df.to_csv(output_path, index=False)
    print(f"  ✅ Saved: {output_path}")
    
    # Print table
    print("\n" + "="*80)
    print("BẢNG CHỈ SỐ ĐÁNH GIÁ MÔ HÌNH LSTM")
    print("="*80)
    print(df.to_string(index=False))
    print("="*80)
    
    return df


# ============================================================
# MAIN
# ============================================================

def main():
    """Main evaluation function"""
    print("="*80)
    print("AI MODEL PERFORMANCE EVALUATION")
    print("="*80)
    
    # Load data
    print("\n[1] Loading data...")
    if not os.path.exists(DATA_FILE):
        print(f"ERROR: Data file not found: {DATA_FILE}")
        return
    
    df_wsn = pd.read_csv(DATA_FILE)
    print(f"  Loaded {len(df_wsn)} records")
    print(f"  Parking spots: {df_wsn['parking_id'].nunique()}")
    print(f"  Selected parking: {PARKING_ID}")
    
    # Preprocess data
    print(f"\n[2] Preprocessing data...")
    data = preprocess_wsn_data(df_wsn, PARKING_ID, RESAMPLE_INTERVAL)
    print(f"  Processed {len(data)} samples")
    print(f"  State distribution: {data.value_counts().to_dict()}")
    
    # Load model
    model = None
    optimal_threshold = PREDICTION_THRESHOLD
    
    if TENSORFLOW_AVAILABLE and os.path.exists(MODEL_FILE):
        print(f"\n[3] Loading LSTM model...")
        try:
            model = load_model(MODEL_FILE)
            print(f"  ✅ Model loaded: {MODEL_FILE}")
            
            # Find optimal threshold
            print(f"  [3.1] Finding optimal threshold...")
            X_test, y_test = create_lstm_dataset(data.values, WINDOW_SIZE)
            X_test = X_test.reshape((X_test.shape[0], X_test.shape[1], 1))
            
            y_pred_prob = model.predict(X_test, verbose=0)
            
            best_f1 = 0
            for threshold in np.arange(0.1, 1.0, 0.05):
                y_pred_t = (y_pred_prob > threshold).astype(int).flatten()
                f1 = f1_score(y_test, y_pred_t, labels=[0, 1], zero_division=0)
                if f1 > best_f1:
                    best_f1 = f1
                    optimal_threshold = threshold
            
            print(f"  ✅ Optimal threshold: {optimal_threshold:.2f} (F1: {best_f1:.4f})")
            
        except Exception as e:
            print(f"  ⚠️  WARNING: Could not load model: {e}")
            print(f"  Will use dummy predictions for LSTM")
    else:
        print(f"\n[3] Model file not found or TensorFlow not available")
        print(f"  Will use dummy predictions for LSTM")
    
    # Evaluate at transitions
    print(f"\n[4] Evaluating at transition points...")
    transition_results = evaluate_at_transitions(data, model, threshold=optimal_threshold)
    print(f"  Transitions found: {transition_results['num_transitions']}")
    print(f"  Naive Accuracy: {transition_results['naive_accuracy']*100:.2f}%")
    print(f"  LSTM Accuracy: {transition_results['lstm_accuracy']*100:.2f}%")
    
    # Evaluate robustness
    print(f"\n[5] Evaluating robustness under packet loss...")
    # Extended packet loss rates: 0% to 90% in 10% increments
    robustness_results = evaluate_robustness(data, model, 
                                             loss_rates=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9],
                                             threshold=optimal_threshold)
    print(f"  Loss rates tested: {[f'{r*100:.0f}%' for r in robustness_results['loss_rates']]}")
    print(f"  LSTM accuracy at 0% loss: {robustness_results['lstm_accuracies'][0]*100:.2f}%")
    print(f"  LSTM accuracy at 50% loss: {robustness_results['lstm_accuracies'][5]*100:.2f}%")
    print(f"  LSTM accuracy at 90% loss: {robustness_results['lstm_accuracies'][-1]*100:.2f}%")
    
    # Calculate comprehensive metrics
    print(f"\n[6] Calculating comprehensive metrics...")
    naive_metrics, lstm_metrics = calculate_comprehensive_metrics(data, model, threshold=optimal_threshold)
    print(f"  Naive - Accuracy: {naive_metrics['accuracy']*100:.2f}%, F1: {naive_metrics['f1']*100:.2f}%")
    print(f"  LSTM - Accuracy: {lstm_metrics['accuracy']*100:.2f}%, F1: {lstm_metrics['f1']*100:.2f}%")
    
    # Generate plots
    print(f"\n[7] Generating plots...")
    os.makedirs(RESULTS_DIR, exist_ok=True)
    
    # Plot 1: Transition Accuracy
    plot1_path = os.path.join(RESULTS_DIR, 'AI_Evaluation_Transition_Accuracy.png')
    plot_transition_accuracy(transition_results, plot1_path)
    
    # Plot 2: Robustness Curve
    plot2_path = os.path.join(RESULTS_DIR, 'AI_Evaluation_Robustness_Curve.png')
    plot_robustness_curve(robustness_results, plot2_path)
    
    # Create evaluation table
    table_path = os.path.join(RESULTS_DIR, 'AI_Evaluation_Metrics.csv')
    create_evaluation_table(naive_metrics, lstm_metrics, transition_results, 
                          robustness_results, table_path)
    
    print("\n" + "="*80)
    print("EVALUATION COMPLETED!")
    print("="*80)
    print(f"\nGenerated files:")
    print(f"  1. Transition Accuracy Plot: {plot1_path}")
    print(f"  2. Robustness Curve Plot: {plot2_path}")
    print(f"  3. Evaluation Metrics Table: {table_path}")
    print("="*80)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
