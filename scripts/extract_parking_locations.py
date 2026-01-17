#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extract Valid Parking Locations from SUMO Network
Only places parking on lanes that allow passenger vehicles
"""

import sumolib
import random
import os

# Configuration
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
NET_FILE = os.path.join(PROJECT_ROOT, 'sumo_sim', 'map.net.xml')
OUTPUT_POSITIONS_CSV = os.path.join(PROJECT_ROOT, 'data', 'parking_positions.csv')
OUTPUT_PARKINGS_XML = os.path.join(PROJECT_ROOT, 'sumo_sim', 'parkings.add.xml')
NUM_PARKING_SPOTS = 100
PARKING_LENGTH = 5.0
RANDOM_SEED = 42

def main():
    print("=" * 70)
    print("EXTRACTING VALID PARKING LOCATIONS")
    print("=" * 70)
    
    print(f"\n[1] Reading network: {NET_FILE}")
    
    if not os.path.exists(NET_FILE):
        print(f"❌ Error: File not found: {NET_FILE}")
        return

    net = sumolib.net.readNet(NET_FILE)
    eligible_lanes = []

    print("\n[2] Filtering lanes (only passenger-allowed)...")
    
    for edge in net.getEdges():
        # Skip internal edges (junctions)
        if edge.getFunction() != '':
            continue
            
        for lane in edge.getLanes():
            # Check lane length
            if lane.getLength() < PARKING_LENGTH * 2:
                continue
            
            # CRITICAL: Only select lanes that allow passenger vehicles
            if lane.allows("passenger"):
                eligible_lanes.append(lane)

    print(f"  Found {len(eligible_lanes)} eligible lanes for parking")

    if len(eligible_lanes) < NUM_PARKING_SPOTS:
        print(f"  ⚠️ Warning: Only {len(eligible_lanes)} lanes available, will reuse lanes")

    if len(eligible_lanes) == 0:
        print("  ❌ ERROR: No eligible lanes found!")
        return

    print(f"\n[3] Generating {NUM_PARKING_SPOTS} parking spots...")
    
    random.seed(RANDOM_SEED)
    parking_spots = []
    
    # Create XML file
    os.makedirs(os.path.dirname(OUTPUT_PARKINGS_XML), exist_ok=True)
    
    with open(OUTPUT_PARKINGS_XML, 'w') as f_xml:
        f_xml.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        f_xml.write('<additional>\n')
        f_xml.write('    <!-- Auto-generated parking areas on passenger-allowed lanes -->\n')
        f_xml.write(f'    <!-- Total spots: {NUM_PARKING_SPOTS} -->\n\n')
        
        for i in range(NUM_PARKING_SPOTS):
            # Randomly select an eligible lane
            lane = random.choice(eligible_lanes)
            lane_id = lane.getID()
            lane_len = lane.getLength()

            # Random position on lane (avoid first/last 5m)
            safe_start = max(5.0, 0)
            safe_end = max(lane_len - PARKING_LENGTH - 5.0, safe_start + PARKING_LENGTH)
            
            if safe_end <= safe_start:
                safe_start = 2.0
                safe_end = lane_len - 2.0
            
            start_pos = random.uniform(safe_start, safe_end - PARKING_LENGTH)
            end_pos = start_pos + PARKING_LENGTH
            
            p_id = f"P{i+1}"
            
            # Write parking area tag
            f_xml.write(f'    <parkingArea id="{p_id}" lane="{lane_id}" ')
            f_xml.write(f'startPos="{start_pos:.2f}" endPos="{end_pos:.2f}" ')
            f_xml.write(f'capacity="1"/>\n')
            
            # Calculate X, Y coordinates for WSN
            center_pos = (start_pos + end_pos) / 2.0
            x, y = sumolib.geomhelper.positionAtShapeOffset(lane.getShape(), center_pos)
            
            parking_spots.append(f"{p_id},{x:.2f},{y:.2f}")

        f_xml.write('</additional>\n')

    print(f"  Saved: {OUTPUT_PARKINGS_XML}")

    # Create CSV file
    os.makedirs(os.path.dirname(OUTPUT_POSITIONS_CSV), exist_ok=True)
    
    with open(OUTPUT_POSITIONS_CSV, 'w') as f_csv:
        f_csv.write("parking_id,x,y\n")
        for line in parking_spots:
            f_csv.write(line + "\n")

    print(f"  Saved: {OUTPUT_POSITIONS_CSV}")
    
    print("\n" + "=" * 70)
    print("PARKING LOCATIONS GENERATED!")
    print("=" * 70)
    print("\nNext steps:")
    print("1. Run: python scripts/generate_sumo_traffic.py")
    print("2. Run SUMO simulation")
    print("3. Check for parking events")

if __name__ == "__main__":
    main()
