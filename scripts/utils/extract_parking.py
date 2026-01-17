#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script trích xuất dữ liệu trạng thái đỗ xe từ mô phỏng SUMO
Mục tiêu: Thu thập dữ liệu từ 100 bãi đỗ xe trong 1 giờ mô phỏng
Sử dụng: python extract_parking.py
"""

import os
import sys
import csv

# ============================================================
# THIẾT LẬP SUMO_HOME
# ============================================================
SUMO_HOME = os.environ.get('SUMO_HOME')
if SUMO_HOME:
    tools = os.path.join(SUMO_HOME, 'tools')
    sys.path.append(tools)
else:
    raise EnvironmentError("❌ SUMO_HOME chưa được thiết lập! Vui lòng cấu hình biến môi trường.")

import traci

# ============================================================
# CẤU HÌNH
# ============================================================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))

SUMO_BINARY = "sumo"  # Sử dụng "sumo" (CLI) để tăng tốc độ
SUMO_CFG = os.path.join(PROJECT_ROOT, "sumo_sim", "my_sim.sumocfg")
OUTPUT_FILE = os.path.join(PROJECT_ROOT, "data", "predictions", "parking_states.csv")
SAMPLE_INTERVAL = 5  # Lấy mẫu mỗi 5 giây

# ============================================================
# HÀM CHÍNH
# ============================================================

def extract_parking_data():
    """
    Hàm chính để chạy mô phỏng và trích xuất dữ liệu
    """
    print("=" * 70)
    print("🚗 SCRIPT TRÍCH XUẤT DỮ LIỆU TRẠNG THÁI ĐỖ XE - SMART PARKING")
    print("=" * 70)
    print(f"📌 Đang sử dụng SUMO binary: {SUMO_BINARY}")
    print(f"📌 File cấu hình: {SUMO_CFG}")
    print(f"📌 File đầu ra: {OUTPUT_FILE}")
    print(f"📌 Tần suất lấy mẫu: mỗi {SAMPLE_INTERVAL} giây")
    print("=" * 70)
    
    # Kiểm tra file cấu hình tồn tại
    if not os.path.exists(SUMO_CFG):
        raise FileNotFoundError(f"❌ Không tìm thấy file cấu hình: {SUMO_CFG}")
    
    # Tạo thư mục data nếu chưa có
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    
    # Khởi động SUMO với TraCI
    print("\n🚀 Đang khởi động SUMO...")
    sumo_cmd = [SUMO_BINARY, "-c", SUMO_CFG]
    traci.start(sumo_cmd)
    
    try:
        # Lấy danh sách tất cả các bãi đỗ xe
        parking_ids = traci.parkingarea.getIDList()
        num_parkings = len(parking_ids)
        
        print(f"✅ Kết nối SUMO thành công!")
        print(f"📊 Tìm thấy {num_parkings} bãi đỗ xe: {', '.join(list(parking_ids)[:5])}...")
        
        if num_parkings == 0:
            print("⚠️  Cảnh báo: Không tìm thấy bãi đỗ xe nào!")
            return
        
        # Mở file CSV để ghi dữ liệu
        with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            
            # Ghi header
            writer.writerow(["timestamp", "parking_id", "state"])
            print(f"\n💾 Đã tạo file CSV: {OUTPUT_FILE}")
            print("📝 Header: timestamp, parking_id, state")
            print("\n🔄 Bắt đầu mô phỏng...")
            print("-" * 70)
            
            # Biến đếm
            step = 0
            data_points_collected = 0
            
            # Vòng lặp mô phỏng
            while traci.simulation.getMinExpectedNumber() > 0:
                # Thực hiện một bước mô phỏng
                traci.simulationStep()
                
                # Thu thập dữ liệu mỗi SAMPLE_INTERVAL giây
                if step % SAMPLE_INTERVAL == 0:
                    current_time = traci.simulation.getTime()
                    
                    # Duyệt qua tất cả các bãi đỗ xe
                    for parking_id in parking_ids:
                        # Lấy danh sách xe đang đỗ tại bãi này
                        vehicles_in_parking = traci.parkingarea.getVehicleIDs(parking_id)
                        
                        # Xác định trạng thái: 1 = có xe, 0 = trống
                        state = 1 if len(vehicles_in_parking) > 0 else 0
                        
                        # Ghi vào CSV
                        writer.writerow([current_time, parking_id, state])
                        data_points_collected += 1
                    
                    # Flush dữ liệu để đảm bảo ghi ngay lập tức
                    f.flush()
                    
                    # In thông báo tiến trình
                    print(f"⏱️  Thời gian: {current_time:6.0f}s | "
                          f"Bước: {step:5d} | "
                          f"Điểm dữ liệu: {data_points_collected:6d}")
                
                # In tiến trình tổng quát mỗi 100 bước
                elif step % 100 == 0 and step > 0:
                    current_time = traci.simulation.getTime()
                    remaining_vehicles = traci.simulation.getMinExpectedNumber()
                    print(f"   Bước {step:5d} | Thời gian: {current_time:6.0f}s | Xe còn lại: {remaining_vehicles}")
                
                step += 1
        
        print("-" * 70)
        print("✨ MÔ PHỎNG HOÀN TẤT!")
        print(f"📊 Tổng số bước: {step}")
        print(f"📊 Tổng điểm dữ liệu: {data_points_collected}")
        print(f"📊 Số bãi đỗ xe: {num_parkings}")
        print(f"💾 Dữ liệu đã được lưu tại: {OUTPUT_FILE}")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n❌ Lỗi trong quá trình mô phỏng: {e}")
        raise
    
    finally:
        # Đóng kết nối TraCI
        traci.close()
        print("\n🔒 Đã đóng kết nối SUMO")


# ============================================================
# ĐIỂM KHỞI ĐỘNG
# ============================================================

if __name__ == "__main__":
    try:
        extract_parking_data()
    except KeyboardInterrupt:
        print("\n\n⚠️  Người dùng dừng chương trình (Ctrl+C)")
        traci.close()
        print("🔒 Đã đóng kết nối SUMO")
    except Exception as e:
        print(f"\n❌ Lỗi nghiêm trọng: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
