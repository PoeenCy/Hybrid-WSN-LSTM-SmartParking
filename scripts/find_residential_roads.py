#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Find exact coordinates of residential roads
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

def main():
    print("=" * 80)
    print("FINDING RESIDENTIAL ROADS COORDINATES")
    print("=" * 80)
    
    print(f"\n[1] Loading network...")
    net = sumolib.net.readNet(NET_FILE)
    
    print(f"\n[2] Finding residential roads that allow passenger...")
    
    residential_lanes = []
    
    for edge in net.getEdges():
        if edge.getFunction() == 'internal':
            continue
        
        edge_type = edge.getType()
        if edge_type != 'highway.residential':
            continue
        
        for lane in edge.getLanes():
            if not lane.allows("passenger"):
                continue
            
            if lane.getLength() < 10:
                continue
            
            # Get coordinates
            shape = lane.getShape()
            all_x = [x for x, y in shape]
            all_y = [y for x, y in shape]
            
            min_x, max_x = min(all_x), max(all_x)
            min_y, max_y = min(all_y), max(all_y)
            
            residential_lanes.append({
                'lane_id': lane.getID(),
                'edge_id': edge.getID(),
                'length': lane.getLength(),
                'speed': lane.getSpeed(),
                'min_x': min_x,
                'max_x': max_x,
                'min_y': min_y,
                'max_y': max_y,
                'center_x': (min_x + max_x) / 2,
                'center_y': (min_y + max_y) / 2
            })
    
    if not residential_lanes:
        print("No residential lanes found!")
        return
    
    print(f"\nFound {len(residential_lanes)} residential lanes:")
    print("\n" + "=" * 80)
    
    for lane in residential_lanes:
        print(f"\nLane: {lane['lane_id']}")
        print(f"  Edge: {lane['edge_id']}")
        print(f"  Length: {lane['length']:.2f}m")
        print(f"  Speed: {lane['speed']:.2f}m/s ({lane['speed']*3.6:.1f} km/h)")
        print(f"  X range: {lane['min_x']:.2f} to {lane['max_x']:.2f}")
        print(f"  Y range: {lane['min_y']:.2f} to {lane['max_y']:.2f}")
        print(f"  Center: ({lane['center_x']:.2f}, {lane['center_y']:.2f})")
    
    # Calculate overall bounds
    all_min_x = min(l['min_x'] for l in residential_lanes)
    all_max_x = max(l['max_x'] for l in residential_lanes)
    all_min_y = min(l['min_y'] for l in residential_lanes)
    all_max_y = max(l['max_y'] for l in residential_lanes)
    
    # Add margins
    margin_x = (all_max_x - all_min_x) * 0.1
    margin_y = (all_max_y - all_min_y) * 0.1
    
    print("\n" + "=" * 80)
    print("RECOMMENDED BOUNDING BOX")
    print("=" * 80)
    
    print(f"\nEXACT (covers all residential roads):")
    print(f"MIN_X = {all_min_x:.2f}")
    print(f"MAX_X = {all_max_x:.2f}")
    print(f"MIN_Y = {all_min_y:.2f}")
    print(f"MAX_Y = {all_max_y:.2f}")
    
    print(f"\nWITH 10% MARGIN (recommended):")
    print(f"MIN_X = {all_min_x - margin_x:.2f}")
    print(f"MAX_X = {all_max_x + margin_x:.2f}")
    print(f"MIN_Y = {all_min_y - margin_y:.2f}")
    print(f"MAX_Y = {all_max_y + margin_y:.2f}")
    
    print(f"\nWITH 20% MARGIN (more area):")
    print(f"MIN_X = {all_min_x - margin_x*2:.2f}")
    print(f"MAX_X = {all_max_x + margin_x*2:.2f}")
    print(f"MIN_Y = {all_min_y - margin_y*2:.2f}")
    print(f"MAX_Y = {all_max_y + margin_y*2:.2f}")
    
    print("\n" + "=" * 80)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
