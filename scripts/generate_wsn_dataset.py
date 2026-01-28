#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WSN Dataset Generator with Realistic Network Degradation
Simulates packet loss and node deaths based on simulation results
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os
from datetime import datetime

# Configuration
RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)

# Paths
DATA_DIR = 'data'
PREDICTIONS_DIR = os.path.join(DATA_DIR, 'predictions')
RESULTS_DIR = 'results'

INPUT_FILE = os.path.join(PREDICTIONS_DIR, 'parking_states.csv')
METRICS_FILE = os.path.join(RESULTS_DIR, 'benchmark_final_results.csv')
OUTPUT_FILE = os.path.join(DATA_DIR, 'wsn_processed_data.csv')

# Simulation parameters
ROUND_DURATION = 600  # seconds
FND_ROUND = 22
DEGRADED_START = 22
CRITICAL_START = 100
TOTAL_ROUNDS = 156

# Packet loss rates by phase
HEALTHY_PACKET_LOSS = 0.01  # 1%
DEGRADED_PACKET_LOSS = 0.02  # 2%
CRITICAL_PACKET_LOSS = 0.05  # 5%

print("=" * 80)
print("WSN DATASET GENERATOR WITH NETWORK DEGRADATION")
print("=" * 80)

# ============================================================
# STEP 1: SIMULATE NETWORK DEGRADATION
# ============================================================

print("\n[STEP 1] Simulating Network Degradation...")

# Load ground truth data
print(f"  Loading ground truth: {INPUT_FILE}")
df_original = pd.read_csv(INPUT_FILE)
print(f"  Loaded {len(df_original)} events")

# Load simulation metrics to get node death information
print(f"  Loading simulation metrics: {METRICS_FILE}")
metrics = pd.read_csv(METRICS_FILE)
print(f"  Loaded {len(metrics)} rounds of metrics")

# Create a copy for degradation
df = df_original.copy()

