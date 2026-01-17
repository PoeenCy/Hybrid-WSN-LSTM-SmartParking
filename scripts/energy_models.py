#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Energy Models Library - Standard WSN Energy Calculations
Based on Heinzelman/Marhoon First-Order Radio Model

This module provides standardized energy calculation functions for WSN simulation.
All energy values are in Joules (J).
"""

import math


class RadioModel:
    """
    First-Order Radio Model for WSN Energy Calculations
    
    Physical constants based on standard WSN research papers:
    - E_ELEC: Electronics energy (50 nJ/bit)
    - E_FS: Free Space amplification (10 pJ/bit/m²)
    - E_MP: Multipath Fading amplification (0.0013 pJ/bit/m⁴)
    - E_DA: Data Aggregation energy (5 nJ/bit/signal)
    """
    
    # Physical Constants
    E_ELEC = 50e-9  # J/bit - Electronics energy
    E_FS = 10e-12  # J/bit/m² - Free Space amplification
    E_MP = 0.0013e-12  # J/bit/m⁴ - Multipath Fading amplification
    E_DA = 5e-9  # J/bit/signal - Data Aggregation energy
    
    # Distance threshold (automatically calculated)
    # Below d0: use Free Space model (d²)
    # Above d0: use Multipath model (d⁴)
    D0 = math.sqrt(E_FS / E_MP)  # ≈ 87.7 meters
    
    @staticmethod
    def calc_tx_energy(bits: int, distance: float) -> float:
        """
        Calculate transmission energy based on First-Order Radio Model.
        
        Automatically selects d² (Free Space) or d⁴ (Multipath) model
        based on distance threshold d0.
        
        Args:
            bits: Number of bits to transmit
            distance: Distance to receiver in meters
        
        Returns:
            Energy consumed in Joules
        
        Formula:
            E_TX = E_ELEC × k + E_amp × k × d^n
            where n = 2 (Free Space) if d < d0, else n = 4 (Multipath)
        """
        if distance < 0:
            raise ValueError(f"Distance cannot be negative: {distance}")
        
        # Electronics energy (constant)
        e_elec_cost = bits * RadioModel.E_ELEC
        
        # Amplification energy (distance-dependent)
        if distance < RadioModel.D0:
            # Free Space model (d²)
            e_amp_cost = bits * RadioModel.E_FS * (distance ** 2)
        else:
            # Multipath model (d⁴)
            e_amp_cost = bits * RadioModel.E_MP * (distance ** 4)
        
        return e_elec_cost + e_amp_cost
    
    @staticmethod
    def calc_rx_energy(bits: int) -> float:
        """
        Calculate reception energy.
        
        Reception only consumes electronics energy (no amplification).
        
        Args:
            bits: Number of bits to receive
        
        Returns:
            Energy consumed in Joules
        
        Formula:
            E_RX = E_ELEC × k
        """
        return bits * RadioModel.E_ELEC
    
    @staticmethod
    def calc_aggregation_energy(bits: int, num_signals: int = 1) -> float:
        """
        Calculate data aggregation energy.
        
        Energy required to process and combine multiple data signals.
        
        Args:
            bits: Number of bits per signal
            num_signals: Number of signals to aggregate
        
        Returns:
            Energy consumed in Joules
        
        Formula:
            E_AGG = E_DA × k × n
            where n = number of signals
        """
        return bits * RadioModel.E_DA * num_signals
    
    @staticmethod
    def get_constants():
        """Get all energy model constants as dictionary."""
        return {
            'E_ELEC': RadioModel.E_ELEC,
            'E_FS': RadioModel.E_FS,
            'E_MP': RadioModel.E_MP,
            'E_DA': RadioModel.E_DA,
            'D0': RadioModel.D0
        }


# ============================================================
# VALIDATION
# ============================================================

if __name__ == "__main__":
    print("=" * 70)
    print("ENERGY MODELS LIBRARY - VALIDATION")
    print("=" * 70)
    
    print("\n[1] Physical Constants:")
    constants = RadioModel.get_constants()
    for key, value in constants.items():
        if key == 'D0':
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
    
    print("\n[2] Test Cases (4000 bits):")
    test_distances = [10, 50, 87.7, 100, 200]
    
    for dist in test_distances:
        e_tx = RadioModel.calc_tx_energy(4000, dist)
        model = "Free Space (d^2)" if dist < RadioModel.D0 else "Multipath (d^4)"
        print(f"\n  Distance: {dist}m ({model})")
        print(f"    E_TX = {e_tx:.9f} J ({e_tx*1e6:.6f} uJ)")
        print(f"    E_RX = {RadioModel.calc_rx_energy(4000):.9f} J ({RadioModel.calc_rx_energy(4000)*1e6:.6f} uJ)")
    
    print("\n[3] Aggregation Test:")
    for n in [1, 5, 10]:
        e_agg = RadioModel.calc_aggregation_energy(4000, num_signals=n)
        print(f"  {n} signals: E_AGG = {e_agg:.9f} J ({e_agg*1e6:.6f} uJ)")
    
    print("\n" + "=" * 70)
    print("VALIDATION COMPLETED")
    print("=" * 70)
