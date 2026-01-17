# -*- coding: utf-8 -*-
"""
I/O Utilities
Functions for loading and saving data files
"""

import csv
from typing import Dict
from ..models import Node, Gateway

# Default initial energy
INITIAL_ENERGY = 5.0  # Joules


def load_sensors_dict(filepath: str, initial_energy: float = INITIAL_ENERGY) -> Dict[str, Node]:
    """
    Load sensor nodes from CSV file
    
    Args:
        filepath: Path to parking_positions.csv
        initial_energy: Initial energy for each node (default: 5.0J)
    
    Returns:
        Dictionary mapping node_id -> Node object
    """
    sensors = {}
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            node_id = row['parking_id']
            sensors[node_id] = Node(
                node_id=node_id,
                x=float(row['x']),
                y=float(row['y']),
                energy=initial_energy
            )
    return sensors


def load_gateways_dict(filepath: str) -> Dict[str, Gateway]:
    """
    Load gateways from CSV file
    
    Args:
        filepath: Path to gateways.csv
    
    Returns:
        Dictionary mapping gateway_id -> Gateway object
    """
    gateways = {}
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            gw_id = row['gateway_id']
            gateways[gw_id] = Gateway(
                gw_id=gw_id,
                x=float(row['x']),
                y=float(row['y'])
            )
    return gateways


def save_results(round_stats, role_log, results_dir):
    """
    Save simulation results to CSV files
    
    Args:
        round_stats: List of round statistics dictionaries
        role_log: List of [round, node_id, role] entries
        results_dir: Directory to save results
    """
    import pandas as pd
    import os
    
    os.makedirs(results_dir, exist_ok=True)
    
    # Save round stats
    stats_file = os.path.join(results_dir, "adaptive_tdma_stats.csv")
    df_stats = pd.DataFrame(round_stats)
    df_stats.to_csv(stats_file, index=False)
    print(f"Saved: {stats_file}")
    
    # Save role log
    roles_file = os.path.join(results_dir, "round_roles.csv")
    df_roles = pd.DataFrame(role_log, columns=['round', 'node_id', 'role'])
    df_roles.to_csv(roles_file, index=False)
    print(f"Saved: {roles_file}")
