#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Enhanced Protocol Comparison Visualization
High-contrast colors and multiple comparison metrics for accessibility
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os

# Paths
RESULTS_DIR = 'results'

# Load metrics
df_direct = pd.read_csv(os.path.join(RESULTS_DIR, 'metrics_Direct.csv'))
df_leach = pd.read_csv(os.path.join(RESULTS_DIR, 'metrics_LEACH.csv'))
df_proposed = pd.read_csv(os.path.join(RESULTS_DIR, 'metrics_Proposed.csv'))

# High-contrast color scheme (accessible for color blindness)
COLORS = {
    'Direct': '#E69F00',    # Orange
    'LEACH': '#0072B2',     # Blue
    'Proposed': '#009E73'   # Green
}

MARKERS = {
    'Direct': 's',      # Square
    'LEACH': '^',       # Triangle
    'Proposed': 'o'     # Circle
}

print("=" * 80)
print("ENHANCED PROTOCOL COMPARISON VISUALIZATION")
print("=" * 80)

# ============================================================
# FIGURE 1: COMPREHENSIVE 6-PANEL COMPARISON
# ============================================================

fig = plt.figure(figsize=(20, 12))
gs = fig.add_gridspec(3, 2, hspace=0.3, wspace=0.3)

# Panel 1: Alive Nodes Over Time
ax1 = fig.add_subplot(gs[0, 0])
for protocol, df, color, marker in [
    ('Direct', df_direct, COLORS['Direct'], MARKERS['Direct']),
    ('LEACH', df_leach, COLORS['LEACH'], MARKERS['LEACH']),
    ('Proposed', df_proposed, COLORS['Proposed'], MARKERS['Proposed'])
]:
    ax1.plot(df['Round'], df['Alive_Nodes'], 
            color=color, linewidth=3, marker=marker, markersize=8, 
            label=protocol, markevery=5)

ax1.set_xlabel('Round', fontsize=14, fontweight='bold')
ax1.set_ylabel('Alive Nodes', fontsize=14, fontweight='bold')
ax1.set_title('Network Lifetime Comparison', fontsize=16, fontweight='bold')
ax1.legend(fontsize=12, loc='upper right', framealpha=0.9)
ax1.grid(True, alpha=0.3, linewidth=1.5)
ax1.tick_params(labelsize=12)

# Panel 2: Energy Consumption Per Round
ax2 = fig.add_subplot(gs[0, 1])
for protocol, df, color, marker in [
    ('Direct', df_direct, COLORS['Direct'], MARKERS['Direct']),
    ('LEACH', df_leach, COLORS['LEACH'], MARKERS['LEACH']),
    ('Proposed', df_proposed, COLORS['Proposed'], MARKERS['Proposed'])
]:
    ax2.plot(df['Round'], df['Energy_Consumed'], 
            color=color, linewidth=3, marker=marker, markersize=8,
            label=protocol, markevery=5)

ax2.set_xlabel('Round', fontsize=14, fontweight='bold')
ax2.set_ylabel('Energy Consumed (J)', fontsize=14, fontweight='bold')
ax2.set_title('Energy Consumption Per Round', fontsize=16, fontweight='bold')
ax2.legend(fontsize=12, loc='upper right', framealpha=0.9)
ax2.grid(True, alpha=0.3, linewidth=1.5)
ax2.tick_params(labelsize=12)

# Panel 3: Cumulative Energy
ax3 = fig.add_subplot(gs[1, 0])
for protocol, df, color, marker in [
    ('Direct', df_direct, COLORS['Direct'], MARKERS['Direct']),
    ('LEACH', df_leach, COLORS['LEACH'], MARKERS['LEACH']),
    ('Proposed', df_proposed, COLORS['Proposed'], MARKERS['Proposed'])
]:
    cumulative = df['Energy_Consumed'].cumsum()
    ax3.plot(df['Round'], cumulative, 
            color=color, linewidth=3, marker=marker, markersize=8,
            label=protocol, markevery=5)

