# -*- coding: utf-8 -*-
"""
TDMA Transmitter
Slot-based transmission with proper buffering and aggregation
"""

from typing import Dict, List, Tuple
import random
from ..models import Node, Gateway
from ..energy import (
    calculate_tx_energy,
    calculate_rx_energy,
    calculate_agg_energy,
    calculate_distance,
    get_energy_loss_factor
)
from ..energy.radio_model import E_AGG, PACKET_SIZE

# Packet loss rate (environmental noise only, no collisions with TDMA)
PACKET_LOSS_RATE = 0.01


def transmit_cluster_tdma(
    ch_id: str,
    event_nodes: List[str],
    topology: Dict,
    slots: Dict,
    sensors: Dict[str, Node],
    gateways: Dict[str, Gateway],
    gw_id: str,
    clusters: Dict
) -> Tuple[int, float]:
    """
    Transmit events from cluster using TDMA slot-based approach
    
    Process:
    1. Clear all node buffers
    2. Initialize event node buffers
    3. Process slots in order (0 -> max):
       - Each node transmits to parent
       - Parent receives and buffers data
    4. CH aggregates and transmits to gateway
    
    Args:
        ch_id: Cluster head ID
        event_nodes: List of nodes with events in this cluster
        topology: Cluster topology
        slots: TDMA slot assignments
        sensors: Dictionary of sensor nodes
        gateways: Dictionary of gateways
        gw_id: Gateway ID for this cluster
        clusters: Cluster membership
    
    Returns:
        (delivered_events, energy_consumed)
    """
    energy_consumed = 0.0
    
    # Clear all node buffers in this cluster
    members = clusters[ch_id]
    for member_id in members:
        if member_id in sensors:
            sensors[member_id].pending_packets = []
    sensors[ch_id].pending_packets = []
    
    # Initialize buffers for event nodes (they have data to send)
    for event_node_id in event_nodes:
        if event_node_id in sensors:
            sensors[event_node_id].pending_packets = [event_node_id]  # Own data
    
    # Get TDMA slots for this cluster
    if not slots:
        return 0, 0.0  # Events lost - no TDMA schedule
    
    # Find max slot
    max_slot = max(slots.values()) if slots else 0
    
    # Process slots in order: 0 -> max_slot
    for current_slot in range(max_slot + 1):
        # Find nodes assigned to this slot
        nodes_in_slot = [nid for nid, slot in slots.items() if slot == current_slot]
        
        for node_id in nodes_in_slot:
            if node_id not in sensors or not sensors[node_id].is_alive:
                continue
            
            node = sensors[node_id]
            parent_id = node.parent
            
            if not parent_id or parent_id not in sensors:
                continue
            
            parent_node = sensors[parent_id]
            
            # Check if node has data to send
            if len(node.pending_packets) == 0:
                continue  # No data, skip
            
            # TX: Send aggregated packet to parent
            dist = calculate_distance(node.x, node.y, parent_node.x, parent_node.y)
            e_tx = calculate_tx_energy(dist) * get_energy_loss_factor()
            
            if node.energy < e_tx:
                continue  # Not enough energy - events lost
            
            node.energy -= e_tx
            energy_consumed += e_tx
            
            if node.energy <= 0:
                node.is_alive = False
                continue
            
            # Packet loss check
            if random.random() < PACKET_LOSS_RATE:
                continue  # Packet lost - events lost
            
            # RX: Parent receives packet
            e_rx = calculate_rx_energy() * get_energy_loss_factor()
            
            if parent_node.energy < e_rx:
                continue  # Events lost
            
            parent_node.energy -= e_rx
            energy_consumed += e_rx
            
            if parent_node.energy <= 0:
                parent_node.is_alive = False
                continue
            
            # Transfer data to parent's buffer
            parent_node.pending_packets.extend(node.pending_packets)
    
    # CH aggregates and transmits to gateway
    ch_node = sensors[ch_id]
    gw_node = gateways[gw_id]
    
    if not ch_node.is_alive:
        return 0, energy_consumed  # Events lost
    
    # Count packets to send
    num_packets = len(ch_node.pending_packets)
    
    if num_packets == 0:
        return 0, energy_consumed  # No data received - events lost
    
    # Aggregation energy
    e_agg = (E_AGG * PACKET_SIZE * num_packets) * get_energy_loss_factor()
    
    if ch_node.energy < e_agg:
        return 0, energy_consumed  # Events lost
    
    ch_node.energy -= e_agg
    energy_consumed += e_agg
    
    # TX to gateway
    dist = calculate_distance(ch_node.x, ch_node.y, gw_node.x, gw_node.y)
    e_tx = calculate_tx_energy(dist) * get_energy_loss_factor()
    
    if ch_node.energy < e_tx:
        return 0, energy_consumed  # Events lost
    
    ch_node.energy -= e_tx
    energy_consumed += e_tx
    
    if ch_node.energy <= 0:
        ch_node.is_alive = False
    
    # Packet loss check
    if random.random() >= PACKET_LOSS_RATE:
        return num_packets, energy_consumed  # All aggregated events delivered
    else:
        return 0, energy_consumed  # Final transmission lost
