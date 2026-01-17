#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Network Topology Visualization
Vẽ cấu trúc kết nối mạng cho 6 vòng đầu tiên
"""

import csv
import json
import os
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec

# ============================================================
# FILES
# ============================================================
TOPOLOGY_FILE = os.path.join("..", "data", "simulation", "ga_cluster_topology.json")
POSITIONS_FILE = os.path.join("..", "data", "network", "parking_positions.csv")
GATEWAYS_FILE = os.path.join("..", "data", "network", "gateways.csv")
OUTPUT_FILE = os.path.join("..", "results", "topology_rounds_1_6.png")

INITIAL_ENERGY = 5.0

# ============================================================
# LOAD DATA
# ============================================================

def load_positions():
    positions = {}
    with open(POSITIONS_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            positions[row['parking_id']] = {
                'x': float(row['x']),
                'y': float(row['y'])
            }
    return positions

def load_gateways():
    gateways = {}
    with open(GATEWAYS_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            gateways[row['gateway_id']] = {
                'x': float(row['x']),
                'y': float(row['y'])
            }
    return gateways

# ============================================================
# VISUALIZE TOPOLOGY
# ============================================================

def visualize_topology(ax, round_num, topology, positions, gateways, title, use_adaptive=False):
    """
    Vẽ topology cho 1 round - Shows chain structure if adaptive topology available
    """
    ch_ids = set(topology['cluster_heads'])
    
    if use_adaptive and 'cluster_topologies' in topology:
        # Draw adaptive chain structure
        cluster_topologies = topology['cluster_topologies']
        
        for ch_id, cluster_topo in cluster_topologies.items():
            parent_map = cluster_topo.get('parent_map', {})
            
            # Draw parent-child connections
            for node_id, parent_id in parent_map.items():
                if node_id in positions and parent_id in positions:
                    x1, y1 = positions[node_id]['x'], positions[node_id]['y']
                    x2, y2 = positions[parent_id]['x'], positions[parent_id]['y']
                    
                    # Color: Blue for to CH, Orange for to other member (chain)
                    if parent_id in ch_ids:
                        color = 'royalblue'
                        linewidth = 1.5
                        alpha = 0.6
                    else:
                        color = 'orange'
                        linewidth = 1.2
                        alpha = 0.7
                    
                    ax.plot([x1, x2], [y1, y2], color=color, 
                           linewidth=linewidth, alpha=alpha, zorder=1)
    else:
        # Draw simple cluster structure (all members → CH)
        clusters = topology.get('clusters', {})
        
        for ch_id, members in clusters.items():
            if ch_id not in positions:
                continue
            
            ch_x, ch_y = positions[ch_id]['x'], positions[ch_id]['y']
            
            for member_id in members:
                if member_id in positions:
                    member_x, member_y = positions[member_id]['x'], positions[member_id]['y']
                    
                    ax.plot([member_x, ch_x], [member_y, ch_y], 
                           color='royalblue', linewidth=1.2, alpha=0.5, zorder=1)
    
    # Draw nodes
    for node_id, pos in positions.items():
        if node_id in ch_ids:
            # Cluster Head
            ax.scatter(pos['x'], pos['y'], c='red', s=250, marker='*',
                      edgecolors='darkred', linewidths=2.5, zorder=3, alpha=0.9)
            ax.text(pos['x'], pos['y']-10, node_id, fontsize=8, 
                   ha='center', fontweight='bold', color='darkred')
        else:
            # Member node
            ax.scatter(pos['x'], pos['y'], c='lightblue', s=100, marker='o',
                      edgecolors='blue', linewidths=1.2, zorder=2, alpha=0.7)
    
    # Draw gateways (for reference, no connections)
    for gw_id, gw_pos in gateways.items():
        ax.scatter(gw_pos['x'], gw_pos['y'], c='gold', s=250, marker='s',
                  edgecolors='darkgoldenrod', linewidths=2, zorder=4, alpha=0.6)
        ax.text(gw_pos['x'], gw_pos['y'], gw_id, fontsize=8,
               ha='center', va='center', fontweight='bold', zorder=5)
    
    # Styling
    ax.set_xlabel('X (m)', fontsize=10, fontweight='bold')
    ax.set_ylabel('Y (m)', fontsize=10, fontweight='bold')
    ax.set_title(title, fontsize=11, fontweight='bold', pad=10)
    ax.grid(True, alpha=0.3, linestyle='--')
    ax.set_aspect('equal', adjustable='box')

# ============================================================
# MAIN
# ============================================================

def main():
    print("=" * 70)
    print("NETWORK TOPOLOGY VISUALIZATION - First 6 Rounds")
    print("=" * 70)
    
    # Load data
    print("\nLoading data...")
    positions = load_positions()
    gateways = load_gateways()
    
    # Try to load adaptive topology first
    adaptive_topology_file = os.path.join("..", "results", "adaptive_topology_rounds.json")
    
    if os.path.exists(adaptive_topology_file):
        print(f"  Loading adaptive topology from simulation...")
        with open(adaptive_topology_file, 'r', encoding='utf-8') as f:
            topology_snapshots = json.load(f)
        use_adaptive = True
    else:
        print(f"  Adaptive topology not found, using GA topology...")
        with open(TOPOLOGY_FILE, 'r', encoding='utf-8') as f:
            ga_topology = json.load(f)
        use_adaptive = False
    
    print(f"  Nodes: {len(positions)}")
    print(f"  Gateways: {len(gateways)}")
    
    # Create figure with 2x3 grid
    print("\nGenerating visualization...")
    
    fig = plt.figure(figsize=(20, 12))
    gs = GridSpec(2, 3, figure=fig, hspace=0.3, wspace=0.25)
    
    for i in range(6):
        row = i // 3
        col = i % 3
        ax = fig.add_subplot(gs[row, col])
        
        round_num = i + 1
        title = f'Round {round_num}'
        
        if use_adaptive:
            round_key = f'round_{round_num}'
            if round_key in topology_snapshots:
                topology = topology_snapshots[round_key]
            else:
                topology = topology_snapshots['round_1']  # Fallback
        else:
            topology = ga_topology
        
        visualize_topology(ax, round_num, topology, positions, gateways, title, use_adaptive)
    
    # Overall title
    if use_adaptive:
        fig.suptitle('WSN Adaptive Topology - Chain Structure (First 6 Rounds)',
                    fontsize=16, fontweight='bold', y=0.98)
    else:
        fig.suptitle('WSN Cluster Structure - Member to CH Connections (First 6 Rounds)',
                    fontsize=16, fontweight='bold', y=0.98)
    
    # Legend
    legend_elements = [
        mpatches.Patch(facecolor='red', edgecolor='darkred', label='Cluster Head (CH)'),
        mpatches.Patch(facecolor='lightblue', edgecolor='blue', label='Member Node'),
        mpatches.Patch(facecolor='gold', edgecolor='darkgoldenrod', label='Gateway (reference)'),
        plt.Line2D([0], [0], color='orange', linewidth=2, label='Member→Member (chain)'),
        plt.Line2D([0], [0], color='royalblue', linewidth=2, label='Member→CH')
    ]
    
    fig.legend(handles=legend_elements, loc='lower center', ncol=5,
              fontsize=11, framealpha=0.95, bbox_to_anchor=(0.5, -0.02))
    
    plt.savefig(OUTPUT_FILE, dpi=300, bbox_inches='tight')
    print(f"\nSaved: {OUTPUT_FILE}")
    
    print("\n" + "=" * 70)
    print("TOPOLOGY VISUALIZATION COMPLETED!")
    print("=" * 70)
    
    # Statistics
    parent_map = topology.get('parent_map', {})
    
    print(f"\nTopology Statistics:")
    print(f"  Total members: {len(parent_map)}")
    
    if len(parent_map) > 0:
        # Count direct-to-CH vs via-member
        direct_to_ch = sum(1 for parent in parent_map.values() 
                          if parent in topology['cluster_heads'])
        via_member = len(parent_map) - direct_to_ch
        
        print(f"  Direct to CH: {direct_to_ch} ({direct_to_ch/len(parent_map)*100:.1f}%)")
        print(f"  Via member: {via_member} ({via_member/len(parent_map)*100:.1f}%)")
        
        # Average children per node
        from collections import defaultdict
        children_count = defaultdict(int)
        for parent in parent_map.values():
            children_count[parent] += 1
        
        if children_count:
            avg_children = sum(children_count.values()) / len(children_count)
            max_children = max(children_count.values())
            print(f"  Avg children/node: {avg_children:.2f}")
            print(f"  Max children: {max_children}")
    else:
        print(f"  Note: No parent_map in topology (nodes connect directly to CHs)")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
