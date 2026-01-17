#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate WSN Output Data for LSTM
Simulates realistic WSN data with packet loss and missing timestamps
"""

import pandas as pd
import numpy as np
import random
import os

# Configuration
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))

GROUND_TRUTH_FILE = os.path.join(PROJECT_ROOT, "data", "predictions", "parking_states.csv")
OUTPUT_FILE = os.path.join(PROJECT_ROOT, "data", "predictions", "wsn_output_for_lstm.csv")
PACKET_LOSS_RATE = 0.01  # 1% packet loss (same as simulation)
RANDOM_SEED = 42

def generate_wsn_output():
    """
    Generate WSN output data with packet loss
    Simulates what WSN actually delivers (not all data)
    """
    print("=" * 70)
    print("GENERATING WSN OUTPUT DATA")
    print("=" * 70)
    
    random.seed(RANDOM_SEED)
    np.random.seed(RANDOM_SEED)
    
    # Load ground truth
    print("\n[1] Loading ground truth data...")
    df = pd.read_csv(GROUND_TRUTH_FILE)
    print(f"  Total records: {len(df)}")
    print(f"  Parking spots: {df['parking_id'].nunique()}")
    print(f"  Time range: {df['timestamp'].min():.0f}s - {df['timestamp'].max():.0f}s")
    
    # Simulate packet loss
    print(f"\n[2] Simulating packet loss ({PACKET_LOSS_RATE*100}%)...")
    
    # For each record, randomly decide if it's delivered
    df['delivered'] = np.random.random(len(df)) >= PACKET_LOSS_RATE
    
    # Keep only delivered packets
    df_wsn = df[df['delivered']].copy()
    df_wsn = df_wsn.drop(columns=['delivered'])
    
    lost_packets = len(df) - len(df_wsn)
    loss_rate = lost_packets / len(df) * 100
    
    print(f"  Original records: {len(df)}")
    print(f"  Delivered records: {len(df_wsn)}")
    print(f"  Lost packets: {lost_packets}")
    print(f"  Actual loss rate: {loss_rate:.2f}%")
    
    # Save WSN output
    print(f"\n[3] Saving WSN output...")
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    df_wsn.to_csv(OUTPUT_FILE, index=False)
    print(f"  Saved: {OUTPUT_FILE}")
    
    # Statistics per parking spot
    print(f"\n[4] Statistics per parking spot:")
    stats = df_wsn.groupby('parking_id').size()
    print(f"  Min records: {stats.min()}")
    print(f"  Max records: {stats.max()}")
    print(f"  Mean records: {stats.mean():.1f}")
    print(f"  Median records: {stats.median():.1f}")
    
    print("\n" + "=" * 70)
    print("WSN OUTPUT DATA GENERATED!")
    print("=" * 70)
    
    return df_wsn


if __name__ == "__main__":
    generate_wsn_output()
