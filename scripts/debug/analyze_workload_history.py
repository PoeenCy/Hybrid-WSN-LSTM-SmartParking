#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Workload History Analysis Tool
Phân tích lịch sử tần suất sự kiện và vai trò của nodes để tìm nguyên nhân chết sớm
"""

import csv
import os
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from collections import Counter, defaultdict

# ============================================================
# CẤU HÌNH
# ============================================================
EVENTS_FILE = os.path.join("..", "data", "predictions", "parking_states.csv")
ROLES_FILE = os.path.join("..", "results", "round_roles.csv")
NODE_STATUS_FILE = os.path.join("..", "results", "node_status_log.csv")
OUTPUT_DIR = os.path.join("..", "results")

# ============================================================
# PART 1: EVENT FREQUENCY ANALYSIS
# ============================================================

def analyze_event_frequency(events_file: str, fnd_node: str):
    """
    Phân tích tần suất sự kiện của mỗi node
    """
    print("=" * 70)
    print("PART 1: EVENT FREQUENCY ANALYSIS")
    print("=" * 70)
    
    print(f"\nLoading events from {events_file}...")
    df = pd.read_csv(events_file)
    
    print(f"  Total events: {len(df)}")
    print(f"  Time range: {df['timestamp'].min()}s - {df['timestamp'].max()}s")
    
    # Đếm số events cho mỗi parking_id
    event_counts = df['parking_id'].value_counts().to_dict()
    
    # Statistics
    total_nodes = len(event_counts)
    avg_events = np.mean(list(event_counts.values()))
    std_events = np.std(list(event_counts.values()))
    max_events = max(event_counts.values())
    min_events = min(event_counts.values())
    
    print(f"\nEvent Statistics:")
    print(f"  Active nodes: {total_nodes}")
    print(f"  Average events per node: {avg_events:.2f}")
    print(f"  Std deviation: {std_events:.2f}")
    print(f"  Min events: {min_events}")
    print(f"  Max events: {max_events}")
    
    # Top 10 most active nodes
    top_10 = sorted(event_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    
    print(f"\nTop 10 Most Active Nodes:")
    for i, (node_id, count) in enumerate(top_10, 1):
        pct = (count / avg_events - 1) * 100
        marker = " ← FND!" if node_id == fnd_node else ""
        print(f"  {i:2d}. {node_id}: {count} events ({pct:+.1f}% vs avg){marker}")
    
    # Check FND node
    fnd_events = event_counts.get(fnd_node, 0)
    fnd_vs_avg = (fnd_events / avg_events) if avg_events > 0 else 0
    
    print(f"\nFND Node Analysis:")
    print(f"  Node: {fnd_node}")
    print(f"  Events: {fnd_events}")
    print(f"  vs Average: {fnd_vs_avg:.2f}x")
    
    if fnd_vs_avg > 2.0:
        print(f"  ⚠️  WARNING: Event frequency is {fnd_vs_avg:.1f}x higher than average!")
    elif fnd_vs_avg > 1.5:
        print(f"  ⚠️  NOTICE: Event frequency is moderately high")
    else:
        print(f"  ✓ Event frequency is normal")
    
    # Visualization
    print(f"\nGenerating event frequency comparison chart...")
    
    fig, ax = plt.subplots(figsize=(12, 6))
    
    # Bar for FND node
    ax.bar(['FND Node\n' + fnd_node], [fnd_events], color='red', alpha=0.8, label='FND Node')
    
    # Bar for average
    ax.bar(['Network\nAverage'], [avg_events], color='green', alpha=0.8, label='Average')
    
    # Bar for max
    max_node = max(event_counts.items(), key=lambda x: x[1])[0]
    ax.bar(['Max Node\n' + max_node], [max_events], color='orange', alpha=0.8, label='Max')
    
    ax.set_ylabel('Number of Events', fontsize=12, fontweight='bold')
    ax.set_title('Event Frequency Comparison', fontsize=14, fontweight='bold')
    ax.legend()
    ax.grid(True, alpha=0.3, axis='y')
    
    # Add value labels on bars
    for i, v in enumerate([fnd_events, avg_events, max_events]):
        ax.text(i, v + max_events*0.02, f'{int(v)}', ha='center', fontweight='bold')
    
    plt.tight_layout()
    
    freq_plot = os.path.join(OUTPUT_DIR, 'event_frequency_analysis.png')
    plt.savefig(freq_plot, dpi=300, bbox_inches='tight')
    print(f"  Saved: {freq_plot}")
    
    return {
        'fnd_events': fnd_events,
        'avg_events': avg_events,
        'fnd_vs_avg': fnd_vs_avg,
        'event_counts': event_counts
    }

# ============================================================
# PART 2: ROLE HISTORY ANALYSIS
# ============================================================

def analyze_role_history(roles_file: str, fnd_node: str):
    """
    Phân tích lịch sử vai trò của nodes qua các rounds
    """
    print("\n" + "=" * 70)
    print("PART 2: ROLE HISTORY ANALYSIS")
    print("=" * 70)
    
    if not os.path.exists(roles_file):
        print(f"\n❌ ERROR: {roles_file} not found!")
        print(f"\nPlease update wsn_sim.py to generate this file.")
        print(f"See recommendations at the end of this script.")
        return None
    
    print(f"\nLoading role history from {roles_file}...")
    df = pd.read_csv(roles_file)
    
    print(f"  Total rounds: {df['round'].max()}")
    print(f"  Total nodes tracked: {df['node_id'].nunique()}")
    
    # Count roles for each node
    role_counts = defaultdict(lambda: {'CH': 0, 'End-node': 0, 'Member': 0, 'total_rounds': 0})
    
    for _, row in df.iterrows():
        node_id = row['node_id']
        role = row['role']
        role_counts[node_id][role] += 1
        role_counts[node_id]['total_rounds'] += 1
    
    # FND node analysis
    fnd_roles = role_counts.get(fnd_node, {})
    
    print(f"\nFND Node Role History:")
    print(f"  Node: {fnd_node}")
    print(f"  Times as CH: {fnd_roles.get('CH', 0)}")
    print(f"  Times as End-node: {fnd_roles.get('End-node', 0)}")
    print(f"  Times as Member: {fnd_roles.get('Member', 0)}")
    print(f"  Total rounds: {fnd_roles.get('total_rounds', 0)}")
    
    # Calculate averages
    avg_ch = np.mean([counts['CH'] for counts in role_counts.values()])
    avg_end = np.mean([counts['End-node'] for counts in role_counts.values()])
    avg_member = np.mean([counts['Member'] for counts in role_counts.values()])
    
    print(f"\nNetwork Averages:")
    print(f"  Avg times as CH: {avg_ch:.2f}")
    print(f"  Avg times as End-node: {avg_end:.2f}")
    print(f"  Avg times as Member: {avg_member:.2f}")
    
    # Compare FND with average
    fnd_ch_ratio = fnd_roles.get('CH', 0) / avg_ch if avg_ch > 0 else 0
    fnd_end_ratio = fnd_roles.get('End-node', 0) / avg_end if avg_end > 0 else 0
    
    print(f"\nFND vs Average:")
    print(f"  CH frequency: {fnd_ch_ratio:.2f}x average")
    print(f"  End-node frequency: {fnd_end_ratio:.2f}x average")
    
    # Warnings
    if fnd_ch_ratio > 2.0:
        print(f"\n⚠️  CRITICAL: Node was CH {fnd_ch_ratio:.1f}x more than average!")
    elif fnd_end_ratio > 2.0:
        print(f"\n⚠️  CRITICAL: Node was End-node {fnd_end_ratio:.1f}x more than average!")
    
    # Visualization
    print(f"\nGenerating role history comparison chart...")
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    
    # Chart 1: Role counts
    roles = ['CH', 'End-node', 'Member']
    fnd_counts = [fnd_roles.get(r, 0) for r in roles]
    avg_counts = [avg_ch, avg_end, avg_member]
    
    x = np.arange(len(roles))
    width = 0.35
    
    ax1.bar(x - width/2, fnd_counts, width, label='FND Node', color='red', alpha=0.8)
    ax1.bar(x + width/2, avg_counts, width, label='Network Average', color='green', alpha=0.8)
    
    ax1.set_ylabel('Number of Rounds', fontsize=11, fontweight='bold')
    ax1.set_title('Role Frequency Comparison', fontsize=13, fontweight='bold')
    ax1.set_xticks(x)
    ax1.set_xticklabels(roles)
    ax1.legend()
    ax1.grid(True, alpha=0.3, axis='y')
    
    # Chart 2: Top 10 nodes by CH count
    top_ch_nodes = sorted(role_counts.items(), key=lambda x: x[1]['CH'], reverse=True)[:10]
    
    node_labels = [node_id for node_id, _ in top_ch_nodes]
    ch_counts = [counts['CH'] for _, counts in top_ch_nodes]
    
    colors = ['red' if node_id == fnd_node else 'blue' for node_id in node_labels]
    
    ax2.barh(node_labels, ch_counts, color=colors, alpha=0.7)
    ax2.set_xlabel('Times Selected as CH', fontsize=11, fontweight='bold')
    ax2.set_title('Top 10 Nodes by CH Selection', fontsize=13, fontweight='bold')
    ax2.grid(True, alpha=0.3, axis='x')
    
    plt.tight_layout()
    
    role_plot = os.path.join(OUTPUT_DIR, 'role_history_analysis.png')
    plt.savefig(role_plot, dpi=300, bbox_inches='tight')
    print(f"  Saved: {role_plot}")
    
    return {
        'fnd_ch_count': fnd_roles.get('CH', 0),
        'fnd_end_count': fnd_roles.get('End-node', 0),
        'avg_ch': avg_ch,
        'avg_end': avg_end,
        'fnd_ch_ratio': fnd_ch_ratio,
        'fnd_end_ratio': fnd_end_ratio
    }

# ============================================================
# PART 3: CONCLUSION
# ============================================================

def generate_conclusion(fnd_node: str, event_analysis: dict, role_analysis: dict):
    """
    Đưa ra kết luận dựa trên dữ liệu
    """
    print("\n" + "=" * 70)
    print("PART 3: DATA-DRIVEN CONCLUSION")
    print("=" * 70)
    
    print(f"\n🔍 COMPREHENSIVE ROOT CAUSE ANALYSIS:")
    print(f"   FND Node: {fnd_node}")
    
    # Identify primary causes
    causes = []
    severity_score = 0
    
    # Check event frequency
    if event_analysis['fnd_vs_avg'] > 3.0:
        causes.append(f"CRITICAL: Extremely high event frequency ({event_analysis['fnd_vs_avg']:.1f}x average) - {event_analysis['fnd_events']} events vs {event_analysis['avg_events']:.0f} average")
        severity_score += 3
    elif event_analysis['fnd_vs_avg'] > 2.0:
        causes.append(f"HIGH: High event frequency ({event_analysis['fnd_vs_avg']:.1f}x average)")
        severity_score += 2
    elif event_analysis['fnd_vs_avg'] > 1.5:
        causes.append(f"MODERATE: Above-average event frequency ({event_analysis['fnd_vs_avg']:.1f}x average)")
        severity_score += 1
    
    # Check role history
    if role_analysis:
        if role_analysis['fnd_ch_ratio'] > 3.0:
            causes.append(f"CRITICAL: Selected as CH {role_analysis['fnd_ch_count']} times ({role_analysis['fnd_ch_ratio']:.1f}x average)")
            severity_score += 3
        elif role_analysis['fnd_ch_ratio'] > 2.0:
            causes.append(f"HIGH: Frequently selected as CH ({role_analysis['fnd_ch_ratio']:.1f}x average)")
            severity_score += 2
        
        if role_analysis['fnd_end_ratio'] > 2.0:
            causes.append(f"HIGH: Frequently selected as End-node ({role_analysis['fnd_end_ratio']:.1f}x average)")
            severity_score += 2
    
    # Print conclusion
    print(f"\n💡 PRIMARY CAUSES (Severity: {severity_score}/10):")
    if causes:
        for i, cause in enumerate(causes, 1):
            print(f"   {i}. {cause}")
    else:
        print(f"   No obvious anomalies detected in event frequency or role assignment")
        print(f"   Consider analyzing: topology positioning, chain structure, or traffic patterns")
    
    # Recommendations
    print(f"\n📝 RECOMMENDATIONS:")
    
    if event_analysis['fnd_vs_avg'] > 2.0:
        print(f"   → Traffic Distribution Issue:")
        print(f"      • Node {fnd_node} experiences {event_analysis['fnd_vs_avg']:.1f}x more events")
        print(f"      • This is a SUMO simulation artifact - real deployment should have more uniform traffic")
        print(f"      • Consider: Load-aware routing or dynamic role rotation")
    
    if role_analysis and role_analysis['fnd_ch_ratio'] > 2.0:
        print(f"   → Role Selection Issue:")
        print(f"      • GA is repeatedly selecting same nodes as CH")
        print(f"      • Enhance GA fitness to penalize recent CH history")
        print(f"      • Implement forced rotation every N rounds")
    
    if role_analysis and role_analysis['fnd_end_ratio'] > 2.0:
        print(f"   → Chain Construction Issue:")
        print(f"      • Chain building algorithm favors certain nodes")
        print(f"      • Consider distance-based end-node selection")
    
    if severity_score < 3:
        print(f"   → Low severity score suggests:")
        print(f"      • Node may be in poor topology position")
        print(f"      • Check distance to CH/Gateway in FND analysis")
        print(f"      • Review chain length and hop count")
    
    print("\n" + "=" * 70)

# ============================================================
# MAIN
# ============================================================

def analyze_workload_history():
    print("\n" + "=" * 80)
    print(" " * 15 + "WORKLOAD HISTORY ANALYSIS TOOL")
    print("=" * 80)
    
    # Find FND node
    print("\nIdentifying FND node...")
    
    if not os.path.exists(NODE_STATUS_FILE):
        print(f"ERROR: {NODE_STATUS_FILE} not found!")
        return
    
    nodes = []
    with open(NODE_STATUS_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            nodes.append((row['node_id'], float(row['remaining_energy'])))
    
    fnd_node, fnd_energy = min(nodes, key=lambda x: x[1])
    print(f"  FND Node: {fnd_node} (Energy: {fnd_energy:.6f} J)")
    
    # Analysis
    event_analysis = analyze_event_frequency(EVENTS_FILE, fnd_node)
    
    role_analysis = analyze_role_history(ROLES_FILE, fnd_node)
    
    generate_conclusion(fnd_node, event_analysis, role_analysis)
    
    print("\n" + "=" * 80)
    print("ANALYSIS COMPLETED!")
    print("=" * 80)
    
    # Guidance if roles file doesn't exist
    if not os.path.exists(ROLES_FILE):
        print("\n" + "=" * 80)
        print("HOW TO GENERATE round_roles.csv:")
        print("=" * 80)
        print("""
You need to update wsn_sim.py to log node roles in each round.
Add this code in the simulation loop:

1. After building chains, create role_log list
2. For each round, track each node's role:
   - Is it a CH?
   - Is it an end-node in a chain?
   - Or just a regular member?
3. Save to CSV at end:

   role_log_file = os.path.join(RESULTS_DIR, "round_roles.csv")
   with open(role_log_file, 'w', newline='') as f:
       writer = csv.writer(f)
       writer.writerow(['round', 'node_id', 'role'])
       writer.writerows(role_log)

Run the updated simulation script first, then run this analysis again.
        """)
        print("=" * 80)

if __name__ == "__main__":
    try:
        analyze_workload_history()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
