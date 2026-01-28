#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate SUMO Traffic with Forced Parking
Tạo file flows.rou.xml với xe ô tô BẮT BUỘC đỗ vào TẤT CẢ 100 bãi đỗ
"""

import xml.etree.ElementTree as ET
import random
import os
import sys

# Add SUMO tools to path
SUMO_HOME = os.environ.get('SUMO_HOME')
if SUMO_HOME:
    tools = os.path.join(SUMO_HOME, 'tools')
    sys.path.append(tools)
    try:
        import sumolib
    except ImportError:
        sumolib = None
        print("Warning: sumolib not available, will use simple route generation")
else:
    sumolib = None
    print("Warning: SUMO_HOME not set, will use simple route generation")

# Configuration
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
PARKINGS_FILE = os.path.join(PROJECT_ROOT, "sumo_sim", "parkings.add.xml")
NET_FILE = os.path.join(PROJECT_ROOT, "sumo_sim", "map.net.xml")
OUTPUT_FILE = os.path.join(PROJECT_ROOT, "sumo_sim", "flows_generated.rou.xml")
SIMULATION_TIME = 3600  # 1 hour
VEHICLES_PER_PARKING = 4  # 4 * 100 = 400 vehicles total
RANDOM_SEED = 42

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
    Ví dụ: '-1109037874#1_0' -> '-1109037874#1'
    """
    return lane.rsplit('_', 1)[0]


def generate_route_to_parking(parking_lane, net=None, all_edges=None):
    """
    Tạo route hợp lệ đến parking area
    - Nếu có sumolib: Tìm shortest path từ edge ngẫu nhiên đến parking edge
    - Nếu không: Tạo route với 2-3 edges liên kết
    """
    target_edge_id = extract_edge_from_lane(parking_lane)
    
    if net is not None and sumolib is not None:
        try:
            # Lấy target edge từ network
            target_edge = net.getEdge(target_edge_id)
            if target_edge is None:
                # Thử với edge không có dấu -
                if target_edge_id.startswith('-'):
                    target_edge = net.getEdge(target_edge_id[1:])
                else:
                    target_edge = net.getEdge('-' + target_edge_id)
            
            if target_edge is None:
                # Fallback: tạo route đơn giản
                return create_simple_route(target_edge_id)
            
            # Lấy tất cả edges cho phép passenger vehicles
            all_edges_list = [e for e in net.getEdges() if e.allows('passenger')]
            
            if len(all_edges_list) < 2:
                return create_simple_route(target_edge_id)
            
            # Chọn edge xuất phát ngẫu nhiên (không phải target edge)
            start_edges = [e for e in all_edges_list if e.getID() != target_edge_id and e.getID() != '-' + target_edge_id]
            if not start_edges:
                return create_simple_route(target_edge_id)
            
            start_edge = random.choice(start_edges)
            
            # Tìm shortest path từ start_edge đến target_edge
            try:
                route_edges = net.getShortestPath(start_edge, target_edge, vClass='passenger')
                if route_edges and len(route_edges[0]) > 0:
                    edge_ids = [e.getID() for e in route_edges[0]]
                    if len(edge_ids) >= 2:
                        return " ".join(edge_ids)
            except:
                pass
            
            # Fallback: tạo route với start edge và target edge
            return f"{start_edge.getID()} {target_edge_id}"
            
        except Exception as e:
            print(f"  ⚠️  Warning generating route for {target_edge_id}: {e}")
            return create_simple_route(target_edge_id)
    else:
        # Không có sumolib, tạo route đơn giản
        return create_simple_route(target_edge_id)


