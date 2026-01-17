#!/bin/bash
# Run SUMO Simulation on WSL and Extract Parking Data

set -e  # Exit on error

echo "========================================================================"
echo "SUMO SIMULATION - SMART PARKING WITH FORCED PARKING EVENTS"
echo "========================================================================"

# Convert Windows path to WSL path
PROJECT_ROOT="/mnt/d/HeThongDoXe/source_code"
SUMO_DIR="$PROJECT_ROOT/sumo_sim"
SCRIPTS_DIR="$PROJECT_ROOT/scripts"
DATA_DIR="$PROJECT_ROOT/data/predictions"

echo ""
echo "[1] Checking SUMO installation..."
if ! command -v sumo &> /dev/null; then
    echo "❌ SUMO not found! Please install SUMO:"
    echo "   sudo add-apt-repository ppa:sumo/stable"
    echo "   sudo apt-get update"
    echo "   sudo apt-get install sumo sumo-tools sumo-doc"
    exit 1
fi

SUMO_VERSION=$(sumo --version | head -n 1)
echo "✅ Found: $SUMO_VERSION"

echo ""
echo "[2] Verifying files..."
cd "$SUMO_DIR"

if [ ! -f "my_sim.sumocfg" ]; then
    echo "❌ Config file not found: my_sim.sumocfg"
    exit 1
fi

if [ ! -f "flows_generated.rou.xml" ]; then
    echo "❌ Traffic file not found: flows_generated.rou.xml"
    echo "   Please run: python scripts/generate_sumo_traffic.py"
    exit 1
fi

if [ ! -f "parkings.add.xml" ]; then
    echo "❌ Parking file not found: parkings.add.xml"
    exit 1
fi

echo "✅ All required files present"

echo ""
echo "[3] Running SUMO simulation..."
echo "   Config: my_sim.sumocfg"
echo "   Duration: 3600 seconds (1 hour)"
echo "   Mode: Headless (no GUI)"
echo ""

# Run SUMO without GUI
sumo -c my_sim.sumocfg --no-warnings 2>&1 | tee sumo_run.log

echo ""
echo "[4] Checking simulation output..."

# Check if simulation completed
if grep -q "Simulation ended" sumo_run.log; then
    echo "✅ Simulation completed successfully"
else
    echo "⚠️ Simulation may have issues, check sumo_run.log"
fi

# Extract statistics
echo ""
echo "[5] Simulation Statistics:"
grep -E "(vehicles|teleports|collisions)" sumo_run.log || echo "  (No statistics found)"

echo ""
echo "[6] Validating parking data..."

# Check if parking_states.csv was generated
if [ -f "$DATA_DIR/parking_states.csv" ]; then
    echo "✅ Found parking_states.csv"
    
    # Quick validation using Python
    python3 << 'PYEOF'
import pandas as pd
import sys

try:
    df = pd.read_csv('/mnt/d/HeThongDoXe/source_code/data/predictions/parking_states.csv')
    total = len(df)
    occupied = (df['state'] == 1).sum()
    empty = (df['state'] == 0).sum()
    
    print(f"\n📊 Data Quality Check:")
    print(f"   Total records: {total:,}")
    print(f"   Occupied (state=1): {occupied:,} ({occupied/total*100:.2f}%)")
    print(f"   Empty (state=0): {empty:,} ({empty/total*100:.2f}%)")
    
    if occupied == 0:
        print("\n❌ CRITICAL: No parking events detected!")
        print("   All states are 0 - vehicles did not park")
        sys.exit(1)
    elif occupied < total * 0.01:
        print("\n⚠️ WARNING: Very low occupancy (<1%)")
        print("   Check if vehicles are actually parking")
    else:
        print("\n✅ SUCCESS: Parking events detected!")
        
        # Sample check
        print("\n📋 Sample parking areas:")
        for pid in ['P1', 'P10', 'P50', 'P100']:
            p_df = df[df['parking_id'] == pid]
            p_occ = (p_df['state'] == 1).sum()
            print(f"   {pid}: {p_occ}/{len(p_df)} occupied ({p_occ/len(p_df)*100:.1f}%)")
            
except FileNotFoundError:
    print("\n❌ ERROR: parking_states.csv not found!")
    print("   Extraction script may have failed")
    sys.exit(1)
except Exception as e:
    print(f"\n❌ ERROR: {e}")
    sys.exit(1)
PYEOF

    VALIDATION_RESULT=$?
    
else
    echo "❌ parking_states.csv not found!"
    echo "   Please check if extraction script ran correctly"
    VALIDATION_RESULT=1
fi

echo ""
echo "========================================================================"
if [ $VALIDATION_RESULT -eq 0 ]; then
    echo "✅ SIMULATION SUCCESSFUL - READY FOR LSTM TRAINING"
    echo "========================================================================"
    echo ""
    echo "Next steps:"
    echo "1. Generate WSN data: python scripts/utils/generate_wsn_data.py"
    echo "2. Train LSTM: python scripts/analysis/train_lstm.py"
else
    echo "❌ SIMULATION COMPLETED WITH ISSUES"
    echo "========================================================================"
    echo ""
    echo "Troubleshooting:"
    echo "1. Check sumo_run.log for errors"
    echo "2. Verify flows_generated.rou.xml is correct"
    echo "3. Run with GUI to debug: sumo-gui -c my_sim.sumocfg"
fi

exit $VALIDATION_RESULT
