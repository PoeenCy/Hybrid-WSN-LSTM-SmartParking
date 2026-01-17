#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Show details of selected parking lanes
"""

import sys
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import xml.etree.ElementTree as ET
import sumolib
import os

# Configuration
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
NET_FILE = os.path.join(PROJECT_ROOT, 'sumo_sim', 'map.net.xml')
PARKING_FILE = os.path.join(PROJECT_ROOT, 'sumo_sim', 'parkings.add.xml')

def main():
    print("=" * 80)
    print("PARKING LANES DETAILS")
    print("=" * 80)
    
    # Load network
    print(f"\n[1] Loading network: {NET_FILE}")
    net = sumolib.net.readNet(NET_FILE)
    
    # Load parking file
    print(f"[2] Loading parking areas: {PARKING_FILE}")
    tree = ET.parse(PARKING_FILE)
    root = tree.getroot()
    
    # Get unique lanes
    parking_lanes = set()
    for parking in root.findall('parkingArea'):
        lane_id = parking.get('lane')
        parking_lanes.add(lane_id)
    
    print(f"\n[3] Analyzing {len(parking_lanes)} unique parking lanes...")
    print("=" * 80)
    
    for lane_id in sorted(parking_lanes):
        try:
            lane = net.getLane(lane_id)
            edge = lane.getEdge()
            
            print(f"\nLane: {lane_id}")
            print(f"  Edge ID: {edge.getID()}")
            print(f"  Edge Type: {edge.getType() if edge.getType() else '(no type)'}")
            print(f"  Length: {lane.getLength():.2f}m")
            print(f"  Speed Limit: {lane.getSpeed():.2f}m/s ({lane.getSpeed()*3.6:.2f} km/h)")
            print(f"  Allows Passenger: {lane.allows('passenger')}")
            print(f"  Width: {lane.getWidth():.2f}m")
            
            # Count parkings on this lane
            count = sum(1 for p in root.findall('parkingArea') if p.get('lane') == lane_id)
            print(f"  Parking Areas: {count}")
            
        except Exception as e:
            print(f"\nLane: {lane_id}")
            print(f"  ERROR: {e}")
    
    print("\n" + "=" * 80)
    print(f"Total unique lanes: {len(parking_lanes)}")
    print(f"Total parking areas: {len(root.findall('parkingArea'))}")
    print("=" * 80)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
