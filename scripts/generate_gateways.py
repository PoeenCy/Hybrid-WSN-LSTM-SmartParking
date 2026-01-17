#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate Random Gateways in Appropriate Range
Tạo 4 Gateway ngẫu nhiên trong phạm vi phù hợp với vị trí nodes
"""

import os
import sys
import csv
import pandas as pd
import numpy as np
import random

# Fix encoding for Windows console
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# ============================================================
# CONFIGURATION
# ============================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, '..'))
DATA_DIR = os.path.join(PROJECT_ROOT, 'data')
NETWORK_DIR = os.path.join(DATA_DIR, 'network')

SENSORS_FILE = os.path.join(NETWORK_DIR, 'parking_positions.csv')
GATEWAYS_FILE = os.path.join(NETWORK_DIR, 'gateways.csv')

NUM_GATEWAYS = 4
MARGIN_RATIO = 0.15  # 15% margin from edges (gateways should be outside node cluster)
MIN_DISTANCE_BETWEEN_GWS = 300  # Minimum distance between gateways (meters)
MIN_DISTANCE_FROM_NODES = 100  # Minimum distance from nearest node (meters)
PREFER_OUTSIDE_NODES = True  # Prefer gateways outside node boundaries


# ============================================================
# FUNCTIONS
# ============================================================

def calculate_distance(x1, y1, x2, y2):
    """Calculate Euclidean distance"""
    return np.sqrt((x2 - x1)**2 + (y2 - y1)**2)


def is_valid_gateway_position(x, y, existing_gateways, sensors_df, min_distance_gw, min_distance_nodes):
    """Check if gateway position is valid (not too close to existing gateways or nodes)"""
    # Check distance to other gateways
    for gw_x, gw_y in existing_gateways:
        dist = calculate_distance(x, y, gw_x, gw_y)
        if dist < min_distance_gw:
            return False
    
    # Check distance to nodes
    if min_distance_nodes > 0:
        for _, node in sensors_df.iterrows():
            dist = calculate_distance(x, y, node['x'], node['y'])
            if dist < min_distance_nodes:
                return False
    
    return True


def generate_gateways_in_range(sensors_df, num_gateways, margin_ratio=0.15, min_distance_gw=300, min_distance_nodes=100, prefer_outside=True):
    """
    Generate random gateways within appropriate range.
    
    Strategy:
    1. Calculate bounding box of nodes
    2. Add small margin (5% by default)
    3. Generate gateways randomly but ensure minimum distance between them
    4. Prefer positions within node boundaries or near node clusters
    """
    # Get node coordinates
    x_coords = sensors_df['x'].values
    y_coords = sensors_df['y'].values
    
    # Calculate bounding box
    x_min, x_max = x_coords.min(), x_coords.max()
    y_min, y_max = y_coords.min(), y_coords.max()
    
    # Calculate ranges
    x_range = x_max - x_min
    y_range = y_max - y_min
    
    # Add margin - gateways should be outside node cluster
    margin_x = x_range * margin_ratio
    margin_y = y_range * margin_ratio
    
    # Calculate center
    center_x = (x_min + x_max) / 2
    center_y = (y_min + y_max) / 2
    
    if prefer_outside:
        # Place gateways outside node boundaries, distributed around the perimeter
        # Create a larger bounding box with margin
        valid_x_min = x_min - margin_x
        valid_x_max = x_max + margin_x
        valid_y_min = y_min - margin_y
        valid_y_max = y_max + margin_y
        
        # But prefer corners and edges (away from center)
        print(f"  Strategy: Place gateways around perimeter (outside node cluster)")
    else:
        valid_x_min = x_min - margin_x
        valid_x_max = x_max + margin_x
        valid_y_min = y_min - margin_y
        valid_y_max = y_max + margin_y
    
    print(f"\nNode coordinate range:")
    print(f"  X: {x_min:.1f} - {x_max:.1f} (range: {x_range:.1f}m)")
    print(f"  Y: {y_min:.1f} - {y_max:.1f} (range: {y_range:.1f}m)")
    print(f"\nValid gateway range (with {margin_ratio*100:.0f}% margin):")
    print(f"  X: {valid_x_min:.1f} - {valid_x_max:.1f}")
    print(f"  Y: {valid_y_min:.1f} - {valid_y_max:.1f}")
    
    # Generate gateways with better distribution - prefer corners and edges
    gateways = []
    max_attempts = 3000
    
    # Strategy: Place gateways at corners and edges (away from node cluster center)
    # Define preferred zones: corners and mid-edges
    preferred_zones = [
        # Corners (preferred - far from nodes)
        (valid_x_min, valid_x_min + margin_x * 0.5, valid_y_min, valid_y_min + margin_y * 0.5),  # Bottom-left corner
        (valid_x_max - margin_x * 0.5, valid_x_max, valid_y_min, valid_y_min + margin_y * 0.5),  # Bottom-right corner
        (valid_x_min, valid_x_min + margin_x * 0.5, valid_y_max - margin_y * 0.5, valid_y_max),  # Top-left corner
        (valid_x_max - margin_x * 0.5, valid_x_max, valid_y_max - margin_y * 0.5, valid_y_max),  # Top-right corner
    ]
    
    # If more than 4 gateways, add mid-edge zones
    if num_gateways > 4:
        preferred_zones.extend([
            ((valid_x_min + valid_x_max) / 2 - margin_x * 0.3, (valid_x_min + valid_x_max) / 2 + margin_x * 0.3, valid_y_min, valid_y_min + margin_y * 0.5),  # Bottom edge
            ((valid_x_min + valid_x_max) / 2 - margin_x * 0.3, (valid_x_min + valid_x_max) / 2 + margin_x * 0.3, valid_y_max - margin_y * 0.5, valid_y_max),  # Top edge
            (valid_x_min, valid_x_min + margin_x * 0.5, (valid_y_min + valid_y_max) / 2 - margin_y * 0.3, (valid_y_min + valid_y_max) / 2 + margin_y * 0.3),  # Left edge
            (valid_x_max - margin_x * 0.5, valid_x_max, (valid_y_min + valid_y_max) / 2 - margin_y * 0.3, (valid_y_min + valid_y_max) / 2 + margin_y * 0.3),  # Right edge
        ])
    
    for i in range(num_gateways):
        attempts = 0
        zone = preferred_zones[i % len(preferred_zones)]  # Cycle through zones
        
        while attempts < max_attempts:
            if i < len(preferred_zones):
                # Use zone-based placement (prefer corners/edges)
                zx_min, zx_max, zy_min, zy_max = zone
                x = random.uniform(zx_min, zx_max)
                y = random.uniform(zy_min, zy_max)
            else:
                # For additional gateways, place at perimeter
                # Randomly choose an edge
                edge = random.choice(['top', 'bottom', 'left', 'right'])
                if edge == 'top':
                    x = random.uniform(valid_x_min, valid_x_max)
                    y = random.uniform(valid_y_max - margin_y * 0.5, valid_y_max)
                elif edge == 'bottom':
                    x = random.uniform(valid_x_min, valid_x_max)
                    y = random.uniform(valid_y_min, valid_y_min + margin_y * 0.5)
                elif edge == 'left':
                    x = random.uniform(valid_x_min, valid_x_min + margin_x * 0.5)
                    y = random.uniform(valid_y_min, valid_y_max)
                else:  # right
                    x = random.uniform(valid_x_max - margin_x * 0.5, valid_x_max)
                    y = random.uniform(valid_y_min, valid_y_max)
            
            # Check if position is valid
            if is_valid_gateway_position(x, y, gateways, sensors_df, min_distance_gw, min_distance_nodes):
                gateways.append((x, y))
                # Calculate distance to nearest node
                min_node_dist = float('inf')
                for _, node in sensors_df.iterrows():
                    dist = calculate_distance(x, y, node['x'], node['y'])
                    min_node_dist = min(min_node_dist, dist)
                print(f"  Gateway {i+1}: ({x:.1f}, {y:.1f}) - Distance to nearest node: {min_node_dist:.1f}m")
                break
            
            attempts += 1
        
        if attempts >= max_attempts:
            print(f"  WARNING: Could not find valid position for Gateway {i+1} after {max_attempts} attempts")
            print(f"  Using fallback: corner position")
            # Fallback: use a corner
            corners = [
                (valid_x_min, valid_y_min),  # Bottom-left
                (valid_x_max, valid_y_min),  # Bottom-right
                (valid_x_min, valid_y_max),  # Top-left
                (valid_x_max, valid_y_max),   # Top-right
            ]
            x, y = corners[i % len(corners)]
            gateways.append((x, y))
    
    return gateways


# ============================================================
# MAIN
# ============================================================

def main():
    """Main function"""
    print("="*80)
    print("GENERATE RANDOM GATEWAYS IN APPROPRIATE RANGE")
    print("="*80)
    
    # Load sensors
    print("\n[1] Loading sensor positions...")
    if not os.path.exists(SENSORS_FILE):
        print(f"  ERROR: Sensors file not found: {SENSORS_FILE}")
        sys.exit(1)
    
    sensors_df = pd.read_csv(SENSORS_FILE)
    print(f"  Loaded {len(sensors_df)} sensor nodes")
    
    # Generate gateways
    print(f"\n[2] Generating {NUM_GATEWAYS} gateways...")
    gateways = generate_gateways_in_range(
        sensors_df, 
        NUM_GATEWAYS, 
        margin_ratio=MARGIN_RATIO,
        min_distance_gw=MIN_DISTANCE_BETWEEN_GWS,
        min_distance_nodes=MIN_DISTANCE_FROM_NODES,
        prefer_outside=PREFER_OUTSIDE_NODES
    )
    
    # Save to CSV
    print(f"\n[3] Saving gateways to {GATEWAYS_FILE}...")
    os.makedirs(NETWORK_DIR, exist_ok=True)
    
    with open(GATEWAYS_FILE, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['gateway_id', 'x', 'y'])
        for i, (x, y) in enumerate(gateways, 1):
            writer.writerow([f'GW{i}', x, y])
    
    print(f"  [OK] Saved {NUM_GATEWAYS} gateways")
    
    # Display summary
    print("\n" + "="*80)
    print("GATEWAY GENERATION COMPLETED!")
    print("="*80)
    print(f"\nGenerated {NUM_GATEWAYS} gateways:")
    for i, (x, y) in enumerate(gateways, 1):
        print(f"  GW{i}: ({x:.1f}, {y:.1f})")
    print(f"\nFile saved: {GATEWAYS_FILE}")
    print("="*80)


if __name__ == "__main__":
    try:
        # Set random seed for reproducibility (can be changed)
        random.seed(42)
        np.random.seed(42)
        main()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