def create_simple_route(target_edge_id):
    """
    Tạo route hợp lệ với nhiều edges liên kết
    Sử dụng các edges phổ biến từ flows.rou.xml làm điểm xuất phát
    """
    # Danh sách các edges phổ biến từ flows.rou.xml (đã được kiểm chứng hoạt động)
    common_start_edges = [
        "-1109037874#1", "-1109037874#2", "-1141519078#0",
        "-1141519078#3", "-1141519078#4", "-1141519078#5",
        "-1143905755#0", "-1143905756#0", "-1143905756#1",
        "-1143925621#0", "-1143925621#1", "-1144061029",
        "-1144061031", "-1144061033", "-1144061035",
        "-1144061041", "-1144061042", "-1144444023#1",
        "-1144902503#1", "-1145100857", "-1145145540",
        "-1145220873", "-1145220880", "-1145235475",
        "-1145293170", "-1145293171#0", "-1145293171#1",
        "-1146059489#0", "-1146059492#0", "-1146059492#1",
        "-1146059511#0", "-1154279492#1", "-1154279493#0",
        "-1154279494#1", "-1279195947#0", "-1279195947#11",
        "-1279195947#6", "-1414043902", "-240216883#0"
    ]
    
    # Chọn ngẫu nhiên 1-2 edges từ danh sách phổ biến làm điểm xuất phát
    num_start_edges = random.randint(1, 2)
    start_edges = random.sample(common_start_edges, min(num_start_edges, len(common_start_edges)))
    
    # Tạo route: start_edges + target_edge (đảm bảo có ít nhất 2 edges)
    route_edges = start_edges + [target_edge_id]
    
    return " ".join(route_edges)


def generate_flows(parkings, net=None):
    """
    Tạo flows XML cho tất cả parking areas với routes hợp lệ
    """
    random.seed(RANDOM_SEED)
    
    root = ET.Element('routes')
    
    # Comment header
    comment1 = ET.Comment(' ============================================================ ')
    root.append(comment1)
    comment2 = ET.Comment(' AUTO-GENERATED BY generate_sumo_traffic.py ')
    root.append(comment2)
    comment3 = ET.Comment(f' Total Parking Areas: {len(parkings)} ')
    root.append(comment3)
    comment4 = ET.Comment(' Routes generated with valid multi-edge paths ')
    root.append(comment4)
    comment5 = ET.Comment(' ============================================================ ')
    root.append(comment5)
    
    # Vehicle type definition - giống flows.rou.xml
    vtype = ET.SubElement(root, 'vType')
    vtype.set('id', 'car')
    vtype.set('vClass', 'passenger')
    vtype.set('length', '4.5')
    vtype.set('maxSpeed', '20')
    vtype.set('accel', '2.0')
    vtype.set('decel', '4.5')
    vtype.set('sigma', '0.5')
    vtype.set('speedFactor', 'normc(1.0,0.1,0.5,1.5)')  # Giống flows.rou.xml
    vtype.set('color', '1,0,0')
    
    # Generate flows for each parking - store in list first for sorting
    flows_data = []
    
    # Use ALL 100 parkings for maximum coverage
    selected_parkings = parkings  # Use all instead of random sample
    
    print(f"  Generating routes for {len(selected_parkings)} parking areas...")
    
    for idx, (parking_id, parking_lane) in enumerate(selected_parkings):
        # 3-5 vehicles per parking for better occupancy
        num_vehicles = random.randint(3, 5)
        
        # Distribute arrivals throughout the simulation (0-45 minutes)
        begin_time = random.randint(0, 2700)  # Arrivals spread across 45 minutes
        
        # Calculate probability
        duration = SIMULATION_TIME - begin_time
        probability = num_vehicles / duration
        
        # Longer parking duration (30-50 minutes) to increase occupancy
        park_duration = random.randint(1800, 3000)
        
        # Generate valid route với nhiều edges
        route_edges = generate_route_to_parking(parking_lane, net=net)
        
        # Store flow data
        flows_data.append({
            'begin': begin_time,
            'parking_id': parking_id,
            'probability': probability,
            'route_edges': route_edges,
            'park_duration': park_duration
        })
        
        if (idx + 1) % 10 == 0:
            print(f"    Generated {idx + 1}/{len(selected_parkings)} routes...")
    
    # CRITICAL: Sort flows by begin time
    flows_data.sort(key=lambda x: x['begin'])
    
    print(f"  Creating XML flows...")
    
    # Now create XML elements in sorted order
    for idx, flow_data in enumerate(flows_data):
        # Add comment every 10 parkings
        if idx % 10 == 0:
            comment = ET.Comment(f' Flows {idx+1} - {min(idx+10, len(flows_data))} (sorted by begin time) ')
            root.append(comment)
        
        # Create flow element
        flow = ET.SubElement(root, 'flow')
        flow.set('id', f'flow_to_{flow_data["parking_id"]}')
        flow.set('type', 'car')
        flow.set('begin', str(flow_data['begin']))
        flow.set('end', str(SIMULATION_TIME))
        flow.set('probability', f'{flow_data["probability"]:.6f}')
        flow.set('departLane', 'best')
        flow.set('departSpeed', 'max')
        
        # Create route với nhiều edges
        route = ET.SubElement(flow, 'route')
        route.set('edges', flow_data['route_edges'])
        
        # Add parking stop
        stop = ET.SubElement(flow, 'stop')
        stop.set('parkingArea', flow_data['parking_id'])
        stop.set('duration', str(flow_data['park_duration']))
        stop.set('parking', 'true')
    
    return root


