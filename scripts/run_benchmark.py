#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Benchmark Runner - Execute and Compare WSN Protocols

This script runs simulations for Direct, LEACH, and Proposed protocols
and collects comprehensive metrics including FND, HND, and LND.
"""

import os
import sys
import csv
import pandas as pd
from typing import Dict, List, Optional

# Add scripts directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from benchmark_core import (
    Node, Gateway, Network,
    DirectProtocol, LEACHProtocol, ProposedProtocol,
    ProtocolRunner,
    INITIAL_ENERGY
)


# ============================================================
# CONFIGURATION
# ============================================================

ROUND_DURATION = 600  # seconds
MAX_ROUNDS = 500  # Maximum rounds to simulate (increased for better observation)
LOOP_DATA = True  # Loop data if simulation exceeds data duration

# Paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, '..'))
DATA_DIR = os.path.join(PROJECT_ROOT, 'data')
NETWORK_DIR = os.path.join(DATA_DIR, 'network')
PREDICTIONS_DIR = os.path.join(DATA_DIR, 'predictions')
RESULTS_DIR = os.path.join(PROJECT_ROOT, 'results')

SENSORS_FILE = os.path.join(NETWORK_DIR, 'parking_positions.csv')
GATEWAYS_FILE = os.path.join(NETWORK_DIR, 'gateways.csv')
EVENTS_FILE = os.path.join(PREDICTIONS_DIR, 'parking_states.csv')
OUTPUT_FILE = os.path.join(RESULTS_DIR, 'benchmark_final_results.csv')

# Create results directory
os.makedirs(RESULTS_DIR, exist_ok=True)


# ============================================================
# DATA LOADING
# ============================================================

def load_sensors(filepath: str) -> Dict[str, Node]:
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


def load_gateways(filepath: str) -> Dict[str, Gateway]:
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


def load_events(filepath: str) -> pd.DataFrame:
    """Load parking state events from CSV"""
    return pd.read_csv(filepath)


def get_round_events(events_df: pd.DataFrame, round_num: int, loop_data: bool = True) -> List[Dict]:
    """
    Get events for a specific round.
    
    Args:
        events_df: Full events dataframe
        round_num: Round number (1-indexed)
        loop_data: Whether to loop data if round exceeds data duration
    
    Returns:
        List of event dictionaries
    """
    round_start = (round_num - 1) * ROUND_DURATION
    round_end = round_num * ROUND_DURATION
    
    if loop_data:
        # Loop data using modulo
        event_duration = events_df['timestamp'].max()
        cycled_start = round_start % event_duration
        cycled_end = round_end % event_duration
        
        if cycled_start < cycled_end:
            round_events = events_df[
                (events_df['timestamp'] >= cycled_start) &
                (events_df['timestamp'] < cycled_end)
            ]
        else:
            # Wrap-around case
            round_events = events_df[
                (events_df['timestamp'] >= cycled_start) |
                (events_df['timestamp'] < cycled_end)
            ]
    else:
        round_events = events_df[
            (events_df['timestamp'] >= round_start) &
            (events_df['timestamp'] < round_end)
        ]
    
    # Convert to list of dictionaries
    return round_events.to_dict('records')


# ============================================================
# SIMULATION RUNNER
# ============================================================

def run_protocol_simulation(
    network: Network,
    protocol_name: str,
    events_df: pd.DataFrame,
    max_rounds: int,
    total_nodes: int
) -> tuple[List[Dict], Dict[str, Optional[int]]]:
    """
    Run simulation for a single protocol.
    
    Returns:
        (metrics_list, lifetime_metrics)
        where lifetime_metrics contains FND, HND, LND round numbers
    """
    print(f"\n{'='*80}")
    print(f"PROTOCOL: {protocol_name}")
    print(f"{'='*80}")
    
    runner = ProtocolRunner(network, protocol_name)
    runner.reset()
    
    metrics = []
    lifetime_metrics = {
        'FND': None,  # First Node Dead
        'HND': None,  # Half Node Dead
        'LND': None   # Last Node Dead
    }
    
    for round_num in range(1, max_rounds + 1):
        network.round_num = round_num
        
        # Get events for this round
        round_events = get_round_events(events_df, round_num, LOOP_DATA)
        
        # Run round
        round_metrics = runner.run_round(round_events)
        metrics.append(round_metrics)
        
        # Check lifetime milestones
        alive_count = round_metrics['Alive_Nodes']
        
        if lifetime_metrics['FND'] is None and alive_count < total_nodes:
            lifetime_metrics['FND'] = round_num
            print(f"  [FND] First Node Dead at Round {round_num} ({alive_count}/{total_nodes} alive)")
        
        if lifetime_metrics['HND'] is None and alive_count < total_nodes // 2:
            lifetime_metrics['HND'] = round_num
            print(f"  [HND] Half Node Dead at Round {round_num} ({alive_count}/{total_nodes} alive)")
        
        if lifetime_metrics['LND'] is None and alive_count == 0:
            lifetime_metrics['LND'] = round_num
            print(f"  [LND] Last Node Dead at Round {round_num}")
            break
        
        # Print progress every 10 rounds
        if round_num % 10 == 0:
            print(f"  Round {round_num}: {alive_count} alive, "
                  f"Energy: {round_metrics['Total_Energy_Consumed']:.4f}J, "
                  f"PDR: {round_metrics['PDR']:.2f}%")
        
        # Stop if all nodes dead
        if alive_count == 0:
            break
        
        # Bug fix: Stop if only 1 node left and it has no events (prevents infinite simulation)
        # This happens when a node has no events in the dataset and only consumes setup phase energy
        if alive_count == 1 and round_metrics['Packets_Sent'] == 0:
            # Check if this node will have events in next few rounds
            has_future_events = False
            for future_round in range(round_num + 1, min(round_num + 6, max_rounds + 1)):
                future_events = get_round_events(events_df, future_round, LOOP_DATA)
                if len(future_events) > 0:
                    has_future_events = True
                    break
            
            if not has_future_events:
                last_node = list(network.get_alive_nodes().keys())[0]
                print(f"  [STOP] Only 1 node left ({last_node}) with no events. Stopping simulation at Round {round_num}.")
                # Mark as LND
                if lifetime_metrics['LND'] is None:
                    lifetime_metrics['LND'] = round_num
                break
    
    print(f"\n  Completed: {len(metrics)} rounds")
    print(f"  FND: Round {lifetime_metrics['FND'] if lifetime_metrics['FND'] else 'N/A'}")
    print(f"  HND: Round {lifetime_metrics['HND'] if lifetime_metrics['HND'] else 'N/A'}")
    print(f"  LND: Round {lifetime_metrics['LND'] if lifetime_metrics['LND'] else 'N/A'}")
    
    return metrics, lifetime_metrics


# ============================================================
# MAIN BENCHMARK
# ============================================================

def main():
    """Main benchmark execution"""
    print("="*80)
    print("WSN PROTOCOL BENCHMARK SUITE")
    print("="*80)
    print(f"Protocols: Direct, LEACH, Proposed (GA-based)")
    print(f"Initial Energy: {INITIAL_ENERGY}J per node")
    print(f"Max Rounds: {MAX_ROUNDS}")
    print(f"Round Duration: {ROUND_DURATION}s")
    print(f"Loop Data: {LOOP_DATA}")
    print("="*80)
    
    # Load data
    print("\n[1] Loading network data...")
    sensors = load_sensors(SENSORS_FILE)
    gateways = load_gateways(GATEWAYS_FILE)
    events_df = load_events(EVENTS_FILE)
    
    total_nodes = len(sensors)
    print(f"  Sensors: {total_nodes}")
    print(f"  Gateways: {len(gateways)}")
    print(f"  Events: {len(events_df)}")
    print(f"  Event duration: {events_df['timestamp'].max():.1f}s")
    
    # Create networks for each protocol (separate instances with deep copy)
    # Need to create new Node objects for each network to avoid state sharing
    def create_node_copy(node_dict: Dict[str, Node]) -> Dict[str, Node]:
        """Create a deep copy of node dictionary"""
        return {
            nid: Node(node.id, node.x, node.y, node.energy)
            for nid, node in node_dict.items()
        }
    
    network_direct = Network(create_node_copy(sensors), gateways, random_seed=42)
    network_leach = Network(create_node_copy(sensors), gateways, random_seed=42)
    network_proposed = Network(create_node_copy(sensors), gateways, random_seed=42)
    
    # Run simulations
    print("\n[2] Running simulations...")
    
    all_metrics = []
    all_lifetime_metrics = {}
    
    # Protocol 1: Direct
    metrics_direct, lifetime_direct = run_protocol_simulation(
        network_direct, "Direct", events_df, MAX_ROUNDS, total_nodes
    )
    all_metrics.extend(metrics_direct)
    all_lifetime_metrics['Direct'] = lifetime_direct
    
    # Protocol 2: LEACH
    metrics_leach, lifetime_leach = run_protocol_simulation(
        network_leach, "LEACH", events_df, MAX_ROUNDS, total_nodes
    )
    all_metrics.extend(metrics_leach)
    all_lifetime_metrics['LEACH'] = lifetime_leach
    
    # Protocol 3: Proposed
    metrics_proposed, lifetime_proposed = run_protocol_simulation(
        network_proposed, "Proposed", events_df, MAX_ROUNDS, total_nodes
    )
    all_metrics.extend(metrics_proposed)
    all_lifetime_metrics['Proposed'] = lifetime_proposed
    
    # Save results
    print("\n[3] Saving results...")
    df_results = pd.DataFrame(all_metrics)
    df_results.to_csv(OUTPUT_FILE, index=False)
    print(f"  Saved: {OUTPUT_FILE}")
    
    # Print summary
    print("\n" + "="*80)
    print("BENCHMARK SUMMARY")
    print("="*80)
    
    for protocol in ['Direct', 'LEACH', 'Proposed']:
        lifetime = all_lifetime_metrics[protocol]
        print(f"\n{protocol}:")
        print(f"  FND: Round {lifetime['FND'] if lifetime['FND'] else 'N/A'}")
        print(f"  HND: Round {lifetime['HND'] if lifetime['HND'] else 'N/A'}")
        print(f"  LND: Round {lifetime['LND'] if lifetime['LND'] else 'N/A'}")
    
    print("\n" + "="*80)
    print("BENCHMARK COMPLETED!")
    print("="*80)
    print(f"\nResults saved to: {OUTPUT_FILE}")
    print("\nNext step: Run 'python scripts/plot_benchmark.py' to generate visualizations.")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
