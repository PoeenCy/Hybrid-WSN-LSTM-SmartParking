#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Check what roads exist in the specified bounding box
"""

import sys
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import sumolib
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
NET_FILE = os.path.join(PROJECT_ROOT, 'sumo_sim', 'map.net.xml')

# Target bounding box
MIN_X = 250.0
MAX_X = 900.0
MIN_Y = 200.0
MAX_Y = 600.0

def main():
    print("=" * 80)
    print(f"CHECKING ROADS IN BOUNDING BOX")
    print(f"X: {MIN_X} to {MAX_X}")
    print(f"Y: {MIN_Y} to {MAX_Y}")
    print("=" * 80)
    
    net = sumolib.net.readNet(NET_FILE)
    
    lanes_in_box = []
    
    for edge in net.getEdges():
        if edge.getFunction() == 'internal':
            continue
        
        for lane in edge.getLanes():
            shape = lane.getShape()
            
            # Check if ANY point is in bounds
            in_bounds = False
            for x, y in shape:
                if MIN_X <= x <= MAX_X and MIN_Y <= y <= MAX_Y:
                    in_bounds = True
                    break
            
            if not in_bounds:
                continue
            
            # Get lane info
            all_x = [x for x, y in shape]
            all_y = [y for x, y in shape]
            
            lanes_in_box.append({
                'lane_id': lane.getID(),
                'edge_type': edge.getType() or '(no type)',
                'length': lane.getLength(),
                'speed': lane.getSpeed(),
                'allows_passenger': lane.allows("passenger"),
                'min_x': min(all_x),
                'max_x': max(all_x),
                'min_y': min(all_y),
                'max_y': max(all_y)
            })
    
    print(f"\nFound {len(lanes_in_box)} lanes in bounding box:")
    print("\n" + "=" * 80)
    
    # Group by type
    by_type = {}
    for lane in lanes_in_box:
        t = lane['edge_type']
        if t not in by_type:
            by_type[t] = []
        by_type[t].append(lane)
    
    for road_type in sorted(by_type.keys()):
        lanes = by_type[road_type]
        print(f"\n{road_type}: {len(lanes)} lanes")
        
        # Show passenger-allowed lanes
        passenger_lanes = [l for l in lanes if l['allows_passenger'] and l['length'] >= 10]
        if passenger_lanes:
            print(f"  Passenger-allowed (>= 10m): {len(passenger_lanes)}")
            for lane in passenger_lanes[:3]:
                print(f"    - {lane['lane_id']}: {lane['length']:.1f}m, "
                      f"{lane['speed']:.1f}m/s ({lane['speed']*3.6:.0f} km/h)")
    
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    
    passenger_ok = [l for l in lanes_in_box if l['allows_passenger'] and l['length'] >= 10]
    print(f"\nTotal lanes with passenger access (>= 10m): {len(passenger_ok)}")
    
    if passenger_ok:
        speeds = [l['speed'] for l in passenger_ok]
        print(f"Speed range: {min(speeds):.1f} - {max(speeds):.1f} m/s "
              f"({min(speeds)*3.6:.0f} - {max(speeds)*3.6:.0f} km/h)")
        
        print(f"\nRecommended MAX_SPEED_LIMIT: {max(speeds) + 1:.1f} m/s")
    
    print("\n" + "=" * 80)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
