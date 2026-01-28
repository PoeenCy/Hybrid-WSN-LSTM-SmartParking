#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate SUMO Traffic - Direct Parking Approach
Tạo xe spawn TRỰC TIẾP tại parking areas (không cần routing)
Giải pháp cho vấn đề disconnected network
"""

import xml.etree.ElementTree as ET
import random
import os
import sys

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Configuration
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
PARKINGS_FILE = os.path.join(PROJECT_ROOT, "sumo_sim", "parkings.add.xml")
OUTPUT_FILE = os.path.join(PROJECT_ROOT, "sumo_sim", "flows_generated.rou.xml")
SIMULATION_TIME = 3600  # 1 hour
VEHICLES_PER_PARKING = 4  # 4 vehicles per parking = 400 total
RANDOM_SEED = 42

random.seed(RANDOM_SEED)


def parse_parkings(xml_file):
    """
    Đọc file parkings.add.xml để lấy danh sách parking areas
    Returns: List of (parking_id, lane)
    """
    tree = ET.parse(xml_file)
    root = tree.getroot()
    
    parkings = []
    for parking in root.findall('parkingArea'):
        pid = parking.get('id')
        lane = parking.get('lane')
        parkings.append((pid, lane))
    
    return parkings


def extract_edge_from_lane(lane):
    """
    Trích xuất edge từ lane name
    Ví dụ: '1145069202#2_0' -> '1145069202#2'
    """
    return lane.rsplit('_', 1)[0]


def generate_direct_traffic():
    """
    Tạo traffic với xe spawn trực tiếp tại parking areas
    Không cần routing - xe xuất hiện và đỗ ngay
    """
    print("=" * 80)
    print("SUMO TRAFFIC GENERATION - DIRECT PARKING APPROACH")
    print("=" * 80)
    
    # Load parkings
    print(f"\n[1] Loading parking areas: {PARKINGS_FILE}")
    parkings = parse_parkings(PARKINGS_FILE)
    print(f"  [OK] Loaded {len(parkings)} parking areas")
    
    # Create XML root
    root = ET.Element('routes')
    root.append(ET.Comment(' Generated with direct parking approach - no routing needed '))
    
    # Define vehicle type
    vtype = ET.SubElement(root, 'vType')
    vtype.set('id', 'car')
    vtype.set('vClass', 'passenger')
    vtype.set('length', '4.5')
    vtype.set('maxSpeed', '20')
    vtype.set('accel', '2.0')
    vtype.set('decel', '4.5')
    vtype.set('sigma', '0.5')
    vtype.set('color', '0,1,0')  # Green
    
    print(f"\n[2] Generating {VEHICLES_PER_PARKING} vehicles per parking...")
    
    vehicle_count = 0
    
    for parking_id, lane in parkings:
        edge = extract_edge_from_lane(lane)
        
        # Tạo VEHICLES_PER_PARKING vehicles cho mỗi parking
        for i in range(VEHICLES_PER_PARKING):
            vehicle_id = f"veh_{parking_id}_{i}"
            
            # Depart time: Phân bổ đều trong 3600s
            depart_time = random.randint(0, SIMULATION_TIME - 1)
            
            # Park duration: 15-45 phút
            park_duration = random.randint(900, 2700)
            
            # Create vehicle with route
            vehicle = ET.SubElement(root, 'vehicle')
            vehicle.set('id', vehicle_id)
            vehicle.set('type', 'car')
            vehicle.set('depart', str(depart_time))
            vehicle.set('departLane', 'best')
            vehicle.set('departSpeed', 'max')
            
            # Route: Chỉ có 1 edge (edge chứa parking)
            route = ET.SubElement(vehicle, 'route')
            route.set('edges', edge)
            
            # Stop at parking
            stop = ET.SubElement(vehicle, 'stop')
            stop.set('parkingArea', parking_id)
            stop.set('duration', str(park_duration))
            stop.set('parking', 'true')
            
            vehicle_count += 1
        
        if (parkings.index((parking_id, lane)) + 1) % 20 == 0:
            print(f"  Progress: {parkings.index((parking_id, lane)) + 1}/{len(parkings)} parkings processed...")
    
    print(f"\n[3] Writing output file: {OUTPUT_FILE}")
    
    # Write to file with pretty formatting
    tree = ET.ElementTree(root)
    ET.indent(tree, space='    ')
    tree.write(OUTPUT_FILE, encoding='UTF-8', xml_declaration=True)
    
    print(f"  [OK] Generated {vehicle_count} vehicles")
    print(f"  [OK] Saved to: {OUTPUT_FILE}")
    
    # Summary
    print(f"\n[4] Summary:")
    print(f"  Total parkings: {len(parkings)}")
    print(f"  Vehicles per parking: {VEHICLES_PER_PARKING}")
    print(f"  Total vehicles: {vehicle_count}")
    print(f"  Simulation time: {SIMULATION_TIME}s (1 hour)")
    print(f"  Expected occupancy: ~{VEHICLES_PER_PARKING * 100 / (SIMULATION_TIME / 1800):.0f}%")
    
    print("\n" + "=" * 80)
    print("[SUCCESS] TRAFFIC GENERATION COMPLETED!")
    print("=" * 80)
    print("\nNext steps:")
    print("1. Run SUMO simulation:")
    print("   python scripts/realtime_simulator.py")
    print("\n2. Or visualize in SUMO-GUI:")
    print("   python scripts/visualize_parkings_gui.py")


if __name__ == "__main__":
    try:
        generate_direct_traffic()
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
