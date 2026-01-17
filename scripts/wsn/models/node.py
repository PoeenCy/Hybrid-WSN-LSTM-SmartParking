# -*- coding: utf-8 -*-
"""
Node and Gateway Data Models
"""

class Node:
    """Sensor node in WSN"""
    
    def __init__(self, node_id: str, x: float, y: float, energy: float):
        self.id = node_id
        self.x = x
        self.y = y
        self.energy = energy
        self.is_alive = True
        
        # Topology
        self.parent = None
        self.children = []
        self.depth = 0
        
        # TDMA
        self.time_slot = -1
        
        # Buffer for TDMA slot-based transmission
        self.pending_packets = []  # List of packet data to aggregate
    
    def __repr__(self):
        return f"Node({self.id}, energy={self.energy:.2f}J, alive={self.is_alive})"


class Gateway:
    """Gateway node"""
    
    def __init__(self, gw_id: str, x: float, y: float):
        self.id = gw_id
        self.x = x
        self.y = y
    
    def __repr__(self):
        return f"Gateway({self.id}, pos=({self.x:.1f}, {self.y:.1f}))"
