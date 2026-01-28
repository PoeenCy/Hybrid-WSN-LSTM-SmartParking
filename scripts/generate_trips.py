#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate SUMO Traffic with TRIPS (not flows)
Generate exact number of vehicles to each parking area
"""

import xml.etree.ElementTree as ET
import random
import os

# Configuration
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
PARKINGS_FILE = os.path.join(PROJECT_ROOT, "sumo_sim", "parkings.add.xml")
OUTPUT_FILE = os.path.join(PROJECT_ROOT, "sumo_sim", "flows_generated.rou.xml")
SIMULATION_TIME = 3600  # 1 hour
VEHICLES_PER_PARKING = (3, 5)  # Min, Max vehicles per parking
RANDOM_SEED = 42

random.seed(RANDOM_SEED)

def parse_parkings(xml_file):
    """Parse parking areas from XML"""
    tree = ET.parse(xml_file)
    root = tree.getroot()
    
    parkings = []
    for parking in root.findall('.//parkingArea'):
        parking_id = parking.get('id')
        parking_lane = parking.get('lane')
        parkings.append((parking_id, parking_lane))
    
    return parkings

def extract_edge_from_lane(lane):
    """Extract edge from lane name"""
    return lane.rsplit('_', 1)[0]

def create_simple_route(target_edge):
    """Create a 2-3 edge route ending at target"""
    # Common edges in the map
    common_edges = [
        '-1144061041', '-1144061035', '-1144061033', '-1143905756#1',
        '-1145220880', '-1146059492#0', '-1154279493#0', '-1279195947#0',
        '709199721#5', '1145069202#2', '1146059501#2', '746537425#1'
    ]
    
    # Pick 1-2 random edges + target
    num_prefix = random.choice([1, 2])
    prefix_edges = random.sample(common_edges, num_prefix)
    return ' '.join(prefix_edges + [target_edge])

def main():
    print("=" * 70)
    print("GENERATING SUMO TRAFFIC WITH TRIPS")
    print("=" * 70)
    
    # Step 1: Read parking areas
    print(f"\n[1] Reading parking areas from {PARKINGS_FILE}...")
    parkings = parse_parkings(PARKINGS_FILE)
    print(f"  Found {len(parkings)} parking areas")
    
    # Step 2: Generate trips
    print(f"\n[2] Generating trips...")
    print(f"  Vehicles per parking: {VEHICLES_PER_PARKING[0]}-{VEHICLES_PER_PARKING[1]}")
    print(f"  Simulation time: {SIMULATION_TIME}s ({SIMULATION_TIME/60:.0f} minutes)")
    
    # Create XML root
    root = ET.Element('routes')
    
    # Add header comment
    comment_text = f' Generated trips for {len(parkings)} parking areas '
    root.append(ET.Comment(comment_text))
    
    # Add vType
    vtype = ET.SubElement(root, 'vType')
    vtype.set('id', 'car')
    vtype.set('vClass', 'passenger')
    vtype.set('length', '4.5')
    vtype.set('maxSpeed', '20')
    vtype.set('accel', '2.0')
    vtype.set('decel', '4.5')
    vtype.set('sigma', '0.5')
    vtype.set('speedFactor', 'normc(1.0,0.1,0.5,1.5)')
    vtype.set('color', '1,0,0')
    
    # Generate trips for each parking
    trip_id = 0
    total_trips = 0
    
    for parking_id, parking_lane in parkings:
        target_edge = extract_edge_from_lane(parking_lane)
        
        # Random number of vehicles for this parking
        num_vehicles = random.randint(VEHICLES_PER_PARKING[0], VEHICLES_PER_PARKING[1])
        
        for i in range(num_vehicles):
            # Random departure time (spread throughout simulation)
            depart_time = random.randint(0, int(SIMULATION_TIME * 0.8))  # First 80% of simulation
            
            # Parking duration (30-50 minutes)
            park_duration = random.randint(1800, 3000)
            
            # Create trip element
            trip = ET.SubElement(root, 'trip')
            trip.set('id', f'trip_{trip_id}')
            trip.set('type', 'car')
            trip.set('depart', str(depart_time))
            trip.set('from', random.choice([
                '-1144061041', '-1144061035', '-1143905756#1', 
                '-1145220880', '-1279195947#0'
            ]))
            trip.set('to', target_edge)
            trip.set('departLane', 'best')
            trip.set('departSpeed', 'max')
            
            # Add parking stop
            stop = ET.SubElement(trip, 'stop')
            stop.set('parkingArea', parking_id)
            stop.set('duration', str(park_duration))
            stop.set('parking', 'true')
            
            trip_id += 1
            total_trips += 1
    
    print(f"  Total trips generated: {total_trips}")
    
    # Step 3: Save
    print(f"\n[3] Saving to {OUTPUT_FILE}...")
    
    # Prettify XML
    def prettify_xml(elem, level=0):
        indent = "\n" + "    " * level
        if len(elem):
            if not elem.text or not elem.text.strip():
                elem.text = indent + "    "
            if not elem.tail or not elem.tail.strip():
                elem.tail = indent
            for child in elem:
                prettify_xml(child, level + 1)
            if not child.tail or not child.tail.strip():
                child.tail = indent
        else:
            if level and (not elem.tail or not elem.tail.strip()):
                elem.tail = indent
    
    prettify_xml(root)
    
    tree = ET.ElementTree(root)
    with open(OUTPUT_FILE, 'wb') as f:
        tree.write(f, encoding='UTF-8', xml_declaration=True)
    
    print(f"  Saved successfully!")
    
    # Step 4: Stats
    print(f"\n[4] Generated Statistics:")
    print(f"  Total trips: {total_trips}")
    print(f"  Total parking areas covered: {len(parkings)}")
    print(f"  Average trips per parking: {total_trips/len(parkings):.1f}")
    
    print("\n" + "=" * 70)
    print("TRAFFIC GENERATION COMPLETED!")
    print("=" * 70)
    print("\nNext step: Run SUMO simulation")
    print("  python scripts/realtime_simulator.py")

if __name__ == "__main__":
    main()