ax3.set_xlabel('Round', fontsize=14, fontweight='bold')
ax3.set_ylabel('Cumulative Energy (J)', fontsize=14, fontweight='bold')
ax3.set_title('Total Energy Consumption', fontsize=16, fontweight='bold')
ax3.legend(fontsize=12, loc='upper left', framealpha=0.9)
ax3.grid(True, alpha=0.3, linewidth=1.5)
ax3.tick_params(labelsize=12)

# Panel 4: Packet Delivery Ratio
ax4 = fig.add_subplot(gs[1, 1])
for protocol, df, color, marker in [
    ('Direct', df_direct, COLORS['Direct'], MARKERS['Direct']),
    ('LEACH', df_leach, COLORS['LEACH'], MARKERS['LEACH']),
    ('Proposed', df_proposed, COLORS['Proposed'], MARKERS['Proposed'])
]:
    ax4.plot(df['Round'], df['PDR'], 
            color=color, linewidth=3, marker=marker, markersize=8,
            label=protocol, markevery=5)

ax4.set_xlabel('Round', fontsize=14, fontweight='bold')
ax4.set_ylabel('PDR (%)', fontsize=14, fontweight='bold')
ax4.set_title('Packet Delivery Ratio', fontsize=16, fontweight='bold')
ax4.legend(fontsize=12, loc='lower left', framealpha=0.9)
ax4.grid(True, alpha=0.3, linewidth=1.5)
ax4.tick_params(labelsize=12)
ax4.set_ylim([0, 105])

# Panel 5: Average Energy Per Alive Node
ax5 = fig.add_subplot(gs[2, 0])
for protocol, df, color, marker in [
    ('Direct', df_direct, COLORS['Direct'], MARKERS['Direct']),
    ('LEACH', df_leach, COLORS['LEACH'], MARKERS['LEACH']),
    ('Proposed', df_proposed, COLORS['Proposed'], MARKERS['Proposed'])
]:
    # Calculate average energy per alive node
    avg_energy_per_node = df['Energy_Consumed'] / df['Alive_Nodes']
    avg_energy_per_node = avg_energy_per_node.replace([np.inf, -np.inf], 0)
    ax5.plot(df['Round'], avg_energy_per_node, 
            color=color, linewidth=3, marker=marker, markersize=8,
            label=protocol, markevery=5)

ax5.set_xlabel('Round', fontsize=14, fontweight='bold')
ax5.set_ylabel('Energy per Node (J)', fontsize=14, fontweight='bold')
ax5.set_title('Energy Efficiency (Energy/Alive Node)', fontsize=16, fontweight='bold')
ax5.legend(fontsize=12, loc='upper right', framealpha=0.9)
ax5.grid(True, alpha=0.3, linewidth=1.5)
ax5.tick_params(labelsize=12)

# Panel 6: Node Death Rate
ax6 = fig.add_subplot(gs[2, 1])
for protocol, df, color, marker in [
    ('Direct', df_direct, COLORS['Direct'], MARKERS['Direct']),
    ('LEACH', df_leach, COLORS['LEACH'], MARKERS['LEACH']),
    ('Proposed', df_proposed, COLORS['Proposed'], MARKERS['Proposed'])
]:
    # Calculate death rate (nodes died per round)
    death_rate = -df['Alive_Nodes'].diff().fillna(0)
    ax6.plot(df['Round'], death_rate, 
            color=color, linewidth=3, marker=marker, markersize=8,
            label=protocol, markevery=5)

ax6.set_xlabel('Round', fontsize=14, fontweight='bold')
ax6.set_ylabel('Nodes Died', fontsize=14, fontweight='bold')
ax6.set_title('Node Death Rate Per Round', fontsize=16, fontweight='bold')
ax6.legend(fontsize=12, loc='upper right', framealpha=0.9)
ax6.grid(True, alpha=0.3, linewidth=1.5)
ax6.tick_params(labelsize=12)

plt.savefig(os.path.join(RESULTS_DIR, 'comprehensive_comparison.png'), 
            dpi=300, bbox_inches='tight', facecolor='white')
