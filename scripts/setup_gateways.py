#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gateway Setup for Far-field WSN Scenario
Creates a single gateway outside the sensor field to demonstrate clustering benefits
"""

import pandas as pd
import matplotlib.pyplot as plt
import os

# Paths
DATA_DIR = 'data'
NETWORK_DIR = os.path.join(DATA_DIR, 'network')
SENSORS_FILE = os.path.join(NETWORK_DIR, 'parking_positions.csv')
GATEWAYS_FILE = os.path.join(NETWORK_DIR, 'gateways.csv')
RESULTS_DIR = 'results'

print("=" * 80)
print("GATEWAY SETUP - FAR-FIELD SCENARIO")
print("=" * 80)

# Load sensor positions
print(f"\n[1] Loading sensor positions from: {SENSORS_FILE}")
df_sensors = pd.read_csv(SENSORS_FILE)

# Calculate field boundaries
x_min = df_sensors['x'].min()
x_max = df_sensors['x'].max()
y_min = df_sensors['y'].min()
y_max = df_sensors['y'].max()

x_center = (x_min + x_max) / 2
y_center = (y_min + y_max) / 2

print(f"\n  Sensor field boundaries:")
print(f"    X: {x_min:.2f} - {x_max:.2f} (center: {x_center:.2f})")
print(f"    Y: {y_min:.2f} - {y_max:.2f} (center: {y_center:.2f})")
print(f"    Field dimensions: {x_max - x_min:.2f} x {y_max - y_min:.2f} meters")

# Create single far-field gateway
# Place it 500m above the top edge of sensor field
GATEWAY_OFFSET = 500  # meters outside the field

gateway_x = x_center
gateway_y = y_max + GATEWAY_OFFSET

print(f"\n[2] Creating single far-field gateway:")
print(f"    Position: ({gateway_x:.2f}, {gateway_y:.2f})")
print(f"    Distance from field edge: {GATEWAY_OFFSET} meters")

# Calculate distance from gateway to furthest sensor
import math
max_distance = 0
for _, sensor in df_sensors.iterrows():
    dist = math.sqrt((sensor['x'] - gateway_x)**2 + (sensor['y'] - gateway_y)**2)
    if dist > max_distance:
        max_distance = dist

print(f"    Max distance to sensor: {max_distance:.2f} meters")
print(f"    d0 threshold: 87.71 meters")
print(f"    Using d^4 model: {'YES' if max_distance > 87.71 else 'NO'}")

# Create gateway dataframe
df_gateways = pd.DataFrame([{
    'gateway_id': 'GW01',
    'x': gateway_x,
    'y': gateway_y
}])

# Save to CSV
os.makedirs(NETWORK_DIR, exist_ok=True)
df_gateways.to_csv(GATEWAYS_FILE, index=False)
print(f"\n[3] Saved gateway configuration to: {GATEWAYS_FILE}")

# ============================================================
# VISUALIZATION
# ============================================================

print(f"\n[4] Creating network topology visualization...")

fig, ax = plt.subplots(figsize=(14, 12))

# Plot sensors
ax.scatter(df_sensors['x'], df_sensors['y'], 
          c='green', s=80, marker='o', 
          edgecolors='black', linewidths=1,
          label=f'Sensor Nodes (n={len(df_sensors)})', 
          alpha=0.7, zorder=2)

# Plot gateway
ax.scatter(gateway_x, gateway_y, 
          c='red', s=500, marker='*',
          edgecolors='black', linewidths=3,
          label='Gateway (Far-field)', 
          zorder=3)

# Draw field boundary
from matplotlib.patches import Rectangle
field_rect = Rectangle((x_min, y_min), x_max - x_min, y_max - y_min,
                       linewidth=3, edgecolor='blue', facecolor='none',
                       linestyle='--', label='Sensor Field')
ax.add_patch(field_rect)

# Draw distance lines from gateway to corners
corners = [
    (x_min, y_min, 'SW'),
    (x_max, y_min, 'SE'),
    (x_min, y_max, 'NW'),
    (x_max, y_max, 'NE')
]

for corner_x, corner_y, label in corners:
    ax.plot([gateway_x, corner_x], [gateway_y, corner_y],
           'gray', linewidth=0.5, alpha=0.3, linestyle=':', zorder=1)
    
    dist = math.sqrt((corner_x - gateway_x)**2 + (corner_y - gateway_y)**2)
    mid_x = (gateway_x + corner_x) / 2
    mid_y = (gateway_y + corner_y) / 2
    
    if label in ['NW', 'NE']:  # Only label top corners to avoid clutter
        ax.text(mid_x, mid_y, f'{dist:.0f}m',
               fontsize=9, ha='center', va='bottom',
               bbox=dict(boxstyle='round,pad=0.3', facecolor='yellow', alpha=0.7))

# Add annotations
ax.annotate(f'Gateway\n({gateway_x:.0f}, {gateway_y:.0f})',
           xy=(gateway_x, gateway_y),
           xytext=(gateway_x + 100, gateway_y + 50),
           fontsize=12, fontweight='bold',
           bbox=dict(boxstyle='round,pad=0.5', facecolor='red', alpha=0.3),
           arrowprops=dict(arrowstyle='->', lw=2))

ax.annotate(f'Sensor Field\n{x_max - x_min:.0f}m × {y_max - y_min:.0f}m',
           xy=(x_center, y_center),
           fontsize=11, fontweight='bold', ha='center',
           bbox=dict(boxstyle='round,pad=0.5', facecolor='lightblue', alpha=0.7))

ax.annotate(f'Far-field Distance:\n{GATEWAY_OFFSET}m',
           xy=(x_center, y_max),
           xytext=(x_center + 200, y_max + GATEWAY_OFFSET/2),
           fontsize=10, fontweight='bold',
           bbox=dict(boxstyle='round,pad=0.5', facecolor='orange', alpha=0.7),
           arrowprops=dict(arrowstyle='<->', lw=2, color='red'))

# Add d0 threshold annotation
ax.text(0.02, 0.98, 
       f'Energy Model:\n' +
       f'd < 87.71m: Free Space (d²)\n' +
       f'd ≥ 87.71m: Multipath (d⁴)\n\n' +
       f'Max distance: {max_distance:.0f}m\n' +
       f'Model used: d⁴ (Multipath)',
       transform=ax.transAxes,
       fontsize=11, verticalalignment='top',
       bbox=dict(boxstyle='round,pad=0.8', facecolor='white', 
                edgecolor='black', linewidth=2, alpha=0.9))

ax.set_xlabel('X Position (m)', fontsize=14, fontweight='bold')
ax.set_ylabel('Y Position (m)', fontsize=14, fontweight='bold')
ax.set_title('WSN Far-field Scenario - Single Remote Gateway', 
            fontsize=16, fontweight='bold')
ax.legend(fontsize=12, loc='upper right')
ax.grid(True, alpha=0.3, linewidth=1)
ax.set_aspect('equal')

# Add some padding to view
padding = 100
ax.set_xlim(x_min - padding, x_max + padding)
ax.set_ylim(y_min - padding, gateway_y + padding)

plt.tight_layout()
viz_file = os.path.join(RESULTS_DIR, 'network_topology_farfield.png')
plt.savefig(viz_file, dpi=300, bbox_inches='tight', facecolor='white')
print(f"  Saved visualization: {viz_file}")

print("\n" + "=" * 80)
print("GATEWAY SETUP COMPLETED!")
print("=" * 80)
print(f"\nConfiguration Summary:")
print(f"  - Gateway count: 1 (Far-field)")
print(f"  - Gateway position: ({gateway_x:.2f}, {gateway_y:.2f})")
print(f"  - Distance from field: {GATEWAY_OFFSET}m")
print(f"  - Max transmission distance: {max_distance:.2f}m")
print(f"  - Energy model: d^4 (Multipath Fading)")
print(f"\nThis setup will demonstrate the benefits of:")
print(f"  [+] Clustering (reduce long-distance transmissions)")
print(f"  [+] Multi-hop routing (energy-efficient paths)")
print(f"  [+] GA optimization (optimal CH selection)")
print("=" * 80)
