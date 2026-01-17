# -*- coding: utf-8 -*-
"""
TDMA Scheduler
Assigns time slots to nodes based on depth in topology tree
"""

from typing import Dict, List
from collections import defaultdict
from ..models import Node

# Debug mode
DEBUG_MODE = True


def assign_tdma_slots(cluster_members: List[str], ch_id: str,
                     topology: Dict, sensors: Dict[str, Node]) -> Dict:
    """
    Assign TDMA time slots to cluster members
    
    Leaf nodes (no children) transmit first, parent nodes transmit later
    This ensures parents receive data from children before transmitting
    
    Args:
        cluster_members: List of member node IDs in cluster
        ch_id: Cluster head ID
        topology: Cluster topology with parent_map
        sensors: Dictionary of sensor nodes
    
    Returns:
        slot_assignment: Dict mapping node_id -> slot_number
    """
    slot_assignment = {}
    current_slot = 0
    
    # Group nodes by depth (distance from CH in hops)
    nodes_by_depth = defaultdict(list)
    
    for member_id in cluster_members:
        if member_id in sensors:
            depth = sensors[member_id].depth
            nodes_by_depth[depth].append(member_id)
    
    # Assign slots from deepest (leaves) to shallowest (near CH)
    max_depth = max(nodes_by_depth.keys()) if nodes_by_depth else 0
    
    # DEBUG LOG: TDMA Order
    if DEBUG_MODE:
        print(f"\n    [TDMA DEBUG] Cluster {ch_id} - Slot Assignment Order:")
    
    for depth in range(max_depth, 0, -1):
        for node_id in nodes_by_depth[depth]:
            slot_assignment[node_id] = current_slot
            sensors[node_id].time_slot = current_slot
            if DEBUG_MODE:
                print(f"      Slot {current_slot}: {node_id} (depth={depth}, parent={sensors[node_id].parent})")
            current_slot += 1
    
    # CH doesn't need slot (only receives and forwards to GW)
    if DEBUG_MODE:
        print(f"      CH {ch_id} transmits last (after all members)")
    
    return slot_assignment
