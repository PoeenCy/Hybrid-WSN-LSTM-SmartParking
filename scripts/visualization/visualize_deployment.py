#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script trực quan hóa "sức khỏe" mạng WSN sau mô phỏng
Hiển thị năng lượng còn lại của các nodes bằng colormap
"""

import csv
import json
import os
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.cm import ScalarMappable
import numpy as np

# ============================================================
# CẤU HÌNH
# ============================================================
SENSORS_FILE = os.path.join("..", "data", "network", "parking_positions.csv")
GATEWAYS_FILE = os.path.join("..", "data", "network", "gateways.csv")
NODE_STATUS_FILE = os.path.join("..", "results", "node_status_log.csv")
TOPOLOGY_FILE = os.path.join("..", "data", "simulation", "network_topology.json")  # Để biết CHs
OUTPUT_FILE = os.path.join("..", "results", "network_health_map.png")

INITIAL_ENERGY = 2.0  # J - Năng lượng ban đầu (để tính %)

# ============================================================
# HÀM CHÍNH
# ============================================================

def visualize_network_health():
    """Vẽ bản đồ nhiệt năng lượng mạng WSN"""
    
    print("=" * 70)
    print("🌡️  SCRIPT VẼ BẢN ĐỒ NHIỆT NĂNG LƯỢNG MẠNG WSN")
    print("=" * 70)
    print(f"📌 Sensors: {SENSORS_FILE}")
    print(f"📌 Gateways: {GATEWAYS_FILE}")
    print(f"📌 Node Status: {NODE_STATUS_FILE}")
    print(f"📌 Output: {OUTPUT_FILE}")
    print("=" * 70)
    
    # Kiểm tra files
    if not os.path.exists(SENSORS_FILE):
        raise FileNotFoundError(f"❌ Không tìm thấy: {SENSORS_FILE}")
    if not os.path.exists(GATEWAYS_FILE):
        raise FileNotFoundError(f"❌ Không tìm thấy: {GATEWAYS_FILE}")
    if not os.path.exists(NODE_STATUS_FILE):
        raise FileNotFoundError(f"❌ Không tìm thấy: {NODE_STATUS_FILE}\n"
                              f"   Vui lòng chạy wsn_sim.py trước!")
    if not os.path.exists(TOPOLOGY_FILE):
        raise FileNotFoundError(f"❌ Không tìm thấy: {TOPOLOGY_FILE}")
    
    # Đọc topology để biết CHs
    print("\n📖 Đang đọc topology...")
    with open(TOPOLOGY_FILE, 'r', encoding='utf-8') as f:
        topology = json.load(f)
    
    cluster_heads = set(topology['cluster_heads'])
    print(f"✅ Cluster Heads: {len(cluster_heads)}")
    
    # Đọc vị trí sensors
    print("\n📖 Đang đọc vị trí sensors...")
    sensor_positions = {}
    with open(SENSORS_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            sensor_positions[row['parking_id']] = {
                'x': float(row['x']),
                'y': float(row['y'])
            }
    
    print(f"✅ Đã đọc {len(sensor_positions)} sensors")
    
    # Đọc vị trí gateways
    print("\n📖 Đang đọc vị trí gateways...")
    gateway_positions = {}
    with open(GATEWAYS_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            gateway_positions[row['gateway_id']] = {
                'x': float(row['x']),
                'y': float(row['y'])
            }
    
    print(f"✅ Đã đọc {len(gateway_positions)} gateways")
    
    # Đọc trạng thái năng lượng nodes
    print("\n📖 Đang đọc trạng thái năng lượng...")
    node_energy = {}
    with open(NODE_STATUS_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            node_id = row['node_id']
            energy = float(row['remaining_energy'])
            node_energy[node_id] = energy
    
    print(f"✅ Đã đọc trạng thái {len(node_energy)} nodes")
    
    # Tính % năng lượng còn lại
    energy_percentages = {}
    alive_count = 0
    dead_count = 0
    
    for node_id, energy in node_energy.items():
        percentage = (energy / INITIAL_ENERGY) * 100
        energy_percentages[node_id] = percentage
        
        if energy > 0:
            alive_count += 1
        else:
            dead_count += 1
    
    print(f"\n📊 Thống kê:")
    print(f"   Nodes còn sống: {alive_count}")
    print(f"   Nodes đã chết: {dead_count}")
    
    # Phân loại nodes theo năng lượng VÀ loại (CH vs Regular)
    # Màu mới: Blue-Orange scheme
    ch_alive_high = [nid for nid, pct in energy_percentages.items() if pct > 50 and nid in cluster_heads]
    ch_alive_low = [nid for nid, pct in energy_percentages.items() if 0 < pct <= 50 and nid in cluster_heads]
    ch_dead = [nid for nid, pct in energy_percentages.items() if pct <= 0 and nid in cluster_heads]
    
    regular_alive_high = [nid for nid, pct in energy_percentages.items() if pct > 50 and nid not in cluster_heads]
    regular_alive_low = [nid for nid, pct in energy_percentages.items() if 0 < pct <= 50 and nid not in cluster_heads]
    regular_dead = [nid for nid, pct in energy_percentages.items() if pct <= 0 and nid not in cluster_heads]
    
    print(f"\n   CHs alive (>50%): {len(ch_alive_high)}")
    print(f"   CHs weak (0-50%): {len(ch_alive_low)}")
    print(f"   CHs dead: {len(ch_dead)}")
    print(f"   Regular alive (>50%): {len(regular_alive_high)}")
    print(f"   Regular weak (0-50%): {len(regular_alive_low)}")
    print(f"   Regular dead: {len(regular_dead)}")
    
    # Vẽ biểu đồ
    print("\n🎨 Đang vẽ biểu đồ...")
    fig, ax = plt.subplots(figsize=(16, 12))
    
    # VE REGULAR NODES (circles)
    # Regular alive high (>50%) - Blue
    if regular_alive_high:
        x = [sensor_positions[nid]['x'] for nid in regular_alive_high]
        y = [sensor_positions[nid]['y'] for nid in regular_alive_high]
        ax.scatter(x, y,
                  c='dodgerblue',
                  marker='o',
                  s=120,
                  alpha=0.8,
                  edgecolors='navy',
                  linewidths=1.2,
                  label=f'Regular Node (>50%): {len(regular_alive_high)}',
                  zorder=2)
    
    # Regular alive low (0-50%) - Orange
    if regular_alive_low:
        x = [sensor_positions[nid]['x'] for nid in regular_alive_low]
        y = [sensor_positions[nid]['y'] for nid in regular_alive_low]
        ax.scatter(x, y,
                  c='orange',
                  marker='o',
                  s=120,
                  alpha=0.8,
                  edgecolors='darkorange',
                  linewidths=1.2,
                  label=f'Regular Node Weak (<=50%): {len(regular_alive_low)}',
                  zorder=2)
    
    # Regular dead - X gray small
    if regular_dead:
        x = [sensor_positions[nid]['x'] for nid in regular_dead]
        y = [sensor_positions[nid]['y'] for nid in regular_dead]
        ax.scatter(x, y,
                  c='gray',
                  marker='x',
                  s=150,
                  alpha=0.7,
                  linewidths=2,
                  label=f'Regular Node Dead: {len(regular_dead)}',
                  zorder=3)
    
    # VE CLUSTER HEADS (stars) - Easy to distinguish!
    # CH alive high (>50%) - Cyan bright
    if ch_alive_high:
        x = [sensor_positions[nid]['x'] for nid in ch_alive_high]
        y = [sensor_positions[nid]['y'] for nid in ch_alive_high]
        ax.scatter(x, y,
                  c='cyan',
                  marker='*',
                  s=350,
                  alpha=0.95,
                  edgecolors='blue',
                  linewidths=2,
                  label=f'CH Alive (>50%): {len(ch_alive_high)}',
                  zorder=4)
    
    # CH alive low (0-50%) - Orange red
    if ch_alive_low:
        x = [sensor_positions[nid]['x'] for nid in ch_alive_low]
        y = [sensor_positions[nid]['y'] for nid in ch_alive_low]
        ax.scatter(x, y,
                  c='orangered',
                  marker='*',
                  s=350,
                  alpha=0.95,
                  edgecolors='darkred',
                  linewidths=2,
                  label=f'CH Weak (<=50%): {len(ch_alive_low)}',
                  zorder=4)
    
    # CH dead - X black LARGE
    if ch_dead:
        x = [sensor_positions[nid]['x'] for nid in ch_dead]
        y = [sensor_positions[nid]['y'] for nid in ch_dead]
        ax.scatter(x, y,
                  c='black',
                  marker='X',
                  s=400,
                  alpha=0.95,
                  linewidths=3,
                  label=f'CH Dead: {len(ch_dead)} <- HOTSPOT!',
                  zorder=5)
    
    # Draw gateways (yellow squares)
    gw_x = [pos['x'] for pos in gateway_positions.values()]
    gw_y = [pos['y'] for pos in gateway_positions.values()]
    
    ax.scatter(gw_x, gw_y,
              c='gold',
              marker='s',
              s=550,
              alpha=1.0,
              edgecolors='darkred',
              linewidths=3.5,
              label='Gateway',
              zorder=10)
    
    # Labels for gateways
    for gw_id, pos in gateway_positions.items():
        ax.annotate(gw_id,
                   (pos['x'], pos['y']),
                   xytext=(10, 10),
                   textcoords='offset points',
                   fontsize=13,
                   fontweight='bold',
                   color='darkred',
                   bbox=dict(boxstyle='round,pad=0.4', 
                           facecolor='yellow', 
                           edgecolor='darkred',
                           linewidth=2,
                           alpha=0.9))
    
    # Title
    title_text = 'WSN Energy Map - Hotspot Problem\n'
    title_text += '(* = Cluster Head dies first due to data aggregation)'
    ax.set_title(title_text,
                fontsize=17,
                fontweight='bold',
                pad=20,
                color='darkblue')
    ax.set_xlabel('Coordinate X (m)', fontsize=14, fontweight='bold')
    ax.set_ylabel('Coordinate Y (m)', fontsize=14, fontweight='bold')
    
    # Grid
    ax.grid(True, alpha=0.35, linestyle='--', linewidth=0.8, color='gray')
    
    # Legend
    legend = ax.legend(loc='upper left', 
                      fontsize=11, 
                      framealpha=0.95,
                      edgecolor='black',
                      fancybox=True,
                      shadow=True,
                      title='Legend',
                      title_fontsize=12)
    
    # Stats box
    total_ch = len(cluster_heads)
    ch_dead_pct = len(ch_dead) / total_ch * 100 if total_ch > 0 else 0
    total_regular = len(sensor_positions) - total_ch
    regular_dead_pct = len(regular_dead) / total_regular * 100 if total_regular > 0 else 0
    
    stats_text = f"HOTSPOT PROBLEM ANALYSIS\n"
    stats_text += f"{'='*35}\n"
    stats_text += f"Cluster Heads ({total_ch} nodes):\n"
    stats_text += f"  * Alive: {len(ch_alive_high + ch_alive_low)}\n"
    stats_text += f"  X Dead: {len(ch_dead)} ({ch_dead_pct:.1f}%)\n\n"
    stats_text += f"Regular Nodes ({total_regular} nodes):\n"
    stats_text += f"  o Alive: {len(regular_alive_high + regular_alive_low)}\n"
    stats_text += f"  x Dead: {len(regular_dead)} ({regular_dead_pct:.1f}%)\n\n"
    stats_text += f"=> CHs die faster because:\n"
    stats_text += f"   - RX from multiple nodes\n"
    stats_text += f"   - TX far to Gateway (d^2)"
    
    ax.text(0.98, 0.02, stats_text,
           transform=ax.transAxes,
           fontsize=10,
           verticalalignment='bottom',
           horizontalalignment='right',
           family='monospace',
           bbox=dict(boxstyle='round,pad=0.8', 
                    facecolor='lightyellow', 
                    edgecolor='red',
                    linewidth=2.5,
                    alpha=0.95))
    
    # Tạo thư mục results nếu chưa có
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    
    # Lưu biểu đồ
    plt.tight_layout()
    plt.savefig(OUTPUT_FILE, dpi=300, bbox_inches='tight')
    print(f"✅ Đã lưu biểu đồ: {OUTPUT_FILE}")
    
    print("\n" + "=" * 70)
    print("✨ HOÀN THÀNH!")
    print(f"💾 Bản đồ nhiệt đã được lưu tại: {OUTPUT_FILE}")
    print("=" * 70)


# ============================================================
# ĐIỂM KHỞI ĐỘNG
# ============================================================

if __name__ == "__main__":
    try:
        visualize_network_health()
    except Exception as e:
        print(f"\n❌ Lỗi: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
