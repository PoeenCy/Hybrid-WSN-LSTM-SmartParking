#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate Long-Term WSN Data with Network Degradation
Loops original data 20x and applies realistic node death scenario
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
OUTPUT_FILE = os.path.join(DATA_DIR, 'wsn_long_term_data.csv')

# Simulation parameters
ROUND_DURATION = 600  # seconds
NUM_LOOPS = 20  # Loop data 20 times
FND_ROUND = 22
DEGRADED_START = 22
DEGRADED_END = 100
CRITICAL_START = 100
CRITICAL_END = 156

# Packet loss rates by phase
HEALTHY_PACKET_LOSS = 0.01  # 1%
DEGRADED_PACKET_LOSS = 0.02  # 2%
CRITICAL_PACKET_LOSS = 0.05  # 5%

print("=" * 80)
print("LONG-TERM WSN DATA GENERATOR")
print("=" * 80)
print(f"Configuration:")
print(f"  Data loops: {NUM_LOOPS}")
print(f"  Round duration: {ROUND_DURATION}s")
print(f"  Expected total rounds: ~{NUM_LOOPS * 10}")
print("=" * 80)

# ============================================================
# STEP 1: DATA LOOPING
# ============================================================

print("\n[STEP 1] Loading and looping original data...")

# Load original data
print(f"  Loading: {INPUT_FILE}")
df_original = pd.read_csv(INPUT_FILE)
print(f"  Original data: {len(df_original)} events")

# Get max timestamp from original data
max_time_original = df_original['timestamp'].max()
print(f"  Original time span: 0 - {max_time_original}s ({max_time_original/3600:.2f} hours)")

# Create looped dataset
df_looped_list = []

for loop_idx in range(NUM_LOOPS):
    df_loop = df_original.copy()
    
    # Update timestamps for this loop
    time_offset = loop_idx * (max_time_original + 1)  # +1 to avoid overlap
    df_loop['timestamp'] = df_loop['timestamp'] + time_offset
    
    # Add loop index
    df_loop['loop_index'] = loop_idx
    
    df_looped_list.append(df_loop)
    
    if (loop_idx + 1) % 5 == 0:
        print(f"  Processed {loop_idx + 1}/{NUM_LOOPS} loops...")

# Concatenate all loops
df = pd.concat(df_looped_list, ignore_index=True)
print(f"\n  Looped data created: {len(df)} events")

# Calculate new max time
max_time_looped = df['timestamp'].max()
print(f"  New time span: 0 - {max_time_looped}s ({max_time_looped/3600:.2f} hours)")

