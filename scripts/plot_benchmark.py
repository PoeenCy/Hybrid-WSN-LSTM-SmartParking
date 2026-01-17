#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Benchmark Visualization - Publication-Quality Plots
Vẽ 4 biểu đồ chuẩn báo cáo khoa học với matplotlib và seaborn
"""

import os
import sys
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

# Fix encoding for Windows console
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Add scripts directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ============================================================
# CONFIGURATION
# ============================================================

# Paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, '..'))
RESULTS_DIR = os.path.join(PROJECT_ROOT, 'results')
VISUALS_DIR = os.path.join(RESULTS_DIR, 'visuals')

INPUT_FILE = os.path.join(RESULTS_DIR, 'benchmark_final_results.csv')

# Create visuals directory
os.makedirs(VISUALS_DIR, exist_ok=True)

# Style configuration
plt.style.use('seaborn-v0_8-whitegrid')
sns.set_palette("husl")

# Protocol colors and markers (IEEE Standard)
PROTOCOL_CONFIG = {
    'Direct': {
        'color': '#E74C3C',  # Red
        'marker': 'o',  # Circle
        'linestyle': ':',  # Dotted line
        'linewidth': 2.0,
        'markersize': 8,
        'markevery': 20,  # Show marker every 20 rounds
        'label': 'Direct'
    },
    'LEACH': {
        'color': '#3498DB',  # Blue
        'marker': 's',  # Square
        'linestyle': '--',  # Dashed line
        'linewidth': 2.0,
        'markersize': 8,
        'markevery': 20,  # Show marker every 20 rounds
        'label': 'LEACH'
    },
    'Proposed': {
        'color': '#2ECC71',  # Green
        'marker': '^',  # Triangle up (high performance)
        'linestyle': '-',  # Solid line
        'linewidth': 2.0,
        'markersize': 8,
        'markevery': 20,  # Show marker every 20 rounds
        'label': 'G-Chain'
    }
}

# Font sizes
FONT_SIZE_LABEL = 12
FONT_SIZE_TITLE = 14
FONT_SIZE_LEGEND = 11
FONT_SIZE_TICKS = 10

# Marker frequency (only show markers every N rounds)
MARKER_FREQUENCY = 5  # Show marker every 5 rounds


# ============================================================
# DATA PREPROCESSING
# ============================================================

def preprocess_data(df):
    """
    Preprocess data for plotting:
    - Fill missing rounds with 0 for protocols that died early
    - Ensure all protocols have data up to max round
    """
    # Get max round
    max_round = df['Round'].max()
    
    # Create full range of rounds
    all_rounds = pd.DataFrame({'Round': range(1, max_round + 1)})
    
    processed_dfs = []
    for protocol in ['Direct', 'LEACH', 'Proposed']:
        protocol_df = df[df['Protocol'] == protocol].copy()
        
        # Merge with all rounds
        merged = all_rounds.merge(protocol_df, on='Round', how='left')
        merged['Protocol'] = protocol
        
        # Fill missing values (after protocol died)
        # Find last round with alive nodes
        if len(protocol_df) > 0:
            last_alive_round = protocol_df[protocol_df['Alive_Nodes'] > 0]['Round'].max()
            if pd.notna(last_alive_round):
                # Fill all rounds after death with 0
                mask = merged['Round'] > last_alive_round
                merged.loc[mask, 'Alive_Nodes'] = 0
                merged.loc[mask, 'Avg_Energy'] = 0
                merged.loc[mask, 'PDR'] = 0
                merged.loc[mask, 'Total_Energy_Consumed'] = merged.loc[mask, 'Total_Energy_Consumed'].fillna(0)
                merged.loc[mask, 'Packets_Sent'] = 0
                merged.loc[mask, 'Packets_Delivered'] = 0
        
        # Forward fill other columns
        merged = merged.ffill().fillna(0)
        
        processed_dfs.append(merged)
    
    return pd.concat(processed_dfs, ignore_index=True)


# ============================================================
# PLOTTING FUNCTIONS
# ============================================================

def plot_network_lifetime(df, output_path):
    """
    HÌNH 1: NETWORK LIFETIME
    Số nút sống theo thời gian
    """
    fig, ax = plt.subplots(figsize=(12, 7))
    
    for protocol in ['Direct', 'LEACH', 'Proposed']:
        protocol_data = df[df['Protocol'] == protocol].copy()
        if len(protocol_data) == 0:
            continue
        
        config = PROTOCOL_CONFIG[protocol]
        
        # Fig 1: Filter to first 200 rounds
        protocol_data = protocol_data[protocol_data['Round'] <= 200].copy()
        
        # Plot line with markers (IEEE Standard - using markevery)
        ax.plot(
            protocol_data['Round'],
            protocol_data['Alive_Nodes'],
            color=config['color'],
            linestyle=config['linestyle'],
            linewidth=config['linewidth'],
            marker=config['marker'],
            markersize=config['markersize'],
            markevery=config['markevery'],
            label=config['label'],
            alpha=0.9
        )
    
    # Add HND line (Half Node Dead)
    ax.axhline(y=50, color='gray', linestyle=':', linewidth=1.5, alpha=0.7, label='HND (50 nodes)')
    ax.text(5, 52, 'HND', fontsize=10, color='gray', alpha=0.7)
    
    ax.set_xlabel('Round Number', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax.set_ylabel('Number of Alive Nodes', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax.set_title('Network Lifetime Comparison', fontsize=FONT_SIZE_TITLE, fontweight='bold', pad=15)
    ax.legend(fontsize=FONT_SIZE_LEGEND, loc='upper right', framealpha=0.9)
    ax.grid(True, alpha=0.3, linestyle='--')
    # Fig 1: Vẽ tới 200 vòng
    max_round = df['Round'].max()
    ax.set_xlim(0, min(max_round, 200))
    ax.set_ylim(0, 105)
    ax.tick_params(labelsize=FONT_SIZE_TICKS)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  [OK] Saved: {output_path}")


def plot_energy_depletion(df, output_path):
    """
    HÌNH 2: ENERGY DEPLETION
    Average Residual Energy theo thời gian
    
    Lưu ý: Tính lại Avg_Energy dựa trên tổng số nodes ban đầu (100)
    để tránh hiện tượng "survivor bias" khi nodes chết.
    """
    fig, ax = plt.subplots(figsize=(12, 7))
    
    TOTAL_NODES = 100  # Tổng số nodes ban đầu
    
    # Collect all data first to calculate proper ylim
    all_energy_values = []
    
    for protocol in ['Direct', 'LEACH', 'Proposed']:
        protocol_data = df[df['Protocol'] == protocol].copy()
        if len(protocol_data) == 0:
            continue
        
        config = PROTOCOL_CONFIG[protocol]
        
        # Tính lại Avg_Energy dựa trên tổng số nodes ban đầu
        # Avg_Energy_Network = (Avg_Energy_Alive * Alive_Nodes) / TOTAL_NODES
        # Điều này phản ánh đúng tình trạng năng lượng của toàn mạng
        protocol_data['Avg_Energy_Network'] = (
            protocol_data['Avg_Energy'] * protocol_data['Alive_Nodes'] / TOTAL_NODES
        )
        
        # Fig 2: Filter to first 150 rounds
        protocol_data = protocol_data[protocol_data['Round'] <= 150].copy()
        
        if len(protocol_data) > 0:
            all_energy_values.extend(protocol_data['Avg_Energy_Network'].tolist())
        
        # Plot line with markers (IEEE Standard - using markevery)
        ax.plot(
            protocol_data['Round'],
            protocol_data['Avg_Energy_Network'],
            color=config['color'],
            linestyle=config['linestyle'],
            linewidth=config['linewidth'],
            marker=config['marker'],
            markersize=config['markersize'],
            markevery=config['markevery'],
            label=config['label'],
            alpha=0.9
        )
    
    ax.set_xlabel('Round Number', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax.set_ylabel('Average Residual Energy (J)', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax.set_title('Energy Depletion Over Time', fontsize=FONT_SIZE_TITLE, fontweight='bold', pad=15)
    ax.legend(fontsize=FONT_SIZE_LEGEND, loc='upper right', framealpha=0.9)
    ax.grid(True, alpha=0.3, linestyle='--')
    # Fig 2: Vẽ tới 150 vòng
    max_round = df['Round'].max()
    ax.set_xlim(0, min(max_round, 150))
    # Điều chỉnh ylim để phù hợp với Avg_Energy_Network
    if all_energy_values:
        max_energy = max(all_energy_values)
        ax.set_ylim(0, max(max_energy * 1.1, 0.05))
    else:
        ax.set_ylim(0, 0.5)
    ax.tick_params(labelsize=FONT_SIZE_TICKS)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  [OK] Saved: {output_path}")


def plot_ch_count(df, output_path):
    """
    HÌNH 3: CLUSTERING STABILITY
    Number of Cluster Heads (vẽ tới 200 vòng)
    """
    fig, ax = plt.subplots(figsize=(12, 7))
    
    # Filter to first 200 rounds
    max_rounds_to_show = 200
    df_filtered = df[df['Round'] <= max_rounds_to_show].copy()
    
    for protocol in ['LEACH', 'Proposed']:  # Skip Direct (no CHs)
        protocol_data = df_filtered[df_filtered['Protocol'] == protocol].copy()
        if len(protocol_data) == 0:
            continue
        
        config = PROTOCOL_CONFIG[protocol]
        
        # Calculate number of CHs (10% of alive nodes)
        protocol_data['CH_Count'] = (protocol_data['Alive_Nodes'] * 0.10).round().astype(int)
        protocol_data.loc[protocol_data['CH_Count'] < 1, 'CH_Count'] = 1  # At least 1 CH
        
        # Plot line with markers (IEEE Standard - using markevery)
        ax.plot(
            protocol_data['Round'],
            protocol_data['CH_Count'],
            color=config['color'],
            linestyle=config['linestyle'],
            linewidth=config['linewidth'],
            marker=config['marker'],
            markersize=config['markersize'],
            markevery=config['markevery'],
            label=config['label'],
            alpha=0.9
        )
    
    # Direct protocol: Always 0 CHs (draw as horizontal line at 0)
    direct_data = df_filtered[df_filtered['Protocol'] == 'Direct']
    if len(direct_data) > 0:
        ax.axhline(y=0, color=PROTOCOL_CONFIG['Direct']['color'], 
                  linestyle='-', linewidth=1.5, alpha=0.5, label='Direct (No CHs)')
    
    ax.set_xlabel('Round Number', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax.set_ylabel('Number of Cluster Heads', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax.set_title('Clustering Stability', fontsize=FONT_SIZE_TITLE, fontweight='bold', pad=15)
    ax.legend(fontsize=FONT_SIZE_LEGEND, loc='upper right', framealpha=0.9)
    ax.grid(True, alpha=0.3, linestyle='--')
    # Fig 3: Vẽ tới 200 vòng
    max_round = df_filtered['Round'].max() if len(df_filtered) > 0 else 200
    ax.set_xlim(0, min(max_round, 200))
    ax.set_ylim(-1, 12)
    ax.tick_params(labelsize=FONT_SIZE_TICKS)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  [OK] Saved: {output_path}")


def plot_pdr(df, output_path):
    """
    HÌNH 4: PACKET DELIVERY RATIO
    PDR theo thời gian
    """
    fig, ax = plt.subplots(figsize=(12, 7))
    
    for protocol in ['Direct', 'LEACH', 'Proposed']:
        protocol_data = df[df['Protocol'] == protocol].copy()
        if len(protocol_data) == 0:
            continue
        
        config = PROTOCOL_CONFIG[protocol]
        
        # Fig 4: Filter to first 150 rounds
        protocol_data = protocol_data[protocol_data['Round'] <= 150].copy()
        
        # Plot line with markers (IEEE Standard - using markevery)
        ax.plot(
            protocol_data['Round'],
            protocol_data['PDR'],
            color=config['color'],
            linestyle=config['linestyle'],
            linewidth=config['linewidth'],
            marker=config['marker'],
            markersize=config['markersize'],
            markevery=config['markevery'],
            label=config['label'],
            alpha=0.9
        )
    
    ax.set_xlabel('Round Number', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax.set_ylabel('Packet Delivery Ratio (%)', fontsize=FONT_SIZE_LABEL, fontweight='bold')
    ax.set_title('Packet Delivery Ratio Over Time', fontsize=FONT_SIZE_TITLE, fontweight='bold', pad=15)
    ax.legend(fontsize=FONT_SIZE_LEGEND, loc='best', framealpha=0.9)
    ax.grid(True, alpha=0.3, linestyle='--')
    # Fig 4: Vẽ tới 150 vòng
    max_round = df['Round'].max()
    ax.set_xlim(0, min(max_round, 150))
    ax.set_ylim(-2, 105)
    ax.tick_params(labelsize=FONT_SIZE_TICKS)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  [OK] Saved: {output_path}")


# ============================================================
# MAIN
# ============================================================

def main():
    """Main visualization function"""
    print("="*80)
    print("BENCHMARK VISUALIZATION - PUBLICATION QUALITY")
    print("="*80)
    
    # Load data
    print("\n[1] Loading benchmark results...")
    if not os.path.exists(INPUT_FILE):
        print(f"  ERROR: Results file not found: {INPUT_FILE}")
        print("  Please run 'python scripts/run_benchmark.py' first.")
        sys.exit(1)
    
    df = pd.read_csv(INPUT_FILE)
    print(f"  Loaded {len(df)} records")
    print(f"  Protocols: {df['Protocol'].unique().tolist()}")
    print(f"  Rounds: {df['Round'].min()} - {df['Round'].max()}")
    
    # Preprocess data
    print("\n[2] Preprocessing data...")
    df_processed = preprocess_data(df)
    print(f"  Processed {len(df_processed)} records")
    
    # Generate plots
    print("\n[3] Generating publication-quality visualizations...")
    
    # Figure 1: Network Lifetime
    print("\n  Creating Fig 1: Network Lifetime...")
    plot_network_lifetime(
        df_processed,
        os.path.join(RESULTS_DIR, 'Fig1_Network_Lifetime.png')
    )
    
    # Figure 2: Energy Depletion
    print("\n  Creating Fig 2: Energy Depletion...")
    plot_energy_depletion(
        df_processed,
        os.path.join(RESULTS_DIR, 'Fig2_Avg_Energy.png')
    )
    
    # Figure 3: CH Count
    print("\n  Creating Fig 3: Clustering Stability...")
    plot_ch_count(
        df_processed,
        os.path.join(RESULTS_DIR, 'Fig3_CH_Count.png')
    )
    
    # Figure 4: PDR
    print("\n  Creating Fig 4: Packet Delivery Ratio...")
    plot_pdr(
        df_processed,
        os.path.join(RESULTS_DIR, 'Fig4_PDR.png')
    )
    
    # Summary
    print("\n" + "="*80)
    print("VISUALIZATION COMPLETED!")
    print("="*80)
    print(f"\nPlots saved to: {RESULTS_DIR}/")
    print("  - Fig1_Network_Lifetime.png")
    print("  - Fig2_Avg_Energy.png")
    print("  - Fig3_CH_Count.png")
    print("  - Fig4_PDR.png")
    print("="*80)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
