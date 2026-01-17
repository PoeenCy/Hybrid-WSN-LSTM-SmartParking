#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Find Network Bounds and Suggest Bounding Box
Tìm tọa độ của mạng lưới và đề xuất bounding box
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
    print("NETWORK BOUNDS ANALYZER")
    print("=" * 80)
    
    print(f"\n[1] Loading network: {NET_FILE}")
    net = sumolib.net.readNet(NET_FILE)
    
    # Get all coordinates
    all_x = []
    all_y = []
    
    for edge in net.getEdges():
        if edge.getFunction() == 'internal':
            continue
        
        for lane in edge.getLanes():
            shape = lane.getShape()
            for x, y in shape:
                all_x.append(x)
                all_y.append(y)
    
    if not all_x:
        print("No coordinates found!")
        return
    
    min_x, max_x = min(all_x), max(all_x)
    min_y, max_y = min(all_y), max(all_y)
    
    center_x = (min_x + max_x) / 2
    center_y = (min_y + max_y) / 2
    
    width = max_x - min_x
    height = max_y - min_y
    
    print("\n" + "=" * 80)
    print("NETWORK BOUNDS")
    print("=" * 80)
    print(f"\nFull Network:")
    print(f"  X: {min_x:.2f}m to {max_x:.2f}m (width: {width:.2f}m)")
    print(f"  Y: {min_y:.2f}m to {max_y:.2f}m (height: {height:.2f}m)")
    print(f"  Center: ({center_x:.2f}, {center_y:.2f})")
    
    # Suggest different bounding boxes
    print("\n" + "=" * 80)
    print("SUGGESTED BOUNDING BOXES")
    print("=" * 80)
    
    # Option 1: Full network
    print(f"\n1. FULL NETWORK (all roads):")
    print(f"   MIN_X = {min_x:.2f}")
    print(f"   MAX_X = {max_x:.2f}")
    print(f"   MIN_Y = {min_y:.2f}")
    print(f"   MAX_Y = {max_y:.2f}")
    
    # Option 2: Center 80%
    margin_x = width * 0.1
    margin_y = height * 0.1
    print(f"\n2. CENTER 80% (exclude edges):")
    print(f"   MIN_X = {min_x + margin_x:.2f}")
    print(f"   MAX_X = {max_x - margin_x:.2f}")
    print(f"   MIN_Y = {min_y + margin_y:.2f}")
    print(f"   MAX_Y = {max_y - margin_y:.2f}")
    
    # Option 3: Center 60%
    margin_x = width * 0.2
    margin_y = height * 0.2
    print(f"\n3. CENTER 60% (campus core):")
    print(f"   MIN_X = {min_x + margin_x:.2f}")
    print(f"   MAX_X = {max_x - margin_x:.2f}")
    print(f"   MIN_Y = {min_y + margin_y:.2f}")
    print(f"   MAX_Y = {max_y - margin_y:.2f}")
    
    # Option 4: Center 40%
    margin_x = width * 0.3
    margin_y = height * 0.3
    print(f"\n4. CENTER 40% (very tight):")
    print(f"   MIN_X = {min_x + margin_x:.2f}")
    print(f"   MAX_X = {max_x - margin_x:.2f}")
    print(f"   MIN_Y = {min_y + margin_y:.2f}")
    print(f"   MAX_Y = {max_y - margin_y:.2f}")
    
    print("\n" + "=" * 80)
    print("HOW TO USE")
    print("=" * 80)
    print("\n1. Choose a bounding box option above")
    print("2. Open: scripts/generate_parking_areas.py")
    print("3. Update lines 30-33 with chosen values")
    print("4. Run: python scripts/generate_parking_areas.py")
    print("\n" + "=" * 80)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
