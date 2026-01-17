# Data Directory Structure

## 📁 Organization

```
data/
├── network/              # Network Configuration
│   ├── parking_positions.csv  # Sensor node positions
│   └── gateways.csv          # Gateway positions
│
├── simulation/           # Simulation Data
│   ├── ga_cluster_topology.json    # GA clustering result
│   ├── ga_clustering_stats.csv     # Clustering statistics
│   ├── ga_stats.csv               # GA optimization stats
│   └── network_topology.json      # Network topology
│
├── predictions/          # LSTM Predictions
│   ├── parking_states.csv         # Historical parking states (5.7MB)
│   ├── predicted_states.csv       # Predicted states
│   └── predicted_occupancy.png    # Occupancy visualization
│
└── archive/              # Old/Backup Files
    ├── ga_stats_old.csv
    ├── network_topology_old.json
    ├── hybrid_topology.json
    └── ... (other old files)
```

## 📝 File Descriptions

### Network Configuration
- **parking_positions.csv** - 100 sensor node coordinates (x, y)
- **gateways.csv** - 4 gateway positions

### Simulation Data
- **ga_cluster_topology.json** - Current GA clustering result
- **ga_clustering_stats.csv** - Clustering performance metrics
- **ga_stats.csv** - GA optimization history
- **network_topology.json** - Network routing topology

### Predictions
- **parking_states.csv** - Time-series parking occupancy data
- **predicted_states.csv** - LSTM model predictions
- **predicted_occupancy.png** - Prediction visualization

### Archive
Old versions and backup files for reference only.

## 🔄 Usage

Scripts automatically use relative paths:
- `../data/network/` - Network configuration
- `../data/simulation/` - Simulation inputs
- `../data/predictions/` - LSTM data

## 📊 Data Size
- Total: ~5.8 MB
- Largest: `parking_states.csv` (5.7 MB)
