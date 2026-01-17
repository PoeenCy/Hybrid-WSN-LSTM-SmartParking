#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Parking Area Generator with STRICT SPATIAL FORCE
Cưỡng chế đặt bãi đỗ trong vùng target bất kể loại đường

Version: 4.0 - Strict Spatial Force
"""

import sumolib
import sumolib.geomhelper
import random
import os
import sys
import subprocess
from typing import List, Dict

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# ============================================================================
# STRICT SPATIAL FORCE CONFIGURATION
# ============================================================================
# CƯỠNG CHẾ: Chỉ chấp nhận đường trong vùng này, BẤT KỂ loại đường

TARGET_X_MIN = 250.0
TARGET_X_MAX = 900.0
TARGET_Y_MIN = 200.0
TARGET_Y_MAX = 600.0

print(f"""
{'='*80}
STRICT SPATIAL FORCE MODE
{'='*80}
Target Area (FORCED):
  X: {TARGET_X_MIN} to {TARGET_X_MAX}
  Y: {TARGET_Y_MIN} to {TARGET_Y_MAX}

Logic: ACCEPT ANY road inside target area
       REJECT ALL roads outside target area
{'='*80}
""")

# ============================================================================
# PATHS
# ============================================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)

NET_FILE = os.path.join(PROJECT_ROOT, 'sumo_sim', 'map.net.xml')
OUTPUT_PARKINGS_XML = os.path.join(PROJECT_ROOT, 'sumo_sim', 'parkings.add.xml')
OUTPUT_POSITIONS_CSV = os.path.join(PROJECT_ROOT, 'data', 'parking_positions.csv')
SUMO_CONFIG = os.path.join(PROJECT_ROOT, 'sumo_sim', 'my_sim.sumocfg')

# ============================================================================
# SETTINGS
# ============================================================================

NUM_PARKING_AREAS = 100
PARKING_LENGTH = 5.0
MIN_LANE_LENGTH = 5.0  # Nới lỏng để chấp nhận đường ngắn
EDGE_BUFFER = 0.5
RANDOM_SEED = 42
AUTO_LAUNCH_SUMO = True


# ============================================================================
# STRICT SPATIAL FILTERING
# ============================================================================

def is_edge_in_target_area(edge) -> bool:
    """
    Kiểm tra edge có nằm trong target area không.
    Chỉ cần TRUNG TÂM của edge nằm trong là OK.
    """
    try:
        lanes = edge.getLanes()
        if len(lanes) == 0:
            return False
        
        shape = lanes[0].getShape()
        if len(shape) == 0:
            return False
        
        # Lấy điểm giữa của shape
        mid_idx = len(shape) // 2
        center_x, center_y = shape[mid_idx]
        
        # Kiểm tra có nằm trong target không
        if (TARGET_X_MIN <= center_x <= TARGET_X_MAX and 
            TARGET_Y_MIN <= center_y <= TARGET_Y_MAX):
            return True
        
        return False
        
    except Exception as e:
        return False


def filter_lanes_strict_spatial(net) -> List:
    """
    Lọc lanes với STRICT SPATIAL FORCE.
    
    Logic:
    1. Kiểm tra vị trí TRƯỚC
    2. Nếu trong target area -> CHẤP NHẬN (bỏ qua mọi kiểm tra khác)
    3. Nếu ngoài target area -> LOẠI BỎ ngay
    """
    print("\n[2] Filtering with STRICT SPATIAL FORCE...")
    print(f"    Target area: X=[{TARGET_X_MIN}, {TARGET_X_MAX}], Y=[{TARGET_Y_MIN}, {TARGET_Y_MAX}]")
    print(f"    Min lane length: {MIN_LANE_LENGTH}m")
    print(f"    Logic: ACCEPT ALL roads inside target, REJECT ALL outside")
    
    eligible_lanes = []
    stats = {
        'total_edges': 0,
        'inside_target': 0,
        'outside_target': 0,
        'too_short': 0,
        'eligible': 0
    }
    
    for edge in net.getEdges():
        stats['total_edges'] += 1
        
        # Skip internal junctions
        if edge.getFunction() == 'internal':
            continue
        
        # CRITICAL: Check location FIRST
        if not is_edge_in_target_area(edge):
            stats['outside_target'] += 1
            continue
        
        # Edge is inside target area!
        stats['inside_target'] += 1
        
        # Get all lanes from this edge
        for lane in edge.getLanes():
            # Only check length (very relaxed)
            if lane.getLength() < MIN_LANE_LENGTH:
                stats['too_short'] += 1
                continue
            
            # ACCEPT THIS LANE (regardless of type, speed, or passenger permission)
            eligible_lanes.append(lane)
            stats['eligible'] += 1
    
    # Print results
    print(f"\n    Results:")
    print(f"    ├─ Total edges: {stats['total_edges']}")
    print(f"    ├─ Inside target area: {stats['inside_target']}")
    print(f"    ├─ Outside target area: {stats['outside_target']}")
    print(f"    ├─ Too short (< {MIN_LANE_LENGTH}m): {stats['too_short']}")
    print(f"    └─ ✓ ELIGIBLE LANES: {stats['eligible']}")
    
    if stats['eligible'] > 0:
        print(f"\n    Sample lanes (first 10):")
        for i, lane in enumerate(eligible_lanes[:10]):
            edge = lane.getEdge()
            shape = lane.getShape()
            center_x, center_y = shape[len(shape)//2]
            print(f"    {i+1}. {lane.getID()}: {lane.getLength():.1f}m, "
                  f"center=({center_x:.1f}, {center_y:.1f}), type={edge.getType() or 'none'}")
    
    return eligible_lanes


# ============================================================================
# PARKING GENERATION
# ============================================================================

def generate_parking_areas(eligible_lanes: List, num_areas: int) -> List[Dict]:
    """
    Tạo parking areas, cho phép lặp lại lanes nếu cần.
    """
    if len(eligible_lanes) == 0:
        raise ValueError(
            f"NO LANES FOUND in target area!\n"
            f"Target: X=[{TARGET_X_MIN}, {TARGET_X_MAX}], Y=[{TARGET_Y_MIN}, {TARGET_Y_MAX}]\n"
            f"Please check if this area contains any roads."
        )
    
    print(f"\n[3] Generating {num_areas} parking areas...")
    print(f"    Available lanes: {len(eligible_lanes)}")
    print(f"    Strategy: Allow multiple parkings per lane if needed")
    
    random.seed(RANDOM_SEED)
    parking_areas = []
    
    for i in range(num_areas):
        # Randomly select a lane (allow repeats)
        lane = random.choice(eligible_lanes)
        
        # Calculate position
        lane_length = lane.getLength()
        safe_start = EDGE_BUFFER
        safe_end = max(lane_length - EDGE_BUFFER, safe_start + PARKING_LENGTH)
        
        if safe_end - safe_start >= PARKING_LENGTH:
            start_pos = random.uniform(safe_start, safe_end - PARKING_LENGTH)
            end_pos = start_pos + PARKING_LENGTH
        else:
            start_pos = safe_start
            end_pos = min(safe_end, start_pos + PARKING_LENGTH)
        
        # Get coordinates
        try:
            center_pos = (start_pos + end_pos) / 2.0
            shape = lane.getShape()
            x, y = sumolib.geomhelper.positionAtShapeOffset(shape, center_pos)
        except:
            # Fallback to shape center
            shape = lane.getShape()
            mid_idx = len(shape) // 2
            x, y = shape[mid_idx]
        
        parking_area = {
            'id': f"P{i+1}",
            'lane_id': lane.getID(),
            'start_pos': start_pos,
            'end_pos': end_pos,
            'x': x,
            'y': y
        }
        
        parking_areas.append(parking_area)
    
    print(f"    ✓ Generated {len(parking_areas)} parking areas")
    
    # Show distribution
    lane_counts = {}
    for pa in parking_areas:
        lane_id = pa['lane_id']
        lane_counts[lane_id] = lane_counts.get(lane_id, 0) + 1
    
    print(f"\n    Distribution across {len(lane_counts)} unique lanes:")
    max_per_lane = max(lane_counts.values())
    for count in range(1, max_per_lane + 1):
        num_lanes = sum(1 for c in lane_counts.values() if c == count)
        if num_lanes > 0:
            print(f"    - {num_lanes} lanes with {count} parking(s)")
    
    return parking_areas


# ============================================================================
# FILE OUTPUT
# ============================================================================

def write_parkings_xml(parking_areas: List[Dict], output_path: str):
    """Write parking areas to XML."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        f.write('<additional>\n')
        f.write('    <!-- STRICT SPATIAL FORCE MODE -->\n')
        f.write(f'    <!-- Target: X=[{TARGET_X_MIN}, {TARGET_X_MAX}], Y=[{TARGET_Y_MIN}, {TARGET_Y_MAX}] -->\n')
        f.write(f'    <!-- Total: {len(parking_areas)} areas -->\n\n')
        
        for pa in parking_areas:
            f.write(f'    <parkingArea id="{pa["id"]}" ')
            f.write(f'lane="{pa["lane_id"]}" ')
            f.write(f'startPos="{pa["start_pos"]:.2f}" ')
            f.write(f'endPos="{pa["end_pos"]:.2f}" ')
            f.write(f'capacity="1" roadsideCapacity="0" onRoad="0"/>\n')
        
        f.write('</additional>\n')
    
    print(f"\n[4] ✓ XML: {output_path}")


