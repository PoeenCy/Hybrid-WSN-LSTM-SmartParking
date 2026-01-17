#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FND (First Node Dead) Analysis Tool
Phân tích chuyên sâu nguyên nhân sụp đổ mạng WSN
"""

import csv
import json
import os
import math
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from typing import Dict, List, Tuple

# ============================================================
# CẤU HÌNH
# ============================================================
TOPOLOGY_FILE = os.path.join("..", "data", "simulation", "ga_cluster_topology.json")  
NODE_STATUS_FILE = os.path.join("..", "results", "node_status_log.csv")
POSITIONS_FILE = os.path.join("..", "data", "network", "parking_positions.csv")
GATEWAYS_FILE = os.path.join("..", "data", "network", "gateways.csv")
OUTPUT_MAP = os.path.join("..", "results", "fnd_analysis_map.png")

INITIAL_ENERGY = 5.0

# ============================================================
# UTILITY FUNCTIONS
# ============================================================

def calculate_distance(x1: float, y1: float, x2: float, y2: float) -> float:
    return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)

def load_positions(filepath: str) -> Dict:
    """Load node positions"""
    positions = {}
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            positions[row['parking_id']] = {
                'x': float(row['x']),
                'y': float(row['y'])
            }
    return positions

def load_gateways(filepath: str) -> Dict:
    """Load gateway positions"""
    gateways = {}
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            gateways[row['gateway_id']] = {
                'x': float(row['x']),
                'y': float(row['y'])
            }
    return gateways

# ============================================================
# STEP 1: IDENTIFY FND
# ============================================================

def find_fnd(node_status_file: str) -> Tuple[str, float]:
    """
    Tìm First Node Dead
    Return: (node_id, remaining_energy)
    """
    print("=" * 70)
    print("STEP 1: IDENTIFYING FIRST NODE DEAD (FND)")
    print("=" * 70)
    
    nodes = []
    with open(node_status_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            node_id = row['node_id']
            energy = float(row['remaining_energy'])
            nodes.append((node_id, energy))
    
    # FND = node có năng lượng thấp nhất (hoặc = 0)
    fnd_node, fnd_energy = min(nodes, key=lambda x: x[1])
    
    print(f"\n🔴 First Node Dead: {fnd_node}")
    print(f"   Remaining Energy: {fnd_energy:.6f} J (out of {INITIAL_ENERGY} J)")
    print(f"   Energy Consumed: {INITIAL_ENERGY - fnd_energy:.6f} J ({((INITIAL_ENERGY - fnd_energy)/INITIAL_ENERGY*100):.2f}%)")
    
    return fnd_node, fnd_energy

# ============================================================
# STEP 2: ANALYZE ROLE
# ============================================================

def analyze_role(fnd_node: str, topology: Dict) -> Dict:
    """
    Phân tích vai trò của FND node
    Return: role_info dict
    """
    print("\n" + "=" * 70)
    print("STEP 2: ANALYZING ROLE OF FND NODE")
    print("=" * 70)
    
    role_info = {
        'is_ch': False,
        'is_end_node': False,
        'cluster_id': None,
        'ch_for_cluster': None,
        'chain_position': None
    }
    
    # Check if CH
    if fnd_node in topology['cluster_heads']:
        role_info['is_ch'] = True
        role_info['cluster_id'] = fnd_node
        print(f"\n📌 Role: CLUSTER HEAD (CH)")
        return role_info
    
    # Check if regular member
    node_to_ch = topology.get('node_to_ch_mapping', {})
    if fnd_node in node_to_ch:
        ch_id = node_to_ch[fnd_node]
        role_info['cluster_id'] = ch_id
        role_info['ch_for_cluster'] = ch_id
        
        # Check if in a chain (if chains exist in topology)
        chains = topology.get('chains', {})
        if chains:
            for cluster_id, chain in chains.items():
                if fnd_node in chain:
                    pos = chain.index(fnd_node)
                    role_info['chain_position'] = pos
                    
                    # Check if end node (closest to CH)
                    # Simplified: assume last or first in chain could be end-node
                    if pos == 0 or pos == len(chain) - 1:
                        role_info['is_end_node'] = True
                    
                    break
        
        if role_info['is_end_node']:
            print(f"\n📌 Role: END-OF-CHAIN NODE")
            print(f"   Cluster: {ch_id}")
            print(f"   Position in chain: {role_info['chain_position']}")
        else:
            print(f"\n📌 Role: REGULAR MEMBER NODE")
            print(f"   Cluster: {ch_id}")
            if role_info['chain_position'] is not None:
                print(f"   Position in chain: {role_info['chain_position']}")
    
    return role_info

# ============================================================
# STEP 3: ANALYZE WORKLOAD
# ============================================================

def analyze_workload(fnd_node: str, role_info: Dict, topology: Dict,
                    positions: Dict, gateways: Dict) -> Dict:
    """
    Phân tích gánh nặng của FND node
    """
    print("\n" + "=" * 70)
    print("STEP 3: ANALYZING WORKLOAD")
    print("=" * 70)
    
    workload = {}
    
    if role_info['is_ch']:
        # Đếm số members
        clusters = topology.get('clusters', {})
        members = clusters.get(fnd_node, [])
        workload['num_members'] = len(members)
        
        print(f"\n⚠️  CH Workload:")
        print(f"   Number of member nodes: {workload['num_members']}")
        
        # Khoảng cách đến gateway
        ch_to_gw = topology.get('ch_to_gateway_mapping', {})
        gw_id = ch_to_gw.get(fnd_node)
        
        if gw_id and gw_id in gateways:
            dist = calculate_distance(
                positions[fnd_node]['x'], positions[fnd_node]['y'],
                gateways[gw_id]['x'], gateways[gw_id]['y']
            )
            workload['distance_to_gw'] = dist
            print(f"   Distance to Gateway {gw_id}: {dist:.2f} m")
    
    elif role_info['is_end_node']:
        # Số nodes trong chain
        chains = topology.get('chains', {})
        cluster_id = role_info['cluster_id']
        
        if cluster_id in chains:
            chain = chains[cluster_id]
            workload['chain_length'] = len(chain)
            print(f"\n⚠️  End-Node Workload:")
            print(f"   Chain length: {workload['chain_length']} nodes")
            print(f"   Must aggregate data from entire chain")
        
        # Khoảng cách đến CH
        ch_id = role_info['ch_for_cluster']
        if ch_id and ch_id in positions:
            dist = calculate_distance(
                positions[fnd_node]['x'], positions[fnd_node]['y'],
                positions[ch_id]['x'], positions[ch_id]['y']
            )
            workload['distance_to_ch'] = dist
            print(f"   Distance to CH {ch_id}: {dist:.2f} m")
    
    else:
        # Regular member
        print(f"\n⚠️  Regular Member Workload:")
        print(f"   Transmits only its own data")
        
        # Khoảng cách đến CH hoặc next hop trong chain
        ch_id = role_info['ch_for_cluster']
        if ch_id and ch_id in positions:
            dist = calculate_distance(
                positions[fnd_node]['x'], positions[fnd_node]['y'],
                positions[ch_id]['x'], positions[ch_id]['y']
            )
            workload['distance_to_ch'] = dist
            print(f"   Distance to CH {ch_id}: {dist:.2f} m")
    
    return workload

# ============================================================
# STEP 4: VISUALIZATION
# ============================================================

def visualize_fnd(fnd_node: str, role_info: Dict, topology: Dict,
                 positions: Dict, gateways: Dict, node_energies: Dict):
    """
    Vẽ bản đồ mạng tại thời điểm FND
    """
    print("\n" + "=" * 70)
    print("STEP 4: CREATING VISUALIZATION")
    print("=" * 70)
    
    fig, ax = plt.subplots(figsize=(16, 12))
    
    # Vẽ tất cả nodes với màu theo năng lượng
    for node_id, pos in positions.items():
        energy_pct = (node_energies.get(node_id, 0) / INITIAL_ENERGY) * 100
        
        # Color scheme
        if energy_pct > 70:
            color = 'green'
            alpha = 0.6
        elif energy_pct > 30:
            color = 'yellow'
            alpha = 0.7
        else:
            color = 'red'
            alpha = 0.8
        
        # Size
        if node_id in topology['cluster_heads']:
            size = 300
            marker = '*'
            edgecolor = 'darkblue'
            linewidth = 2
        else:
            size = 150
            marker = 'o'
            edgecolor = 'black'
            linewidth = 1
        
        ax.scatter(pos['x'], pos['y'], c=color, s=size, marker=marker,
                  alpha=alpha, edgecolors=edgecolor, linewidths=linewidth, zorder=2)
    
    # Highlight FND node
    fnd_pos = positions[fnd_node]
    
    # Large red circle
    circle = patches.Circle((fnd_pos['x'], fnd_pos['y']), radius=15,
                           fill=False, edgecolor='red', linewidth=4, zorder=10)
    ax.add_patch(circle)
    
    # Arrow pointing to FND
    ax.annotate('FND!', xy=(fnd_pos['x'], fnd_pos['y']),
               xytext=(fnd_pos['x'] + 30, fnd_pos['y'] + 30),
               fontsize=16, fontweight='bold', color='red',
               bbox=dict(boxstyle='round,pad=0.5', facecolor='yellow', edgecolor='red', linewidth=2),
               arrowprops=dict(arrowstyle='->', color='red', lw=3),
               zorder=11)
    
    # Vẽ connections của FND
    if role_info['is_ch']:
        # CH connections to members
        clusters = topology.get('clusters', {})
        members = clusters.get(fnd_node, [])
        
        for member_id in members:
            if member_id in positions:
                ax.plot([fnd_pos['x'], positions[member_id]['x']],
                       [fnd_pos['y'], positions[member_id]['y']],
                       color='orange', linewidth=2, alpha=0.7, zorder=1)
        
        # CH to gateway
        ch_to_gw = topology.get('ch_to_gateway_mapping', {})
        gw_id = ch_to_gw.get(fnd_node)
        if gw_id and gw_id in gateways:
            ax.plot([fnd_pos['x'], gateways[gw_id]['x']],
                   [fnd_pos['y'], gateways[gw_id]['y']],
                   color='red', linewidth=3, alpha=0.8, linestyle='--', zorder=1)
    
    else:
        # Member to CH
        ch_id = role_info['ch_for_cluster']
        if ch_id and ch_id in positions:
            ax.plot([fnd_pos['x'], positions[ch_id]['x']],
                   [fnd_pos['y'], positions[ch_id]['y']],
                   color='orange', linewidth=2.5, alpha=0.8, zorder=1)
    
    # Vẽ gateways
    for gw_id, gw_pos in gateways.items():
        ax.scatter(gw_pos['x'], gw_pos['y'], c='gold', s=500, marker='s',
                  edgecolors='darkred', linewidths=3, zorder=5)
        ax.text(gw_pos['x'], gw_pos['y'], gw_id, fontsize=12,
               fontweight='bold', ha='center', va='center', zorder=6)
    
    # Labels and title
    ax.set_xlabel('X Coordinate (m)', fontsize=14, fontweight='bold')
    ax.set_ylabel('Y Coordinate (m)', fontsize=14, fontweight='bold')
    ax.set_title(f'FND Analysis: Node {fnd_node} - Network State Before Failure',
                fontsize=16, fontweight='bold', pad=20)
    ax.grid(True, alpha=0.3)
    
    # Legend
    from matplotlib.lines import Line2D
    legend_elements = [
        Line2D([0], [0], marker='o', color='w', markerfacecolor='green',
               markersize=10, label='Node (>70% energy)', alpha=0.6),
        Line2D([0], [0], marker='o', color='w', markerfacecolor='yellow',
               markersize=10, label='Node (30-70% energy)', alpha=0.7),
        Line2D([0], [0], marker='o', color='w', markerfacecolor='red',
               markersize=10, label='Node (<30% energy)', alpha=0.8),
        Line2D([0], [0], marker='*', color='w', markerfacecolor='blue',
               markersize=15, label='Cluster Head', markeredgecolor='darkblue'),
        Line2D([0], [0], marker='s', color='w', markerfacecolor='gold',
               markersize=12, label='Gateway', markeredgecolor='darkred'),
        Line2D([0], [0], marker='o', color='w', markerfacecolor='red',
               markersize=15, label='FND Node', markeredgewidth=3, markeredgecolor='red')
    ]
    ax.legend(handles=legend_elements, loc='upper left', fontsize=11, framealpha=0.95)
    
    plt.tight_layout()
    plt.savefig(OUTPUT_MAP, dpi=300, bbox_inches='tight')
    
    print(f"\n✓ Visualization saved: {OUTPUT_MAP}")

# ============================================================
# STEP 5: CONCLUSION
# ============================================================

def generate_conclusion(fnd_node: str, role_info: Dict, workload: Dict):
    """
    Đưa ra kết luận tự động về nguyên nhân
    """
    print("\n" + "=" * 70)
    print("STEP 5: AUTOMATED CONCLUSION")
    print("=" * 70)
    
    print(f"\n🔍 ROOT CAUSE ANALYSIS:")
    print(f"   FND Node: {fnd_node}")
    
    # Phân tích nguyên nhân
    causes = []
    
    if role_info['is_ch']:
        print(f"   Role: Cluster Head")
        
        num_members = workload.get('num_members', 0)
        if num_members > 12:
            causes.append(f"Very high member count ({num_members} nodes) causes excessive RX energy")
        elif num_members > 8:
            causes.append(f"High member count ({num_members} nodes)")
        
        dist_to_gw = workload.get('distance_to_gw', 0)
        if dist_to_gw > 300:
            causes.append(f"Extremely long distance to gateway ({dist_to_gw:.1f}m) causes high TX energy (d^2 factor)")
        elif dist_to_gw > 200:
            causes.append(f"Long distance to gateway ({dist_to_gw:.1f}m)")
    
    elif role_info['is_end_node']:
        print(f"   Role: End-of-Chain Node")
        
        chain_len = workload.get('chain_length', 0)
        if chain_len > 15:
            causes.append(f"Very long chain ({chain_len} nodes) causes excessive RX from chain aggregation")
        elif chain_len > 10:
            causes.append(f"Long chain ({chain_len} nodes)")
        
        dist_to_ch = workload.get('distance_to_ch', 0)
        if dist_to_ch > 150:
            causes.append(f"Long distance to CH ({dist_to_ch:.1f}m) for final transmission")
    
    else:
        print(f"   Role: Regular Member Node")
        dist_to_ch = workload.get('distance_to_ch', 0)
        if dist_to_ch > 200:
            causes.append(f"Extremely long distance to CH/next-hop ({dist_to_ch:.1f}m)")
    
    # In kết luận
    print(f"\n💡 CONCLUSION:")
    if causes:
        print(f"   Primary causes of early death:")
        for i, cause in enumerate(causes, 1):
            print(f"   {i}. {cause}")
    else:
        print(f"   Node workload appears normal. May need deeper analysis of traffic patterns.")
    
    print(f"\n📝 RECOMMENDATION:")
    if role_info['is_ch'] and workload.get('num_members', 0) > 10:
        print(f"   → Consider increasing number of clusters to reduce CH workload")
    elif role_info['is_ch'] and workload.get('distance_to_gw', 0) > 250:
        print(f"   → Consider adding more gateways or repositioning existing ones")
    elif role_info['is_end_node'] and workload.get('chain_length', 0) > 12:
        print(f"   → Consider shorter chains or direct transmission from members to CH")
    else:
        print(f"   → Review cluster formation and chain building algorithms")
    
    print("\n" + "=" * 70)

# ============================================================
# MAIN
# ============================================================

def analyze_fnd():
    print("\n" + "=" * 80)
    print(" " * 20 + "FND ANALYSIS TOOL")
    print("=" * 80)
    
    # Load data
    print("\nLoading configuration files...")
    
    if not os.path.exists(NODE_STATUS_FILE):
        print(f"ERROR: {NODE_STATUS_FILE} not found!")
        print("Please run wsn_sim.py first")
        return
    
    if not os.path.exists(TOPOLOGY_FILE):
        print(f"ERROR: {TOPOLOGY_FILE} not found!")
        print("Please run optimize_ga.py first")
        return
    
    positions = load_positions(POSITIONS_FILE)
    gateways = load_gateways(GATEWAYS_FILE)
    
    with open(TOPOLOGY_FILE, 'r', encoding='utf-8') as f:
        topology = json.load(f)
    
    # Load node energies
    node_energies = {}
    with open(NODE_STATUS_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            node_energies[row['node_id']] = float(row['remaining_energy'])
    
    print("✓ All files loaded successfully\n")
    
    # Analysis steps
    fnd_node, fnd_energy = find_fnd(NODE_STATUS_FILE)
    
    role_info = analyze_role(fnd_node, topology)
    
    workload = analyze_workload(fnd_node, role_info, topology, positions, gateways)
    
    visualize_fnd(fnd_node, role_info, topology, positions, gateways, node_energies)
    
    generate_conclusion(fnd_node, role_info, workload)
    
    print("\n" + "=" * 80)
    print("ANALYSIS COMPLETED!")
    print("=" * 80)

if __name__ == "__main__":
    try:
        analyze_fnd()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