# Add round number
df['round'] = (df['timestamp'] // ROUND_DURATION).astype(int) + 1
max_round = df['round'].max()
print(f"  Total rounds: {max_round}")

# ============================================================
# STEP 2: CREATE DEATH SCENARIO
# ============================================================

print("\n[STEP 2] Creating node death schedule...")

# Get all unique nodes
all_nodes = df_original['parking_id'].unique()
num_nodes = len(all_nodes)
print(f"  Total nodes: {num_nodes}")

# Create death schedule
node_death_schedule = {}

# Phase 1: Healthy (R0-22) - No deaths
print(f"  Phase 1 (Healthy R0-{FND_ROUND}): All {num_nodes} nodes alive")

# Phase 2: Degraded (R22-100) - 0% to 50% dead
# At R22: 12 nodes die (FND)
# At R100: 46 nodes dead (50% of 100)
degraded_deaths_total = 46
degraded_rounds = DEGRADED_END - DEGRADED_START

# FND: 12 nodes die at round 22
fnd_deaths = np.random.choice(all_nodes, size=12, replace=False)
for node in fnd_deaths:
    node_death_schedule[node] = FND_ROUND

remaining_nodes = [n for n in all_nodes if n not in fnd_deaths]

# Gradual deaths R23-100: 34 more nodes (46 - 12 = 34)
degraded_additional = 34
for i in range(degraded_additional):
    node = remaining_nodes[i]
    # Spread deaths linearly across R23-100
    death_round = DEGRADED_START + 1 + int((i / degraded_additional) * (degraded_rounds - 1))
    node_death_schedule[node] = death_round

remaining_nodes = remaining_nodes[degraded_additional:]

print(f"  Phase 2 (Degraded R{DEGRADED_START}-{DEGRADED_END}):")
print(f"    FND at R{FND_ROUND}: {len(fnd_deaths)} nodes die")
print(f"    Gradual deaths R{DEGRADED_START+1}-{DEGRADED_END}: {degraded_additional} nodes")
print(f"    Total dead by R{DEGRADED_END}: {len(node_death_schedule)} nodes ({len(node_death_schedule)/num_nodes*100:.0f}%)")

# Phase 3: Critical (R100-156) - 50% to 100% dead
# Remaining 54 nodes die across R101-156
critical_rounds = CRITICAL_END - CRITICAL_START
for i, node in enumerate(remaining_nodes):
    # Spread deaths across R101-156
    death_round = CRITICAL_START + 1 + int((i / len(remaining_nodes)) * (critical_rounds - 1))
    node_death_schedule[node] = death_round

print(f"  Phase 3 (Critical R{CRITICAL_START}-{CRITICAL_END}):")
print(f"    All remaining {len(remaining_nodes)} nodes die")
print(f"    Total dead by R{CRITICAL_END}: {num_nodes} nodes (100%)")

# ============================================================
# STEP 3: APPLY DEGRADATION
# ============================================================

print("\n[STEP 3] Applying network degradation...")

# Initialize quality flag (1 = good data)
df['quality_flag'] = 1
df['original_state'] = df['state'].copy()  # Keep original for reference

degraded_count = 0
packet_loss_count = 0

print("  Processing degradation...")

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
        df.at[idx, 'quality_flag'] = 0  # Packet lost
        packet_loss_count += 1
    
    # Progress indicator
    if (idx + 1) % 50000 == 0:
        print(f"    Processed {idx + 1}/{len(df)} events...")

print(f"\n  Degradation applied:")
print(f"    Dead node data: {degraded_count} ({degraded_count/len(df)*100:.2f}%)")
print(f"    Packet loss data: {packet_loss_count} ({packet_loss_count/len(df)*100:.2f}%)")
print(f"    Total missing: {degraded_count + packet_loss_count} ({(degraded_count + packet_loss_count)/len(df)*100:.2f}%)")

# ============================================================
# STEP 4: PREPROCESSING
# ============================================================

print("\n[STEP 4] Applying preprocessing...")

# Sort by parking_id and timestamp
df = df.sort_values(['parking_id', 'timestamp']).reset_index(drop=True)

# 4.1: Smart Imputation
print("  [4.1] Smart imputation...")

imputed_short = 0
marked_dead = 0

for parking_id in all_nodes:
    mask = df['parking_id'] == parking_id
    node_data = df[mask].copy()
    
    # Find missing values
    missing_mask = node_data['state'].isna()
    
    if not missing_mask.any():
        continue
    
    # Group consecutive missing values
    missing_groups = (missing_mask != missing_mask.shift()).cumsum()
    
    for group_id in missing_groups[missing_mask].unique():
        group_mask = (missing_groups == group_id) & missing_mask
        group_indices = node_data[group_mask].index
        
        if len(group_indices) == 0:
            continue
        
        # Check quality flags
        quality_flags = df.loc[group_indices, 'quality_flag'].values
        
        if -1 in quality_flags:
            # Node death - mark as -1
            df.loc[group_indices, 'state'] = -1
            marked_dead += len(group_indices)
        else:
            # Packet loss - forward fill
            # Get previous valid value
            prev_indices = node_data.index[node_data.index < group_indices[0]]
            if len(prev_indices) > 0:
                prev_idx = prev_indices[-1]
                prev_value = df.loc[prev_idx, 'state']
                if not pd.isna(prev_value):
                    df.loc[group_indices, 'state'] = prev_value
                    imputed_short += len(group_indices)
                else:
                    df.loc[group_indices, 'state'] = 0  # Default to free
                    imputed_short += len(group_indices)
            else:
                df.loc[group_indices, 'state'] = 0  # Default to free
                imputed_short += len(group_indices)

print(f"    Imputed (short gaps): {imputed_short}")
print(f"    Marked as dead: {marked_dead}")

# 4.2: Feature Engineering
print("  [4.2] Feature engineering...")

# Convert timestamp to datetime
df['datetime'] = pd.to_datetime(df['timestamp'], unit='s')

# Extract hour
df['hour'] = df['datetime'].dt.hour

# Cyclical encoding
df['hour_sin'] = np.sin(2 * np.pi * df['hour'] / 24)
df['hour_cos'] = np.cos(2 * np.pi * df['hour'] / 24)

# Duration since last event
df['duration'] = df.groupby('parking_id')['timestamp'].diff().fillna(0)

# Add phase labels
df['phase'] = 'healthy'
df.loc[df['round'] >= DEGRADED_START, 'phase'] = 'degraded'
df.loc[df['round'] >= CRITICAL_START, 'phase'] = 'critical'

print(f"    Added features: hour_sin, hour_cos, duration, phase")

# ============================================================
# STEP 5: SAVE AND STATISTICS
# ============================================================

print(f"\n[STEP 5] Saving output...")

# Select output columns
output_columns = [
    'timestamp', 'datetime', 'parking_id', 'state', 'quality_flag',
    'hour', 'hour_sin', 'hour_cos', 'duration', 'round', 'phase', 'loop_index'
]

df_output = df[output_columns].copy()

# Save
df_output.to_csv(OUTPUT_FILE, index=False)
print(f"  Saved: {OUTPUT_FILE}")
print(f"  Total records: {len(df_output)}")

# ============================================================
# STATISTICS
# ============================================================

print("\n" + "=" * 80)
print("DATASET STATISTICS")
print("=" * 80)

print(f"\nTime Coverage:")
print(f"  Total duration: {max_time_looped}s ({max_time_looped/3600:.2f} hours)")
print(f"  Total rounds: {max_round}")

print(f"\nData Quality Distribution:")
quality_counts = df['quality_flag'].value_counts().sort_index()
for flag, count in quality_counts.items():
    flag_name = {-1: 'Dead Node', 0: 'Imputed', 1: 'Good'}[flag]
    print(f"  {flag_name:12} ({flag:2}): {count:7} ({count/len(df)*100:5.2f}%)")

print(f"\nPhase Distribution:")
phase_counts = df['phase'].value_counts()
for phase in ['healthy', 'degraded', 'critical']:
    if phase in phase_counts.index:
        count = phase_counts[phase]
        print(f"  {phase.capitalize():12}: {count:7} ({count/len(df)*100:5.2f}%)")

print(f"\nState Distribution:")
state_counts = df['state'].value_counts().sort_index()
for state, count in state_counts.items():
    state_name = {-1: 'Dead', 0: 'Free', 1: 'Occupied'}[state]
    print(f"  {state_name:12} ({state:2}): {count:7} ({count/len(df)*100:5.2f}%)")

# Phase-specific statistics
print(f"\nPhase-Specific Statistics:")
for phase in ['healthy', 'degraded', 'critical']:
    phase_data = df[df['phase'] == phase]
    if len(phase_data) > 0:
        dead_count = (phase_data['quality_flag'] == -1).sum()
        good_count = (phase_data['quality_flag'] == 1).sum()
        imputed_count = (phase_data['quality_flag'] == 0).sum()
        
        print(f"\n  {phase.capitalize()} Phase:")
        print(f"    Total samples: {len(phase_data)}")
        print(f"    Good data: {good_count} ({good_count/len(phase_data)*100:.2f}%)")
        print(f"    Imputed: {imputed_count} ({imputed_count/len(phase_data)*100:.2f}%)")
        print(f"    Dead nodes: {dead_count} ({dead_count/len(phase_data)*100:.2f}%)")

# ============================================================
# VISUALIZATION
# ============================================================

print(f"\n[STEP 6] Creating visualizations...")

fig, axes = plt.subplots(3, 1, figsize=(16, 12))

# Plot 1: Data quality over rounds
ax1 = axes[0]
round_quality = df.groupby('round')['quality_flag'].value_counts().unstack(fill_value=0)
if -1 in round_quality.columns:
    ax1.plot(round_quality.index, round_quality[-1], 'r-', linewidth=2, label='Dead Node Data')
if 0 in round_quality.columns:
    ax1.plot(round_quality.index, round_quality[0], 'orange', linewidth=2, label='Packet Loss')
if 1 in round_quality.columns:
    ax1.plot(round_quality.index, round_quality[1], 'g-', linewidth=2, label='Good Data')

ax1.axvline(FND_ROUND, color='red', linestyle='--', linewidth=2, alpha=0.5, label=f'FND (R{FND_ROUND})')
ax1.axvline(CRITICAL_START, color='orange', linestyle='--', linewidth=2, alpha=0.5, label=f'Critical (R{CRITICAL_START})')

ax1.set_xlabel('Round', fontsize=12, fontweight='bold')
ax1.set_ylabel('Data Points', fontsize=12, fontweight='bold')
ax1.set_title('Data Quality Over Time', fontsize=14, fontweight='bold')
ax1.legend(fontsize=10)
ax1.grid(True, alpha=0.3)

# Plot 2: Alive nodes per round
ax2 = axes[1]
alive_nodes_per_round = []
for round_num in range(1, max_round + 1):
    alive_count = num_nodes
    for node, death_round in node_death_schedule.items():
        if round_num >= death_round:
            alive_count -= 1
    alive_nodes_per_round.append(alive_count)

ax2.plot(range(1, max_round + 1), alive_nodes_per_round, 'b-', linewidth=3)
ax2.fill_between(range(1, max_round + 1), alive_nodes_per_round, alpha=0.3)
ax2.axvline(FND_ROUND, color='red', linestyle='--', linewidth=2, alpha=0.5)
ax2.axvline(CRITICAL_START, color='orange', linestyle='--', linewidth=2, alpha=0.5)

ax2.set_xlabel('Round', fontsize=12, fontweight='bold')
ax2.set_ylabel('Alive Nodes', fontsize=12, fontweight='bold')
ax2.set_title('Network Degradation Timeline', fontsize=14, fontweight='bold')
ax2.grid(True, alpha=0.3)

# Plot 3: Phase distribution
ax3 = axes[2]
phase_counts_plot = df['phase'].value_counts()
colors = {'healthy': 'green', 'degraded': 'orange', 'critical': 'red'}
bars = ax3.bar(range(len(phase_counts_plot)), phase_counts_plot.values, 
               color=[colors[p] for p in phase_counts_plot.index])

ax3.set_xticks(range(len(phase_counts_plot)))
ax3.set_xticklabels([p.capitalize() for p in phase_counts_plot.index], fontsize=12, fontweight='bold')
ax3.set_ylabel('Number of Samples', fontsize=12, fontweight='bold')
ax3.set_title('Data Distribution by Phase', fontsize=14, fontweight='bold')
ax3.grid(True, alpha=0.3, axis='y')

# Add value labels on bars
for bar in bars:
    height = bar.get_height()
    ax3.text(bar.get_x() + bar.get_width()/2., height,
            f'{int(height):,}\n({height/len(df)*100:.1f}%)',
            ha='center', va='bottom', fontsize=11, fontweight='bold')

plt.tight_layout()
plt.savefig(os.path.join(RESULTS_DIR, 'long_term_data_analysis.png'), dpi=300, bbox_inches='tight')
print(f"  Saved: {RESULTS_DIR}/long_term_data_analysis.png")

print("\n" + "=" * 80)
print("LONG-TERM DATASET GENERATION COMPLETED!")
print("=" * 80)
print(f"\nOutput: {OUTPUT_FILE}")
print(f"Ready for resilient LSTM training!")
print("=" * 80)
