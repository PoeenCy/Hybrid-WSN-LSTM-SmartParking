# WSN Simulation - Modular Structure

## Overview
This package provides a modular framework for Wireless Sensor Network (WSN) simulation with GA-based clustering, adaptive routing, and TDMA scheduling.

## Directory Structure

```
scripts/
├── wsn/                          # Main WSN package
│   ├── __init__.py              # Package entry point
│   ├── models/                   # Data models
│   │   ├── __init__.py
│   │   └── node.py              # Node, Gateway classes
│   ├── energy/                   # Energy calculations
│   │   ├── __init__.py
│   │   └── radio_model.py       # First-order radio model
│   ├── routing/                  # Routing algorithms
│   │   ├── __init__.py
│   │   ├── marginal_cost.py     # Marginal cost calculation
│   │   └── topology_builder.py  # Adaptive topology construction
│   ├── tdma/                     # TDMA scheduling
│   │   ├── __init__.py
│   │   ├── scheduler.py         # Slot assignment
│   │   └── transmitter.py       # Slot-based transmission
│   ├── clustering/               # Clustering algorithms (TBD)
│   │   └── __init__.py
│   └── utils/                    # Utilities
│       ├── __init__.py
│       ├── io.py                # File I/O functions
│       └── metrics.py           # PDR, FND calculations
├── optimize_ga.py               # Entry point for GA clustering
├── wsn_sim.py                   # Entry point for simulation
├── visualize_topology.py        # Topology visualization
└── debug/                        # Debug scripts
    ├── debug_wsn_logic.py       # Logic verification
    ├── debug_marginal_cost.py   # Cost calculation test
    ├── debug_event_loss.py      # Event loss analysis
    └── analyze_pdr.py           # PDR analysis
```

## Modules

### `wsn.models`
Data structures for nodes and gateways.

**Classes:**
- `Node`: Sensor node with energy, position, topology info, TDMA slot, and packet buffer
- `Gateway`: Gateway node with position

### `wsn.energy`
Energy model based on first-order radio model (Heinzelman et al., 2000).

**Functions:**
- `calculate_tx_energy(distance)`: Transmission energy
- `calculate_rx_energy()`: Reception energy
- `calculate_agg_energy(num_packets)`: Aggregation energy
- `calculate_distance(x1, y1, x2, y2)`: Euclidean distance
- `get_energy_loss_factor()`: Random energy variation [0.9, 1.1]

**Parameters:**
- `E_ELEC = 50 nJ/bit`: Electronics energy
- `E_AMP = 100 pJ/bit/m²`: Amplifier energy
- `E_AGG = 5 nJ/bit`: Aggregation energy
- `PACKET_SIZE = 4000 bits`

### `wsn.routing`
Adaptive topology construction using marginal cost analysis.

**Functions:**
- `calculate_marginal_cost(dist_ab, energy_b)`: Calculate cost for A→B transmission
- `build_adaptive_topology(members, ch_id, sensors)`: Build routing tree

**Algorithm:**
```
For each node A:
  Cost_Direct = E_TX(A→CH)
  For each neighbor B in tree:
    Cost_Send = E_TX(A→B)
    Cost_Impact = (E_RX / B.energy) × PENALTY_WEIGHT
    Total_Cost = Cost_Send + Cost_Impact
  Choose parent = min(Cost_Direct, min(Total_Cost_neighbors))
```

**Parameters:**
- `PENALTY_WEIGHT = 10.0`: Impact weight (lower = more chains)

### `wsn.tdma`
TDMA scheduling and slot-based transmission.

**Functions:**
- `assign_tdma_slots(members, ch_id, topology, sensors)`: Assign time slots
- `transmit_cluster_tdma(...)`: Execute slot-based transmission

**Algorithm:**
1. Assign slots by depth (leaves first, parents last)
2. Process slots in order (0 → max)
3. Each node transmits to parent in its slot
4. Parent buffers received data
5. CH aggregates all buffered data
6. CH transmits to gateway

**Parameters:**
- `PACKET_LOSS_RATE = 0.01`: Environmental noise (1%)

### `wsn.utils`
Utility functions for I/O and metrics.

**I/O Functions:**
- `load_sensors_dict(filepath)`: Load nodes from CSV
- `load_gateways_dict(filepath)`: Load gateways from CSV

**Metrics Functions:**
- `calculate_pdr(delivered, sent)`: Packet Delivery Ratio
- `calculate_fnd(round_stats)`: First Node Death

## Usage

### Basic Import
```python
from wsn.models import Node, Gateway
from wsn.energy import calculate_tx_energy, calculate_distance
from wsn.routing import build_adaptive_topology
from wsn.tdma import assign_tdma_slots, transmit_cluster_tdma
from wsn.utils import load_sensors_dict, calculate_pdr
```

### Running Simulation
```bash
# Step 1: GA clustering
python optimize_ga.py

# Step 2: Run simulation
python wsn_sim.py

# Step 3: Visualize topology
python visualize_topology.py
```

### Debug Tools
```bash
# Verify logic
python debug/debug_wsn_logic.py

# Analyze PDR
python debug/analyze_pdr.py

# Check event loss
python debug/debug_event_loss.py
```

## Current Status

✅ **Completed:**
- Modular structure created
- All core modules extracted
- TDMA slot synchronization fixed
- Proper buffering implemented

⚠️ **In Progress:**
- PDR optimization (currently 3.28%, target ~99%)
- Event delivery debugging

## Next Steps

1. Fix PDR calculation logic
2. Optimize energy consumption
3. Add clustering module (GA optimizer)
4. Create comprehensive tests
5. Add performance benchmarks
