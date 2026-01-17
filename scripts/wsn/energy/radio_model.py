#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
First-Order Radio Energy Model
Based on: Marhoon et al. (2025)

This module provides standardized energy calculation functions for WSN simulation.
All energy values are in Joules (J).
"""

import math

# ============================================================
# PHYSICAL CONSTANTS (DO NOT MODIFY)
# ============================================================

# Energy dissipation for electronics (TX and RX)
E_ELEC = 50e-9  # J/bit

# Free Space amplification coefficient (d^2 model)
E_FS = 10e-12  # J/bit/m²

# Multipath Fading amplification coefficient (d^4 model)
E_MP = 0.0013e-12  # J/bit/m⁴

# Data Aggregation energy
E_DA = 5e-9  # J/bit/signal

# Standard packet size
PACKET_SIZE = 4000  # bits

# Control packet size (for LEACH setup phase)
CONTROL_PACKET_SIZE = 200  # bits

# ============================================================
# DISTANCE THRESHOLD CALCULATION
# ============================================================

# Calculate crossover distance d₀
# Below d₀: use Free Space model (d²)
# Above d₀: use Multipath model (d⁴)
D0 = math.sqrt(E_FS / E_MP)

print(f"[Energy Model] Distance threshold d0 = {D0:.2f} meters")
print(f"[Energy Model] Distance < {D0:.2f}m: Free Space (d^2)")
print(f"[Energy Model] Distance >= {D0:.2f}m: Multipath (d^4)")

# ============================================================
# ENERGY CALCULATION FUNCTIONS
# ============================================================

def calculate_tx_energy(distance: float, num_bits: int = PACKET_SIZE) -> float:
    """
    Calculate transmission energy based on First-Order Radio Model.
    
    Uses Free Space (d²) model for short distances (< d₀)
    Uses Multipath (d⁴) model for long distances (≥ d₀)
    
    Args:
        distance: Distance to receiver in meters
        num_bits: Number of bits to transmit (default: PACKET_SIZE)
    
    Returns:
        Energy consumed in Joules
    
    Formula:
        E_TX = E_ELEC × k + E_amp × k × d^n
        where n = 2 (Free Space) or 4 (Multipath)
    """
    if distance < 0:
        raise ValueError(f"Distance cannot be negative: {distance}")
    
    # Electronics energy (constant)
    e_elec_cost = num_bits * E_ELEC
    
    # Amplification energy (distance-dependent)
    if distance < D0:
        # Free Space model (d²)
        e_amp_cost = num_bits * E_FS * (distance ** 2)
    else:
        # Multipath model (d⁴)
        e_amp_cost = num_bits * E_MP * (distance ** 4)
    
    return e_elec_cost + e_amp_cost


def calculate_rx_energy(num_bits: int = PACKET_SIZE) -> float:
    """
    Calculate reception energy.
    
    Reception only consumes electronics energy (no amplification).
    
    Args:
        num_bits: Number of bits to receive (default: PACKET_SIZE)
    
    Returns:
        Energy consumed in Joules
    
    Formula:
        E_RX = E_ELEC × k
    """
    return num_bits * E_ELEC


def calculate_aggregation_energy(num_bits: int = PACKET_SIZE, num_signals: int = 1) -> float:
    """
    Calculate data aggregation energy.
    
    Energy required to process and combine multiple data signals.
    
    Args:
        num_bits: Number of bits per signal (default: PACKET_SIZE)
        num_signals: Number of signals to aggregate
    
    Returns:
        Energy consumed in Joules
    
    Formula:
        E_AGG = E_DA × k × n
        where n = number of signals
    """
    return num_bits * E_DA * num_signals


def get_energy_constants():
    """
    Get all energy model constants.
    
    Returns:
        Dictionary containing all constants
    """
    return {
        'E_ELEC': E_ELEC,
        'E_FS': E_FS,
        'E_MP': E_MP,
        'E_DA': E_DA,
        'D0': D0,
        'PACKET_SIZE': PACKET_SIZE
    }


# ============================================================
# VALIDATION
# ============================================================

if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("FIRST-ORDER RADIO ENERGY MODEL - VALIDATION")
    print("=" * 70)
    
    # Print constants
    print("\n[1] Physical Constants:")
    constants = get_energy_constants()
    for key, value in constants.items():
        if key == 'PACKET_SIZE':
            print(f"  {key} = {value} bits")
        elif key == 'D0':
            print(f"  {key} = {value:.2f} meters")
        else:
            suffix = ""
            if key == 'E_FS':
                suffix = "/m^2"
            elif key == 'E_MP':
                suffix = "/m^4"
            elif key == 'E_DA':
                suffix = "/signal"
            print(f"  {key} = {value:.2e} J/bit{suffix}")
    
    # Test cases
    print("\n[2] Test Cases (4000 bits):")
    
    test_distances = [10, 50, 87.7, 100, 200]
    
    for dist in test_distances:
        e_tx = calculate_tx_energy(dist)
        model = "Free Space (d^2)" if dist < D0 else "Multipath (d^4)"
        print(f"\n  Distance: {dist}m ({model})")
        print(f"    E_TX = {e_tx:.9f} J ({e_tx*1e6:.6f} uJ)")
        print(f"    E_RX = {calculate_rx_energy():.9f} J ({calculate_rx_energy()*1e6:.6f} uJ)")
    
    # Aggregation test
    print("\n[3] Aggregation Test:")
    for n in [1, 5, 10]:
        e_agg = calculate_aggregation_energy(num_signals=n)
        print(f"  {n} signals: E_AGG = {e_agg:.9f} J ({e_agg*1e6:.6f} uJ)")
    
    print("\n" + "=" * 70)
    print("VALIDATION COMPLETED")
    print("=" * 70)
