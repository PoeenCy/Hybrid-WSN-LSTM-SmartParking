#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script tự động sinh vị trí đỗ xe từ bản đồ SUMO
Mục tiêu: Tạo 100 chỗ đỗ xe tự động dựa trên phân tích các làn đường phù hợp
"""

import os
import sys
import csv
import math
import random

# ============================================================
# CẤU HÌNH
# ============================================================
NUM_PARKING_SPOTS = 100  # Số lượng chỗ đỗ xe cần tạo
MIN_LANE_LENGTH = 10     # Chiều dài tối thiểu của làn đường (m) - giảm từ 20 xuống 10
PARKING_LENGTH = 5       # Chiều dài mỗi chỗ đỗ (m)
PARKING_CAPACITY = 1     # Sức chứa mỗi chỗ đỗ

# File đầu vào/đầu ra
NET_FILE = "../sumo_sim/map.net.xml"
OUTPUT_XML = "../sumo_sim/parkings.add.xml"
OUTPUT_CSV = "../data/network/parking_positions.csv"

# ============================================================
# THIẾT LẬP SUMO_HOME
# ============================================================
# Check SUMO_HOME
if 'SUMO_HOME' in os.environ:
    tools = os.path.join(os.environ['SUMO_HOME'], 'tools')
    sys.path.append(tools)
else:
    # Fallback to default Windows path
    SUMO_HOME = r"C:\Program Files (x86)\Eclipse\Sumo"
    if os.path.exists(SUMO_HOME):
        os.environ['SUMO_HOME'] = SUMO_HOME
        tools = os.path.join(SUMO_HOME, 'tools')
        sys.path.append(tools)
        print(f"DEBUG: Added SUMO tools from {tools}")
    
try:
    import sumolib
except ImportError:
    print("CRITICAL ERROR: Cannot import 'sumolib'.")
    print("Please set SUMO_HOME environment variable correctly.")
    sys.exit(1)

# ============================================================
# HÀM TIỆN ÍCH
# ============================================================

def is_suitable_lane(edge, lane):
    """
    Kiểm tra xem làn đường có phù hợp để đặt chỗ đỗ xe không
    
    Tiêu chí (đã nới lỏng để phù hợp với bản đồ thực tế):
    - Không phải làn nội bộ của junction (bắt đầu bằng ':')
    - Chiều dài đủ lớn (>= MIN_LANE_LENGTH)
    - Ưu tiên các làn cho phép xe đi qua
    """
    edge_id = edge.getID()
    
    # Loại bỏ các edge nội bộ (internal edges) - thường bắt đầu bằng ':'
    if edge_id.startswith(':'):
        return False
    
    # Kiểm tra chiều dài làn đường
    if lane.getLength() < MIN_LANE_LENGTH:
        return False
    
    # Chấp nhận hầu hết các làn đường (trừ khi bị cấm rõ ràng)
    # Không cần kiểm tra edge type quá nghiêm ngặt vì nhiều bản đồ không có thông tin này
    
    return True


def get_xy_from_lane_pos(lane, pos):
    """
    Tính toán tọa độ (x, y) tại vị trí pos trên làn đường
    
    Args:
        lane: Đối tượng lane từ sumolib
        pos: Vị trí trên làn (m)
    
    Returns:
        Tuple (x, y): Tọa độ Cartesian
    """
    shape = lane.getShape()
    
    # Nếu shape chỉ có một điểm
    if len(shape) < 2:
        return shape[0]
    
    # Tính toán tọa độ dựa trên interpolation tuyến tính
    dist_accumulated = 0
    for i in range(len(shape) - 1):
        (x1, y1), (x2, y2) = shape[i], shape[i + 1]
        segment_length = math.hypot(x2 - x1, y2 - y1)
        
        if dist_accumulated + segment_length >= pos:
            # Tìm thấy đoạn chứa vị trí pos
            ratio = (pos - dist_accumulated) / segment_length
            x = x1 + ratio * (x2 - x1)
            y = y1 + ratio * (y2 - y1)
            return (x, y)
        
        dist_accumulated += segment_length
    
    # Nếu pos vượt quá chiều dài, trả về điểm cuối
    return shape[-1]


def generate_parking_spots(net, num_spots):
    """
    Tự động sinh ra các chỗ đỗ xe dựa trên phân tích bản đồ
    
    Args:
        net: Đối tượng network từ sumolib
        num_spots: Số lượng chỗ đỗ cần tạo
    
    Returns:
        List các parking spot dưới dạng dict
    """
    # Bước 1: Thu thập tất cả các làn đường phù hợp
    suitable_lanes = []
    
    print("🔍 Đang phân tích bản đồ để tìm làn đường phù hợp...")
    for edge in net.getEdges():
        for lane in edge.getLanes():
            if is_suitable_lane(edge, lane):
                suitable_lanes.append({
                    'edge': edge,
                    'lane': lane,
                    'lane_id': lane.getID(),
                    'length': lane.getLength()
                })
    
    print(f"✅ Tìm thấy {len(suitable_lanes)} làn đường phù hợp")
    
    if len(suitable_lanes) == 0:
        raise ValueError("❌ Không tìm thấy làn đường phù hợp nào! Vui lòng kiểm tra bản đồ.")
    
    # Bước 2: Phân bổ các chỗ đỗ xe lên các làn đường
    parking_spots = []
    lanes_cycle = 0  # Đếm vòng lặp qua các làn
    
    while len(parking_spots) < num_spots and lanes_cycle < 100:  # Giới hạn 100 vòng để tránh vô hạn
        for lane_info in suitable_lanes:
            if len(parking_spots) >= num_spots:
                break
            
            lane = lane_info['lane']
            lane_id = lane_info['lane_id']
            lane_length = lane_info['length']
            
            # Tính số chỗ đỗ tối đa có thể đặt trên làn này
            max_spots_on_lane = int((lane_length - 4) / (PARKING_LENGTH + 1))  # Dự phòng 4m đầu cuối
            
            if max_spots_on_lane <= 0:
                continue
            
            # Số chỗ đỗ đã đặt trên làn này trong vòng lặp hiện tại
            spots_on_this_lane = sum(1 for p in parking_spots if p['lane'] == lane_id)
            
            if spots_on_this_lane >= max_spots_on_lane:
                continue  # Làn này đã đầy
            
            # Tính vị trí bắt đầu cho chỗ đỗ mới
            start_pos = 2 + spots_on_this_lane * (PARKING_LENGTH + 1)
            end_pos = start_pos + PARKING_LENGTH
            
            # Đảm bảo không vượt quá chiều dài làn
            if end_pos > lane_length - 2:
                continue
            
            # Tạo parking spot
            parking_id = f"P{len(parking_spots) + 1}"
            
            # Tính tọa độ trung tâm
            mid_pos = (start_pos + end_pos) / 2
            (x, y) = get_xy_from_lane_pos(lane, mid_pos)
            
            parking_spots.append({
                'id': parking_id,
                'lane': lane_id,
                'startPos': round(start_pos, 2),
                'endPos': round(end_pos, 2),
                'capacity': PARKING_CAPACITY,
                'x': round(x, 2),
                'y': round(y, 2)
            })
        
        lanes_cycle += 1
    
    print(f"✅ Đã tạo {len(parking_spots)} chỗ đỗ xe")
    
    if len(parking_spots) < num_spots:
        print(f"⚠️  Cảnh báo: Chỉ có thể tạo {len(parking_spots)}/{num_spots} chỗ đỗ do hạn chế bản đồ")
    
    return parking_spots


def write_parkings_xml(parking_spots, output_file):
    """
    Ghi các chỗ đỗ xe ra file XML theo định dạng SUMO
    
    Args:
        parking_spots: Danh sách các parking spot
        output_file: Đường dẫn file XML đầu ra
    """
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        f.write('<additional>\n')
        f.write('    <!-- Tự động sinh bởi extract_parking_locations.py -->\n')
        f.write(f'    <!-- Tổng số chỗ đỗ xe: {len(parking_spots)} -->\n\n')
        
        for spot in parking_spots:
            f.write(f'    <parkingArea id="{spot["id"]}" '
                   f'lane="{spot["lane"]}" '
                   f'startPos="{spot["startPos"]}" '
                   f'endPos="{spot["endPos"]}" '
                   f'capacity="{spot["capacity"]}"/>\n')
        
        f.write('</additional>\n')
    
    print(f"✅ Đã ghi file XML: {output_file}")


def write_positions_csv(parking_spots, output_file):
    """
    Ghi tọa độ các chỗ đỗ xe ra file CSV
    
    Args:
        parking_spots: Danh sách các parking spot
        output_file: Đường dẫn file CSV đầu ra
    """
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['parking_id', 'x', 'y'])
        
        for spot in parking_spots:
            writer.writerow([spot['id'], spot['x'], spot['y']])
    
    print(f"✅ Đã ghi file CSV: {output_file}")


# ============================================================
# MAIN
# ============================================================

def main():
    """Hàm chính của chương trình"""
    print("=" * 60)
    print("🚗 SCRIPT TỰ ĐỘNG SINH VỊ TRÍ ĐỖ XE - SMART PARKING")
    print("=" * 60)
    print(f"📌 Số lượng chỗ đỗ cần tạo: {NUM_PARKING_SPOTS}")
    print(f"📌 File bản đồ: {NET_FILE}")
    print(f"📌 File XML đầu ra: {OUTPUT_XML}")
    print(f"📌 File CSV đầu ra: {OUTPUT_CSV}")
    print("=" * 60)
    
    # Đọc bản đồ SUMO
    print("\n📖 Đang đọc bản đồ SUMO...")
    if not os.path.exists(NET_FILE):
        raise FileNotFoundError(f"❌ Không tìm thấy file bản đồ: {NET_FILE}")
    
    net = sumolib.net.readNet(NET_FILE)
    print(f"✅ Đọc bản đồ thành công: {len(net.getEdges())} edges, {len(net.getNodes())} nodes")
    
    # Sinh các chỗ đỗ xe
    print("\n🎯 Đang sinh vị trí đỗ xe...")
    parking_spots = generate_parking_spots(net, NUM_PARKING_SPOTS)
    
    # Ghi kết quả ra file
    print("\n💾 Đang ghi kết quả...")
    write_parkings_xml(parking_spots, OUTPUT_XML)
    write_positions_csv(parking_spots, OUTPUT_CSV)
    
    print("\n" + "=" * 60)
    print("✨ HOÀN THÀNH!")
    print(f"📊 Tổng số chỗ đỗ đã tạo: {len(parking_spots)}")
    print("=" * 60)


if __name__ == "__main__":
    main()
