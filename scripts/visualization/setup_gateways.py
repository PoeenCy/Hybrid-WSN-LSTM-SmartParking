#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script tạo vị trí Gateway cho mạng WSN
Mục tiêu: Đặt 4 Gateway ngẫu nhiên BÊN TRONG khu vực sensors với khoảng cách hợp lý
"""

import csv
import os
import random
import math

# ============================================================
# CẤU HÌNH
# ============================================================
INPUT_FILE = os.path.join("..", "data", "network", "parking_positions.csv")
OUTPUT_FILE = os.path.join("..", "data", "network", "gateways.csv")
NUM_GATEWAYS = 4  # Số lượng gateway
RANDOM_SEED = 42  # Seed để có thể tái tạo kết quả (set None nếu muốn hoàn toàn ngẫu nhiên)

# ============================================================
# HÀM TIỆN ÍCH
# ============================================================

def calculate_distance(x1, y1, x2, y2):
    """Tính khoảng cách Euclidean giữa 2 điểm"""
    return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)


def is_valid_position(x, y, existing_gateways, min_distance):
    """
    Kiểm tra xem vị trí (x, y) có đảm bảo khoảng cách tối thiểu 
    với các gateway đã tạo không
    """
    for gw in existing_gateways:
        dist = calculate_distance(x, y, gw['x'], gw['y'])
        if dist < min_distance:
            return False
    return True


# ============================================================
# HÀM CHÍNH
# ============================================================

def setup_gateways():
    """
    Đọc vị trí các parking sensors và tạo 4 Gateway ngẫu nhiên bên trong khu vực
    """
    # Thiết lập seed cho random (để có thể tái tạo)
    if RANDOM_SEED is not None:
        random.seed(RANDOM_SEED)
    
    print("=" * 70)
    print("📡 SCRIPT TẠO VỊ TRÍ GATEWAY - SMART PARKING WSN")
    print("=" * 70)
    print(f"📌 Đọc dữ liệu từ: {INPUT_FILE}")
    print(f"📌 Lưu kết quả vào: {OUTPUT_FILE}")
    print(f"📌 Số lượng gateways: {NUM_GATEWAYS}")
    print("=" * 70)
    
    # Kiểm tra file đầu vào
    if not os.path.exists(INPUT_FILE):
        raise FileNotFoundError(f"❌ Không tìm thấy file: {INPUT_FILE}")
    
    # Đọc tọa độ các parking sensors
    x_coords = []
    y_coords = []
    
    print("\n📖 Đang đọc file parking_positions.csv...")
    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            x_coords.append(float(row['x']))
            y_coords.append(float(row['y']))
    
    num_sensors = len(x_coords)
    print(f"✅ Đã đọc {num_sensors} vị trí parking sensors")
    
    if num_sensors == 0:
        raise ValueError("❌ File parking_positions.csv rỗng!")
    
    # Tìm ranh giới khu vực
    x_min = min(x_coords)
    x_max = max(x_coords)
    y_min = min(y_coords)
    y_max = max(y_coords)
    
    width = x_max - x_min
    height = y_max - y_min
    diagonal = math.sqrt(width**2 + height**2)
    
    print(f"\n📊 Ranh giới khu vực:")
    print(f"   X: [{x_min:.2f}, {x_max:.2f}] (chiều rộng: {width:.2f}m)")
    print(f"   Y: [{y_min:.2f}, {y_max:.2f}] (chiều dài: {height:.2f}m)")
    print(f"   Đường chéo: {diagonal:.2f}m")
    
    # Tính khoảng cách tối thiểu giữa các gateway (20% đường chéo)
    min_distance = diagonal * 0.20
    print(f"\n🎯 Khoảng cách tối thiểu giữa các gateway: {min_distance:.2f}m")
    
    # Tạo margin để gateway nằm BÊN TRONG khu vực (không sát biên)
    margin = min(width, height) * 0.1  # 10% kích thước nhỏ hơn
    x_min_safe = x_min + margin
    x_max_safe = x_max - margin
    y_min_safe = y_min + margin
    y_max_safe = y_max - margin
    
    print(f"🔒 Khu vực an toàn cho gateway:")
    print(f"   X: [{x_min_safe:.2f}, {x_max_safe:.2f}]")
    print(f"   Y: [{y_min_safe:.2f}, {y_max_safe:.2f}]")
    
    # Tạo các gateway ngẫu nhiên với khoảng cách tối thiểu
    gateways = []
    max_attempts = 1000  # Số lần thử tối đa cho mỗi gateway
    
    print(f"\n🎲 Đang tạo {NUM_GATEWAYS} gateway ngẫu nhiên...")
    
    for i in range(NUM_GATEWAYS):
        gateway_placed = False
        attempts = 0
        
        while not gateway_placed and attempts < max_attempts:
            # Tạo tọa độ ngẫu nhiên trong khu vực an toàn
            x = random.uniform(x_min_safe, x_max_safe)
            y = random.uniform(y_min_safe, y_max_safe)
            
            # Kiểm tra khoảng cách với các gateway đã tạo
            if is_valid_position(x, y, gateways, min_distance):
                gateway_id = f"GW{i + 1}"
                gateways.append({
                    "gateway_id": gateway_id,
                    "x": x,
                    "y": y
                })
                print(f"   ✅ {gateway_id}: ({x:.2f}, {y:.2f}) - Thử {attempts + 1} lần")
                gateway_placed = True
            
            attempts += 1
        
        if not gateway_placed:
            print(f"   ⚠️  Cảnh báo: Không thể đặt gateway {i + 1} sau {max_attempts} lần thử")
            print(f"       Giảm min_distance hoặc tăng khu vực")
    
    if len(gateways) < NUM_GATEWAYS:
        raise RuntimeError(f"❌ Chỉ tạo được {len(gateways)}/{NUM_GATEWAYS} gateways!")
    
    # Tạo thư mục data nếu chưa có
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    
    # Ghi vào file CSV
    print(f"\n💾 Đang ghi file {OUTPUT_FILE}...")
    with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['gateway_id', 'x', 'y'])
        
        for gw in gateways:
            writer.writerow([gw['gateway_id'], round(gw['x'], 2), round(gw['y'], 2)])
    
    print("✅ Đã lưu file thành công!")
    
    # Tính khoảng cách thực tế giữa các gateway
    print(f"\n📏 Khoảng cách giữa các gateway:")
    for i in range(len(gateways)):
        for j in range(i + 1, len(gateways)):
            dist = calculate_distance(
                gateways[i]['x'], gateways[i]['y'],
                gateways[j]['x'], gateways[j]['y']
            )
            print(f"   {gateways[i]['gateway_id']} ↔ {gateways[j]['gateway_id']}: {dist:.2f}m")
    
    print("\n" + "=" * 70)
    print("✨ HOÀN THÀNH!")
    print(f"📊 Khu vực: {width:.2f}m × {height:.2f}m")
    print(f"📊 Số lượng sensors: {num_sensors}")
    print(f"📊 Số lượng gateways: {len(gateways)}")
    print(f"💾 File gateways: {OUTPUT_FILE}")
    print("=" * 70)


# ============================================================
# ĐIỂM KHỞI ĐỘNG
# ============================================================

if __name__ == "__main__":
    try:
        setup_gateways()
    except Exception as e:
        print(f"\n❌ Lỗi: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
