# -*- coding: utf-8 -*-
"""
Adaptive Topology Builder
Constructs energy-efficient routing tree using marginal cost analysis
"""

from typing import Dict, List
from collections import defaultdict
from ..models import Node
from ..energy import calculate_tx_energy, calculate_distance
from .marginal_cost import calculate_marginal_cost


def build_adaptive_topology(cluster_members: List[str], ch_id: str, 
                           sensors: Dict[str, Node]) -> Dict:
    """
    Build adaptive topology using Energy-Impact Aware Chaining with Marginal Cost
    
    Each node selects parent based on:
    Total_Cost = Cost_Send(A→B) + Cost_Receive_Impact(B)
    
    Where:
    - Cost_Send = E_TX(distance)
    - Cost_Receive_Impact = (Marginal_RX / B.energy) × PENALTY_WEIGHT
    
    Compares with Cost_Direct(A→CH) and chooses minimum
    
    Args:
        cluster_members: List of member node IDs
        ch_id: Cluster head ID
        sensors: Dictionary of sensor nodes
    
    Returns:
        topology: Dict with 'ch', 'parent_map', 'children_map'
    """
    ch_node = sensors[ch_id]
    ch_node.parent = None
    ch_node.children = []
    ch_node.depth = 0
    
    # Topology structure
    topology = {
        'ch': ch_id,
        'parent_map': {},
        'children_map': defaultdict(list)
    }
    
    # Sort members by distance to CH (process closer nodes first)
    member_distances = []
    for member_id in cluster_members:
        if member_id in sensors:
            dist = calculate_distance(
                sensors[member_id].x, sensors[member_id].y,
                ch_node.x, ch_node.y
            )
            member_distances.append((member_id, dist))
    
    member_distances.sort(key=lambda x: x[1])
    
    # Build tree using Marginal Cost algorithm
    for member_id, dist_to_ch in member_distances:
        member_node = sensors[member_id]
        
        # Option 1: Direct to CH
        cost_direct = calculate_tx_energy(dist_to_ch)
        
        # Option 2: Via neighbors (already in tree)
        best_neighbor = None
        min_neighbor_cost = float('inf')
        
        for other_id, other_dist_to_ch in member_distances:
            if other_id == member_id:
                break  # Only consider nodes processed before
            
            if other_id not in topology['parent_map'] and other_id != ch_id:
                continue
            
            other_node = sensors[other_id]
            
            if not other_node.is_alive or other_node.energy <= 0:
                continue
            
            # Calculate marginal cost
            dist_ab = calculate_distance(member_node.x, member_node.y, other_node.x, other_node.y)
            total_cost, _, _ = calculate_marginal_cost(dist_ab, other_node.energy)
            
            if total_cost < min_neighbor_cost:
                min_neighbor_cost = total_cost
                best_neighbor = other_id
        
        # Decision: Direct or via neighbor?
        if best_neighbor and min_neighbor_cost < cost_direct:
            # Via neighbor is better
            best_parent = best_neighbor
        else:
            # Direct to CH is better (or only option)
            best_parent = ch_id
        
        # Assign parent
        member_node.parent = best_parent
        topology['parent_map'][member_id] = best_parent
        topology['children_map'][best_parent].append(member_id)
        sensors[best_parent].children.append(member_id)
    
    # Calculate depth for each node (BFS from CH)
    _calculate_depths(ch_id, sensors, topology)
    
    return topology


def _calculate_depths(ch_id: str, sensors: Dict[str, Node], topology: Dict):
    """
    Calculate depth of each node in tree using BFS
    
    Args:
        ch_id: Cluster head ID
        sensors: Dictionary of sensor nodes
        topology: Topology structure
    """
    from collections import deque
    
    queue = deque([(ch_id, 0)])
    visited = {ch_id}
    
    while queue:
        node_id, depth = queue.popleft()
        sensors[node_id].depth = depth
        
        # Add children to queue
        for child_id in topology['children_map'].get(node_id, []):
            if child_id not in visited:
                visited.add(child_id)
                queue.append((child_id, depth + 1))