# Add round number based on timestamp
df['round'] = (df['timestamp'] // ROUND_DURATION) + 1
df['round'] = df['round'].clip(upper=TOTAL_ROUNDS)

# Initialize quality flag (1 = good data)
df['quality_flag'] = 1

print(f"\n  Simulating node deaths and packet loss...")

# Get all unique parking IDs
all_nodes = df['parking_id'].unique()
num_nodes = len(all_nodes)
print(f"  Total nodes: {num_nodes}")

# Simulate which nodes die in which rounds
# Based on simulation: 100 nodes at start, 0 at round 156
# We'll create a realistic death schedule

# Create node death schedule
node_death_schedule = {}

# Round 22 (FND): 12 nodes die
fnd_deaths = np.random.choice(all_nodes, size=12, replace=False)
for node in fnd_deaths:
    node_death_schedule[node] = FND_ROUND

remaining_nodes = [n for n in all_nodes if n not in fnd_deaths]

# Rounds 23-100: Gradual deaths (88 -> 54 nodes, so 34 deaths)
degraded_deaths = np.random.choice(remaining_nodes, size=34, replace=False)
for i, node in enumerate(degraded_deaths):
    # Spread deaths across rounds 23-100
    death_round = 23 + int((i / 34) * 77)
    node_death_schedule[node] = death_round

remaining_nodes = [n for n in remaining_nodes if n not in degraded_deaths]

# Rounds 101-156: Critical phase deaths (54 -> 0 nodes, so 54 deaths)
for i, node in enumerate(remaining_nodes):
    # Spread deaths across rounds 101-156
    death_round = 101 + int((i / len(remaining_nodes)) * 55)
    node_death_schedule[node] = death_round

print(f"  Created death schedule for {len(node_death_schedule)} nodes")
print(f"    FND (R22): {len(fnd_deaths)} nodes")
print(f"    Degraded (R23-100): {len(degraded_deaths)} nodes")
print(f"    Critical (R101-156): {len(remaining_nodes)} nodes")

# Apply degradation
degraded_count = 0
packet_loss_count = 0

for idx, row in df.iterrows():
    node_id = row['parking_id']
    round_num = row['round']
    
    # Check if node is dead
    if node_id in node_death_schedule:
        death_round = node_death_schedule[node_id]
        if round_num >= death_round:
            # Node is dead - mark data as missing
            df.at[idx, 'state'] = np.nan
            df.at[idx, 'quality_flag'] = -1  # Dead node
            degraded_count += 1
            continue
    
    # Apply packet loss based on phase
    if round_num < DEGRADED_START:
        packet_loss_rate = HEALTHY_PACKET_LOSS
    elif round_num < CRITICAL_START:
        packet_loss_rate = DEGRADED_PACKET_LOSS
    else:
        packet_loss_rate = CRITICAL_PACKET_LOSS
    
    # Simulate packet loss
    if np.random.random() < packet_loss_rate:
        df.at[idx, 'state'] = np.nan
        df.at[idx, 'quality_flag'] = 0  # Packet lost (will be imputed)
        packet_loss_count += 1

print(f"\n  Degradation applied:")
print(f"    Dead node data points: {degraded_count}")
print(f"    Packet loss data points: {packet_loss_count}")
print(f"    Total missing: {degraded_count + packet_loss_count} / {len(df)} ({(degraded_count + packet_loss_count)/len(df)*100:.2f}%)")

# ============================================================
# STEP 2: ROBUST PREPROCESSING
# ============================================================

print("\n[STEP 2] Applying Robust Preprocessing...")

# Sort by parking_id and timestamp for proper imputation
df = df.sort_values(['parking_id', 'timestamp']).reset_index(drop=True)

# 2.1: Smart Imputation
print("  [2.1] Smart imputation...")

imputed_count = 0
dead_marked_count = 0

for parking_id in df['parking_id'].unique():
    mask = df['parking_id'] == parking_id
    node_data = df[mask].copy()
    
    # Find gaps
    missing_mask = node_data['state'].isna()
    
    if missing_mask.any():
        # Group consecutive missing values
        missing_groups = (missing_mask != missing_mask.shift()).cumsum()
        
        for group_id in missing_groups[missing_mask].unique():
            group_mask = (missing_groups == group_id) & missing_mask
            group_indices = node_data[group_mask].index
            
            if len(group_indices) == 0:
                continue
            
            # Calculate gap duration
            gap_start_idx = group_indices[0]
            gap_end_idx = group_indices[-1]
            
            # Get timestamps
            if gap_start_idx > node_data.index[0]:
                prev_idx = node_data.index[node_data.index < gap_start_idx][-1]
                gap_start_time = node_data.loc[prev_idx, 'timestamp']
            else:
                gap_start_time = node_data.loc[gap_start_idx, 'timestamp']
            
            if gap_end_idx < node_data.index[-1]:
                next_idx = node_data.index[node_data.index > gap_end_idx][0]
                gap_end_time = node_data.loc[next_idx, 'timestamp']
            else:
                gap_end_time = node_data.loc[gap_end_idx, 'timestamp']
            
            gap_duration = gap_end_time - gap_start_time
            
            # Check quality flag to determine imputation strategy
            quality_flags = df.loc[group_indices, 'quality_flag'].values
            
            if -1 in quality_flags:
                # Node death - mark as -1
                df.loc[group_indices, 'state'] = -1
                dead_marked_count += len(group_indices)
            elif gap_duration < 1800:  # < 30 minutes
                # Short gap - forward fill
                df.loc[group_indices, 'state'] = df.loc[group_indices, 'state'].fillna(method='ffill')
                # If still NaN (at start), use backfill
                df.loc[group_indices, 'state'] = df.loc[group_indices, 'state'].fillna(method='bfill')
                # If still NaN, use 0
                df.loc[group_indices, 'state'] = df.loc[group_indices, 'state'].fillna(0)
                imputed_count += len(group_indices)
            else:  # > 30 minutes - long gap
                # Likely node death or major issue - mark as -1
                df.loc[group_indices, 'state'] = -1
                df.loc[group_indices, 'quality_flag'] = -1
                dead_marked_count += len(group_indices)

print(f"    Imputed (short gaps): {imputed_count}")
print(f"    Marked as dead (long gaps): {dead_marked_count}")

# 2.2: Feature Engineering
print("  [2.2] Feature engineering...")

# Convert timestamp to datetime
df['datetime'] = pd.to_datetime(df['timestamp'], unit='s')

# Extract hour
df['hour'] = df['datetime'].dt.hour

# Cyclical encoding for hour
df['hour_sin'] = np.sin(2 * np.pi * df['hour'] / 24)
df['hour_cos'] = np.cos(2 * np.pi * df['hour'] / 24)

# Calculate duration (time since last state change)
df['duration'] = df.groupby('parking_id')['timestamp'].diff().fillna(0)

# Add phase indicator
df['phase'] = 'healthy'
df.loc[df['round'] >= DEGRADED_START, 'phase'] = 'degraded'
df.loc[df['round'] >= CRITICAL_START, 'phase'] = 'critical'

print(f"    Added features: hour_sin, hour_cos, duration, phase")

# Final cleanup - ensure state is numeric
df['state'] = pd.to_numeric(df['state'], errors='coerce').fillna(-1)

# ============================================================
# SAVE OUTPUT
# ============================================================

print(f"\n[STEP 3] Saving processed data...")

# Select columns for output
output_columns = [
    'timestamp', 'datetime', 'parking_id', 'state', 'quality_flag',
    'hour', 'hour_sin', 'hour_cos', 'duration', 'round', 'phase'
]

df_output = df[output_columns].copy()

# Save to CSV
df_output.to_csv(OUTPUT_FILE, index=False)
print(f"  Saved: {OUTPUT_FILE}")
print(f"  Total records: {len(df_output)}")

# ============================================================
# STATISTICS
# ============================================================

print("\n" + "=" * 80)
print("DATASET STATISTICS")
print("=" * 80)

print(f"\nData Quality Distribution:")
quality_counts = df['quality_flag'].value_counts().sort_index()
for flag, count in quality_counts.items():
    flag_name = {1: 'Good', 0: 'Imputed', -1: 'Dead'}[flag]
    print(f"  {flag_name:10} ({flag:2}): {count:6} ({count/len(df)*100:5.2f}%)")

print(f"\nPhase Distribution:")
phase_counts = df['phase'].value_counts()
for phase, count in phase_counts.items():
    print(f"  {phase.capitalize():10}: {count:6} ({count/len(df)*100:5.2f}%)")

print(f"\nState Distribution:")
state_counts = df['state'].value_counts().sort_index()
for state, count in state_counts.items():
    state_name = {-1: 'Dead', 0: 'Free', 1: 'Occupied'}[state]
    print(f"  {state_name:10} ({state:2}): {count:6} ({count/len(df)*100:5.2f}%)")

# ============================================================
# VISUALIZATION: NODE DEATH TIMELINE
# ============================================================

print(f"\n[STEP 4] Creating visualization...")

# Find a node that died early (around FND)
early_death_node = fnd_deaths[0] if len(fnd_deaths) > 0 else all_nodes[0]

print(f"  Visualizing node: {early_death_node} (died at round {node_death_schedule.get(early_death_node, 'N/A')})")

# Get data for this node
node_data = df[df['parking_id'] == early_death_node].copy()

# Create figure
fig, axes = plt.subplots(2, 1, figsize=(16, 10))

# Plot 1: State over time
ax1 = axes[0]
colors = {-1: 'red', 0: 'green', 1: 'blue'}
for state in [-1, 0, 1]:
    state_data = node_data[node_data['state'] == state]
    label = {-1: 'Dead', 0: 'Free', 1: 'Occupied'}[state]
    ax1.scatter(state_data['timestamp'], state_data['state'], 
               c=colors[state], label=label, alpha=0.6, s=20)

# Mark FND
fnd_time = FND_ROUND * ROUND_DURATION
ax1.axvline(fnd_time, color='orange', linestyle='--', linewidth=2, label=f'FND (Round {FND_ROUND})')

# Mark node death
if early_death_node in node_death_schedule:
    death_time = node_death_schedule[early_death_node] * ROUND_DURATION
    ax1.axvline(death_time, color='red', linestyle='--', linewidth=2, 
               label=f'Node Death (Round {node_death_schedule[early_death_node]})')

ax1.set_xlabel('Time (seconds)', fontsize=12, fontweight='bold')
ax1.set_ylabel('State', fontsize=12, fontweight='bold')
ax1.set_title(f'Node {early_death_node} - State Timeline', fontsize=14, fontweight='bold')
ax1.set_ylim([-1.5, 1.5])
ax1.set_yticks([-1, 0, 1])
ax1.set_yticklabels(['Dead', 'Free', 'Occupied'])
ax1.grid(True, alpha=0.3)
ax1.legend(fontsize=10)

# Plot 2: Quality flag over time
ax2 = axes[1]
quality_colors = {-1: 'red', 0: 'orange', 1: 'green'}
for flag in [-1, 0, 1]:
    flag_data = node_data[node_data['quality_flag'] == flag]
    label = {-1: 'Dead Node', 0: 'Packet Loss/Imputed', 1: 'Good Data'}[flag]
    ax2.scatter(flag_data['timestamp'], flag_data['quality_flag'], 
               c=quality_colors[flag], label=label, alpha=0.6, s=20)

ax2.axvline(fnd_time, color='orange', linestyle='--', linewidth=2, alpha=0.5)
if early_death_node in node_death_schedule:
    ax2.axvline(death_time, color='red', linestyle='--', linewidth=2, alpha=0.5)

ax2.set_xlabel('Time (seconds)', fontsize=12, fontweight='bold')
ax2.set_ylabel('Quality Flag', fontsize=12, fontweight='bold')
ax2.set_title(f'Node {early_death_node} - Data Quality Timeline', fontsize=14, fontweight='bold')
ax2.set_ylim([-1.5, 1.5])
ax2.set_yticks([-1, 0, 1])
ax2.set_yticklabels(['Dead', 'Imputed', 'Good'])
ax2.grid(True, alpha=0.3)
ax2.legend(fontsize=10)

plt.tight_layout()
plt.savefig(os.path.join(RESULTS_DIR, 'node_degradation_timeline.png'), dpi=300, bbox_inches='tight')
print(f"  Saved: {RESULTS_DIR}/node_degradation_timeline.png")

print("\n" + "=" * 80)
print("DATASET GENERATION COMPLETED!")
print("=" * 80)
print(f"\nOutput file: {OUTPUT_FILE}")
print(f"Ready for LSTM training!")
print("=" * 80)
