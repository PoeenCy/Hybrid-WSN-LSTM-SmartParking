import xml.etree.ElementTree as ET
import csv
import math
import os

# Paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
NET_FILE = os.path.join(PROJECT_ROOT, 'sumo_sim', 'map.net.xml')
ADD_FILE = os.path.join(PROJECT_ROOT, 'sumo_sim', 'parkings.add.xml')
OUTPUT_FILE = os.path.join(PROJECT_ROOT, 'data', 'network', 'parking_positions.csv')

def parse_shape(shape_str):
    points = []
    for coord in shape_str.split():
        if ',' in coord:
            x, y = map(float, coord.split(','))
            points.append((x, y))
    return points

def filter_passenger_lanes(net_file):
    """
    Parse .net.xml to get only passenger-allowed lanes
    """
    tree = ET.parse(net_file)
    root = tree.getroot()
    
    passenger_lanes = {} # lane_id -> shape
    
    # Iterate over edges
    for edge in root.findall('edge'):
        # Iterate over lanes
        for lane in edge.findall('lane'):
            lane_id = lane.get('id')
            allow = lane.get('allow')
            disallow = lane.get('disallow')
            shape = lane.get('shape')
            
            # Check permissions
            is_passenger = True
            if allow and 'passenger' not in allow:
                is_passenger = False
            if disallow and 'passenger' in disallow:
                is_passenger = False
                
            if is_passenger and shape:
                passenger_lanes[lane_id] = parse_shape(shape)
                
    return passenger_lanes

def interpolate_pos(shape, pos):
    """
    Get (x, y) at distance 'pos' along the shape
    """
    total_len = 0
    segments = []
    
    # Calculate lengths of segments
    for i in range(len(shape) - 1):
        p1 = shape[i]
        p2 = shape[i+1]
        dist = math.sqrt((p2[0]-p1[0])**2 + (p2[1]-p1[1])**2)
        segments.append((dist, p1, p2))
        total_len += dist
        
    if pos < 0: pos = 0
    if pos > total_len: pos = total_len
    
    # Find segment
    current_dist = 0
    for dist, p1, p2 in segments:
        if current_dist + dist >= pos:
            # Found segment
            ratio = (pos - current_dist) / dist
            x = p1[0] + (p2[0] - p1[0]) * ratio
            y = p1[1] + (p2[1] - p1[1]) * ratio
            return x, y
        current_dist += dist
        
    return shape[-1] # End of lane

def extract_parkings():
    print("1. Parsing Network file...")
    lanes = filter_passenger_lanes(NET_FILE)
    print(f"   Found {len(lanes)} passenger lanes.")
    
    print("2. Parsing Parking Area file...")
    tree = ET.parse(ADD_FILE)
    root = tree.getroot()
    
    parkings = []
    
    for pa in root.findall('parkingArea'):
        pid = pa.get('id')
        lane_id = pa.get('lane')
        start_pos = float(pa.get('startPos', 0))
        end_pos = float(pa.get('endPos', 0))
        
        # Calculate center position
        center_pos = (start_pos + end_pos) / 2
        
        if lane_id in lanes:
            x, y = interpolate_pos(lanes[lane_id], center_pos)
            parkings.append({
                'parking_id': pid,
                'x': round(x, 2),
                'y': round(y, 2)
            })
            
    print(f"   Extracted {len(parkings)} parking positions.")
    
    # Save CSV
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    
    # ADD RANDOM JITTER for realistic "messy" look
    import random
    random.seed(42)
    
    with open(OUTPUT_FILE, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['parking_id', 'x', 'y'])
        for p in parkings:
            # Add small random noise (+/- 2m) to avoid perfect lines
            x_noise = random.uniform(-2.0, 2.0)
            y_noise = random.uniform(-2.0, 2.0)
            
            writer.writerow([p['parking_id'], round(p['x'] + x_noise, 2), round(p['y'] + y_noise, 2)])
            
    print(f"3. Saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    extract_parkings()
