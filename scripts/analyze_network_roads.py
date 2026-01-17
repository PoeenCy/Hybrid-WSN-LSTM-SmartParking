#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analyze SUMO Network Road Types
Identify school campus and internal roads for parking placement
"""

import sys
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import sumolib
import os

# Configuration
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
NET_FILE = os.path.join(PROJECT_ROOT, 'sumo_sim', 'map.net.xml')

def main():
    print("=" * 80)
    print("SUMO NETWORK ROAD TYPE ANALYSIS")
    print("=" * 80)
    
    print(f"\n[1] Loading network: {NET_FILE}")
    net = sumolib.net.readNet(NET_FILE)
    
    # Collect statistics by road type
    road_types = {}
    edge_samples = {}
    
    print("\n[2] Analyzing edges...")
    for edge in net.getEdges():
        # Skip internal edges
        if edge.getFunction() == 'internal':
            continue
        
        edge_type = edge.getType()
        edge_id = edge.getID()
        
        # Get edge properties
        lanes = edge.getLanes()
        if len(lanes) == 0:
            continue
        
        lane = lanes[0]
        length = lane.getLength()
        allows_passenger = lane.allows("passenger")
        speed = lane.getSpeed()
        
        # Categorize
        if edge_type not in road_types:
            road_types[edge_type] = {
                'count': 0,
                'total_length': 0,
                'passenger_allowed': 0,
                'avg_speed': 0,
                'speeds': []
            }
            edge_samples[edge_type] = []
        
        road_types[edge_type]['count'] += 1
        road_types[edge_type]['total_length'] += length
        if allows_passenger:
            road_types[edge_type]['passenger_allowed'] += 1
        road_types[edge_type]['speeds'].append(speed)
        
        # Store sample edges
        if len(edge_samples[edge_type]) < 5:
            edge_samples[edge_type].append({
                'id': edge_id,
                'length': length,
                'speed': speed,
                'passenger': allows_passenger
            })
    
    # Calculate averages
    for road_type in road_types:
        speeds = road_types[road_type]['speeds']
        road_types[road_type]['avg_speed'] = sum(speeds) / len(speeds) if speeds else 0
    
    # Display results
    print("\n" + "=" * 80)
    print("ROAD TYPE STATISTICS")
    print("=" * 80)
    
    # Sort by count
    sorted_types = sorted(road_types.items(), key=lambda x: x[1]['count'], reverse=True)
    
    for road_type, stats in sorted_types:
        print(f"\n{'='*80}")
        print(f"Road Type: {road_type if road_type else '(no type)'}")
        print(f"{'='*80}")
        print(f"  Total edges: {stats['count']}")
        print(f"  Total length: {stats['total_length']:.2f}m")
        print(f"  Passenger allowed: {stats['passenger_allowed']} ({stats['passenger_allowed']/stats['count']*100:.1f}%)")
        print(f"  Average speed: {stats['avg_speed']:.2f} m/s ({stats['avg_speed']*3.6:.2f} km/h)")
        
        print(f"\n  Sample edges:")
        for sample in edge_samples[road_type]:
            print(f"    - {sample['id']}: {sample['length']:.2f}m, {sample['speed']:.2f}m/s, passenger={sample['passenger']}")
    
    # Recommendations
    print("\n" + "=" * 80)
    print("RECOMMENDATIONS FOR PARKING PLACEMENT")
    print("=" * 80)
    
    print("\n✓ SUITABLE for parking (internal/service roads):")
    for road_type, stats in sorted_types:
        if road_type in ['highway.service', 'highway.residential', ''] and stats['passenger_allowed'] > 0:
            print(f"  - {road_type if road_type else '(no type)'}: {stats['passenger_allowed']} edges")
    
    print("\n✗ NOT SUITABLE for parking (main roads):")
    for road_type, stats in sorted_types:
        if road_type in ['highway.primary', 'highway.secondary', 'highway.tertiary']:
            print(f"  - {road_type}: {stats['count']} edges")
    
    print("\n" + "=" * 80)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
