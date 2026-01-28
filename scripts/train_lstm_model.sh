#!/bin/bash
# Script để train LSTM model trên Ubuntu WSL
# Sử dụng: bash scripts/train_lstm_model.sh

echo "=========================================="
echo "LSTM MODEL TRAINING SCRIPT"
echo "=========================================="

# Di chuyển đến thư mục gốc của project
cd "$(dirname "$0")/.." || exit

# Kiểm tra Python
echo "[1] Checking Python..."
python3 --version || { echo "ERROR: Python3 not found!"; exit 1; }

# Kiểm tra TensorFlow
echo "[2] Checking TensorFlow..."
python3 -c "import tensorflow as tf; print(f'TensorFlow version: {tf.__version__}')" || {
    echo "WARNING: TensorFlow not found. Installing..."
    pip3 install tensorflow
}

# Kiểm tra các thư viện cần thiết
echo "[3] Checking dependencies..."
python3 -c "import pandas, numpy, sklearn, matplotlib, seaborn" || {
    echo "Installing dependencies..."
    pip3 install pandas numpy scikit-learn matplotlib seaborn
}

# Kiểm tra file dữ liệu
echo "[4] Checking data files..."
if [ ! -f "data/predictions/wsn_output_for_lstm.csv" ]; then
    echo "ERROR: Data file not found: data/predictions/wsn_output_for_lstm.csv"
    exit 1
fi
echo "  ✅ Data file found"

# Chạy training script
echo ""
echo "[5] Starting LSTM training..."
echo "=========================================="
python3 scripts/analysis/train_lstm.py

# Kiểm tra model đã được tạo
if [ -f "results/lstm_model.h5" ]; then
    echo ""
    echo "=========================================="
    echo "✅ TRAINING COMPLETED!"
    echo "=========================================="
    echo "Model saved: results/lstm_model.h5"
    echo ""
    echo "Next step: Copy model to models/ directory:"
    echo "  cp results/lstm_model.h5 models/lstm_parking.h5"
    echo ""
    echo "Then run evaluation:"
    echo "  python3 scripts/evaluate_ai_performance.py"
else
    echo ""
    echo "WARNING: Model file not found after training!"
fi
