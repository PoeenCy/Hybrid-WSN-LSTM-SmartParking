#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script trực quan hóa cấu trúc mạng WSN
Hiển thị sensors, cluster heads, gateways và các kết nối
"""

import json
import csv
import os
import matplotlib.pyplot as plt
import networkx as nx

# ============================================================
# CẤU HÌNH
# ============================================================
TOPOLOGY_FILE = os.path.join("..", "data", "simulation", "network_topology.json")
SENSORS_FILE = os.path.join("..", "data", "network", "parking_positions.csv")
GATEWAYS_FILE = os.path.join("..", "data", "network", "gateways.csv")
OUTPUT_FILE = os.path.join("..", "results", "network_topology.png")

# ============================================================
# HÀM CHÍNH
# ============================================================

def plot_network():
    """Vẽ biểu đồ cấu trúc mạng WSN"""
    
    print("=" * 70)
    print("📊 SCRIPT TRỰC QUAN HÓA CẤU TRÚC MẠNG WSN")
    print("=" * 70)
    print(f"📌 Topology: {TOPOLOGY_FILE}")
    print(f"📌 Sensors: {SENSORS_FILE}")
    print(f"📌 Gateways: {GATEWAYS_FILE}")
    print(f"📌 Output: {OUTPUT_FILE}")
    print("=" * 70)
    
    # Kiểm tra files
    if not os.path.exists(TOPOLOGY_FILE):
        raise FileNotFoundError(f"❌ Không tìm thấy file: {TOPOLOGY_FILE}")
    if not os.path.exists(SENSORS_FILE):
        raise FileNotFoundError(f"❌ Không tìm thấy file: {SENSORS_FILE}")
    if not os.path.exists(GATEWAYS_FILE):
        raise FileNotFoundError(f"❌ Không tìm thấy file: {GATEWAYS_FILE}")
    
    # Đọc topology
    print("\n📖 Đang đọc network topology...")
    with open(TOPOLOGY_FILE, 'r', encoding='utf-8') as f:
        topology = json.load(f)
    
    cluster_heads = set(topology['cluster_heads'])
    node_to_ch = topology['node_to_ch_mapping']
    ch_to_gw = topology['ch_to_gateway_mapping']
    
    print(f"✅ Số Cluster Heads: {len(cluster_heads)}")
    print(f"✅ Số node-to-CH links: {len(node_to_ch)}")
    print(f"✅ Số CH-to-Gateway links: {len(ch_to_gw)}")
    
    # Đọc tọa độ sensors
    print("\n📖 Đang đọc vị trí sensors...")
    sensor_positions = {}
    with open(SENSORS_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            sensor_positions[row['parking_id']] = (float(row['x']), float(row['y']))
    
    print(f"✅ Đã đọc {len(sensor_positions)} sensors")
    
    # Đọc tọa độ gateways
    print("\n📖 Đang đọc vị trí gateways...")
    gateway_positions = {}
    with open(GATEWAYS_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            gateway_positions[row['gateway_id']] = (float(row['x']), float(row['y']))
    
    print(f"✅ Đã đọc {len(gateway_positions)} gateways")
    
    # Tạo đồ thị NetworkX
    print("\n🎨 Đang tạo đồ thị mạng...")
    G = nx.Graph()
    
    # Thêm tất cả nodes (sensors và gateways)
    for node_id, pos in sensor_positions.items():
        G.add_node(node_id, pos=pos, node_type='sensor')
    
    for gw_id, pos in gateway_positions.items():
        G.add_node(gw_id, pos=pos, node_type='gateway')
    
    # Thêm edges: node → CH
    for node_id, ch_id in node_to_ch.items():
        G.add_edge(node_id, ch_id, edge_type='node_to_ch')
    
    # Thêm edges: CH → Gateway
    for ch_id, gw_id in ch_to_gw.items():
        G.add_edge(ch_id, gw_id, edge_type='ch_to_gw')
    
    print(f"✅ Đồ thị: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    
    # Vẽ biểu đồ
    print("\n🎨 Đang vẽ biểu đồ...")
    fig, ax = plt.subplots(figsize=(14, 10))
    
    # Lấy positions cho tất cả nodes
    pos = nx.get_node_attributes(G, 'pos')
    
    # Phân loại nodes
    regular_nodes = [n for n in sensor_positions.keys() if n not in cluster_heads]
    ch_nodes = list(cluster_heads)
    gw_nodes = list(gateway_positions.keys())
    
    # Vẽ edges trước (dưới cùng)
    # Edges node → CH (màu xám nhạt, mỏng)
    node_to_ch_edges = [(u, v) for u, v, data in G.edges(data=True) 
                        if data.get('edge_type') == 'node_to_ch']
    nx.draw_networkx_edges(G, pos, 
                          edgelist=node_to_ch_edges,
                          edge_color='lightgray',
                          width=0.5,
                          alpha=0.4,
                          ax=ax)
    
    # Edges CH → Gateway (màu cam đậm, đậm hơn)
    ch_to_gw_edges = [(u, v) for u, v, data in G.edges(data=True) 
                      if data.get('edge_type') == 'ch_to_gw']
    nx.draw_networkx_edges(G, pos, 
                          edgelist=ch_to_gw_edges,
                          edge_color='darkorange',
                          width=2.0,
                          alpha=0.7,
                          ax=ax)
    
    # Vẽ nodes
    # Regular nodes (xanh dương, nhỏ)
    if regular_nodes:
        nx.draw_networkx_nodes(G, pos,
                              nodelist=regular_nodes,
                              node_color='skyblue',
                              node_size=50,
                              alpha=0.7,
                              edgecolors='darkblue',
                              linewidths=0.5,
                              ax=ax,
                              label='Sensor Node')
    
    # Cluster Head nodes (đỏ, trung bình)
    if ch_nodes:
        nx.draw_networkx_nodes(G, pos,
                              nodelist=ch_nodes,
                              node_color='red',
                              node_size=150,
                              alpha=0.8,
                              edgecolors='darkred',
                              linewidths=1.5,
                              ax=ax,
                              label='Cluster Head')
    
    # Gateway nodes (vàng, hình vuông, lớn)
    if gw_nodes:
        nx.draw_networkx_nodes(G, pos,
                              nodelist=gw_nodes,
                              node_color='gold',
                              node_shape='s',  # square
                              node_size=400,
                              alpha=0.9,
                              edgecolors='darkorange',
                              linewidths=2.5,
                              ax=ax,
                              label='Gateway')
    
    # Vẽ labels cho Gateways
    gateway_labels = {gw_id: gw_id for gw_id in gw_nodes}
    nx.draw_networkx_labels(G, pos,
                           labels=gateway_labels,
                           font_size=10,
                           font_weight='bold',
                           font_color='darkred',
                           ax=ax)
    
    # Thiết lập tiêu đề và labels
    ax.set_title('Cấu Trúc Mạng WSN - Smart Parking System', 
                fontsize=16, 
                fontweight='bold',
                pad=20)
    ax.set_xlabel('Tọa độ X (m)', fontsize=12)
    ax.set_ylabel('Tọa độ Y (m)', fontsize=12)
    
    # Legend
    ax.legend(loc='upper right', fontsize=11, framealpha=0.9)
    
    # Grid
    ax.grid(True, alpha=0.2, linestyle='--', linewidth=0.5)
    
    # Tạo thư mục results nếu chưa có
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    
    # Lưu biểu đồ
    plt.tight_layout()
    plt.savefig(OUTPUT_FILE, dpi=300, bbox_inches='tight')
    print(f"✅ Đã lưu biểu đồ: {OUTPUT_FILE}")
    
    # Hiển thị thống kê
    print("\n📊 Thống kê mạng:")
    print(f"   Regular nodes: {len(regular_nodes)}")
    print(f"   Cluster Heads: {len(ch_nodes)}")
    print(f"   Gateways: {len(gw_nodes)}")
    print(f"   Node→CH links: {len(node_to_ch_edges)}")
    print(f"   CH→GW links: {len(ch_to_gw_edges)}")
    print(f"   Total links: {G.number_of_edges()}")
    
    print("\n" + "=" * 70)
    print("✨ HOÀN THÀNH!")
    print(f"💾 Biểu đồ đã được lưu tại: {OUTPUT_FILE}")
    print("=" * 70)


# ============================================================
# ĐIỂM KHỞI ĐỘNG
# ============================================================

if __name__ == "__main__":
    try:
        plot_network()
    except Exception as e:
        print(f"\n❌ Lỗi: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
