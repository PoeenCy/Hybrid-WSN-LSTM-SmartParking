#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script so sánh kết quả OLD GA vs NEW GA
Chạy wsn_sim.py với cả 2 topology và so sánh metrics
"""

import subprocess
import json
import os
import shutil
import re

SCRIPTS_DIR = os.path.dirname(__file__)
os.chdir(SCRIPTS_DIR)

print("=" * 70)
print("COMPARISON EXPERIMENT: OLD GA vs NEW GA")
print("=" * 70)

# ============================================================
# BƯỚC 1: CHẠY SIMULATION VỚI OLD GA
# ============================================================

print("\n[1/2] Running WSN Simulation with OLD GA topology...")
print("-" * 70)

# Backup topology mới
shutil.copy("../data/simulation/network_topology.json", "../data/network_topology_new_backup.json")

# Dùng topology cũ
shutil.copy("../data/network_topology_old.json", "../data/simulation/network_topology.json")

# Chạy simulation
result_old = subprocess.run(
    ["python", "wsn_sim.py"],
    capture_output=True,
    text=True
)

print(result_old.stdout)

# Lưu kết quả
shutil.copy("../results/node_status_log.csv", "../results/node_status_log_old.csv")

# Trích xuất metrics
fnd_old = None
pdr_old = None
total_energy_old = None

for line in result_old.stdout.split('\n'):
    if 'First Node Dead' in line and 'FND' in line:
        match = re.search(r'(\d+)s', line)
        if match:
            fnd_old = int(match.group(1))
    
    if 'Packet Delivery Ratio' in line:
        match = re.search(r'([\d.]+)%', line)
        if match:
            pdr_old = float(match.group(1))
    
    if 'Total energy consumed' in line:
        match = re.search(r'([\d.]+)\s*J', line)
        if match:
            total_energy_old = float(match.group(1))

# ============================================================
# BƯỚC 2: CHẠY SIMULATION VỚI NEW GA
# ============================================================

print("\n[2/2] Running WSN Simulation with NEW GA topology...")
print("-" * 70)

# Restore topology mới
shutil.copy("../data/network_topology_new_backup.json", "../data/simulation/network_topology.json")

# Chạy simulation
result_new = subprocess.run(
    ["python", "wsn_sim.py"],
    capture_output=True,
    text=True
)

print(result_new.stdout)

# Lưu kết quả
shutil.copy("../results/node_status_log.csv", "../results/node_status_log_new.csv")

# Trích xuất metrics
fnd_new = None
pdr_new = None
total_energy_new = None

for line in result_new.stdout.split('\n'):
    if 'First Node Dead' in line and 'FND' in line:
        match = re.search(r'(\d+)s', line)
        if match:
            fnd_new = int(match.group(1))
    
    if 'Packet Delivery Ratio' in line:
        match = re.search(r'([\d.]+)%', line)  
        if match:
            pdr_new = float(match.group(1))
    
    if 'Total energy consumed' in line:
        match = re.search(r'([\d.]+)\s*J', line)
        if match:
            total_energy_new = float(match.group(1))

# ============================================================
# BƯỚC 3: SO SÁNH KẾT QUẢ
# ============================================================

print("\n" + "=" * 70)
print("COMPARISON RESULTS")
print("=" * 70)

print(f"\n{'Metric':<30} {'OLD GA':<20} {'NEW GA':<20} {'Improvement':<15}")
print("-" * 85)

# FND Time
if fnd_old and fnd_new:
    fnd_improvement = ((fnd_new - fnd_old) / fnd_old) * 100
    print(f"{'First Node Dead (FND)':<30} {f'{fnd_old}s':<20} {f'{fnd_new}s':<20} {f'{fnd_improvement:+.2f}%':<15}")
else:
    print(f"{'First Node Dead (FND)':<30} {'N/A':<20} {'N/A':<20} {'N/A':<15}")

# PDR
if pdr_old is not None and pdr_new is not None:
    pdr_improvement = pdr_new - pdr_old
    print(f"{'Packet Delivery Ratio':<30} {f'{pdr_old:.2f}%':<20} {f'{pdr_new:.2f}%':<20} {f'{pdr_improvement:+.2f}%':<15}")
else:
    print(f"{'Packet Delivery Ratio':<30} {'N/A':<20} {'N/A':<20} {'N/A':<15}")

# Energy
if total_energy_old and total_energy_new:
    energy_improvement = ((total_energy_old - total_energy_new) / total_energy_old) * 100
    print(f"{'Total Energy Consumed':<30} {f'{total_energy_old:.4f}J':<20} {f'{total_energy_new:.4f}J':<20} {f'{energy_improvement:+.2f}%':<15}")
else:
    print(f"{'Total Energy Consumed':<30} {'N/A':<20} {'N/A':<20} {'N/A':<15}")

print("-" * 85)

# Kết luận
print("\nCONCLUSION:")
if fnd_old and fnd_new:
    if fnd_new > fnd_old:
        improvement_pct = ((fnd_new - fnd_old) / fnd_old) * 100
        print(f"  ✓ NEW GA is BETTER!")
        print(f"  ✓ Network lifetime increased by {improvement_pct:.1f}%")
        print(f"  ✓ First node dies {fnd_new - fnd_old}s later")
    elif fnd_new < fnd_old:
        decrease_pct = ((fnd_old - fnd_new) / fnd_old) * 100
        print(f"  ✗ OLD GA performed better")
        print(f"  ✗ Network lifetime decreased by {decrease_pct:.1f}%")
    else:
        print(f"  = Both algorithms performed equally")
else:
    print(f"  ! Could not extract FND times for comparison")

print(f"\nResult files saved:")
print(f"  - results/node_status_log_old.csv")
print(f"  - results/node_status_log_new.csv")

print("\n" + "=" * 70)
