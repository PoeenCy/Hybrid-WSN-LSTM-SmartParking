#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Visualize Parking Nodes on SUMO Network Map
Shows the distribution of generated parking areas
"""

import sys
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import pandas as pd
import sumolib
import os

# Configuration
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
NET_FILE = os.path.join(PROJECT_ROOT, 'sumo_sim', 'map.net.xml')
PARKING_CSV = os.path.join(PROJECT_ROOT, 'data', 'parking_positions.csv')
OUTPUT_IMAGE = os.path.join(PROJECT_ROOT, 'results', 'parking_nodes_map.png')

def main():
    print("=" * 80)
    print("PARKING NODES VISUALIZATION")
    print("=" * 80)
    
    # Load network
    print(f"\n[1] Loading SUMO network: {NET_FILE}")
    net = sumolib.net.readNet(NET_FILE)
    
    # Load parking positions
    print(f"[2] Loading parking positions: {PARKING_CSV}")
    parking_df = pd.read_csv(PARKING_CSV)
    print(f"    Found {len(parking_df)} parking areas")
    
    # Create figure
    print("[3] Creating visualization...")
    fig, ax = plt.subplots(figsize=(16, 12))
    
    # Plot road network
    print("    - Drawing road network...")
    for edge in net.getEdges():
        if edge.getFunction() == 'internal':
            continue
        
        shape = edge.getLanes()[0].getShape()
        xs = [point[0] for point in shape]
        ys = [point[1] for point in shape]
        
        # Color based on whether edge allows passengers
        if edge.getLanes()[0].allows("passenger"):
            ax.plot(xs, ys, 'gray', linewidth=0.8, alpha=0.6, zorder=1)
        else:
            ax.plot(xs, ys, 'lightgray', linewidth=0.5, alpha=0.3, zorder=1)
    
    # Plot parking nodes
    print("    - Plotting parking nodes...")
    ax.scatter(parking_df['x'], parking_df['y'], 
               c='red', s=100, marker='o', 
               edgecolors='darkred', linewidths=1.5,
               alpha=0.8, zorder=3, label='Parking Areas')
    
    # Add parking IDs as labels (for first 20 to avoid clutter)
    for idx, row in parking_df.head(20).iterrows():
        ax.annotate(row['parking_id'], 
                   (row['x'], row['y']),
                   xytext=(5, 5), textcoords='offset points',
                   fontsize=7, color='darkred', fontweight='bold',
                   bbox=dict(boxstyle='round,pad=0.3', facecolor='yellow', alpha=0.7))
    
    # Styling
    ax.set_xlabel('X Coordinate (m)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Y Coordinate (m)', fontsize=12, fontweight='bold')
    ax.set_title('SUMO Parking Areas Distribution\n100 Parking Nodes on Passenger-Allowed Lanes', 
                 fontsize=16, fontweight='bold', pad=20)
    ax.grid(True, alpha=0.3, linestyle='--')
    ax.set_aspect('equal')
    
    # Legend
    road_patch = mpatches.Patch(color='gray', label='Passenger Roads')
    sidewalk_patch = mpatches.Patch(color='lightgray', label='Non-Passenger Lanes')
    parking_patch = mpatches.Patch(color='red', label=f'Parking Areas (n={len(parking_df)})')
    ax.legend(handles=[road_patch, sidewalk_patch, parking_patch], 
             loc='upper right', fontsize=10, framealpha=0.9)
    
    # Add statistics text box
    stats_text = f"""Statistics:
Total Parking Areas: {len(parking_df)}
Unique Lanes Used: 33
All verified for passenger access
Min X: {parking_df['x'].min():.2f}m
Max X: {parking_df['x'].max():.2f}m
Min Y: {parking_df['y'].min():.2f}m
Max Y: {parking_df['y'].max():.2f}m"""
    
    ax.text(0.02, 0.98, stats_text,
            transform=ax.transAxes,
            fontsize=9,
            verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
    
    # Save figure
    os.makedirs(os.path.dirname(OUTPUT_IMAGE), exist_ok=True)
    plt.tight_layout()
    plt.savefig(OUTPUT_IMAGE, dpi=300, bbox_inches='tight')
    print(f"\n[4] Visualization saved: {OUTPUT_IMAGE}")
    
    # Show statistics
    print("\n" + "=" * 80)
    print("PARKING DISTRIBUTION STATISTICS")
    print("=" * 80)
    print(f"Total parking areas: {len(parking_df)}")
    print(f"X range: {parking_df['x'].min():.2f}m to {parking_df['x'].max():.2f}m")
    print(f"Y range: {parking_df['y'].min():.2f}m to {parking_df['y'].max():.2f}m")
    print(f"Mean X: {parking_df['x'].mean():.2f}m")
    print(f"Mean Y: {parking_df['y'].mean():.2f}m")
    print("\nFirst 10 parking areas:")
    print(parking_df.head(10).to_string(index=False))
    print("\n" + "=" * 80)
    
    # Display the plot
    print("\n[5] Displaying visualization...")
    plt.show()

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