print(f"Saved: {RESULTS_DIR}/comprehensive_comparison.png")

# ============================================================
# FIGURE 2: BAR CHART COMPARISON (SUMMARY STATISTICS)
# ============================================================

fig, axes = plt.subplots(2, 2, figsize=(16, 12))

protocols = ['Direct', 'LEACH', 'Proposed']
colors = [COLORS[p] for p in protocols]

# Calculate summary statistics
stats = {}
for protocol, df in [('Direct', df_direct), ('LEACH', df_leach), ('Proposed', df_proposed)]:
    stats[protocol] = {
        'FND': df[df['Alive_Nodes'] < 100]['Round'].min() if (df['Alive_Nodes'] < 100).any() else 50,
        'Final_Alive': df['Alive_Nodes'].iloc[-1],
        'Total_Energy': df['Energy_Consumed'].sum(),
        'Avg_PDR': df['PDR'].mean()
    }

# Chart 1: First Node Dead (FND)
ax1 = axes[0, 0]
fnd_values = [stats[p]['FND'] for p in protocols]
bars1 = ax1.bar(protocols, fnd_values, color=colors, edgecolor='black', linewidth=2)
ax1.set_ylabel('Round', fontsize=14, fontweight='bold')
ax1.set_title('First Node Dead (FND) - Higher is Better', fontsize=16, fontweight='bold')
ax1.tick_params(labelsize=12)
ax1.grid(True, alpha=0.3, axis='y', linewidth=1.5)

# Add value labels
for bar in bars1:
    height = bar.get_height()
    ax1.text(bar.get_x() + bar.get_width()/2., height,
            f'{int(height)}',
            ha='center', va='bottom', fontsize=14, fontweight='bold')

# Chart 2: Final Alive Nodes
ax2 = axes[0, 1]
alive_values = [stats[p]['Final_Alive'] for p in protocols]
bars2 = ax2.bar(protocols, alive_values, color=colors, edgecolor='black', linewidth=2)
ax2.set_ylabel('Nodes', fontsize=14, fontweight='bold')
ax2.set_title('Final Alive Nodes - Higher is Better', fontsize=16, fontweight='bold')
ax2.tick_params(labelsize=12)
ax2.grid(True, alpha=0.3, axis='y', linewidth=1.5)

for bar in bars2:
    height = bar.get_height()
    ax2.text(bar.get_x() + bar.get_width()/2., height,
            f'{int(height)}',
            ha='center', va='bottom', fontsize=14, fontweight='bold')

# Chart 3: Total Energy Consumed
ax3 = axes[1, 0]
energy_values = [stats[p]['Total_Energy'] for p in protocols]
bars3 = ax3.bar(protocols, energy_values, color=colors, edgecolor='black', linewidth=2)
ax3.set_ylabel('Energy (J)', fontsize=14, fontweight='bold')
ax3.set_title('Total Energy Consumed - Lower is Better', fontsize=16, fontweight='bold')
ax3.tick_params(labelsize=12)
ax3.grid(True, alpha=0.3, axis='y', linewidth=1.5)

for bar in bars3:
    height = bar.get_height()
    ax3.text(bar.get_x() + bar.get_width()/2., height,
            f'{height:.2f}',
            ha='center', va='bottom', fontsize=14, fontweight='bold')

# Chart 4: Average PDR
ax4 = axes[1, 1]
pdr_values = [stats[p]['Avg_PDR'] for p in protocols]
bars4 = ax4.bar(protocols, pdr_values, color=colors, edgecolor='black', linewidth=2)
ax4.set_ylabel('PDR (%)', fontsize=14, fontweight='bold')
ax4.set_title('Average Packet Delivery Ratio - Higher is Better', fontsize=16, fontweight='bold')
ax4.tick_params(labelsize=12)
ax4.grid(True, alpha=0.3, axis='y', linewidth=1.5)
ax4.set_ylim([0, 105])

for bar in bars4:
    height = bar.get_height()
    ax4.text(bar.get_x() + bar.get_width()/2., height,
            f'{height:.1f}%',
            ha='center', va='bottom', fontsize=14, fontweight='bold')

