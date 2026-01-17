# -*- coding: utf-8 -*-
"""
Marginal Cost Calculation
Energy-Impact Aware parent selection
"""

from ..energy import calculate_tx_energy, calculate_rx_energy

# Marginal cost parameters
PENALTY_WEIGHT = 10.0  # Weight for receive impact (lower = more chains)


def calculate_marginal_cost(dist_ab: float, energy_b: float) -> tuple:
    """
    Calculate marginal cost for node A sending to node B
    
    Total_Cost = Cost_Send + Cost_Receive_Impact
    
    Cost_Send: Energy for A to transmit to B
    Cost_Receive_Impact: Marginal energy impact on B weighted by its remaining energy
    
    Args:
        dist_ab: Distance from A to B (meters)
        energy_b: Remaining energy of node B (Joules)
    
    Returns:
        (total_cost, cost_send, cost_receive_impact) in Joules
    """
    # Cost_Send: Energy for A to transmit
    cost_send = calculate_tx_energy(dist_ab)
    
    # Marginal RX energy
    marginal_rx = calculate_rx_energy()
    
    # Impact Factor: How much this reception impacts B's lifetime
    if energy_b > 0:
        impact_factor = marginal_rx / energy_b
    else:
        return float('inf'), cost_send, float('inf')
    
    # Cost_Receive_Impact: Weighted impact
    cost_receive_impact = impact_factor * PENALTY_WEIGHT
    
    # Total cost
    total_cost = cost_send + cost_receive_impact
    
    return total_cost, cost_send, cost_receive_impact
