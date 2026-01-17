# -*- coding: utf-8 -*-
"""
Metrics Utilities
Functions for calculating performance metrics
"""

def calculate_pdr(packets_delivered: int, packets_sent: int) -> float:
    """
    Calculate Packet Delivery Ratio
    
    Args:
        packets_delivered: Number of successfully delivered packets
        packets_sent: Total number of packets sent
    
    Returns:
        PDR as percentage (0-100)
    """
    if packets_sent == 0:
        return 0.0
    return (packets_delivered / packets_sent) * 100


def calculate_fnd(round_stats: list) -> tuple:
    """
    Calculate First Node Death time and round
    
    Args:
        round_stats: List of round statistics dictionaries
    
    Returns:
        (fnd_round, fnd_time) or (None, None) if no nodes died
    """
    for stats in round_stats:
        if stats['alive_nodes'] < stats.get('total_nodes', 100):
            return stats['round'], stats['time_end']
    return None, None
