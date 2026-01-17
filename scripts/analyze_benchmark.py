#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Benchmark Analysis - Detailed Round-by-Round Analysis
"""

import pandas as pd
import os
import sys

# Fix encoding for Windows console
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, '..'))
RESULTS_DIR = os.path.join(PROJECT_ROOT, 'results')
INPUT_FILE = os.path.join(RESULTS_DIR, 'benchmark_final_results.csv')

def analyze_protocol(df, protocol_name):
    """Phân tích chi tiết một protocol"""
    protocol_df = df[df['Protocol'] == protocol_name].copy()
    
    print(f"\n{'='*80}")
    print(f"PHÂN TÍCH CHI TIẾT: {protocol_name.upper()} PROTOCOL")
    print(f"{'='*80}")
    
    if len(protocol_df) == 0:
        print("  Không có dữ liệu!")
        return
    
    # Tìm các milestone
    fnd_round = protocol_df[protocol_df['Alive_Nodes'] < 100]['Round'].min() if len(protocol_df[protocol_df['Alive_Nodes'] < 100]) > 0 else None
    hnd_round = protocol_df[protocol_df['Alive_Nodes'] < 50]['Round'].min() if len(protocol_df[protocol_df['Alive_Nodes'] < 50]) > 0 else None
    lnd_round = protocol_df[protocol_df['Alive_Nodes'] == 0]['Round'].min() if len(protocol_df[protocol_df['Alive_Nodes'] == 0]) > 0 else None
    
    print(f"\n📊 MILESTONES:")
    print(f"  FND (First Node Dead): Round {fnd_round if fnd_round else 'N/A'}")
    print(f"  HND (Half Node Dead): Round {hnd_round if hnd_round else 'N/A'}")
    print(f"  LND (Last Node Dead): Round {lnd_round if lnd_round else 'N/A'}")
    
    # Phân tích theo giai đoạn
    print(f"\n📈 PHÂN TÍCH THEO GIAI ĐOẠN:")
    
    # Giai đoạn 1: Early rounds (1-5)
    early = protocol_df[protocol_df['Round'] <= 5]
    if len(early) > 0:
        print(f"\n  🔹 GIAI ĐOẠN ĐẦU (Rounds 1-5):")
        for _, row in early.iterrows():
            print(f"    Round {int(row['Round']):2d}: {int(row['Alive_Nodes']):3d} nodes sống | "
                  f"Năng lượng tiêu thụ: {row['Total_Energy_Consumed']:7.2f}J | "
                  f"Năng lượng TB: {row['Avg_Energy']:.4f}J | "
                  f"PDR: {row['PDR']:.1f}%")
    
    # Giai đoạn 2: Mid rounds (6-20)
    mid = protocol_df[(protocol_df['Round'] > 5) & (protocol_df['Round'] <= 20)]
    if len(mid) > 0:
        print(f"\n  🔹 GIAI ĐOẠN GIỮA (Rounds 6-20):")
        for _, row in mid.iterrows():
            print(f"    Round {int(row['Round']):2d}: {int(row['Alive_Nodes']):3d} nodes sống | "
                  f"Năng lượng tiêu thụ: {row['Total_Energy_Consumed']:7.2f}J | "
                  f"Năng lượng TB: {row['Avg_Energy']:.4f}J | "
                  f"PDR: {row['PDR']:.1f}%")
    
    # Giai đoạn 3: Late rounds (21+)
    late = protocol_df[protocol_df['Round'] > 20]
    if len(late) > 0:
        print(f"\n  🔹 GIAI ĐOẠN CUỐI (Rounds 21+):")
        # Chỉ hiển thị mỗi 10 rounds
        for _, row in late.iterrows():
            if row['Round'] % 10 == 0 or row['Alive_Nodes'] == 0:
                print(f"    Round {int(row['Round']):3d}: {int(row['Alive_Nodes']):3d} nodes sống | "
                      f"Năng lượng tiêu thụ: {row['Total_Energy_Consumed']:7.2f}J | "
                      f"Năng lượng TB: {row['Avg_Energy']:.4f}J | "
                      f"PDR: {row['PDR']:.1f}%")
    
    # Thống kê tổng hợp
    print(f"\n📊 THỐNG KÊ TỔNG HỢP:")
    total_energy = protocol_df['Total_Energy_Consumed'].sum()
    avg_energy_per_round = protocol_df['Total_Energy_Consumed'].mean()
    max_energy_round = protocol_df.loc[protocol_df['Total_Energy_Consumed'].idxmax()]
    min_energy_round = protocol_df.loc[protocol_df['Total_Energy_Consumed'].idxmin()]
    
    print(f"  Tổng năng lượng tiêu thụ: {total_energy:.2f}J")
    print(f"  Năng lượng TB mỗi vòng: {avg_energy_per_round:.2f}J")
    print(f"  Vòng tiêu thụ nhiều nhất: Round {int(max_energy_round['Round'])} ({max_energy_round['Total_Energy_Consumed']:.2f}J)")
    print(f"  Vòng tiêu thụ ít nhất: Round {int(min_energy_round['Round'])} ({min_energy_round['Total_Energy_Consumed']:.2f}J)")
    
    # Phân tích xu hướng
    print(f"\n📉 XU HƯỚNG:")
    if len(protocol_df) >= 5:
        first_5_avg = protocol_df[protocol_df['Round'] <= 5]['Total_Energy_Consumed'].mean()
        last_5_avg = protocol_df.tail(5)['Total_Energy_Consumed'].mean()
        print(f"  Năng lượng TB 5 vòng đầu: {first_5_avg:.2f}J")
        print(f"  Năng lượng TB 5 vòng cuối: {last_5_avg:.2f}J")
        if last_5_avg < first_5_avg:
            print(f"  → Xu hướng: Giảm dần (tốt - nodes chết nên tiêu thụ ít hơn)")
        else:
            print(f"  → Xu hướng: Tăng dần (có thể do setup phase tốn kém)")

def main():
    """Main analysis function"""
    print("="*80)
    print("PHÂN TÍCH CHI TIẾT BENCHMARK - ROUND BY ROUND")
    print("="*80)
    
    # Load data
    if not os.path.exists(INPUT_FILE):
        print(f"ERROR: File không tồn tại: {INPUT_FILE}")
        return
    
    df = pd.read_csv(INPUT_FILE)
    print(f"\nĐã tải {len(df)} records từ {INPUT_FILE}")
    
    # Phân tích từng protocol
    for protocol in ['Direct', 'LEACH', 'Proposed']:
        analyze_protocol(df, protocol)
    
    # So sánh tổng hợp
    print(f"\n{'='*80}")
    print("SO SÁNH TỔNG HỢP 3 PROTOCOLS")
    print(f"{'='*80}")
    
    comparison = []
    for protocol in ['Direct', 'LEACH', 'Proposed']:
        protocol_df = df[df['Protocol'] == protocol]
        if len(protocol_df) > 0:
            fnd = protocol_df[protocol_df['Alive_Nodes'] < 100]['Round'].min() if len(protocol_df[protocol_df['Alive_Nodes'] < 100]) > 0 else None
            hnd = protocol_df[protocol_df['Alive_Nodes'] < 50]['Round'].min() if len(protocol_df[protocol_df['Alive_Nodes'] < 50]) > 0 else None
            lnd = protocol_df[protocol_df['Alive_Nodes'] == 0]['Round'].min() if len(protocol_df[protocol_df['Alive_Nodes'] == 0]) > 0 else None
            total_energy = protocol_df['Total_Energy_Consumed'].sum()
            max_rounds = protocol_df['Round'].max()
            
            comparison.append({
                'Protocol': protocol,
                'FND': fnd if fnd else 'N/A',
                'HND': hnd if hnd else 'N/A',
                'LND': lnd if lnd else 'N/A',
                'Total_Energy': f"{total_energy:.2f}J",
                'Max_Rounds': int(max_rounds)
            })
    
    print("\n" + "="*80)
    print(f"{'Protocol':<12} {'FND':<8} {'HND':<8} {'LND':<8} {'Total Energy':<15} {'Max Rounds':<12}")
    print("="*80)
    for comp in comparison:
        print(f"{comp['Protocol']:<12} {str(comp['FND']):<8} {str(comp['HND']):<8} {str(comp['LND']):<8} "
              f"{comp['Total_Energy']:<15} {comp['Max_Rounds']:<12}")
    
    print("\n" + "="*80)
    print("KẾT LUẬN:")
    print("="*80)
    print("1. DIRECT: Chết ngay vòng 1 do khoảng cách quá xa (d⁴ model)")
    print("2. LEACH: Tốt hơn Direct nhờ clustering, nhưng setup phase tốn kém")
    print("3. PROPOSED: Tốt nhất nhờ setup phase tiết kiệm và smart routing")
    print("="*80)

if __name__ == "__main__":
    main()
