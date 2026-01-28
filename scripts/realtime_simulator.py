#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script mô phỏng đồng thời SUMO và mạng WSN
Mục tiêu: Theo dõi trạng thái bãi đỗ và tính toán năng lượng tiêu thụ WSN
Sử dụng: python scripts/realtime_simulator.py
"""

import os
import sys
import csv
import platform
from datetime import datetime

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
import traci.exceptions

# ============================================================
# CẤU HÌNH
# ============================================================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)

# Note: WSL path handling removed - use paths as-is

SUMO_BINARY = "sumo"  # Sử dụng "sumo" (CLI) để tăng tốc độ
SUMO_CFG = os.path.join(PROJECT_ROOT, "sumo_sim", "my_sim.sumocfg")
OUTPUT_FILE = os.path.join(PROJECT_ROOT, "data", "parking_states.csv")
CHECK_INTERVAL = 5  # Kiểm tra trạng thái mỗi 5 giây

# Thông số năng lượng WSN (mJ)
ETX = 50.0  # Năng lượng truyền (Transmission Energy)
ERX = 20.0  # Năng lượng nhận (Reception Energy)

# Danh sách bãi đỗ cần theo dõi (TẤT CẢ 100 bãi)
PARKING_IDS = [f'P{i}' for i in range(1, 101)]  # P1 to P100


# ============================================================
# HÀM TÍNH NĂNG LƯỢNG WSN
# ============================================================

def calculate_wsn_energy():
    """
    Tính năng lượng tiêu thụ khi có thay đổi trạng thái bãi đỗ
    
    Giả định:
    - 1 lần truyền từ nút cảm biến đến CH (Cluster Head): ETX
    - 1 lần nhận tại CH: ERX
    - 1 lần truyền từ CH về Gateway: ETX
    
    Tổng: ETX + ERX + ETX = 2*ETX + ERX
    """
    return 2 * ETX + ERX


# ============================================================
# HÀM CHÍNH
# ============================================================

def run_realtime_simulation():
    """
    Hàm chính để chạy mô phỏng đồng thời SUMO và WSN
    (Giống extract_parking.py nhưng chỉ ghi khi có thay đổi và tính năng lượng)
    """
    print("=" * 70)
    print("🚗 MÔ PHỎNG ĐỒNG THỜI SUMO VÀ MẠNG WSN - SMART PARKING")
    print("=" * 70)
    print(f"📌 Đang sử dụng SUMO binary: {SUMO_BINARY}")
    print(f"📌 File cấu hình: {SUMO_CFG}")
    print(f"📌 File đầu ra: {OUTPUT_FILE}")
    print(f"📌 Tần suất kiểm tra: mỗi {CHECK_INTERVAL} giây")
    print(f"📌 Bãi đỗ theo dõi: {', '.join(PARKING_IDS)}")
    print(f"📌 Thông số WSN:")
    print(f"   - ETX (Năng lượng truyền): {ETX} mJ")
    print(f"   - ERX (Năng lượng nhận): {ERX} mJ")
    print(f"   - Năng lượng mỗi sự kiện: {calculate_wsn_energy()} mJ")
    print("=" * 70)
    
    # Kiểm tra file cấu hình tồn tại
    if not os.path.exists(SUMO_CFG):
        raise FileNotFoundError(f"❌ Không tìm thấy file cấu hình: {SUMO_CFG}")
    
    # Tạo thư mục data nếu chưa có
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    
    # Khởi tạo biến
    total_energy_consumed = 0.0  # Tổng năng lượng tiêu thụ (mJ)
    parking_states = {}  # Lưu trạng thái trước đó của các bãi đỗ
    events_count = 0  # Đếm số sự kiện thay đổi
    
    # Khởi động SUMO với TraCI (giống extract_parking.py - đơn giản)
    print("\n🚀 Đang khởi động SUMO...")
    sumo_cmd = [SUMO_BINARY, "-c", SUMO_CFG]
    traci.start(sumo_cmd)
    
    try:
        # Lấy danh sách tất cả các bãi đỗ xe
        all_parkings = traci.parkingarea.getIDList()
        
        print(f"✅ Kết nối SUMO thành công!")
        print(f"📊 Tìm thấy {len(all_parkings)} bãi đỗ xe")
        
        # Khởi tạo trạng thái ban đầu cho các bãi đỗ cần theo dõi
        for parking_id in PARKING_IDS:
            if parking_id not in all_parkings:
                print(f"⚠️  Cảnh báo: Bãi đỗ {parking_id} không tồn tại trong mô phỏng!")
            else:
                vehicles = traci.parkingarea.getVehicleIDs(parking_id)
                parking_states[parking_id] = 1 if len(vehicles) > 0 else 0
        
        print(f"✅ Đã khởi tạo trạng thái ban đầu cho {len(parking_states)} bãi đỗ")
        
        # Mở file CSV để ghi (chế độ append)
        file_exists = os.path.exists(OUTPUT_FILE)
        with open(OUTPUT_FILE, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Ghi header nếu file mới
            if not file_exists:
                writer.writerow(['timestamp', 'parking_id', 'state'])
                print(f"\n💾 Đã tạo file CSV: {OUTPUT_FILE}")
            else:
                print(f"\n💾 Đang ghi nối tiếp vào file: {OUTPUT_FILE}")
            
            print("\n🔄 Bắt đầu mô phỏng...")
            print("-" * 70)
            
            # Biến đếm và tracking
            step = 0
            records_written = 0  # Số records đã ghi
            last_progress_step = 0  # Step của lần báo cáo tiến độ cuối
            
            # Vòng lặp mô phỏng (giống extract_parking.py)
            while traci.simulation.getMinExpectedNumber() > 0:
                try:
                    # Thực hiện một bước mô phỏng
                    traci.simulationStep()
                except traci.exceptions.FatalTraCIError as e:
                    # SUMO đã đóng kết nối (có thể do routes không hợp lệ hoặc SUMO crash)
                    print(f"\n⚠️  SUMO đã đóng kết nối: {e}")
                    print("   Điều này có thể do routes không hợp lệ hoặc SUMO gặp lỗi.")
                    print(f"   Dữ liệu đã thu thập: {records_written} records")
                    print("   Dữ liệu đã được lưu vào file.")
                    break
                except Exception as e:
                    # Lỗi khác
                    print(f"\n⚠️  Lỗi khi thực hiện simulation step: {e}")
                    print(f"   Saving partial data: {records_written} records...")
                    break
                
                # Progress tracking mỗi 100 steps
                if step % 100 == 0 and step > last_progress_step:
                    current_time = traci.simulation.getTime()
                    alive_vehicles = len(traci.vehicle.getIDList())
                    print(f"📊 [{step:4d}s / {int(current_time):4d}s] "
                          f"Vehicles: {alive_vehicles:3d} | "
                          f"Records: {records_written:5d} | "
                          f"Events: {events_count:3d}")
                    last_progress_step = step
                
                # Thu thập dữ liệu mỗi CHECK_INTERVAL giây (giống extract_parking.py)
                if step % CHECK_INTERVAL == 0:
                    current_time = traci.simulation.getTime()
                    
                    # Kiểm tra từng bãi đỗ cần theo dõi
                    for parking_id in PARKING_IDS:
                        if parking_id not in all_parkings:
                            continue
                        
                        # Lấy danh sách xe đang đỗ tại bãi này
                        vehicles_in_parking = traci.parkingarea.getVehicleIDs(parking_id)
                        
                        # Xác định trạng thái: 1 = có xe, 0 = trống
                        current_state = 1 if len(vehicles_in_parking) > 0 else 0
                        
                        # Kiểm tra thay đổi trạng thái
                        if parking_id in parking_states:
                            previous_state = parking_states[parking_id]
                            
                            if current_state != previous_state:
                                # Có thay đổi trạng thái!
                                events_count += 1
                                
                                # Tính năng lượng tiêu thụ
                                energy_consumed = calculate_wsn_energy()
                                total_energy_consumed += energy_consumed
                                
                                # Ghi vào CSV
                                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                                writer.writerow([timestamp, parking_id, current_state])
                                f.flush()  # Đảm bảo ghi ngay lập tức
                                records_written += 1  # Tăng counter
                                
                                # In log
                                state_change = f"{previous_state}→{current_state}"
                                print(f"⏱️  [{current_time:6.0f}s] {parking_id}: {state_change} | "
                                      f"Năng lượng: {energy_consumed:.1f} mJ | "
                                      f"Tổng: {total_energy_consumed:.1f} mJ")
                        
                        # Cập nhật trạng thái hiện tại
                        parking_states[parking_id] = current_state
                
                # In tiến trình tổng quát mỗi 100 bước
                elif step % 100 == 0 and step > 0:
                    current_time = traci.simulation.getTime()
                    remaining_vehicles = traci.simulation.getMinExpectedNumber()
                    print(f"   Bước {step:5d} | Thời gian: {current_time:6.1f}s | "
                          f"Xe còn lại: {remaining_vehicles:3d} | "
                          f"Sự kiện: {events_count:3d} | "
                          f"Năng lượng: {total_energy_consumed:.1f} mJ")
                
                step += 1
        
        print("-" * 70)
        print("✨ MÔ PHỎNG HOÀN TẤT!")
        print(f"📊 Tổng số bước: {step}")
        print(f"📊 Số sự kiện thay đổi: {events_count}")
        print(f"📊 Tổng năng lượng WSN tiêu thụ: {total_energy_consumed:.2f} mJ")
        if events_count > 0:
            print(f"📊 Năng lượng trung bình mỗi sự kiện: {total_energy_consumed/events_count:.2f} mJ")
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
# ĐIỂM VÀO CHÍNH
# ============================================================

if __name__ == "__main__":
    try:
        run_realtime_simulation()
    except KeyboardInterrupt:
        print("\n\n⚠️  Người dùng dừng chương trình (Ctrl+C)")
        traci.close()
        print("🔒 Đã đóng kết nối SUMO")
    except Exception as e:
        print(f"\n❌ Lỗi nghiêm trọng: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
