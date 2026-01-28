#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
G-Chain PDR Analysis Plot
Phân tích và vẽ biểu đồ PDR (Packet Delivery Ratio) cho G-Chain protocol sau TDMA
"""

import os
import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

# Fix encoding for Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# ============================================================
# CONFIGURATION
# ============================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, '..'))
RESULTS_DIR = os.path.join(PROJECT_ROOT, 'results')

INPUT_FILE = os.path.join(RESULTS_DIR, 'benchmark_final_results.csv')
OUTPUT_FILE = os.path.join(RESULTS_DIR, 'GChain_PDR_Analysis.png')

# Plotting style
try:
    plt.style.use('seaborn-v0_8-whitegrid')
except:
    plt.style.use('seaborn-whitegrid')
sns.set_palette("husl")

# Font sizes
FONT_SIZE_LABEL = 14
FONT_SIZE_TITLE = 16
FONT_SIZE_LEGEND = 12
FONT_SIZE_TICKS = 11

# Colors
GCHAIN_COLOR = '#2ecc71'  # Green
TREND_COLOR = '#e74c3c'  # Red for trend line
AVG_LINE_COLOR = '#3498db'  # Blue for average line

# ============================================================
# DATA LOADING AND PROCESSING
# ============================================================

def load_and_process_data():
    """Load and process G-Chain PDR data"""
    if not os.path.exists(INPUT_FILE):
        print(f"ERROR: File not found: {INPUT_FILE}")
        return None
    
    df = pd.read_csv(INPUT_FILE)
    
    # Filter for G-Chain (Proposed) protocol only
    df_gchain = df[df['Protocol'] == 'Proposed'].copy()
    
    if len(df_gchain) == 0:
        print("ERROR: No G-Chain (Proposed) data found!")
        return None
    
    # Sort by round
    df_gchain = df_gchain.sort_values('Round').reset_index(drop=True)
    
    # Calculate moving average for smoother trend
    window_size = 10  # 10-round moving average
    df_gchain['PDR_MA'] = df_gchain['PDR'].rolling(window=window_size, min_periods=1).mean()
    
    # Calculate statistics
    avg_pdr = df_gchain['PDR'].mean()
    median_pdr = df_gchain['PDR'].median()
    std_pdr = df_gchain['PDR'].std()
    min_pdr = df_gchain['PDR'].min()
    max_pdr = df_gchain['PDR'].max()
    
    # Calculate PDR by phase (early, middle, late)
    total_rounds = len(df_gchain)
    early_rounds = df_gchain[df_gchain['Round'] <= total_rounds // 3]
    middle_rounds = df_gchain[(df_gchain['Round'] > total_rounds // 3) & 
                              (df_gchain['Round'] <= 2 * total_rounds // 3)]
    late_rounds = df_gchain[df_gchain['Round'] > 2 * total_rounds // 3]
    
    stats_dict = {
        'avg_pdr': avg_pdr,
        'median_pdr': median_pdr,
        'std_pdr': std_pdr,
        'min_pdr': min_pdr,
        'max_pdr': max_pdr,
        'early_avg': early_rounds['PDR'].mean() if len(early_rounds) > 0 else 0,
        'middle_avg': middle_rounds['PDR'].mean() if len(middle_rounds) > 0 else 0,
        'late_avg': late_rounds['PDR'].mean() if len(late_rounds) > 0 else 0,
        'total_rounds': total_rounds
    }
    
    return df_gchain, stats_dict


# ============================================================
# PLOTTING FUNCTIONS
# ============================================================

def plot_pdr_analysis(df_gchain, stats_dict):
    """Create comprehensive PDR analysis plot"""
    
    # Create figure with subplots
    fig = plt.figure(figsize=(16, 12))
    gs = fig.add_gridspec(3, 2, hspace=0.3, wspace=0.3)
    
    # Main PDR plot (top, spans 2 columns)
    ax_main = fig.add_subplot(gs[0, :])
    
    # PDR distribution (middle left)
    ax_dist = fig.add_subplot(gs[1, 0])
    
    # PDR by phase (middle right)
    ax_phase = fig.add_subplot(gs[1, 1])
    
    # PDR vs Alive Nodes (bottom left)
    ax_alive = fig.add_subplot(gs[2, 0])
    
    # PDR vs Energy Efficiency (bottom right)
    ax_energy = fig.add_subplot(gs[2, 1])
    
    # ============================================================
    # Plot 1: Main PDR Timeline
    # ============================================================
    rounds = df_gchain['Round'].values
    pdr = df_gchain['PDR'].values
    pdr_ma = df_gchain['PDR_MA'].values
    
    # Plot actual PDR with markers
    ax_main.plot(rounds, pdr, color=GCHAIN_COLOR, alpha=0.3, linewidth=1.0, 
                 label='PDR thực tế', marker='o', markersize=3, markevery=20)
    
    # Plot moving average (trend line)
    ax_main.plot(rounds, pdr_ma, color=TREND_COLOR, linewidth=2.5, 
                 label=f'Xu hướng (MA {10} rounds)', linestyle='-')
    
    # Plot average line
    ax_main.axhline(y=stats_dict['avg_pdr'], color=AVG_LINE_COLOR, 
                    linewidth=2.0, linestyle='--', label=f'Trung bình: {stats_dict["avg_pdr"]:.2f}%')
    
    # Plot 95% target line
    ax_main.axhline(y=95.0, color='orange', linewidth=2.0, 
                    linestyle=':', label='Mục tiêu: 95%', alpha=0.7)
    
    # Plot 98% target line
    ax_main.axhline(y=98.0, color='purple', linewidth=2.0, 
                    linestyle=':', label='Mục tiêu: 98%', alpha=0.7)
    
    ax_main.set_xlabel('Round (Vòng)', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax_main.set_ylabel('PDR (%)', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax_main.set_title('G-Chain Protocol: Phân tích PDR theo thời gian (với TDMA)', 
                     fontsize=FONT_SIZE_TITLE, fontweight='bold', pad=20)
    ax_main.set_xlim(0, min(df_gchain['Round'].max(), 200))
    ax_main.set_ylim(-2, 105)
    ax_main.grid(True, alpha=0.3, linestyle='--')
    ax_main.legend(loc='best', fontsize=FONT_SIZE_LEGEND, framealpha=0.9)
    ax_main.tick_params(labelsize=FONT_SIZE_TICKS)
    
    # Add statistics text box
    stats_text = f'Thống kê:\n'
    stats_text += f'Trung bình: {stats_dict["avg_pdr"]:.2f}%\n'
    stats_text += f'Trung vị: {stats_dict["median_pdr"]:.2f}%\n'
    stats_text += f'Độ lệch chuẩn: {stats_dict["std_pdr"]:.2f}%\n'
    stats_text += f'Min: {stats_dict["min_pdr"]:.2f}%\n'
    stats_text += f'Max: {stats_dict["max_pdr"]:.2f}%\n'
    stats_text += f'Tổng rounds: {stats_dict["total_rounds"]}'
    
    ax_main.text(0.02, 0.98, stats_text, transform=ax_main.transAxes,
                fontsize=10, verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
    
    # ============================================================
    # Plot 2: PDR Distribution (Histogram)
    # ============================================================
    ax_dist.hist(pdr, bins=30, color=GCHAIN_COLOR, alpha=0.7, edgecolor='black', linewidth=1.2)
    ax_dist.axvline(x=stats_dict['avg_pdr'], color=AVG_LINE_COLOR, 
                    linewidth=2.5, linestyle='--', label=f'Trung bình: {stats_dict["avg_pdr"]:.2f}%')
    ax_dist.axvline(x=stats_dict['median_pdr'], color='orange', 
                    linewidth=2.5, linestyle='--', label=f'Trung vị: {stats_dict["median_pdr"]:.2f}%')
    ax_dist.set_xlabel('PDR (%)', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax_dist.set_ylabel('Tần suất', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax_dist.set_title('Phân bố PDR', fontsize=FONT_SIZE_TITLE, fontweight='bold')
    ax_dist.grid(True, alpha=0.3, axis='y', linestyle='--')
    ax_dist.legend(fontsize=FONT_SIZE_LEGEND)
    ax_dist.tick_params(labelsize=FONT_SIZE_TICKS)
    
    # ============================================================
    # Plot 3: PDR by Phase
    # ============================================================
    phases = ['Giai đoạn đầu\n(1/3 đầu)', 'Giai đoạn giữa\n(1/3 giữa)', 'Giai đoạn cuối\n(1/3 cuối)']
    phase_pdr = [stats_dict['early_avg'], stats_dict['middle_avg'], stats_dict['late_avg']]
    colors_phase = ['#3498db', '#2ecc71', '#e74c3c']
    
    bars = ax_phase.bar(phases, phase_pdr, color=colors_phase, alpha=0.8, edgecolor='black', linewidth=1.5)
    ax_phase.axhline(y=95.0, color='orange', linewidth=2.0, linestyle=':', label='Mục tiêu: 95%', alpha=0.7)
    ax_phase.axhline(y=98.0, color='purple', linewidth=2.0, linestyle=':', label='Mục tiêu: 98%', alpha=0.7)
    
    # Add value labels on bars
    for bar, value in zip(bars, phase_pdr):
        height = bar.get_height()
        ax_phase.text(bar.get_x() + bar.get_width()/2., height,
                     f'{value:.2f}%', ha='center', va='bottom', 
                     fontsize=12, fontweight='bold')
    
    ax_phase.set_ylabel('PDR Trung bình (%)', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax_phase.set_title('PDR theo Giai đoạn', fontsize=FONT_SIZE_TITLE, fontweight='bold')
    ax_phase.set_ylim(0, 105)
    ax_phase.grid(True, alpha=0.3, axis='y', linestyle='--')
    ax_phase.legend(fontsize=FONT_SIZE_LEGEND)
    ax_phase.tick_params(labelsize=FONT_SIZE_TICKS)
    
    # ============================================================
    # Plot 4: PDR vs Alive Nodes
    # ============================================================
    ax_alive.scatter(df_gchain['Alive_Nodes'], df_gchain['PDR'], 
                    color=GCHAIN_COLOR, alpha=0.6, s=50, edgecolors='black', linewidth=0.5)
    
    # Add trend line
    if len(df_gchain) > 1:
        z = np.polyfit(df_gchain['Alive_Nodes'], df_gchain['PDR'], 1)
        p = np.poly1d(z)
        x_trend = np.linspace(df_gchain['Alive_Nodes'].min(), df_gchain['Alive_Nodes'].max(), 100)
        ax_alive.plot(x_trend, p(x_trend), color=TREND_COLOR, linewidth=2.5, 
                     linestyle='--', label='Xu hướng', alpha=0.8)
    
    ax_alive.set_xlabel('Số Nodes Còn Sống', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax_alive.set_ylabel('PDR (%)', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax_alive.set_title('PDR vs Số Nodes Còn Sống', fontsize=FONT_SIZE_TITLE, fontweight='bold')
    ax_alive.grid(True, alpha=0.3, linestyle='--')
    ax_alive.legend(fontsize=FONT_SIZE_LEGEND)
    ax_alive.tick_params(labelsize=FONT_SIZE_TICKS)
    
    # ============================================================
    # Plot 5: PDR vs Energy Efficiency
    # ============================================================
    ax_energy.scatter(df_gchain['Energy_Efficiency'], df_gchain['PDR'], 
                     color=GCHAIN_COLOR, alpha=0.6, s=50, edgecolors='black', linewidth=0.5)
    
    # Add trend line
    if len(df_gchain) > 1 and df_gchain['Energy_Efficiency'].std() > 0:
        z = np.polyfit(df_gchain['Energy_Efficiency'], df_gchain['PDR'], 1)
        p = np.poly1d(z)
        x_trend = np.linspace(df_gchain['Energy_Efficiency'].min(), 
                             df_gchain['Energy_Efficiency'].max(), 100)
        ax_energy.plot(x_trend, p(x_trend), color=TREND_COLOR, linewidth=2.5, 
                      linestyle='--', label='Xu hướng', alpha=0.8)
    
    ax_energy.set_xlabel('Energy Efficiency (packets/J)', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax_energy.set_ylabel('PDR (%)', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax_energy.set_title('PDR vs Energy Efficiency', fontsize=FONT_SIZE_TITLE, fontweight='bold')
    ax_energy.grid(True, alpha=0.3, linestyle='--')
    ax_energy.legend(fontsize=FONT_SIZE_LEGEND)
    ax_energy.tick_params(labelsize=FONT_SIZE_TICKS)
    
    # ============================================================
    # Final touches
    # ============================================================
    fig.suptitle('G-Chain Protocol: Phân tích Độ tin cậy Truyền thông (PDR) với TDMA', 
                 fontsize=18, fontweight='bold', y=0.995)
    
    # Adjust layout to prevent warnings
    try:
        plt.tight_layout()
    except:
        pass
    
    plt.savefig(OUTPUT_FILE, dpi=300, bbox_inches='tight')
    print(f"\n✅ Đã lưu biểu đồ: {OUTPUT_FILE}")
    
    return fig


# ============================================================
# MAIN
# ============================================================

def main():
    """Main function"""
    print("="*80)
    print("G-CHAIN PDR ANALYSIS PLOT GENERATOR")
    print("="*80)
    
    # Load and process data
    print("\n[1] Loading and processing data...")
    result = load_and_process_data()
    
    if result is None:
        print("ERROR: Failed to load data!")
        return
    
    df_gchain, stats_dict = result
    print(f"  Loaded {len(df_gchain)} rounds of G-Chain data")
    print(f"\n  PDR Statistics:")
    print(f"    Average: {stats_dict['avg_pdr']:.2f}%")
    print(f"    Median: {stats_dict['median_pdr']:.2f}%")
    print(f"    Std Dev: {stats_dict['std_pdr']:.2f}%")
    print(f"    Min: {stats_dict['min_pdr']:.2f}%")
    print(f"    Max: {stats_dict['max_pdr']:.2f}%")
    print(f"    Early Phase: {stats_dict['early_avg']:.2f}%")
    print(f"    Middle Phase: {stats_dict['middle_avg']:.2f}%")
    print(f"    Late Phase: {stats_dict['late_avg']:.2f}%")
    
    # Generate plot
    print("\n[2] Generating PDR analysis plot...")
    plot_pdr_analysis(df_gchain, stats_dict)
    
    print("\n" + "="*80)
    print("ANALYSIS COMPLETED!")
    print("="*80)
    print(f"\nOutput file: {OUTPUT_FILE}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
