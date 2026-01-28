#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validate Parking Routes
Kiểm tra tất cả routes trong flows_generated.rou.xml có thể đến parking areas không
"""

import os
import sys
import xml.etree.ElementTree as ET

# Add SUMO tools to path
SUMO_HOME = os.environ.get('SUMO_HOME')
if SUMO_HOME:
    tools = os.path.join(SUMO_HOME, 'tools')
    sys.path.append(tools)
    try:
        import sumolib
    except ImportError:
        print("ERROR: Cannot import sumolib. Please set SUMO_HOME correctly.")
        sys.exit(1)
else:
    print("ERROR: SUMO_HOME environment variable not set.")
    sys.exit(1)

# Configuration
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
NET_FILE = os.path.join(PROJECT_ROOT, "sumo_sim", "map.net.xml")
ROUTES_FILE = os.path.join(PROJECT_ROOT, "sumo_sim", "flows_generated.rou.xml")
PARKINGS_FILE = os.path.join(PROJECT_ROOT, "sumo_sim", "parkings.add.xml")
REPORT_FILE = os.path.join(PROJECT_ROOT, "results", "route_validation.txt")


def extract_edge_from_lane(lane):
    """Extract edge ID from lane name"""
    return lane.rsplit('_', 1)[0]


def load_parkings(xml_file):
    """Load parking areas from XML"""
    tree = ET.parse(xml_file)
    root = tree.getroot()
    
    parkings = {}
    for parking in root.findall('parkingArea'):
        pid = parking.get('id')
        lane = parking.get('lane')
        edge = extract_edge_from_lane(lane)
        parkings[pid] = {'lane': lane, 'edge': edge}
    
    return parkings


def load_trips(xml_file):
    """Load trips from XML"""
    tree = ET.parse(xml_file)
    root = tree.getroot()
    
    trips = []
    for trip in root.findall('trip'):
        trip_id = trip.get('id')
        from_edge = trip.get('from')
        to_edge = trip.get('to')
        
        # Find parking area in stop element
        stop = trip.find('stop')
        parking_id = stop.get('parkingArea') if stop is not None else None
        
        trips.append({
            'id': trip_id,
            'from': from_edge,
            'to': to_edge,
            'parking': parking_id
        })
    
    return trips


def validate_route(net, from_edge_id, to_edge_id):
    """
    Validate if route from_edge -> to_edge is valid
    Returns: (is_valid, route_length, error_message)
    """
    try:
        # Get edges
        from_edge = net.getEdge(from_edge_id)
        to_edge = net.getEdge(to_edge_id)
        
        if from_edge is None:
            return (False, 0, f"Start edge '{from_edge_id}' not found")
        
        if to_edge is None:
            return (False, 0, f"Target edge '{to_edge_id}' not found")
        
        # Find shortest path
        route = net.getShortestPath(from_edge, to_edge, vClass='passenger')
        
        if route and route[0] and len(route[0]) > 0:
            route_length = len(route[0])
            return (True, route_length, None)
        else:
            return (False, 0, f"No path found from '{from_edge_id}' to '{to_edge_id}'")
            
    except Exception as e:
        return (False, 0, f"Exception: {str(e)}")


def main():
    """Main validation function"""
    print("=" * 80)
    print("SUMO PARKING ROUTES VALIDATION")
    print("=" * 80)
    
    # Load network
    print(f"\n[1] Loading SUMO network: {NET_FILE}")
    if not os.path.exists(NET_FILE):
        print(f"ERROR: Network file not found: {NET_FILE}")
        return
    
    net = sumolib.net.readNet(NET_FILE)
    print(f"  ✅ Loaded {len(net.getEdges())} edges")
    
    # Load parkings
    print(f"\n[2] Loading parking areas: {PARKINGS_FILE}")
    parkings = load_parkings(PARKINGS_FILE)
    print(f"  ✅ Loaded {len(parkings)} parking areas")
    
    # Load trips
    print(f"\n[3] Loading trips: {ROUTES_FILE}")
    trips = load_trips(ROUTES_FILE)
    print(f"  ✅ Loaded {len(trips)} trips")
    
    # Validate routes
    print(f"\n[4] Validating routes...")
    valid_count = 0
    invalid_count = 0
    validation_results = []
    
    for i, trip in enumerate(trips):
        if (i + 1) % 50 == 0:
            print(f"  Progress: {i+1}/{len(trips)} trips validated...")
        
        is_valid, route_length, error = validate_route(
            net, trip['from'], trip['to']
        )
        
        if is_valid:
            valid_count += 1
            validation_results.append({
                'trip_id': trip['id'],
                'parking': trip['parking'],
                'status': 'VALID',
                'route_length': route_length,
                'error': None
            })
        else:
            invalid_count += 1
            validation_results.append({
                'trip_id': trip['id'],
                'parking': trip['parking'],
                'status': 'INVALID',
                'route_length': 0,
                'error': error
            })
            print(f"  ❌ {trip['id']}: {error}")
    
    # Summary
    print(f"\n[5] Validation Summary:")
    print(f"  ✅ Valid routes: {valid_count}/{len(trips)} ({valid_count/len(trips)*100:.1f}%)")
    print(f"  ❌ Invalid routes: {invalid_count}/{len(trips)} ({invalid_count/len(trips)*100:.1f}%)")
    
    # Save report
    print(f"\n[6] Saving validation report: {REPORT_FILE}")
    os.makedirs(os.path.dirname(REPORT_FILE), exist_ok=True)
    
    with open(REPORT_FILE, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("SUMO PARKING ROUTES VALIDATION REPORT\n")
        f.write("=" * 80 + "\n\n")
        
        f.write(f"Total trips: {len(trips)}\n")
        f.write(f"Valid routes: {valid_count} ({valid_count/len(trips)*100:.1f}%)\n")
        f.write(f"Invalid routes: {invalid_count} ({invalid_count/len(trips)*100:.1f}%)\n\n")
        
        if invalid_count > 0:
            f.write("=" * 80 + "\n")
            f.write("INVALID ROUTES DETAILS\n")
            f.write("=" * 80 + "\n\n")
            
            for result in validation_results:
                if result['status'] == 'INVALID':
                    f.write(f"Trip ID: {result['trip_id']}\n")
                    f.write(f"  Parking: {result['parking']}\n")
                    f.write(f"  Error: {result['error']}\n\n")
    
    print(f"  ✅ Report saved")
    
    print("\n" + "=" * 80)
    if invalid_count == 0:
        print("✅ ALL ROUTES ARE VALID!")
    else:
        print(f"⚠️  WARNING: {invalid_count} invalid routes found. Check report for details.")
    print("=" * 80)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
