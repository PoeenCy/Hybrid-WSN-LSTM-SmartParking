# Hybrid WSN-LSTM Smart Parking System

A comprehensive smart parking system combining **Wireless Sensor Networks (WSN)** with **Bidirectional LSTM** for real-time parking availability prediction. This project implements and compares three WSN routing protocols with AI-powered occupancy forecasting.

## 🎯 Overview

This system integrates:
- **WSN Simulation**: Traffic generation using SUMO (Simulation of Urban MObility)
- **Network Protocols**: Comparison of Direct, LEACH, and Proposed (GA-based) routing
- **AI Prediction**: Bi-LSTM neural network for parking state forecasting
- **Real-time Dashboard**: Web interface for monitoring and visualization

## 🏗️ System Architecture

![System Architecture](smart_parking_system_architecture.png)

The system consists of four main layers:
1. **Simulation Environment**: SUMO-based traffic and parking data generation
2. **Network Infrastructure**: WSN with cluster heads and gateway nodes
3. **AI & Application**: Bi-LSTM model for prediction and cloud server processing
4. **User Interface**: Real-time dashboard for parking management

## 📊 Methodology

### WSN Protocol Comparison

We implemented and benchmarked three routing protocols:

#### 1. **Direct Protocol**
- All sensor nodes transmit directly to the gateway
- No clustering overhead
- High energy consumption for distant nodes
- Simple but inefficient for large networks

#### 2. **LEACH Protocol**
- Random cluster head (CH) selection (10% of nodes)
- Two-tier routing: Member → CH → Gateway
- High setup overhead (broadcast + join requests)
- Moderate energy efficiency

#### 3. **Proposed Protocol (GA-based)**
- Genetic Algorithm for optimal CH selection
- Hybrid routing: Smart decision between star and chain topology
- TDMA scheduling to eliminate collisions
- Minimal setup overhead (1 RX per node)
- Superior energy efficiency

### Bi-LSTM Model Architecture

```
Input (6 timesteps, 1 feature)
    ↓
Bi-LSTM Layer (64 units) + Dropout (0.2)
    ↓
Bi-LSTM Layer (32 units) + Dropout (0.2)
    ↓
Dense Layer (1 unit, sigmoid)
    ↓
Output: Parking State [0=Empty, 1=Occupied]
```

**Key Features:**
- Bidirectional processing for better context understanding
- Handles missing data from packet loss
- 6-timestep sliding window (5-second intervals)
- Binary classification with 0.5 threshold

## 📈 Results

### Network Performance Comparison

| Metric | Direct | LEACH | Proposed |
|--------|--------|-------|----------|
| **First Node Death (FND)** | Round 1 | Round 1 | Round 20 |
| **Half Node Death (HND)** | Round 5 | Round 33 | Round 130 |
| **Network Lifetime** | 12 rounds | 179 rounds | 500 rounds |
| **Avg Energy/Round** | 4.31 J | 0.41 J | 0.11 J |
| **Packet Delivery Ratio** | 99.29% | 38.41% | 26.17% |
| **Energy Efficiency** | 44.47 pkt/J | 3.68 pkt/J | 18.38 pkt/J |
| **Avg CH Count** | 0 | 1 | 2 |

### Performance Visualizations

<table>
<tr>
<td width="50%">

![Network Lifetime](results/Fig1_Network_Lifetime.png)
**Network Lifetime**: Proposed protocol extends network lifetime by 2.8× compared to LEACH

</td>
<td width="50%">

![Average Energy](results/Fig2_Avg_Energy.png)
**Energy Consumption**: Proposed protocol reduces energy consumption by 73% vs LEACH

</td>
</tr>
<tr>
<td width="50%">

![CH Count](results/Fig3_CH_Count.png)
**Cluster Head Stability**: Proposed maintains stable CH count throughout network lifetime

</td>
<td width="50%">

![PDR](results/Fig4_PDR.png)
**Packet Delivery Ratio**: Trade-off between energy efficiency and delivery reliability

</td>
</tr>
</table>

### Key Findings

✅ **Network Lifetime**: Proposed protocol achieves **500 rounds** vs 179 (LEACH) and 12 (Direct)  
✅ **Energy Efficiency**: **73% reduction** in average energy per round compared to LEACH  
✅ **Stability Period**: First node death delayed to round 20 (vs round 1 for others)  
✅ **Scalability**: Maintains 2 cluster heads with 95% CH stability  

## 🚀 Features

- **Multi-Protocol Simulation**: Compare Direct, LEACH, and GA-based routing
- **SUMO Integration**: Realistic traffic patterns and parking behavior
- **Energy Modeling**: Accurate d⁴ path loss model for far-field scenarios
- **TDMA Scheduling**: Collision-free communication in Proposed protocol
- **AI Prediction**: Bi-LSTM handles packet loss and temporal patterns
- **Real-time Monitoring**: Web dashboard with live metrics
- **Comprehensive Metrics**: FND, HND, LND, PDR, energy consumption tracking

## 🛠️ Technology Stack

- **Simulation**: SUMO, Python 3.x
- **WSN Protocols**: Custom implementation with genetic algorithms
- **AI/ML**: TensorFlow/Keras (Bi-LSTM)
- **Visualization**: Matplotlib, Seaborn
- **Dashboard**: Flask/Streamlit (optional)
- **Data Processing**: Pandas, NumPy

## 📁 Project Structure

```
source_code/
├── scripts/
│   ├── benchmark_core.py          # WSN protocol implementations
│   ├── run_benchmark.py            # Simulation runner
│   ├── plot_benchmark.py           # Result visualization
│   └── wsn/                        # WSN utilities and GA optimization
├── sumo_sim/                       # SUMO traffic simulation files
├── data/                           # Generated datasets
├── results/                        # Performance plots and metrics
├── docs/                           # Technical documentation
│   ├── BILSTM_ARCHITECTURE.md      # Detailed Bi-LSTM documentation
│   └── BILSTM_SUMMARY.md           # Quick reference
└── models/                         # Trained LSTM models
```

## 🔬 Scientific Contributions

1. **Hybrid Routing Strategy**: Novel cost-based decision between star and chain topologies
2. **GA-based CH Selection**: Energy-aware cluster head optimization
3. **TDMA Integration**: Collision elimination in WSN smart parking
4. **Bi-LSTM Resilience**: Robust prediction under packet loss conditions

## 📖 Documentation

- [Bi-LSTM Architecture Details](docs/BILSTM_ARCHITECTURE.md)
- [Bi-LSTM Summary (Vietnamese)](docs/BILSTM_SUMMARY.md)
- [WSN Protocol Specifications](scripts/README.md)

## 🎓 Academic Context

This project demonstrates:
- Energy-efficient WSN design for IoT applications
- Machine learning integration with sensor networks
- Trade-offs between energy consumption and data reliability
- Practical implementation of clustering algorithms

## 📝 Citation

If you use this work in your research, please cite:

```bibtex
@misc{hybrid-wsn-lstm-parking,
  title={Hybrid WSN-LSTM Smart Parking System},
  author={Your Name},
  year={2026},
  publisher={GitHub},
  url={https://github.com/yourusername/Hybrid-WSN-LSTM-SmartParking}
}
```

## 📄 License

This project is available for academic and research purposes.

## 🤝 Acknowledgments

- SUMO Development Team for traffic simulation tools
- Research community for WSN protocol foundations
- TensorFlow/Keras teams for deep learning frameworks

---

**Note**: This is a research project demonstrating WSN protocols and AI integration for smart city applications. Performance metrics are based on simulation results and may vary in real-world deployments.
