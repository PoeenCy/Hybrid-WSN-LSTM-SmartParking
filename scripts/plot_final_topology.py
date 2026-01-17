#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Plot Final WSN Network Topology
Visualizes optimized network structure with nodes, cluster heads, and gateways
"""

import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import json
import re

# Paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)

PARKING_FILE = os.path.join(PROJECT_ROOT, 'data', 'parking_positions.csv')
GATEWAYS_FILE = os.path.join(PROJECT_ROOT, 'data', 'network', 'gateways.csv')
TOPOLOGY_FILE = os.path.join(PROJECT_ROOT, 'results', 'adaptive_topology_rounds.json')
OUTPUT_FILE = os.path.join(PROJECT_ROOT, 'results', 'final_topology.png')

# Create results directory
os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)

print("=" * 70)
print("PLOTTING ADAPTIVE WSN NETWORK TOPOLOGY")
print("=" * 70)

# Load data
print("\n[1] Loading data...")
df_parking = pd.read_csv(PARKING_FILE)
print(f"  Loaded {len(df_parking)} parking positions")

# Check if gateways file exists
if os.path.exists(GATEWAYS_FILE):
    df_gateways = pd.read_csv(GATEWAYS_FILE)
    print(f"  Loaded {len(df_gateways)} gateways")
else:
    # Create default gateways if not exists
    print("  No gateways file found, creating default gateways...")
    df_gateways = pd.DataFrame({
        'gateway_id': ['GW1', 'GW2', 'GW3'],
        'x': [500, 800, 300],
        'y': [300, 500, 600]
    })

# Load topology from simulation results
topology_data = None
selected_round = None

if os.path.exists(TOPOLOGY_FILE):
    with open(TOPOLOGY_FILE, 'r') as f:
        full_topology = json.load(f)
        
    # Get the last round
    rounds = list(full_topology.keys())
    if rounds:
        # Sort rounds naturally (round_1, round_2, ..., round_10)
        rounds.sort(key=lambda x: int(re.search(r'\d+', x).group()) if re.search(r'\d+', x) else 0)
        selected_round = rounds[-1] # Take the last round
        topology_data = full_topology[selected_round]
        print(f"  Loaded topology from {selected_round}")
    else:
        print("  Topology file is empty")
else:
    print(f"  Topology file not found: {TOPOLOGY_FILE}")

# Create figure
print("\n[2] Creating visualization...")
fig, ax = plt.subplots(figsize=(16, 12))

# Plot regular nodes (parking sensors)
ax.scatter(df_parking['x'], df_parking['y'], 
          c='lightblue', s=50, alpha=0.6, 
          edgecolors='blue', linewidths=0.5,
          label='Sensor Nodes', zorder=1)

# Plot connections based on adaptive topology
if topology_data:
    print("  Drawing adaptive connections...")
    
    # Get Cluster Heads
    cluster_heads = topology_data.get('cluster_heads', [])
    clusters = topology_data.get('clusters', {})
    cluster_topologies = topology_data.get('cluster_topologies', {})
    
    # 1. Draw intra-cluster connections (Chains/Tree)
    for ch_id, cluster_info in cluster_topologies.items():
        parent_map = cluster_info.get('parent_map', {})
        
        for child_id, parent_id in parent_map.items():
            child_node = df_parking[df_parking['parking_id'] == child_id]
            parent_node = df_parking[df_parking['parking_id'] == parent_id]
            
            if not child_node.empty and not parent_node.empty:
                # Draw arrow from child to parent
                ax.arrow(child_node['x'].values[0], child_node['y'].values[0],
                        parent_node['x'].values[0] - child_node['x'].values[0],
                        parent_node['y'].values[0] - child_node['y'].values[0],
                        head_width=10, head_length=15, fc='gray', ec='gray', 
                        alpha=0.4, length_includes_head=True, zorder=2)

    # 2. Plot Cluster Heads
    ch_positions = df_parking[df_parking['parking_id'].isin(cluster_heads)]
    ax.scatter(ch_positions['x'], ch_positions['y'],
              marker='*', s=120, c='red', 
              edgecolors='darkred', linewidths=1,
              label='Cluster Heads', zorder=3)
    
    # 3. Connect CH to nearest Gateway
    print("  Drawing CH to Gateway connections...")
    for ch_id in cluster_heads:
        ch_pos = df_parking[df_parking['parking_id'] == ch_id]
        if ch_pos.empty: continue
            
        # Find nearest gateway
        min_dist = float('inf')
        nearest_gw = None
        
        for _, gw in df_gateways.iterrows():
            dist = np.sqrt((ch_pos['x'].values[0] - gw['x'])**2 + 
                          (ch_pos['y'].values[0] - gw['y'])**2)
            if dist < min_dist:
                min_dist = dist
                nearest_gw = gw
                
        if nearest_gw is not None:
            ax.plot([ch_pos['x'].values[0], nearest_gw['x']],
                   [ch_pos['y'].values[0], nearest_gw['y']],
                   'orange', linewidth=2, alpha=0.7, linestyle='--', zorder=2)

else:
    print("  WARNING: No topology data available to plot connections!")

# Plot gateways
ax.scatter(df_gateways['x'], df_gateways['y'],
          marker='s', s=150, c='gold', 
          edgecolors='orange', linewidths=1.5,
          label='Gateways', zorder=4)

# Styling
ax.set_xlabel('X Coordinate (m)', fontsize=12)
ax.set_ylabel('Y Coordinate (m)', fontsize=12)
title = f'Optimized WSN Network Topology\n(Adaptive Chain-based Routing'
if selected_round:
    title += f' - {selected_round}'
title += ')'

ax.set_title(title, fontsize=16, fontweight='bold', pad=20)
ax.legend(loc='upper right', fontsize=11, framealpha=0.9)
ax.grid(True, alpha=0.3, linestyle='--')
ax.set_aspect('equal', adjustable='box')

# Add statistics box
stats_text = f"Network Statistics:\n"
stats_text += f"• Total Nodes: {len(df_parking)}\n"
if topology_data:
    stats_text += f"• Cluster Heads: {len(cluster_heads)}\n"
    stats_text += f"• Gateways: {len(df_gateways)}"

ax.text(0.02, 0.98, stats_text,
       transform=ax.transAxes,
       fontsize=10,
       verticalalignment='top',
       bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))

plt.tight_layout()

# Save
print(f"\n[3] Saving visualization...")
plt.savefig(OUTPUT_FILE, dpi=300, bbox_inches='tight')
print(f"  Saved: {OUTPUT_FILE}")

plt.show()

print("\n" + "=" * 70)
print("TOPOLOGY VISUALIZATION COMPLETED!")
print("=" * 70)
print(f"\nOutput: {OUTPUT_FILE}")
