#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Benchmark Core - WSN Protocol Simulation Engine
Implements Direct, LEACH, and Proposed (GA-based) protocols

This module provides the core simulation engine for comparing WSN protocols.
All protocols implement traffic scaling and energy-aware operations.
"""

import math
import random
from typing import Dict, List, Tuple, Optional
from collections import defaultdict
from enum import Enum

from energy_models import RadioModel

# ============================================================
# VALIDATION: Energy Constants Check
# ============================================================

# Validate energy constants at import time
# Use tolerance for floating point comparison
E_ELEC_EXPECTED = 50e-9
E_ELEC_TOLERANCE = 1e-15
assert abs(RadioModel.E_ELEC - E_ELEC_EXPECTED) < E_ELEC_TOLERANCE, \
    f"E_ELEC must be 50e-9 J/bit (50 nJ/bit), got {RadioModel.E_ELEC} (diff: {abs(RadioModel.E_ELEC - E_ELEC_EXPECTED)})"


# ============================================================
# CONFIGURATION
# ============================================================

# Energy and packet parameters
INITIAL_ENERGY = 0.5  # Joules - Standard research value
PACKET_SIZE = 4000  # bits
CTRL_PACKET_SIZE = 200  # bits
PACKET_LOSS_RATE = 0.01  # Default: 1% (for Direct/LEACH - includes collisions)
TDMA_ENVIRONMENTAL_LOSS_RATE = 0.005  # 0.5% for TDMA (Proposed) - only environmental noise, no collisions
CH_PERCENTAGE = 0.10  # 10% of nodes become CHs

# Traffic scaling parameters (to reduce workload and prevent early node death)
EVENT_SAMPLE_RATE = 0.15  # Sample 15% of events per round (reduce workload)
MAX_PACKETS_PER_NODE = 5  # Maximum packets per node per round

# Energy debugging parameters
ENERGY_WARNING_THRESHOLD = 0.10  # 10% of initial energy - warn if single operation exceeds this

# Idle energy consumption (nodes consume energy even when not transmitting)
IDLE_ENERGY_PER_ROUND = 1e-6  # 1 uJ per round for idle listening/sensing


# ============================================================
# DATA STRUCTURES
# ============================================================

class NodeRole(Enum):
    """Node role in the network"""
    REGULAR = "regular"
    CLUSTER_HEAD = "cluster_head"
    GATEWAY = "gateway"


class Node:
    """
    Represents a sensor node in the WSN.
    
    Each node has:
    - Position (x, y)
    - Energy level (decreases with operations)
    - Role (regular, cluster head, gateway)
    - Parent node (for routing)
    """
    
    def __init__(self, node_id: str, x: float, y: float, energy: float = INITIAL_ENERGY):
        self.id = node_id
        self.x = x
        self.y = y
        self.initial_energy = energy  # Store initial energy for warning threshold
        self.energy = energy
        self.is_alive = True
        self.role = NodeRole.REGULAR
        self.parent = None  # Can be Node or Gateway
        self.cluster_id = None  # ID of CH this node belongs to
        self.children = []  # For chain topology
        self.buffer = []  # TDMA: Buffer for aggregated packets (list of node IDs whose data is in buffer)
        self.tdma_slot = None  # TDMA: Assigned time slot
        self.depth = 0  # TDMA: Depth in cluster tree (distance from CH in hops)
        
    def reset(self, energy: float = INITIAL_ENERGY):
        """Reset node to initial state"""
        self.initial_energy = energy
        self.energy = energy
        self.is_alive = True
        self.role = NodeRole.REGULAR
        self.parent = None
        self.cluster_id = None
        self.children = []
        self.buffer = []
        self.tdma_slot = None
        self.depth = 0
    
    def consume_energy(self, amount: float, operation_name: str = "unknown"):
        """
        Consume energy and check if node dies.
        
        Args:
            amount: Energy to consume in Joules
            operation_name: Description of operation (for debugging)
        
        Logic:
            - If amount > 10% of initial energy, print warning
            - Subtract energy
            - If energy <= 0, set is_alive = False
        """
        # Debug: Warn if single operation consumes > 10% of initial energy
        if amount > self.initial_energy * ENERGY_WARNING_THRESHOLD:
            percentage = (amount / self.initial_energy) * 100
            print(f"  [WARNING] Node {self.id} consumed {amount:.6f}J ({percentage:.1f}% of battery) in {operation_name}!")
        
        self.energy -= amount
        if self.energy <= 0:
            self.energy = 0
            self.is_alive = False
    
    def __repr__(self):
        return f"Node({self.id}, E={self.energy:.4f}J, alive={self.is_alive}, role={self.role.value})"


class Gateway:
    """Represents a gateway node (unlimited energy)"""
    
    def __init__(self, gw_id: str, x: float, y: float):
        self.id = gw_id
        self.x = x
        self.y = y
    
    def __repr__(self):
        return f"Gateway({self.id})"


class Network:
    """Network simulation engine"""
    
    def __init__(self, nodes: Dict[str, Node], gateways: Dict[str, Gateway], random_seed: int = 42):
        self.nodes = nodes
        self.gateways = gateways
        self.round_num = 0
        random.seed(random_seed)
    
    def reset_all_nodes(self):
        """Reset all nodes to initial state"""
        for node in self.nodes.values():
            node.reset()
    
    def get_alive_nodes(self) -> Dict[str, Node]:
        """Get dictionary of alive nodes"""
        return {nid: node for nid, node in self.nodes.items() if node.is_alive}
    
    def calculate_distance(self, node1, target) -> float:
        """Calculate Euclidean distance between node and target (Node or Gateway)"""
        return math.sqrt((target.x - node1.x)**2 + (target.y - node1.y)**2)
    
    def find_nearest_gateway(self, node: Node) -> Gateway:
        """Find nearest gateway to a node"""
        min_dist = float('inf')
        nearest_gw = None
        for gw in self.gateways.values():
            dist = self.calculate_distance(node, gw)
            if dist < min_dist:
                min_dist = dist
                nearest_gw = gw
        return nearest_gw


# ============================================================
# PROTOCOL 1: DIRECT
# ============================================================

class DirectProtocol:
    """
    Direct Protocol: All nodes send directly to Gateway
    
    Characteristics:
    - No setup phase (no overhead)
    - Simple: Node -> Gateway (single hop)
    - High energy consumption for distant nodes
    """
    
    @staticmethod
    def setup_phase(network: Network) -> float:
        """
        Setup phase for Direct protocol.
        No setup overhead - nodes just know to send to nearest gateway.
        
        Returns:
            Setup energy consumed (0 for Direct)
        """
        # No setup phase - nodes send directly
        return 0.0
    
    @staticmethod
    def steady_phase(network: Network, events: List[Dict]) -> Tuple[int, int, float]:
        """
        Steady phase: Nodes send directly to nearest gateway.
        
        Traffic Scaling:
        - Sample 15% of events using random.sample()
        - Enforce MAX_PACKETS_PER_NODE limit per node
        
        Args:
            network: Network instance
            events: List of events (dict with 'parking_id')
        
        Returns:
            (packets_sent, packets_delivered, energy_consumed)
        """
        packets_sent = 0
        packets_delivered = 0
        energy_consumed = 0.0
        
        alive_nodes = network.get_alive_nodes()
        
        # Traffic Scaling: Sample events to reduce workload
        if len(events) > 0:
            num_samples = max(1, int(len(events) * EVENT_SAMPLE_RATE))
            sampled_events = random.sample(events, min(num_samples, len(events)))
        else:
            sampled_events = []
        
        # Track packets per node to enforce MAX_PACKETS_PER_NODE limit
        node_packet_counts = defaultdict(int)
        
        for event in sampled_events:
            node_id = event.get('parking_id')
            if node_id not in alive_nodes:
                continue
            
            node = network.nodes[node_id]
            if not node.is_alive:
                continue
            
            # Enforce max packets per node per round
            if node_packet_counts[node_id] >= MAX_PACKETS_PER_NODE:
                continue
            
            # Find nearest gateway
            nearest_gw = network.find_nearest_gateway(node)
            
            # TX energy to gateway
            dist = network.calculate_distance(node, nearest_gw)
            e_tx = RadioModel.calc_tx_energy(PACKET_SIZE, dist)
            
            node.consume_energy(e_tx, operation_name=f"TX to Gateway (Direct, {dist:.1f}m)")
            energy_consumed += e_tx
            
            # Check if node died during transmission
            if not node.is_alive:
                continue
            
            # Increment packet count and sent counter
            node_packet_counts[node_id] += 1
            packets_sent += 1
            
            # Packet loss check - packet is delivered if it reaches gateway
            # Only count as delivered if node is still alive and packet not lost
            if random.random() >= PACKET_LOSS_RATE:
                packets_delivered += 1
        
        return packets_sent, packets_delivered, energy_consumed


# ============================================================
# PROTOCOL 2: LEACH
# ============================================================

class LEACHProtocol:
    """
    LEACH Protocol: Random CH selection with expensive setup phase
    
    Characteristics:
    - Setup phase: CH broadcast, nodes join clusters
    - Steady phase: Member -> CH -> Gateway with aggregation
    - Setup phase is expensive (broadcast + join requests)
    """
    
    @staticmethod
    def setup_phase(network: Network) -> float:
        """
        Setup phase for LEACH protocol.
        
        Steps:
        1. Random CH selection (10% of alive nodes)
        2. CHs broadcast advertisements (1 TX per CH)
        3. Non-CH nodes receive advertisements (N_CH RX per node)
        4. Non-CH nodes send join requests (1 TX per node)
        5. CHs receive join requests (1 RX per join request)
        
        Returns:
            Setup energy consumed
        """
        setup_energy = 0.0
        alive_nodes = network.get_alive_nodes()
        
        if len(alive_nodes) == 0:
            return 0.0
        
        # Reset all nodes
        for node in network.nodes.values():
            node.role = NodeRole.REGULAR
            node.parent = None
            node.cluster_id = None
        
        # Step 1: Random CH selection (10% of alive nodes)
        num_ch = max(1, int(len(alive_nodes) * CH_PERCENTAGE))
        ch_ids = random.sample(list(alive_nodes.keys()), num_ch)
        
        # Mark CHs
        for ch_id in ch_ids:
            network.nodes[ch_id].role = NodeRole.CLUSTER_HEAD
            network.nodes[ch_id].cluster_id = ch_id
        
        # Step 2: CHs broadcast advertisements (ONCE per CH)
        # Use large broadcast radius to cover entire network (~200m)
        BROADCAST_RADIUS = 200.0
        for ch_id in ch_ids:
            ch_node = network.nodes[ch_id]
            if not ch_node.is_alive:
                continue
            
            # Broadcast TX energy (ONLY ONCE per CH)
            e_broadcast = RadioModel.calc_tx_energy(CTRL_PACKET_SIZE, BROADCAST_RADIUS)
            ch_node.consume_energy(e_broadcast, operation_name=f"LEACH Setup Broadcast ({BROADCAST_RADIUS:.1f}m)")
            setup_energy += e_broadcast
        
        # Step 3: All non-CH nodes receive CH advertisements
        # Each non-CH node receives from ALL CHs (correct behavior)
        for node_id, node in alive_nodes.items():
            if node.role == NodeRole.CLUSTER_HEAD:
                continue
            
            if not node.is_alive:
                continue
            
            # Receive advertisement from each CH (N_CH RX per node)
            e_rx = RadioModel.calc_rx_energy(CTRL_PACKET_SIZE) * len(ch_ids)
            node.consume_energy(e_rx, operation_name=f"LEACH Setup Listen ({len(ch_ids)} CHs)")
            setup_energy += e_rx
        
        # Step 4: Non-CH nodes send join request to nearest CH (ONCE per node)
        for node_id, node in alive_nodes.items():
            if node.role == NodeRole.CLUSTER_HEAD:
                continue
            
            if not node.is_alive:
                continue
            
            # Find nearest CH
            min_dist = float('inf')
            nearest_ch = None
            for ch_id in ch_ids:
                ch_node = network.nodes[ch_id]
                if not ch_node.is_alive:
                    continue
                dist = network.calculate_distance(node, ch_node)
                if dist < min_dist:
                    min_dist = dist
                    nearest_ch = ch_node
            
            if nearest_ch:
                node.parent = nearest_ch
                node.cluster_id = nearest_ch.id
                
                # TX join request (ONCE per node)
                e_tx = RadioModel.calc_tx_energy(CTRL_PACKET_SIZE, min_dist)
                node.consume_energy(e_tx, operation_name=f"LEACH Join TX ({min_dist:.1f}m)")
                setup_energy += e_tx
                
                if not node.is_alive:
                    continue
                
                # RX at CH (ONCE per join request received)
                e_rx = RadioModel.calc_rx_energy(CTRL_PACKET_SIZE)
                nearest_ch.consume_energy(e_rx, operation_name="LEACH Join RX")
                setup_energy += e_rx
        
        # CHs connect to nearest gateway
        for ch_id in ch_ids:
            ch_node = network.nodes[ch_id]
            if ch_node.is_alive:
                ch_node.parent = network.find_nearest_gateway(ch_node)
        
        return setup_energy
    
    @staticmethod
    def steady_phase(network: Network, events: List[Dict]) -> Tuple[int, int, float]:
        """
        Steady phase: Member -> CH -> Gateway with aggregation.
        
        Traffic Scaling:
        - Sample 15% of events using random.sample()
        - Enforce MAX_PACKETS_PER_NODE limit per node
        
        Returns:
            (packets_sent, packets_delivered, energy_consumed)
        """
        packets_sent = 0
        packets_delivered = 0
        energy_consumed = 0.0
        
        alive_nodes = network.get_alive_nodes()
        ch_packets = defaultdict(int)  # Track packets at each CH
        
        # Traffic Scaling: Sample events to reduce workload
        if len(events) > 0:
            num_samples = max(1, int(len(events) * EVENT_SAMPLE_RATE))
            sampled_events = random.sample(events, min(num_samples, len(events)))
        else:
            sampled_events = []
        
        # Track packets per node to enforce MAX_PACKETS_PER_NODE limit
        node_packet_counts = defaultdict(int)
        
        # Member -> CH transmission
        for event in sampled_events:
            node_id = event.get('parking_id')
            if node_id not in alive_nodes:
                continue
            
            node = network.nodes[node_id]
            if node.role == NodeRole.CLUSTER_HEAD or not node.is_alive:
                continue
            
            if not node.parent or not isinstance(node.parent, Node):
                continue
            
            ch_node = node.parent
            if not ch_node.is_alive:
                continue
            
            # Enforce max packets per node per round
            if node_packet_counts[node_id] >= MAX_PACKETS_PER_NODE:
                continue
            
            # TX energy
            dist = network.calculate_distance(node, ch_node)
            e_tx = RadioModel.calc_tx_energy(PACKET_SIZE, dist)
            node.consume_energy(e_tx, operation_name=f"TX to CH (LEACH, {dist:.1f}m)")
            energy_consumed += e_tx
            
            if not node.is_alive:
                continue
            
            # RX energy at CH
            e_rx = RadioModel.calc_rx_energy(PACKET_SIZE)
            ch_node.consume_energy(e_rx, operation_name="RX from Member (LEACH)")
            energy_consumed += e_rx
            
            if not ch_node.is_alive:
                continue
            
            node_packet_counts[node_id] += 1
            ch_packets[ch_node.id] += 1
        
        # CH -> Gateway transmission with aggregation
        for ch_id, num_packets in ch_packets.items():
            if ch_id not in network.nodes:
                continue
            
            ch_node = network.nodes[ch_id]
            if not ch_node.is_alive or not ch_node.parent:
                continue
            
            # Aggregation energy
            e_agg = RadioModel.calc_aggregation_energy(PACKET_SIZE, num_signals=num_packets)
            ch_node.consume_energy(e_agg, operation_name=f"Aggregation (LEACH, {num_packets} signals)")
            energy_consumed += e_agg
            
            if not ch_node.is_alive:
                continue
            
            # TX to gateway
            if isinstance(ch_node.parent, Gateway):
                dist = network.calculate_distance(ch_node, ch_node.parent)
            else:
                continue
            
            e_tx = RadioModel.calc_tx_energy(PACKET_SIZE, dist)
            ch_node.consume_energy(e_tx, operation_name=f"TX to Gateway (LEACH, {dist:.1f}m)")
            energy_consumed += e_tx
            
            if not ch_node.is_alive:
                continue
            
            # Only count as sent if CH is still alive after transmission
            packets_sent += 1
            
            # Packet loss check - packet is delivered if it reaches gateway
            # Only count as delivered if packet not lost
            if random.random() >= PACKET_LOSS_RATE:
                packets_delivered += 1
        
        return packets_sent, packets_delivered, energy_consumed


# ============================================================
# PROTOCOL 3: PROPOSED (GA-based + Hybrid Routing)
# ============================================================

class ProposedProtocol:
    """
    Proposed Protocol: GA-based CH selection + Smart Hybrid Routing
    
    Characteristics:
    - Setup phase: Low overhead (1 RX per node for routing config)
    - Steady phase: Smart hybrid routing (Star/Chain based on cost)
    - GA-based CH selection (energy-aware)
    """
    
    @staticmethod
    def select_chs_with_ga(network: Network, num_ch: int) -> List[str]:
        """
        Simplified GA-based CH selection.
        For full implementation, this would call the GA optimization module.
        Here we use a simplified version that selects CHs based on energy and position.
        
        Returns:
            List of CH node IDs
        """
        alive_nodes = network.get_alive_nodes()
        
        if len(alive_nodes) < num_ch:
            return list(alive_nodes.keys())
        
        # Simplified: Select CHs based on energy and distance to gateway
        # In real implementation, this would use full GA optimization
        candidates = []
        for node_id, node in alive_nodes.items():
            if not node.is_alive:
                continue
            nearest_gw = network.find_nearest_gateway(node)
            dist_to_gw = network.calculate_distance(node, nearest_gw)
            # Score: higher energy and closer to gateway is better
            score = node.energy * 1000 - dist_to_gw
            candidates.append((score, node_id))
        
        # Select top num_ch candidates
        candidates.sort(reverse=True, key=lambda x: x[0])
        ch_ids = [node_id for _, node_id in candidates[:num_ch]]
        
        return ch_ids
    
    @staticmethod
    def build_hybrid_topology(network: Network, ch_ids: List[str], clusters: Dict[str, List[str]]):
        """
        Build Smart Hybrid Routing topology:
        - Intra-cluster: Compare Direct-to-CH vs Chain (use cheaper option)
          * If E_TX(Direct_to_CH) < E_TX(Relay) + E_RX(Relay): Use Star (Direct)
          * Otherwise: Use Chain (Relay)
        - Inter-cluster: CH -> Gateway (direct)
        """
        alive_nodes = network.get_alive_nodes()
        
        # Intra-cluster routing: Smart decision for each member
        for ch_id, members in clusters.items():
            if ch_id not in network.nodes:
                continue
            
            ch_node = network.nodes[ch_id]
            if not ch_node.is_alive:
                continue
            
            # Build list of connected nodes (starts with CH)
            connected_nodes = {ch_id: ch_node}
            
            # Sort members by distance to CH (process closer nodes first)
            members_with_dist = []
            for member_id in members:
                if member_id == ch_id or member_id not in alive_nodes:
                    continue
                member_node = network.nodes[member_id]
                if not member_node.is_alive:
                    continue
                dist_to_ch = network.calculate_distance(member_node, ch_node)
                members_with_dist.append((member_id, dist_to_ch))
            
            members_with_dist.sort(key=lambda x: x[1])  # Sort by distance
            
            # For each member, decide: Direct to CH or Relay through connected node
            for member_id, dist_to_ch in members_with_dist:
                member_node = network.nodes[member_id]
                
                # Cost of direct transmission to CH
                cost_direct = RadioModel.calc_tx_energy(PACKET_SIZE, dist_to_ch)
                
                # Find best relay option (if any)
                best_relay = None
                best_relay_cost = float('inf')
                
                # Check all already-connected nodes as potential relays
                for connected_id, connected_node in connected_nodes.items():
                    if connected_id == member_id:
                        continue
                    
                    # Calculate relay cost: TX to relay + RX at relay
                    dist_to_relay = network.calculate_distance(member_node, connected_node)
                    cost_tx_relay = RadioModel.calc_tx_energy(PACKET_SIZE, dist_to_relay)
                    cost_rx_relay = RadioModel.calc_rx_energy(PACKET_SIZE)
                    cost_relay_total = cost_tx_relay + cost_rx_relay
                    
                    if cost_relay_total < best_relay_cost:
                        best_relay_cost = cost_relay_total
                        best_relay = connected_node
                
                # Decision: Use direct if cheaper, otherwise use relay
                if cost_direct < best_relay_cost:
                    # Direct to CH (Star topology)
                    member_node.parent = ch_node
                else:
                    # Relay through best connected node (Chain topology)
                    member_node.parent = best_relay
                
                member_node.cluster_id = ch_id
                connected_nodes[member_id] = member_node
        
        # Inter-cluster: CH -> Gateway (direct)
        for ch_id in ch_ids:
            if ch_id not in network.nodes:
                continue
            ch_node = network.nodes[ch_id]
            if ch_node.is_alive:
                ch_node.parent = network.find_nearest_gateway(ch_node)
    
    @staticmethod
    def setup_phase(network: Network) -> float:
        """
        Setup phase for Proposed protocol.
        - Gateway runs GA (no node energy cost)
        - Gateway sends configuration down (1 RX per node)
        
        Returns:
            Setup energy consumed (very low)
        """
        setup_energy = 0.0
        alive_nodes = network.get_alive_nodes()
        
        if len(alive_nodes) == 0:
            return 0.0
        
        # Reset all nodes
        for node in network.nodes.values():
            node.role = NodeRole.REGULAR
            node.parent = None
            node.cluster_id = None
        
        # GA-based CH selection (simplified)
        num_ch = max(1, int(len(alive_nodes) * CH_PERCENTAGE))
        ch_ids = ProposedProtocol.select_chs_with_ga(network, num_ch)
        
        # Mark CHs
        for ch_id in ch_ids:
            if ch_id in network.nodes:
                network.nodes[ch_id].role = NodeRole.CLUSTER_HEAD
                network.nodes[ch_id].cluster_id = ch_id
        
        # Build clusters (assign members to nearest CH)
        clusters = defaultdict(list)
        for ch_id in ch_ids:
            clusters[ch_id].append(ch_id)  # CH is in its own cluster
        
        for node_id, node in alive_nodes.items():
            if node.role == NodeRole.CLUSTER_HEAD:
                continue
            
            # Find nearest CH
            min_dist = float('inf')
            nearest_ch_id = None
            for ch_id in ch_ids:
                ch_node = network.nodes[ch_id]
                if not ch_node.is_alive:
                    continue
                dist = network.calculate_distance(node, network.nodes[ch_id])
                if dist < min_dist:
                    min_dist = dist
                    nearest_ch_id = ch_id
            
            if nearest_ch_id:
                clusters[nearest_ch_id].append(node_id)
        
        # Build hybrid topology
        ProposedProtocol.build_hybrid_topology(network, ch_ids, clusters)
        
        # Setup phase: Each node receives routing configuration (1 RX per node)
        for node in alive_nodes.values():
            if node.is_alive:
                e_rx = RadioModel.calc_rx_energy(CTRL_PACKET_SIZE)
                node.consume_energy(e_rx, operation_name="RX Routing Config (Proposed)")
                setup_energy += e_rx
        
        return setup_energy
    
    @staticmethod
    def calculate_node_depths(network: Network, cluster_members: List[str], ch_id: str):
        """
        Calculate depth (distance from CH in hops) for each node in cluster.
        Depth = 0 for CH, depth = 1 for direct children, etc.
        """
        # Reset depths
        for member_id in cluster_members:
            if member_id in network.nodes:
                network.nodes[member_id].depth = -1  # Uninitialized
        
        # CH has depth 0
        if ch_id in network.nodes:
            network.nodes[ch_id].depth = 0
        
        # BFS from CH to calculate depths
        queue = [ch_id]
        visited = {ch_id}
        
        while queue:
            current_id = queue.pop(0)
            current_node = network.nodes[current_id]
            
            # Find all children (nodes whose parent is current)
            for member_id in cluster_members:
                if member_id == ch_id or member_id not in network.nodes:
                    continue
                member_node = network.nodes[member_id]
                if member_node.parent == current_node and member_id not in visited:
                    member_node.depth = current_node.depth + 1
                    visited.add(member_id)
                    queue.append(member_id)
    
    @staticmethod
    def assign_tdma_slots(network: Network, cluster_members: List[str], ch_id: str) -> Dict[str, int]:
        """
        Assign TDMA time slots to cluster members.
        
        Rules:
        - Leaf nodes (no children) transmit first (slot 0, 1, 2, ...)
        - Parent nodes transmit after receiving from children
        - Nodes at same depth can share slots (simplified: each node gets unique slot)
        - CH doesn't need slot (transmits to gateway after all members)
        
        Args:
            network: Network object
            cluster_members: List of member node IDs in cluster (including CH)
            ch_id: Cluster head ID
        
        Returns:
            slot_assignment: Dict mapping node_id -> slot_number
        """
        # Calculate depths first
        ProposedProtocol.calculate_node_depths(network, cluster_members, ch_id)
        
        slot_assignment = {}
        current_slot = 0
        
        # Group nodes by depth
        nodes_by_depth = defaultdict(list)
        for member_id in cluster_members:
            if member_id == ch_id:
                continue  # CH doesn't get a slot
            if member_id not in network.nodes:
                continue
            node = network.nodes[member_id]
            if node.depth < 0:
                continue  # Uninitialized depth
            nodes_by_depth[node.depth].append(member_id)
        
        if not nodes_by_depth:
            return slot_assignment
        
        # Assign slots from deepest (leaves) to shallowest (near CH)
        max_depth = max(nodes_by_depth.keys())
        
        for depth in range(max_depth, 0, -1):  # From max_depth down to 1
            for node_id in nodes_by_depth[depth]:
                slot_assignment[node_id] = current_slot
                network.nodes[node_id].tdma_slot = current_slot
                current_slot += 1
        
        return slot_assignment
    
    @staticmethod
    def steady_phase(network: Network, events: List[Dict]) -> Tuple[int, int, float]:
        """
        Steady phase: Smart Hybrid Routing with TDMA
        - Intra-cluster: TDMA slot-based transmission (no collisions)
        - Inter-cluster: CH -> Gateway
        
        TDMA Process:
        1. Assign TDMA slots (from leaves to CH)
        2. Initialize buffers for nodes with events
        3. Process slots in order (0 -> max_slot)
        4. At each slot: node aggregates buffer + own data, transmits to parent
        5. CH aggregates all received data and transmits to gateway
        
        Traffic Scaling:
        - Sample 15% of events using random.sample()
        - Enforce MAX_PACKETS_PER_NODE limit per node
        
        Returns:
            (packets_sent, packets_delivered, energy_consumed)
        """
        packets_sent = 0
        packets_delivered = 0
        energy_consumed = 0.0
        
        alive_nodes = network.get_alive_nodes()
        
        # Traffic Scaling: Sample events to reduce workload
        if len(events) > 0:
            num_samples = max(1, int(len(events) * EVENT_SAMPLE_RATE))
            sampled_events = random.sample(events, min(num_samples, len(events)))
        else:
            sampled_events = []
        
        # Track packets per node to enforce MAX_PACKETS_PER_NODE limit
        node_packet_counts = defaultdict(int)
        
        # Group events by cluster
        events_by_cluster = defaultdict(list)
        for event in sampled_events:
            node_id = event.get('parking_id')
            if node_id not in alive_nodes:
                continue
            node = network.nodes[node_id]
            if not node.is_alive or not node.cluster_id:
                continue
            # Enforce max packets per node per round
            if node_packet_counts[node_id] >= MAX_PACKETS_PER_NODE:
                continue
            events_by_cluster[node.cluster_id].append(event)
            node_packet_counts[node_id] += 1
        
        # Process each cluster with TDMA
        for ch_id, cluster_events in events_by_cluster.items():
            if ch_id not in network.nodes:
                continue
            
            ch_node = network.nodes[ch_id]
            if not ch_node.is_alive or ch_node.role != NodeRole.CLUSTER_HEAD:
                continue
            
            # Get cluster members
            cluster_members = []
            for node_id, node in alive_nodes.items():
                if node.cluster_id == ch_id:
                    cluster_members.append(node_id)
            
            if len(cluster_members) == 0:
                continue
            
            # Assign TDMA slots
            slot_assignment = ProposedProtocol.assign_tdma_slots(network, cluster_members, ch_id)
            
            if not slot_assignment:
                continue  # No valid slots assigned
            
            # Clear all buffers in cluster
            for member_id in cluster_members:
                if member_id in network.nodes:
                    network.nodes[member_id].buffer = []
            
            # Initialize buffers: nodes with events have their own data in buffer
            event_node_ids = set()
            for event in cluster_events:
                node_id = event.get('parking_id')
                if node_id in network.nodes and node_id in cluster_members:
                    network.nodes[node_id].buffer = [node_id]  # Own data
                    event_node_ids.add(node_id)
            
            # Process TDMA slots in order (0 -> max_slot)
            max_slot = max(slot_assignment.values()) if slot_assignment else -1
            
            for current_slot in range(max_slot + 1):
                # Find nodes assigned to this slot
                nodes_in_slot = [nid for nid, slot in slot_assignment.items() if slot == current_slot]
                
                for node_id in nodes_in_slot:
                    if node_id not in network.nodes:
                        continue
                    
                    node = network.nodes[node_id]
                    if not node.is_alive or not node.parent:
                        continue
                    
                    # Check if node has data to send
                    if len(node.buffer) == 0:
                        continue  # No data, skip
                    
                    parent_node = node.parent
                    if not isinstance(parent_node, Node) or not parent_node.is_alive:
                        continue
                    
                    # TX: Send aggregated packet to parent
                    dist = network.calculate_distance(node, parent_node)
                    e_tx = RadioModel.calc_tx_energy(PACKET_SIZE, dist)
                    node.consume_energy(e_tx, operation_name=f"TX TDMA Slot {current_slot} (Proposed, {dist:.1f}m)")
                    energy_consumed += e_tx
                    
                    if not node.is_alive:
                        continue
                    
                    # Environmental packet loss check (very low rate for TDMA)
                    if random.random() < TDMA_ENVIRONMENTAL_LOSS_RATE:
                        continue  # Packet lost due to environmental noise
                    
                    # RX: Parent receives packet
                    e_rx = RadioModel.calc_rx_energy(PACKET_SIZE)
                    parent_node.consume_energy(e_rx, operation_name=f"RX TDMA Slot {current_slot} (Proposed)")
                    energy_consumed += e_rx
                    
                    if not parent_node.is_alive:
                        continue
                    
                    # Transfer data to parent's buffer (aggregation)
                    parent_node.buffer.extend(node.buffer)
                    node.buffer = []  # Clear sender's buffer
            
            # CH aggregates all received data and transmits to gateway
            if len(ch_node.buffer) == 0:
                continue  # No data received at CH
            
            num_original_packets = len(ch_node.buffer)  # Count original packets
            
            # Aggregation energy
            e_agg = RadioModel.calc_aggregation_energy(PACKET_SIZE, num_signals=num_original_packets)
            ch_node.consume_energy(e_agg, operation_name=f"Aggregation TDMA (Proposed, {num_original_packets} signals)")
            energy_consumed += e_agg
            
            if not ch_node.is_alive:
                continue
            
            # TX to gateway
            if not isinstance(ch_node.parent, Gateway):
                continue
            
            dist = network.calculate_distance(ch_node, ch_node.parent)
            e_tx = RadioModel.calc_tx_energy(PACKET_SIZE, dist)
            ch_node.consume_energy(e_tx, operation_name=f"TX to Gateway TDMA (Proposed, {dist:.1f}m)")
            energy_consumed += e_tx
            
            if not ch_node.is_alive:
                continue
            
            # Count as sent: each original packet counts as 1 sent packet
            packets_sent += num_original_packets
            
            # Packet loss check - only environmental loss for TDMA
            if random.random() >= TDMA_ENVIRONMENTAL_LOSS_RATE:
                # All original packets in aggregated packet are delivered
                packets_delivered += num_original_packets
            
            # Clear CH buffer
            ch_node.buffer = []
        
        return packets_sent, packets_delivered, energy_consumed


# ============================================================
# PROTOCOL RUNNER
# ============================================================

class ProtocolRunner:
    """
    Runs a protocol simulation for multiple rounds.
    
    This class coordinates setup and steady phases for a given protocol.
    """
    
    def __init__(self, network: Network, protocol_name: str):
        self.network = network
        self.protocol_name = protocol_name
        
        # Select protocol implementation
        if protocol_name == "Direct":
            self.protocol = DirectProtocol
        elif protocol_name == "LEACH":
            self.protocol = LEACHProtocol
        elif protocol_name == "Proposed":
            self.protocol = ProposedProtocol
        else:
            raise ValueError(f"Unknown protocol: {protocol_name}")
    
    def run_round(self, events: List[Dict]) -> Dict:
        """
        Run one simulation round.
        
        Returns:
            Dictionary with metrics for this round including 3 key metrics:
            1. Energy Efficiency (Packets per Joule)
            2. Average Hop Count
            3. Network Coverage (%)
        """
        # Setup phase
        setup_energy = self.protocol.setup_phase(self.network)
        
        # Steady phase
        packets_sent, packets_delivered, steady_energy = self.protocol.steady_phase(self.network, events)
        
        # Calculate metrics
        alive_nodes = self.network.get_alive_nodes()
        alive_count = len(alive_nodes)
        total_nodes = len(self.network.nodes)
        total_energy = setup_energy + steady_energy
        
        # Average energy of alive nodes
        if alive_count > 0:
            avg_energy = sum(node.energy for node in alive_nodes.values()) / alive_count
        else:
            avg_energy = 0.0
        
        # PDR (Packet Delivery Ratio)
        # Only calculate if packets were sent
        pdr = (packets_delivered / packets_sent * 100) if packets_sent > 0 else 0.0
        
        # ============================================================
        # 3 KEY METRICS
        # ============================================================
        
        # 1. Energy Efficiency (Packets per Joule)
        # Measures how many packets can be delivered per unit of energy
        if total_energy > 0:
            energy_efficiency = packets_delivered / total_energy
        else:
            energy_efficiency = 0.0
        
        # 2. Average Hop Count
        # Measures average number of hops from source to gateway
        # Direct: 1 hop (node -> gateway)
        # LEACH/Proposed: 2 hops (node -> CH -> gateway) or more for chain routing
        hop_counts = []
        for node_id, node in alive_nodes.items():
            if node.role == NodeRole.CLUSTER_HEAD:
                # CH to gateway: 1 hop
                hop_counts.append(1)
            elif node.parent:
                # Count hops from node to gateway
                hops = 1  # Start with 1 (node to parent)
                current = node.parent
                while current and isinstance(current, Node):
                    hops += 1
                    current = current.parent
                hop_counts.append(hops)
            else:
                # Direct to gateway: 1 hop
                hop_counts.append(1)
        
        avg_hop_count = sum(hop_counts) / len(hop_counts) if hop_counts else 0.0
        
        # 3. Network Coverage (%)
        # Percentage of nodes still alive (network coverage)
        network_coverage = (alive_count / total_nodes * 100) if total_nodes > 0 else 0.0
        
        return {
            'Round': self.network.round_num,
            'Protocol': self.protocol_name,
            'Alive_Nodes': alive_count,
            'Total_Energy_Consumed': total_energy,
            'Avg_Energy': avg_energy,
            'PDR': pdr,
            'Packets_Sent': packets_sent,
            'Packets_Delivered': packets_delivered,
            # 3 Key Metrics
            'Energy_Efficiency': energy_efficiency,  # Packets per Joule
            'Avg_Hop_Count': avg_hop_count,  # Average number of hops
            'Network_Coverage': network_coverage  # Percentage of alive nodes
        }
    
    def reset(self):
        """Reset network for new simulation"""
        self.network.reset_all_nodes()
        self.network.round_num = 0
