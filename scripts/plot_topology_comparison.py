#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Topology Visualization - Compare 3 Protocols
Vẽ topology mạng của 3 giao thức: Direct, LEACH, Proposed
"""

import os
import sys
import csv
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import math

# Add scripts directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from benchmark_core import (
    Node, Gateway, Network,
    DirectProtocol, LEACHProtocol, ProposedProtocol,
    INITIAL_ENERGY
)

# Fix encoding for Windows console
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# ============================================================
# CONFIGURATION
# ============================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, '..'))
DATA_DIR = os.path.join(PROJECT_ROOT, 'data')
NETWORK_DIR = os.path.join(DATA_DIR, 'network')
RESULTS_DIR = os.path.join(PROJECT_ROOT, 'results')

SENSORS_FILE = os.path.join(NETWORK_DIR, 'parking_positions.csv')
GATEWAYS_FILE = os.path.join(NETWORK_DIR, 'gateways.csv')
OUTPUT_FILE = os.path.join(RESULTS_DIR, 'Topology_Comparison.png')

# Style
plt.style.use('seaborn-v0_8-whitegrid')


# ============================================================
# DATA LOADING
# ============================================================

def load_sensors(filepath: str) -> dict:
    """Load sensor nodes from CSV"""
    sensors = {}
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            node = Node(
                node_id=row['parking_id'],
                x=float(row['x']),
                y=float(row['y']),
                energy=INITIAL_ENERGY
            )
            sensors[node.id] = node
    return sensors


def load_gateways(filepath: str) -> dict:
    """Load gateway nodes from CSV"""
    gateways = {}
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            gw = Gateway(
                gw_id=row['gateway_id'],
                x=float(row['x']),
                y=float(row['y'])
            )
            gateways[gw.id] = gw
    return gateways


def calculate_distance(x1, y1, x2, y2):
    """Calculate Euclidean distance"""
    return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)


# ============================================================
# TOPOLOGY EXTRACTION
# ============================================================

def extract_direct_topology(network: Network):
    """Extract topology for Direct protocol"""
    topology = {
        'nodes': [],
        'gateways': [],
        'connections': []  # (node_id, gateway_id)
    }
    
    # Get all nodes
    for node_id, node in network.nodes.items():
        if node.is_alive:
            topology['nodes'].append({
                'id': node_id,
                'x': node.x,
                'y': node.y,
                'role': 'regular'
            })
            
            # Find nearest gateway
            nearest_gw = network.find_nearest_gateway(node)
            if nearest_gw:
                topology['connections'].append((node_id, nearest_gw.id))
    
    # Get gateways
    for gw_id, gw in network.gateways.items():
        topology['gateways'].append({
            'id': gw_id,
            'x': gw.x,
            'y': gw.y
        })
    
    return topology


def extract_leach_topology(network: Network):
    """Extract topology for LEACH protocol"""
    topology = {
        'nodes': [],
        'cluster_heads': [],
        'gateways': [],
        'connections': []  # (node_id, target_id, type: 'to_ch' or 'ch_to_gw')
    }
    
    # Get cluster heads
    chs = []
    for node_id, node in network.nodes.items():
        if node.is_alive:
            if node.role.value == 'cluster_head':
                chs.append(node_id)
                topology['cluster_heads'].append({
                    'id': node_id,
                    'x': node.x,
                    'y': node.y
                })
            else:
                topology['nodes'].append({
                    'id': node_id,
                    'x': node.x,
                    'y': node.y,
                    'role': 'regular',
                    'cluster_id': node.cluster_id
                })
    
    # Build connections
    for node_id, node in network.nodes.items():
        if not node.is_alive:
            continue
            
        if node.role.value == 'cluster_head':
            # CH to Gateway
            nearest_gw = network.find_nearest_gateway(node)
            if nearest_gw:
                topology['connections'].append((node_id, nearest_gw.id, 'ch_to_gw'))
        else:
            # Regular node to CH
            if node.cluster_id and node.cluster_id in network.nodes:
                topology['connections'].append((node_id, node.cluster_id, 'to_ch'))
    
    # Get gateways
    for gw_id, gw in network.gateways.items():
        topology['gateways'].append({
            'id': gw_id,
            'x': gw.x,
            'y': gw.y
        })
    
    return topology


def extract_proposed_topology(network: Network):
    """Extract topology for Proposed protocol"""
    topology = {
        'nodes': [],
        'cluster_heads': [],
        'gateways': [],
        'connections': []  # (node_id, target_id, type: 'to_ch', 'to_parent', 'ch_to_gw')
    }
    
    # Get cluster heads
    chs = []
    for node_id, node in network.nodes.items():
        if node.is_alive:
            if node.role.value == 'cluster_head':
                chs.append(node_id)
                topology['cluster_heads'].append({
                    'id': node_id,
                    'x': node.x,
                    'y': node.y
                })
            else:
                topology['nodes'].append({
                    'id': node_id,
                    'x': node.x,
                    'y': node.y,
                    'role': 'regular',
                    'cluster_id': node.cluster_id,
                    'parent': node.parent.id if node.parent else None
                })
    
    # Build connections
    for node_id, node in network.nodes.items():
        if not node.is_alive:
            continue
            
        if node.role.value == 'cluster_head':
            # CH to Gateway
            nearest_gw = network.find_nearest_gateway(node)
            if nearest_gw:
                topology['connections'].append((node_id, nearest_gw.id, 'ch_to_gw'))
        else:
            # Regular node: check if direct to CH or via parent
            if node.cluster_id and node.cluster_id in network.nodes:
                if node.parent and node.parent.id != node.cluster_id:
                    # Chain routing: node -> parent
                    topology['connections'].append((node_id, node.parent.id, 'to_parent'))
                else:
                    # Direct to CH (Star)
                    topology['connections'].append((node_id, node.cluster_id, 'to_ch'))
    
    # Get gateways
    for gw_id, gw in network.gateways.items():
        topology['gateways'].append({
            'id': gw_id,
            'x': gw.x,
            'y': gw.y
        })
    
    return topology


# ============================================================
# PLOTTING
# ============================================================

def plot_topology(ax, topology, protocol_name, color_scheme):
    """Plot topology on given axes"""
    
    # Plot regular nodes
    if 'nodes' in topology and len(topology['nodes']) > 0:
        node_x = [n['x'] for n in topology['nodes']]
        node_y = [n['y'] for n in topology['nodes']]
        ax.scatter(node_x, node_y, 
                  c=color_scheme['node_color'], 
                  s=30, alpha=0.6, 
                  edgecolors=color_scheme['node_edge'], 
                  linewidths=0.5,
                  label='Sensor Nodes', zorder=2)
    
    # Plot cluster heads (nhỏ lại 30%: 200 -> 60)
    if 'cluster_heads' in topology and len(topology['cluster_heads']) > 0:
        ch_x = [ch['x'] for ch in topology['cluster_heads']]
        ch_y = [ch['y'] for ch in topology['cluster_heads']]
        ax.scatter(ch_x, ch_y,
                  marker='*', s=60, c=color_scheme['ch_color'],
                  edgecolors=color_scheme['ch_edge'], linewidths=1.0,
                  label='Cluster Heads', zorder=4)
    
    # Plot connections
    if 'connections' in topology:
        for conn in topology['connections']:
            if len(conn) == 2:
                # Direct: (node_id, gateway_id)
                node_id, gw_id = conn
                node = next((n for n in topology['nodes'] if n['id'] == node_id), None)
                gw = next((g for g in topology['gateways'] if g['id'] == gw_id), None)
                
                if node and gw:
                    ax.plot([node['x'], gw['x']], [node['y'], gw['y']],
                           color=color_scheme['connection_color'],
                           linewidth=1, alpha=0.4, linestyle='-', zorder=1)
            
            elif len(conn) == 3:
                # LEACH/Proposed: (node_id, target_id, type)
                node_id, target_id, conn_type = conn
                
                # Find source node
                source = None
                if 'nodes' in topology:
                    source = next((n for n in topology['nodes'] if n['id'] == node_id), None)
                if not source and 'cluster_heads' in topology:
                    source = next((ch for ch in topology['cluster_heads'] if ch['id'] == node_id), None)
                
                # Find target
                target = None
                if conn_type == 'ch_to_gw':
                    target = next((g for g in topology['gateways'] if g['id'] == target_id), None)
                elif conn_type in ['to_ch', 'to_parent']:
                    if 'cluster_heads' in topology:
                        target = next((ch for ch in topology['cluster_heads'] if ch['id'] == target_id), None)
                    if not target and 'nodes' in topology:
                        target = next((n for n in topology['nodes'] if n['id'] == target_id), None)
                
                if source and target:
                    if conn_type == 'ch_to_gw':
                        # CH to Gateway: dashed line
                        ax.plot([source['x'], target['x']], [source['y'], target['y']],
                               color=color_scheme['ch_connection_color'],
                               linewidth=2, alpha=0.6, linestyle='--', zorder=1)
                    else:
                        # Node to CH/Parent: solid line
                        ax.plot([source['x'], target['x']], [source['y'], target['y']],
                               color=color_scheme['connection_color'],
                               linewidth=1, alpha=0.3, linestyle='-', zorder=1)
    
    # Plot gateways (nhỏ lại 50%: 300 -> 150)
    if 'gateways' in topology:
        gw_x = [gw['x'] for gw in topology['gateways']]
        gw_y = [gw['y'] for gw in topology['gateways']]
        ax.scatter(gw_x, gw_y,
                  marker='s', s=150, c=color_scheme['gw_color'],
                  edgecolors=color_scheme['gw_edge'], linewidths=1.5,
                  label='Gateway', zorder=5)
    
    # Styling
    ax.set_xlabel('X Coordinate (m)', fontsize=11, fontweight='bold')
    ax.set_ylabel('Y Coordinate (m)', fontsize=11, fontweight='bold')
    ax.set_title(f'{protocol_name} Protocol Topology', fontsize=13, fontweight='bold', pad=10)
    ax.legend(loc='upper left', fontsize=9, framealpha=0.9)
    ax.grid(True, alpha=0.3, linestyle='--')
    ax.set_aspect('equal', adjustable='box')


# ============================================================
# MAIN
# ============================================================

def main():
    """Main function"""
    print("="*80)
    print("TOPOLOGY VISUALIZATION - 3 PROTOCOLS COMPARISON")
    print("="*80)
    
    # Load data
    print("\n[1] Loading network data...")
    sensors = load_sensors(SENSORS_FILE)
    gateways = load_gateways(GATEWAYS_FILE)
    print(f"  Loaded {len(sensors)} sensors")
    print(f"  Loaded {len(gateways)} gateways")
    
    # Create networks
    print("\n[2] Creating networks and running setup phase...")
    network_direct = Network(sensors.copy(), gateways, random_seed=42)
    network_leach = Network(sensors.copy(), gateways, random_seed=42)
    network_proposed = Network(sensors.copy(), gateways, random_seed=42)
    
    # Run setup phase for each protocol
    print("  Running Direct protocol setup...")
    DirectProtocol.setup_phase(network_direct)  # No setup for Direct
    
    print("  Running LEACH protocol setup...")
    LEACHProtocol.setup_phase(network_leach)
    
    print("  Running Proposed protocol setup...")
    ProposedProtocol.setup_phase(network_proposed)
    
    # Extract topologies
    print("\n[3] Extracting topologies...")
    topology_direct = extract_direct_topology(network_direct)
    topology_leach = extract_leach_topology(network_leach)
    topology_proposed = extract_proposed_topology(network_proposed)
    
    print(f"  Direct: {len(topology_direct['nodes'])} nodes, {len(topology_direct['connections'])} connections")
    print(f"  LEACH: {len(topology_leach['nodes'])} nodes, {len(topology_leach['cluster_heads'])} CHs, {len(topology_leach['connections'])} connections")
    print(f"  Proposed: {len(topology_proposed['nodes'])} nodes, {len(topology_proposed['cluster_heads'])} CHs, {len(topology_proposed['connections'])} connections")
    
    # Color schemes
    color_schemes = {
        'Direct': {
            'node_color': '#E74C3C',  # Red
            'node_edge': '#C0392B',
            'gw_color': '#F39C12',
            'gw_edge': '#E67E22',
            'connection_color': '#E74C3C',
            'ch_color': None,
            'ch_edge': None,
            'ch_connection_color': None
        },
        'LEACH': {
            'node_color': '#3498DB',  # Blue
            'node_edge': '#2980B9',
            'gw_color': '#F39C12',
            'gw_edge': '#E67E22',
            'connection_color': '#3498DB',
            'ch_color': '#E74C3C',
            'ch_edge': '#C0392B',
            'ch_connection_color': '#E67E22'
        },
        'Proposed': {
            'node_color': '#2ECC71',  # Green
            'node_edge': '#27AE60',
            'gw_color': '#F39C12',
            'gw_edge': '#E67E22',
            'connection_color': '#2ECC71',
            'ch_color': '#E74C3C',
            'ch_edge': '#C0392B',
            'ch_connection_color': '#E67E22'
        }
    }
    
    # Create figure with 3 subplots
    print("\n[4] Creating visualization...")
    fig, axes = plt.subplots(1, 3, figsize=(20, 7))
    
    # Plot each topology
    plot_topology(axes[0], topology_direct, 'Direct', color_schemes['Direct'])
    plot_topology(axes[1], topology_leach, 'LEACH', color_schemes['LEACH'])
    plot_topology(axes[2], topology_proposed, 'G-Chain', color_schemes['Proposed'])
    
    # Overall title
    fig.suptitle('WSN Network Topology Comparison', fontsize=16, fontweight='bold', y=1.02)
    
    plt.tight_layout()
    
    # Save
    print(f"\n[5] Saving visualization...")
    os.makedirs(RESULTS_DIR, exist_ok=True)
    plt.savefig(OUTPUT_FILE, dpi=300, bbox_inches='tight')
    print(f"  [OK] Saved: {OUTPUT_FILE}")
    
    print("\n" + "="*80)
    print("TOPOLOGY VISUALIZATION COMPLETED!")
    print("="*80)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