def write_positions_csv(parking_areas: List[Dict], output_path: str):
    """Write parking coordinates to CSV."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('parking_id,x,y\n')
        for pa in parking_areas:
            f.write(f"{pa['id']},{pa['x']:.2f},{pa['y']:.2f}\n")
    
    print(f"[5] ✓ CSV: {output_path}")


# ============================================================================
# AUTO LAUNCH
# ============================================================================

def launch_sumo_gui():
    """Auto-launch SUMO-GUI."""
    if not AUTO_LAUNCH_SUMO:
        return
    
    print("\n[6] Launching SUMO-GUI...")
    
    try:
        if sys.platform == 'win32':
            wsl_path = SUMO_CONFIG.replace('\\', '/').replace('D:', '/mnt/d')
            cmd = f'wsl sumo-gui -c {wsl_path}'
            subprocess.Popen(cmd, shell=True, 
                           stdout=subprocess.DEVNULL, 
                           stderr=subprocess.DEVNULL)
            print(f"    ✓ SUMO-GUI launched!")
        else:
            cmd = f'sumo-gui -c {SUMO_CONFIG}'
            subprocess.Popen(cmd.split(), 
                           stdout=subprocess.DEVNULL, 
                           stderr=subprocess.DEVNULL)
            print(f"    ✓ SUMO-GUI launched!")
    except Exception as e:
        print(f"    ⚠️ Could not launch: {e}")


# ============================================================================
# MAIN
# ============================================================================

def main():
    print("=" * 80)
    print("PARKING AREA GENERATOR v4.0")
    print("STRICT SPATIAL FORCE MODE")
    print("=" * 80)
    
    # Load network
    print(f"\n[1] Loading network: {NET_FILE}")
    if not os.path.exists(NET_FILE):
        print(f"    ✗ File not found!")
        sys.exit(1)
    
    try:
        net = sumolib.net.readNet(NET_FILE)
        print(f"    ✓ Loaded {len(net.getEdges())} edges")
    except Exception as e:
        print(f"    ✗ Error: {e}")
        sys.exit(1)
    
    # Filter lanes with strict spatial force
    try:
        eligible_lanes = filter_lanes_strict_spatial(net)
        
        if len(eligible_lanes) == 0:
            print("\n" + "=" * 80)
            print("✗ CRITICAL ERROR: NO LANES IN TARGET AREA!")
            print("=" * 80)
            print(f"\nTarget area: X=[{TARGET_X_MIN}, {TARGET_X_MAX}], Y=[{TARGET_Y_MIN}, {TARGET_Y_MAX}]")
            print("\nPossible reasons:")
            print("1. Target area is outside the network bounds")
            print("2. Target area contains only pedestrian paths")
            print("3. Target coordinates are incorrect")
            print("\nSuggestions:")
            print("- Run: python scripts/find_network_bounds.py")
            print("- Check SUMO-GUI to see actual road locations")
            print("- Adjust TARGET_X/Y values at top of this script")
            sys.exit(1)
    
    except Exception as e:
        print(f"\n✗ Error filtering: {e}")
        sys.exit(1)
    
    # Generate parking areas
    try:
        parking_areas = generate_parking_areas(eligible_lanes, NUM_PARKING_AREAS)
    except Exception as e:
        print(f"\n✗ Error generating: {e}")
        sys.exit(1)
    
    # Write files
    try:
        write_parkings_xml(parking_areas, OUTPUT_PARKINGS_XML)
        write_positions_csv(parking_areas, OUTPUT_POSITIONS_CSV)
    except Exception as e:
        print(f"\n✗ Error writing files: {e}")
        sys.exit(1)
    
    # Launch SUMO
    launch_sumo_gui()
    
    # Summary
    print("\n" + "=" * 80)
    print("✓ SUCCESS!")
    print("=" * 80)
    print(f"\nGenerated {len(parking_areas)} parking areas")
    print(f"Target area: X=[{TARGET_X_MIN}, {TARGET_X_MAX}], Y=[{TARGET_Y_MIN}, {TARGET_Y_MAX}]")
    
    # Show coordinate range
    all_x = [pa['x'] for pa in parking_areas]
    all_y = [pa['y'] for pa in parking_areas]
    print(f"\nActual parking coordinates:")
    print(f"  X: {min(all_x):.2f} to {max(all_x):.2f}")
    print(f"  Y: {min(all_y):.2f} to {max(all_y):.2f}")
    
    print(f"\nFiles:")
    print(f"  - {OUTPUT_PARKINGS_XML}")
    print(f"  - {OUTPUT_POSITIONS_CSV}")
    
    if AUTO_LAUNCH_SUMO:
        print(f"\nSUMO-GUI should open automatically.")
        print(f"Look for RED parking areas on the map!")
    
    print("\n" + "=" * 80)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️ Interrupted")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