plt.tight_layout()
plt.savefig(os.path.join(RESULTS_DIR, 'summary_comparison.png'), 
            dpi=300, bbox_inches='tight', facecolor='white')
print(f"Saved: {RESULTS_DIR}/summary_comparison.png")

# ============================================================
# FIGURE 3: PERFORMANCE IMPROVEMENT TABLE
# ============================================================

fig, ax = plt.subplots(figsize=(14, 8))
ax.axis('tight')
ax.axis('off')

# Calculate improvements relative to LEACH (baseline)
baseline = 'LEACH'
improvements = []

for metric, label, direction in [
    ('FND', 'First Node Dead (Round)', 'higher'),
    ('Final_Alive', 'Final Alive Nodes', 'higher'),
    ('Total_Energy', 'Total Energy (J)', 'lower'),
    ('Avg_PDR', 'Avg PDR (%)', 'higher')
]:
    row = [label]
    
    for protocol in protocols:
        value = stats[protocol][metric]
        baseline_value = stats[baseline][metric]
        
        if baseline_value != 0:
            if direction == 'higher':
                improvement = ((value - baseline_value) / baseline_value) * 100
            else:
                improvement = ((baseline_value - value) / baseline_value) * 100
        else:
            improvement = 0
        
        if metric == 'Avg_PDR':
            row.append(f'{value:.1f}% ({improvement:+.1f}%)')
        elif metric == 'Total_Energy':
            row.append(f'{value:.2f}J ({improvement:+.1f}%)')
        else:
            row.append(f'{int(value)} ({improvement:+.1f}%)')
    
    improvements.append(row)

# Create table
table_data = [['Metric', 'Direct', 'LEACH (Baseline)', 'Proposed']] + improvements

table = ax.table(cellText=table_data, cellLoc='center', loc='center',
                colWidths=[0.35, 0.22, 0.22, 0.22])

table.auto_set_font_size(False)
table.set_fontsize(12)
table.scale(1, 3)

# Style header
for i in range(4):
    table[(0, i)].set_facecolor('#404040')
    table[(0, i)].set_text_props(weight='bold', color='white', fontsize=14)

# Style cells
for i in range(1, len(table_data)):
    table[(i, 0)].set_facecolor('#E0E0E0')
    table[(i, 0)].set_text_props(weight='bold')
    
    for j in range(1, 4):
        if j == 1:  # Direct
            table[(i, j)].set_facecolor('#FFE4B3')
        elif j == 2:  # LEACH
            table[(i, j)].set_facecolor('#B3D9FF')
        else:  # Proposed
            table[(i, j)].set_facecolor('#B3FFD9')

plt.title('Performance Comparison Table\n(% improvement relative to LEACH)', 
         fontsize=16, fontweight='bold', pad=20)
plt.savefig(os.path.join(RESULTS_DIR, 'performance_table.png'), 
            dpi=300, bbox_inches='tight', facecolor='white')
print(f"Saved: {RESULTS_DIR}/performance_table.png")

# ============================================================
# PRINT SUMMARY
# ============================================================

print("\n" + "=" * 80)
print("SUMMARY STATISTICS")
print("=" * 80)

for protocol in protocols:
    print(f"\n{protocol}:")
    print(f"  FND: Round {int(stats[protocol]['FND'])}")
    print(f"  Final Alive: {int(stats[protocol]['Final_Alive'])} nodes")
    print(f"  Total Energy: {stats[protocol]['Total_Energy']:.2f} J")
    print(f"  Avg PDR: {stats[protocol]['Avg_PDR']:.2f}%")

print("\n" + "=" * 80)
print("VISUALIZATION COMPLETED!")
print("=" * 80)
print("\nGenerated 3 high-contrast visualization files:")
print("  1. comprehensive_comparison.png - 6-panel detailed comparison")
print("  2. summary_comparison.png - Bar charts for key metrics")
print("  3. performance_table.png - Performance improvement table")
print("=" * 80)
