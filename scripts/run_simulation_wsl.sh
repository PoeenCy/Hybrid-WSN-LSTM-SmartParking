#!/bin/bash
# Quick Run Script - Headless SUMO Simulation
# Chạy SUMO simulation KHÔNG CẦN GUI

echo "========================================"
echo "RUNNING SUMO SIMULATION (HEADLESS)"
echo "========================================"

# Set SUMO_HOME
export SUMO_HOME=/usr/share/sumo
echo "SUMO_HOME=$SUMO_HOME"

# Navigate to project
if [ -d "/mnt/host/d/HeThongDoXe/source_code" ]; then
    cd /mnt/host/d/HeThongDoXe/source_code
elif [ -d "/mnt/d/HeThongDoXe/source_code" ]; then
    cd /mnt/d/HeThongDoXe/source_code
else
    echo "[ERROR] Cannot find project directory"
    exit 1
fi

echo "Current directory: $(pwd)"
echo ""

# Run simulation
echo "Starting SUMO simulation..."
echo "This will monitor 100 parking areas and save data to data/parking_states.csv"
echo ""

python3 scripts/realtime_simulator.py