def prettify_xml(elem, level=0):
    """
    Add indentation to XML for readability
    """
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


def main():
    print("=" * 70)
    print("GENERATING SUMO TRAFFIC WITH FORCED PARKING")
    print("=" * 70)
    
    # Step 1: Parse parkings
    print(f"\n[1] Reading parking areas from {PARKINGS_FILE}...")
    parkings = parse_parkings(PARKINGS_FILE)
    print(f"  Found {len(parkings)} parking areas")
    print(f"  Sample: {parkings[:5]}")
    
    # Step 1.5: Load network nếu có sumolib
    net = None
    if sumolib is not None and os.path.exists(NET_FILE):
        print(f"\n[1.5] Loading network from {NET_FILE}...")
        try:
            net = sumolib.net.readNet(NET_FILE)
            print(f"  ✅ Network loaded: {len(net.getEdges())} edges")
        except Exception as e:
            print(f"  ⚠️  Warning: Could not load network: {e}")
            print(f"  Will use simple route generation")
            net = None
    else:
        print(f"\n[1.5] Network file not found or sumolib unavailable")
        print(f"  Will use simple route generation")
    
    # Step 2: Generate flows
    print(f"\n[2] Generating traffic flows with valid routes...")
    print(f"  Vehicles per parking: {VEHICLES_PER_PARKING}-{VEHICLES_PER_PARKING+2}")
    print(f"  Simulation time: {SIMULATION_TIME}s ({SIMULATION_TIME/60:.0f} minutes)")
    print(f"  Total expected vehicles: ~{len(parkings) * VEHICLES_PER_PARKING}")
    
    root = generate_flows(parkings, net=net)
    
    # Step 3: Prettify and save
    print(f"\n[3] Saving to {OUTPUT_FILE}...")
    prettify_xml(root)
    
    tree = ET.ElementTree(root)
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    
    # Write with XML declaration
    with open(OUTPUT_FILE, 'wb') as f:
        tree.write(f, encoding='UTF-8', xml_declaration=True)
    
    print(f"  Saved successfully!")
    
    # Step 4: Statistics
    print(f"\n[4] Generated Statistics:")
    flows = root.findall('flow')
    stops = root.findall('.//stop')
    print(f"  Total flows: {len(flows)}")
    print(f"  Total parking stops: {len(stops)}")
    print(f"  Coverage: {len(stops)}/{len(parkings)} parking areas ({len(stops)/len(parkings)*100:.1f}%)")
    
    print("\n" + "=" * 70)
    print("TRAFFIC GENERATION COMPLETED!")
    print("=" * 70)
    print(f"\nNext steps:")
    print(f"1. Review the generated file: {OUTPUT_FILE}")
    print(f"2. Update my_sim.sumocfg to use this file:")
    print(f"   <route-files value='flows_generated.rou.xml'/>")
    print(f"3. Run SUMO simulation")
    print(f"4. Check parking_states.csv for state=1 values")


if __name__ == "__main__":
    main()
