# 🚀 Quick Start - Run SUMO on WSL

## ✅ Prerequisites

1. **WSL installed** (Ubuntu recommended)
2. **SUMO installed in WSL:**
   ```bash
   sudo add-apt-repository ppa:sumo/stable
   sudo apt-get update
   sudo apt-get install sumo sumo-tools sumo-doc
   ```

---

## 🎯 One-Command Execution

```bash
wsl bash /mnt/d/HeThongDoXe/source_code/scripts/run_sumo_wsl.sh
```

**This will:**
1. ✅ Check SUMO installation
2. ✅ Verify all required files
3. ✅ Run simulation (3600s = 1 hour)
4. ✅ Validate parking data
5. ✅ Show statistics

---

## 📊 Expected Output

```
========================================================================
SUMO SIMULATION - SMART PARKING WITH FORCED PARKING EVENTS
========================================================================

[1] Checking SUMO installation...
✅ Found: Eclipse SUMO Version 1.20.0

[2] Verifying files...
✅ All required files present

[3] Running SUMO simulation...
   Config: my_sim.sumocfg
   Duration: 3600 seconds (1 hour)
   Mode: Headless (no GUI)

Loading net-file from 'map.net.xml'... done (1234ms).
Loading additional-files from 'parkings.add.xml'... done (56ms).
Loading routes from 'flows_generated.rou.xml'... done (234ms).
...
Simulation ended at time: 3600.00

[4] Checking simulation output...
✅ Simulation completed successfully

[5] Simulation Statistics:
   Total vehicles: 287
   Vehicles arrived: 287
   Teleports: 0
   Collisions: 0

[6] Validating parking data...
✅ Found parking_states.csv

📊 Data Quality Check:
   Total records: 72,000
   Occupied (state=1): 8,543 (11.86%)
   Empty (state=0): 63,457 (88.14%)

✅ SUCCESS: Parking events detected!

📋 Sample parking areas:
   P1: 15/720 occupied (2.1%)
   P10: 18/720 occupied (2.5%)
   P50: 12/720 occupied (1.7%)
   P100: 20/720 occupied (2.8%)

========================================================================
✅ SIMULATION SUCCESSFUL - READY FOR LSTM TRAINING
========================================================================

Next steps:
1. Generate WSN data: python scripts/utils/generate_wsn_data.py
2. Train LSTM: python scripts/analysis/train_lstm.py
```

---

## 🔧 Troubleshooting

### Issue: SUMO not found

```bash
# Install SUMO in WSL
wsl
sudo add-apt-repository ppa:sumo/stable
sudo apt-get update
sudo apt-get install sumo sumo-tools
```

### Issue: Permission denied

```bash
wsl chmod +x /mnt/d/HeThongDoXe/source_code/scripts/run_sumo_wsl.sh
```

### Issue: Still getting all zeros

**Run with GUI to debug:**
```bash
wsl
cd /mnt/d/HeThongDoXe/source_code/sumo_sim
sumo-gui -c my_sim.sumocfg
```

Watch for:
- Are vehicles spawning? (should see red cars)
- Are they driving to parking areas?
- Do parking areas change color when occupied?

---

## 📝 Manual Steps (if script fails)

```bash
# 1. Enter WSL
wsl

# 2. Navigate to SUMO directory
cd /mnt/d/HeThongDoXe/source_code/sumo_sim

# 3. Run SUMO
sumo -c my_sim.sumocfg

# 4. Check results
cd ../data/predictions
head -20 parking_states.csv
grep ",1" parking_states.csv | wc -l
```

---

## ⏱️ Estimated Time

- **Simulation:** 5-10 minutes
- **Validation:** 1 minute
- **Total:** ~10 minutes

---

## ✅ Success Criteria

After running, you should see:
- ✅ `parking_states.csv` with state=1 values
- ✅ Occupancy rate: 5-20%
- ✅ All 100 parking areas have some events
- ✅ No SUMO errors in log

**If successful → Proceed to WSN data generation and LSTM training!**
