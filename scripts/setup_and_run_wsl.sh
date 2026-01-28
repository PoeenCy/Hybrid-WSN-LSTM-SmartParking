#!/bin/bash
# SUMO Setup and Run Script for WSL Ubuntu
# Hướng dẫn cài đặt và chạy SUMO trên WSL

echo "========================================"
echo "SUMO INSTALLATION CHECK FOR WSL"
echo "========================================"

# Check if SUMO is installed
echo ""
echo "[1] Checking SUMO installation..."
if command -v sumo &> /dev/null; then
    echo "  [OK] SUMO is installed"
    sumo --version | head -3
else
    echo "  [NOT FOUND] SUMO is not installed"
    echo ""
    echo "To install SUMO on WSL Ubuntu:"
    echo "  sudo add-apt-repository ppa:sumo/stable"
    echo "  sudo apt-get update"
    echo "  sudo apt-get install sumo sumo-tools sumo-doc"
    echo ""
    echo "After installation, set SUMO_HOME:"
    echo "  echo 'export SUMO_HOME=/usr/share/sumo' >> ~/.bashrc"
    echo "  source ~/.bashrc"
    exit 1
fi

# Check SUMO_HOME
echo ""
echo "[2] Checking SUMO_HOME..."
if [ -z "$SUMO_HOME" ]; then
    echo "  [WARNING] SUMO_HOME not set"
    echo "  Setting temporarily..."
    export SUMO_HOME=/usr/share/sumo
    echo "  SUMO_HOME=$SUMO_HOME"
    echo ""
    echo "  To make permanent, add to ~/.bashrc:"
    echo "    echo 'export SUMO_HOME=/usr/share/sumo' >> ~/.bashrc"
else
    echo "  [OK] SUMO_HOME=$SUMO_HOME"
fi

# Check Python
echo ""
echo "[3] Checking Python..."
if command -v python3 &> /dev/null; then
    echo "  [OK] Python3 is installed"
    python3 --version
else
    echo "  [ERROR] Python3 not found"
    exit 1
fi

# Navigate to project
echo ""
echo "[4] Navigating to project directory..."
cd /mnt/d/HeThongDoXe/source_code 2>/dev/null || cd /mnt/host/d/HeThongDoXe/source_code || {
    echo "  [ERROR] Cannot find project directory"
    echo "  Tried: /mnt/d/HeThongDoXe/source_code"
    echo "         /mnt/host/d/HeThongDoXe/source_code"
    exit 1
}
echo "  [OK] Current directory: $(pwd)"

# Check files
echo ""
echo "[5] Checking required files..."
files=(
    "sumo_sim/my_sim.sumocfg"
    "sumo_sim/parkings.add.xml"
    "sumo_sim/flows_generated.rou.xml"
    "sumo_sim/map.net.xml"
)

for file in "${files[@]}"; do
    if [ -f "$file" ]; then
        echo "  [OK] $file"
    else
        echo "  [MISSING] $file"
    fi
done

echo ""
echo "========================================"
echo "READY TO RUN SIMULATION"
echo "========================================"
echo ""
echo "Choose an option:"
echo ""
echo "1. Run simulation (headless - no GUI):"
echo "   python3 scripts/realtime_simulator.py"
echo ""
echo "2. Run SUMO-GUI (requires X server):"
echo "   sumo-gui -c sumo_sim/my_sim.sumocfg"
echo ""
echo "3. Quick test (5 seconds):"
echo "   sumo -c sumo_sim/my_sim.sumocfg --end 5"
echo ""
