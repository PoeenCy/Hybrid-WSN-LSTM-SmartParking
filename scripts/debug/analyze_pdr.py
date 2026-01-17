#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analyze PDR Issue - Why 0% PDR?
"""

import csv

stats_file = "../results/adaptive_tdma_stats.csv"

print("=" * 70)
print("PDR ANALYSIS")
print("=" * 70)

with open(stats_file, 'r') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

print(f"\nTotal rounds: {len(rows)}")

# Analyze first 5 rounds
print("\nFirst 5 rounds detail:")
for row in rows[:5]:
    round_num = row['round']
    packets_sent = int(row['packets_sent'])
    packets_delivered = int(row['packets_delivered'])
    pdr = float(row['pdr'])
    
    print(f"\nRound {round_num}:")
    print(f"  Sent: {packets_sent}")
    print(f"  Delivered: {packets_delivered}")
    print(f"  PDR: {pdr:.2f}%")
    print(f"  Lost: {packets_sent - packets_delivered}")

# Check if any round has PDR > 0
non_zero_rounds = [r for r in rows if float(r['pdr']) > 0]
print(f"\nRounds with PDR > 0: {len(non_zero_rounds)}/{len(rows)}")

if non_zero_rounds:
    print("\nRounds with successful delivery:")
    for row in non_zero_rounds[:10]:
        print(f"  Round {row['round']}: PDR={row['pdr']}%, Delivered={row['packets_delivered']}/{row['packets_sent']}")

print("\n" + "=" * 70)
print("CONCLUSION:")
print("=" * 70)

if len(non_zero_rounds) == 0:
    print("\nALL rounds have PDR=0%!")
    print("This means NO packets reached gateway in ANY round.")
    print("\nPossible causes:")
    print("1. Path tracing error - cannot find route to CH")
    print("2. All packets lost due to energy depletion mid-transmission")
    print("3. Logic error in transmit_with_tdma function")
else:
    avg_pdr = sum(float(r['pdr']) for r in rows) / len(rows)
    print(f"\nAverage PDR: {avg_pdr:.2f}%")
    print(f"Rounds with delivery: {len(non_zero_rounds)}/{len(rows)}")

print("=" * 70)
