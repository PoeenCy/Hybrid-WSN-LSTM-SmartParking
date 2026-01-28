#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SUMO-GUI Parking Visualization
Launch SUMO-GUI với parking areas được highlight
"""

import os
import sys
import subprocess
import xml.etree.ElementTree as ET

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Configuration
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
SUMO_SIM_DIR = os.path.join(PROJECT_ROOT, "sumo_sim")
CONFIG_FILE = os.path.join(SUMO_SIM_DIR, "my_sim.sumocfg")
GUI_SETTINGS_FILE = os.path.join(SUMO_SIM_DIR, "gui_settings.xml")


def create_gui_settings():
    """
    Create SUMO GUI settings to highlight parking areas
    """
    settings = """<?xml version="1.0" encoding="UTF-8"?>
<viewsettings>
    <scheme name="parking_view">
        <!-- Parking areas: Red, thick lines -->
        <parkingArea color="1,0,0" width="5.0"/>
        
        <!-- Vehicles: Green -->
        <vehicle color="0,1,0" width="2.0"/>
        
        <!-- Lanes: Light gray -->
        <lane color="0.8,0.8,0.8" width="1.0"/>
        
        <!-- Edges: Dark gray -->
        <edge color="0.5,0.5,0.5" width="1.0"/>
        
        <!-- Background: White -->
        <background backgroundColor="1,1,1"/>
    </scheme>
    
    <!-- Default view settings -->
    <delay value="50"/>
    <viewport zoom="150.0" x="575.0" y="400.0"/>
    <scheme name="parking_view"/>
</viewsettings>
"""
    
    with open(GUI_SETTINGS_FILE, 'w', encoding='utf-8') as f:
        f.write(settings)
    
    print(f"[OK] Created GUI settings: {GUI_SETTINGS_FILE}")


def count_parkings():
    """Count parking areas in parkings.add.xml"""
    parkings_file = os.path.join(SUMO_SIM_DIR, "parkings.add.xml")
    
    if not os.path.exists(parkings_file):
        return 0
    
    tree = ET.parse(parkings_file)
    root = tree.getroot()
    return len(root.findall('parkingArea'))


def launch_sumo_gui():
    """Launch SUMO-GUI with parking visualization"""
    
    # Check if SUMO_HOME is set
    sumo_home = os.environ.get('SUMO_HOME')
    if not sumo_home:
        print("[WARNING] SUMO_HOME not set. Trying to find sumo-gui in PATH...")
        sumo_gui_cmd = "sumo-gui"
    else:
        sumo_gui_cmd = os.path.join(sumo_home, "bin", "sumo-gui")
        if sys.platform == "win32":
            sumo_gui_cmd += ".exe"
    
    # Check if config file exists
    if not os.path.exists(CONFIG_FILE):
        print(f"[ERROR] Config file not found: {CONFIG_FILE}")
        return
    
    # Create GUI settings
    create_gui_settings()
    
    # Count parkings
    num_parkings = count_parkings()
    
    # Build command
    cmd = [
        sumo_gui_cmd,
        "-c", CONFIG_FILE,
        "--gui-settings-file", GUI_SETTINGS_FILE,
        "--start",  # Auto-start simulation
        "--quit-on-end"  # Close when simulation ends
    ]
    
    print("=" * 80)
    print("LAUNCHING SUMO-GUI WITH PARKING VISUALIZATION")
    print("=" * 80)
    print(f"\nConfig: {CONFIG_FILE}")
    print(f"Parking areas: {num_parkings}")
    print(f"\nCommand: {' '.join(cmd)}")
    print("\n" + "=" * 80)
    print("INSTRUCTIONS:")
    print("=" * 80)
    print("1. Trong SUMO-GUI, click vao View > Edit Visualization")
    print("2. Chon scheme 'parking_view' de highlight parking areas")
    print("3. Parking areas se hien thi mau DO, day 5.0")
    print("4. Xe se hien thi mau XANH LA")
    print("5. Click vao parking area de xem ID (P1, P2, ..., P100)")
    print("6. Nhan Play de chay simulation")
    print("=" * 80 + "\n")
    
    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as e:
        print(f"\n[ERROR] launching SUMO-GUI: {e}")
        print("\nTroubleshooting:")
        print("1. Kiem tra SUMO_HOME da set chua:")
        print("   set SUMO_HOME=C:\\Program Files (x86)\\Eclipse\\Sumo")
        print("\n2. Kiem tra sumo-gui co trong PATH khong:")
        print("   where sumo-gui")
    except FileNotFoundError:
        print(f"\n[ERROR] sumo-gui not found!")
        print("\nPlease install SUMO or set SUMO_HOME correctly.")
        print("Download: https://sumo.dlr.de/docs/Downloads.php")


if __name__ == "__main__":
    launch_sumo_gui()
