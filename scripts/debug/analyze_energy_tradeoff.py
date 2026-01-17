#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Energy Trade-off Analysis Tool
So sánh chi phí năng lượng giữa Chain-based Routing vs Direct Transmission
"""

import csv
import json
import os
import math

# ============================================================
# CẤU HÌNH
# ============================================================
POSITIONS_FILE = os.path.join("..", "data", "network", "parking_positions.csv")
TOPOLOGY_FILE = os.path.join("..", "data", "simulation", "ga_cluster_topology.json")
NODE_STATUS_FILE = os.path.join("..", "results", "node_status_log.csv")

# Energy model parameters
E_ELEC = 50e-9      # J/bit
E_AMP = 100e-12     # J/bit/m²
PACKET_SIZE = 4000  # bits

# ============================================================
# UTILITY FUNCTIONS
# ============================================================

def calculate_distance(x1, y1, x2, y2):
    return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)

def calculate_tx_energy(distance):
    """TX energy using First Order Radio Model"""
    return E_ELEC * PACKET_SIZE + E_AMP * PACKET_SIZE * (distance ** 2)

def calculate_rx_energy():
    """RX energy"""
    return E_ELEC * PACKET_SIZE

def load_positions():
    """Load node positions"""
    positions = {}
    with open(POSITIONS_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            positions[row['parking_id']] = {
                'x': float(row['x']),
                'y': float(row['y'])
            }
    return positions

def find_fnd_node():
    """Find first node dead"""
    nodes = []
    with open(NODE_STATUS_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            nodes.append((row['node_id'], float(row['remaining_energy'])))
    
    fnd_node, _ = min(nodes, key=lambda x: x[1])
    return fnd_node

# ============================================================
# CHAIN ANALYSIS
# ============================================================

def analyze_chain_position(fnd_node, topology, positions):
    """
    Phân tích vị trí của FND node trong chain
    Return: dict với thông tin chain
    """
    print("=" * 70)
    print("ANALYZING CHAIN STRUCTURE")
    print("=" * 70)
    
    # Find CH for this node
    node_to_ch = topology.get('node_to_ch_mapping', {})
    ch_id = node_to_ch.get(fnd_node)
    
    if not ch_id:
        print(f"\n❌ ERROR: {fnd_node} is a CH, not a member node!")
        return None
    
    print(f"\nNode: {fnd_node}")
    print(f"Cluster Head: {ch_id}")
    
    # Get cluster members
    clusters = topology.get('clusters', {})
    members = clusters.get(ch_id, [])
    
    print(f"Cluster size: {len(members)} members")
    
    # Check if chains exist in topology
    chains = topology.get('chains', {})
    
    if not chains or ch_id not in chains:
        print(f"\n⚠️  WARNING: No chain information in topology!")
        print(f"Using simplified analysis (assuming chain exists)")
        
        # Create a simple chain order (by distance to CH)
        ch_pos = positions[ch_id]
        member_distances = []
        
        for member_id in members:
            if member_id in positions:
                dist = calculate_distance(
                    positions[member_id]['x'], positions[member_id]['y'],
                    ch_pos['x'], ch_pos['y']
                )
                member_distances.append((member_id, dist))
        
        # Sort by distance (closest to CH is likely end-node)
        member_distances.sort(key=lambda x: x[1])
        chain = [m[0] for m in member_distances]
        
        print(f"Estimated chain order (by distance to CH): {len(chain)} nodes")
    else:
        chain = chains[ch_id]
        print(f"Chain from topology: {len(chain)} nodes")
    
    # Find position of FND node in chain
    if fnd_node not in chain:
        print(f"\n❌ ERROR: {fnd_node} not found in chain!")
        return None
    
    fnd_position = chain.index(fnd_node)
    
    print(f"\nChain Analysis:")
    print(f"  Position in chain: {fnd_position + 1}/{len(chain)}")
    print(f"  Nodes before (must relay): {fnd_position}")
    print(f"  Nodes after: {len(chain) - fnd_position - 1}")
    
    # Determine relay burden
    # Nodes BEFORE fnd_node in chain will send data THROUGH fnd_node
    nodes_relaying_through = []
    
    # Find end-node (closest to CH)
    end_node_id = None
    min_dist_to_ch = float('inf')
    
    for node_id in chain:
        if node_id in positions:
            dist = calculate_distance(
                positions[node_id]['x'], positions[node_id]['y'],
                positions[ch_id]['x'], positions[ch_id]['y']
            )
            if dist < min_dist_to_ch:
                min_dist_to_ch = dist
                end_node_id = node_id
    
    print(f"  End-node (closest to CH): {end_node_id}")
    
    # Determine data flow direction
    end_position = chain.index(end_node_id) if end_node_id in chain else -1
    
    if fnd_position < end_position:
        # Data flows forward (fnd -> ... -> end)
        nodes_relaying_through = chain[:fnd_position]
        next_hop = chain[fnd_position + 1] if fnd_position + 1 < len(chain) else None
    else:
        # Data flows backward (fnd -> ... -> end)
        nodes_relaying_through = chain[fnd_position + 1:]
        next_hop = chain[fnd_position - 1] if fnd_position > 0 else None
    
    print(f"  Relay burden: Must aggregate data from {len(nodes_relaying_through)} nodes")
    print(f"  Next hop: {next_hop}")
    
    # Calculate distances
    next_hop_dist = None
    if next_hop and next_hop in positions:
        next_hop_dist = calculate_distance(
            positions[fnd_node]['x'], positions[fnd_node]['y'],
            positions[next_hop]['x'], positions[next_hop]['y']
        )
        print(f"  Distance to next hop: {next_hop_dist:.2f} m")
    
    dist_to_ch = calculate_distance(
        positions[fnd_node]['x'], positions[fnd_node]['y'],
        positions[ch_id]['x'], positions[ch_id]['y']
    )
    print(f"  Distance to CH (direct): {dist_to_ch:.2f} m")
    
    return {
        'ch_id': ch_id,
        'chain': chain,
        'position': fnd_position,
        'relay_count': len(nodes_relaying_through),
        'next_hop': next_hop,
        'next_hop_dist': next_hop_dist,
        'dist_to_ch': dist_to_ch
    }

# ============================================================
# COST CALCULATION
# ============================================================

def calculate_costs(fnd_node, chain_info):
    """
    Tính toán chi phí năng lượng cho cả 2 phương án
    """
    print("\n" + "=" * 70)
    print("ENERGY COST CALCULATION")
    print("=" * 70)
    
    # ========================================================
    # COST A: CHAIN-BASED ROUTING
    # ========================================================
    
    print("\n[COST A] Chain-based Routing:")
    print("-" * 70)
    
    relay_count = chain_info['relay_count']
    next_hop_dist = chain_info['next_hop_dist']
    
    # RX cost: Nhận dữ liệu từ N nodes phía trước
    rx_cost = relay_count * calculate_rx_energy()
    
    print(f"  1. RX from {relay_count} previous nodes:")
    print(f"     Energy = {relay_count} × E_rx")
    print(f"     Energy = {relay_count} × {calculate_rx_energy():.2e} J")
    print(f"     Energy = {rx_cost:.2e} J")
    
    # TX cost: Gửi gói tổng hợp đến next hop
    if next_hop_dist:
        tx_cost = calculate_tx_energy(next_hop_dist)
        print(f"\n  2. TX aggregated data to next hop ({next_hop_dist:.2f}m):")
        print(f"     Energy = E_elec×k + E_amp×k×d²")
        print(f"     Energy = {E_ELEC:.2e}×{PACKET_SIZE} + {E_AMP:.2e}×{PACKET_SIZE}×{next_hop_dist:.2f}²")
        print(f"     Energy = {tx_cost:.2e} J")
    else:
        tx_cost = 0
        print(f"\n  2. No next hop (end of chain)")
    
    cost_a = rx_cost + tx_cost
    
    print(f"\n  TOTAL COST A = {cost_a:.2e} J")
    print(f"                = {cost_a * 1e6:.4f} µJ")
    
    # ========================================================
    # COST B: DIRECT TRANSMISSION
    # ========================================================
    
    print("\n[COST B] Direct Transmission to CH:")
    print("-" * 70)
    
    dist_to_ch = chain_info['dist_to_ch']
    
    # Only TX cost (no relay burden)
    cost_b = calculate_tx_energy(dist_to_ch)
    
    print(f"  TX directly to CH ({dist_to_ch:.2f}m):")
    print(f"  Energy = E_elec×k + E_amp×k×d²")
    print(f"  Energy = {E_ELEC:.2e}×{PACKET_SIZE} + {E_AMP:.2e}×{PACKET_SIZE}×{dist_to_ch:.2f}²")
    print(f"  Energy = {cost_b:.2e} J")
    print(f"           = {cost_b * 1e6:.4f} µJ")
    
    # ========================================================
    # COMPARISON
    # ========================================================
    
    print("\n" + "=" * 70)
    print("COST COMPARISON")
    print("=" * 70)
    
    print(f"\nCost A (Chain-based):  {cost_a:.2e} J = {cost_a * 1e6:.4f} µJ")
    print(f"Cost B (Direct):       {cost_b:.2e} J = {cost_b * 1e6:.4f} µJ")
    
    diff = cost_a - cost_b
    ratio = cost_a / cost_b if cost_b > 0 else float('inf')
    
    print(f"\nDifference: {diff:.2e} J ({diff * 1e6:+.4f} µJ)")
    print(f"Ratio: Cost A / Cost B = {ratio:.2f}x")
    
    return cost_a, cost_b, ratio

# ============================================================
# CONCLUSION
# ============================================================

def generate_conclusion(fnd_node, cost_a, cost_b, ratio, chain_info):
    """
    Đưa ra kết luận dựa trên phân tích
    """
    print("\n" + "=" * 70)
    print("CONCLUSION & RECOMMENDATIONS")
    print("=" * 70)
    
    print(f"\nNode: {fnd_node}")
    print(f"Relay burden: {chain_info['relay_count']} nodes")
    
    if ratio > 1.5:
        print(f"\n❌ CHAIN-BASED ROUTING IS HARMFUL!")
        print(f"   Chain cost is {ratio:.1f}x higher than direct transmission")
        print(f"   Overhead: {(cost_a - cost_b) * 1e6:+.2f} µJ per event")
        
        print(f"\n💡 ROOT CAUSE:")
        print(f"   Excessive relay burden ({chain_info['relay_count']} nodes)")
        print(f"   RX energy dominates: {chain_info['relay_count']} × {calculate_rx_energy() * 1e6:.4f} µJ")
        
        print(f"\n📝 RECOMMENDATIONS:")
        print(f"   1. LIMIT CHAIN LENGTH to max 5-7 nodes")
        print(f"   2. Use DIRECT TRANSMISSION for nodes with high relay burden")
        print(f"   3. Consider HYBRID approach:")
        print(f"      - Nodes with relay_count > 5: Direct to CH")
        print(f"      - Others: Chain-based")
        print(f"   4. Or RETURN TO PURE CLUSTERING (no chains)")
    
    elif ratio > 1.1:
        print(f"\n⚠️  CHAIN-BASED ROUTING HAS OVERHEAD")
        print(f"   Chain cost is {ratio:.1f}x higher than direct")
        print(f"   Marginal overhead: {(cost_a - cost_b) * 1e6:+.2f} µJ per event")
        
        print(f"\n💡 ANALYSIS:")
        print(f"   Relay burden ({chain_info['relay_count']} nodes) adds moderate cost")
        print(f"   Trade-off depends on traffic patterns")
        
        print(f"\n📝 RECOMMENDATIONS:")
        print(f"   1. Monitor chain lengths - keep under 10 nodes")
        print(f"   2. Acceptable if traffic is sparse")
        print(f"   3. Consider direct transmission if events are frequent")
    
    else:
        print(f"\n✓ CHAIN-BASED ROUTING IS BENEFICIAL")
        print(f"   Chain cost is comparable or lower ({ratio:.2f}x)")
        
        if cost_a < cost_b:
            print(f"   Savings: {(cost_b - cost_a) * 1e6:.2f} µJ per event")
        
        print(f"\n💡 ANALYSIS:")
        print(f"   Short hops in chain offset the RX overhead")
        print(f"   Node position benefits from chain aggregation")
        
        print(f"\n💡 ALTERNATIVE EXPLANATION:")
        print(f"   If {fnd_node} still died first, the cause is likely:")
        print(f"   1. HIGH EVENT FREQUENCY (check parking_states.csv)")
        print(f"   2. REPEATED CH SELECTION (check round_roles.csv)")
        print(f"   3. POOR TOPOLOGY POSITION")
        print(f"   → Run analyze_workload_history.py for deeper analysis")
    
    print("\n" + "=" * 70)

# ============================================================
# MAIN
# ============================================================

def analyze_energy_tradeoff():
    print("\n" + "=" * 80)
    print(" " * 20 + "ENERGY TRADE-OFF ANALYSIS")
    print("=" * 80)
    
    # Load data
    print("\nLoading configuration...")
    
    if not os.path.exists(TOPOLOGY_FILE):
        print(f"ERROR: {TOPOLOGY_FILE} not found!")
        return
    
    positions = load_positions()
    
    with open(TOPOLOGY_FILE, 'r', encoding='utf-8') as f:
        topology = json.load(f)
    
    # Find FND node
    fnd_node = find_fnd_node()
    print(f"FND Node: {fnd_node}\n")
    
    # Analyze chain structure
    chain_info = analyze_chain_position(fnd_node, topology, positions)
    
    if not chain_info:
        print("\nCannot proceed with analysis - missing chain information")
        return
    
    # Calculate costs
    cost_a, cost_b, ratio = calculate_costs(fnd_node, chain_info)
    
    # Generate conclusion
    generate_conclusion(fnd_node, cost_a, cost_b, ratio, chain_info)
    
    print("\n" + "=" * 80)
    print("ANALYSIS COMPLETED!")
    print("=" * 80)

if __name__ == "__main__":
    try:
        analyze_energy_tradeoff()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
