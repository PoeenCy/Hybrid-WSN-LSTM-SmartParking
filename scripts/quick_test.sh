#!/bin/bash
# Quick Test Script for SUMO Parking Fixes
# Chạy các tests cơ bản để verify implementation

echo "=========================================="
echo "SUMO PARKING FIXES - QUICK TEST"
echo "=========================================="

cd /mnt/host/d/HeThongDoXe/source_code

echo ""
echo "[1] Checking Python environment..."
which python3
python3 --version

echo ""
echo "[2] Checking SUMO installation..."
which sumo
sumo --version 2>&1 | head -3

echo ""
echo "[3] Checking file structure..."
ls -lh sumo_sim/parkings.add.xml
ls -lh sumo_sim/flows_generated.rou.xml
ls -lh sumo_sim/my_sim.sumocfg

echo ""
echo "[4] Counting parking areas..."
grep -c "parkingArea id=" sumo_sim/parkings.add.xml

echo ""
echo "[5] Counting trips..."
grep -c "<trip id=" sumo_sim/flows_generated.rou.xml

echo ""
echo "[6] Testing route validation script..."
if [ -f "scripts/validate_parking_routes.py" ]; then
    echo "✅ validate_parking_routes.py exists"
    head -5 scripts/validate_parking_routes.py
else
    echo "❌ validate_parking_routes.py NOT FOUND"
fi

echo ""
echo "[7] Testing GUI visualization script..."
if [ -f "scripts/visualize_parkings_gui.py" ]; then
    echo "✅ visualize_parkings_gui.py exists"
    head -5 scripts/visualize_parkings_gui.py
else
    echo "❌ visualize_parkings_gui.py NOT FOUND"
fi

echo ""
echo "=========================================="
echo "QUICK TEST COMPLETED"
echo "=========================================="
