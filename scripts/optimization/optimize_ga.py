#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GA-based Clustering với Multi-Objective Fitness
Chọn 10% nodes làm CHs và phân chia members vào cụm
Output: ga_cluster_topology.json (KHÔNG có chain - chain sẽ được build trong sim)
"""

import csv
import json
import random
import math
import os
import sys
import statistics
from typing import List, Dict

# Add parent directory to path for WSN imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

# Import First-Order Radio Energy Model
from wsn.energy.radio_model import (
    calculate_tx_energy,
    calculate_rx_energy,
    D0,
    PACKET_SIZE as MODEL_PACKET_SIZE
)

# ============================================================
# CẤU HÌNH
# ============================================================

# PATHS
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, '..', '..'))
DATA_DIR = os.path.join(PROJECT_ROOT, 'data')
NETWORK_DIR = os.path.join(DATA_DIR, 'network')
SIMULATION_DIR = os.path.join(DATA_DIR, 'simulation')

SENSORS_FILE = os.path.join(NETWORK_DIR, 'parking_positions.csv')
GATEWAYS_FILE = os.path.join(NETWORK_DIR, 'gateways.csv')
OUTPUT_FILE = os.path.join(SIMULATION_DIR, 'ga_cluster_topology.json')
STATS_FILE = os.path.join(DATA_DIR, 'ga_clustering_stats.csv')

# GA Parameters
POPULATION_SIZE = 50
NUM_GENERATIONS = 100
MUTATION_RATE = 0.1
CROSSOVER_RATE = 0.8
CH_PERCENTAGE = 0.10
RANDOM_SEED = 42

# Energy parameters  
E0 = 5.0
# NOTE: Energy model now uses First-Order Radio Model from wsn.energy.radio_model
# Old constants (E_ELEC, E_AMP) are replaced by the new model with d^2/d^4 logic

# Multi-objective fitness weights
W_ENERGY = 0.5              # Chi phí năng lượng truyền tin
W_REMAINING = 0.3           # Năng lượng còn lại của CHs
W_BALANCE = 0.2             # Cân bằng tải
PENALTY_DISCONNECT = 1e9

# ============================================================
# DATA STRUCTURES
# ============================================================

class Node:
    def __init__(self, node_id: str, x: float, y: float, energy: float = E0):
        self.id = node_id
        self.x = x
        self.y = y
        self.energy = energy

class Gateway:
    def __init__(self, gw_id: str, x: float, y: float):
        self.id = gw_id
        self.x = x
        self.y = y

# ============================================================
# UTILITY FUNCTIONS
# ============================================================

def calculate_distance(x1: float, y1: float, x2: float, y2: float) -> float:
    return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)

# NOTE: calculate_tx_energy and calculate_rx_energy are now imported from wsn.energy.radio_model
# The new model uses d^2 (Free Space) for distances < 87.71m
# and d^4 (Multipath) for distances >= 87.71m

def load_sensors(filepath: str) -> List[Node]:
    sensors = []
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            sensors.append(Node(
                node_id=row['parking_id'],
                x=float(row['x']),
                y=float(row['y']),
                energy=E0
            ))
    return sensors

def load_gateways(filepath: str) -> List[Gateway]:
    gateways = []
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            gateways.append(Gateway(
                gw_id=row['gateway_id'],
                x=float(row['x']),
                y=float(row['y'])
            ))
    return gateways

# ============================================================
# GA CLUSTERING
# ============================================================

class Individual:
    """
    Chromosome: List[bool] - True nếu node là CH
    """
    def __init__(self, chromosome: List[bool]):
        self.chromosome = chromosome
        self.fitness = 0.0
        self.penalty_score = float('inf')
        self.topology = None

def create_individual(num_nodes: int, num_ch: int) -> Individual:
    chromosome = [False] * num_nodes
    ch_indices = random.sample(range(num_nodes), num_ch)
    for idx in ch_indices:
        chromosome[idx] = True
    return Individual(chromosome)

def calculate_fitness_multi_objective(individual: Individual, sensors: List[Node], 
                                     gateways: List[Gateway]) -> float:
    """
    Multi-objective fitness: Energy cost + Remaining energy + Load balance
    """
    chromosome = individual.chromosome
    ch_indices = [i for i, is_ch in enumerate(chromosome) if is_ch]
    
    if len(ch_indices) == 0:
        individual.penalty_score = PENALTY_DISCONNECT * 10
        individual.fitness = -individual.penalty_score
        return individual.fitness
    
    ch_nodes = [sensors[i] for i in ch_indices]
    
    topology = {
        "cluster_heads": [],
        "node_to_ch": {},
        "ch_to_gateway": {}
    }
    
    ch_member_count = {ch.id: 0 for ch in ch_nodes}
    
    energy_cost = 0.0
    connectivity_penalty = 0.0
    
    # Component 1: Energy cost (Node->CH, CH->GW)
    for i, node in enumerate(sensors):
        if chromosome[i]:
            continue
        
        min_dist = float('inf')
        nearest_ch = None
        
        for ch in ch_nodes:
            dist = calculate_distance(node.x, node.y, ch.x, ch.y)
            if dist < min_dist:
                min_dist = dist
                nearest_ch = ch
        
        if nearest_ch is None:
            connectivity_penalty += PENALTY_DISCONNECT
            continue
        
        e_tx_member = calculate_tx_energy(min_dist)
        e_rx_ch = calculate_rx_energy()
        energy_cost += (e_tx_member + e_rx_ch)
        
        topology["node_to_ch"][node.id] = nearest_ch.id
        ch_member_count[nearest_ch.id] += 1
    
    # CH -> Gateway
    for ch in ch_nodes:
        min_dist = float('inf')
        nearest_gw = None
        
        for gw in gateways:
            dist = calculate_distance(ch.x, ch.y, gw.x, gw.y)
            if dist < min_dist:
                min_dist = dist
                nearest_gw = gw
        
        if nearest_gw is None:
            connectivity_penalty += PENALTY_DISCONNECT
            continue
        
        e_tx_ch = calculate_tx_energy(min_dist)
        energy_cost += e_tx_ch
        
        topology["ch_to_gateway"][ch.id] = nearest_gw.id
        topology["cluster_heads"].append(ch.id)
    
    energy_cost_normalized = energy_cost / len(sensors)
    
    # Component 2: Remaining energy of CHs
    total_ch_energy = sum(sensors[i].energy for i in ch_indices)
    
    if total_ch_energy > 0:
        remaining_energy_inverse = 1.0 / total_ch_energy
    else:
        remaining_energy_inverse = 1e6
    
    remaining_energy_inverse_normalized = remaining_energy_inverse * len(ch_indices) * E0
    
    # Component 3: Load balance
    member_counts = list(ch_member_count.values())
    
    if len(member_counts) > 1:
        try:
            load_imbalance = statistics.stdev(member_counts)
        except:
            load_imbalance = 0.0
    else:
        load_imbalance = 0.0
    
    avg_members = sum(member_counts) / len(member_counts) if len(member_counts) > 0 else 1
    load_imbalance_normalized = load_imbalance / avg_members if avg_members > 0 else 0.0
    
    # Total penalty
    penalty_score = (
        W_ENERGY * energy_cost_normalized +
        W_REMAINING * remaining_energy_inverse_normalized +
        W_BALANCE * load_imbalance_normalized +
        connectivity_penalty
    )
    
    individual.penalty_score = penalty_score
    individual.fitness = -penalty_score
    individual.topology = topology
    
    return individual.fitness

def tournament_selection(population: List[Individual], tournament_size: int = 3) -> Individual:
    tournament = random.sample(population, tournament_size)
    return max(tournament, key=lambda ind: ind.fitness)

def crossover(parent1: Individual, parent2: Individual, num_ch: int):
    size = len(parent1.chromosome)
    child1_chromosome = []
    child2_chromosome = []
    
    for i in range(size):
        if random.random() < 0.5:
            child1_chromosome.append(parent1.chromosome[i])
            child2_chromosome.append(parent2.chromosome[i])
        else:
            child1_chromosome.append(parent2.chromosome[i])
            child2_chromosome.append(parent1.chromosome[i])
    
    child1 = fix_chromosome(child1_chromosome, num_ch)
    child2 = fix_chromosome(child2_chromosome, num_ch)
    
    return Individual(child1), Individual(child2)

def fix_chromosome(chromosome: List[bool], target_ch: int) -> List[bool]:
    current_ch = sum(chromosome)
    
    if current_ch == target_ch:
        return chromosome
    
    chromosome = chromosome.copy()
    
    if current_ch < target_ch:
        non_ch_indices = [i for i, is_ch in enumerate(chromosome) if not is_ch]
        to_add = random.sample(non_ch_indices, target_ch - current_ch)
        for idx in to_add:
            chromosome[idx] = True
    else:
        ch_indices = [i for i, is_ch in enumerate(chromosome) if is_ch]
        to_remove = random.sample(ch_indices, current_ch - target_ch)
        for idx in to_remove:
            chromosome[idx] = False
    
    return chromosome

def mutate(individual: Individual, num_ch: int):
    chromosome = individual.chromosome
    ch_indices = [i for i, is_ch in enumerate(chromosome) if is_ch]
    non_ch_indices = [i for i, is_ch in enumerate(chromosome) if not is_ch]
    
    if len(ch_indices) == 0 or len(non_ch_indices) == 0:
        return
    
    ch_idx = random.choice(ch_indices)
    non_ch_idx = random.choice(non_ch_indices)
    
    individual.chromosome[ch_idx] = False
    individual.chromosome[non_ch_idx] = True

# ============================================================
# MAIN
# ============================================================

def optimize_ga_clustering():
    random.seed(RANDOM_SEED)
    
    print("=" * 70)
    print("GA-BASED CLUSTERING WITH MULTI-OBJECTIVE FITNESS")
    print("=" * 70)
    print(f"Goal: Select optimal CHs and assign members to clusters")
    print(f"Fitness: Energy={W_ENERGY}, Remaining={W_REMAINING}, Balance={W_BALANCE}")
    print("=" * 70)
    
    # Load data
    print("\nLoading network...")
    sensors = load_sensors(SENSORS_FILE)
    gateways = load_gateways(GATEWAYS_FILE)
    
    num_sensors = len(sensors)
    num_ch = max(1, int(num_sensors * CH_PERCENTAGE))
    
    print(f"  Sensors: {num_sensors}")
    print(f"  Gateways: {len(gateways)}")
    print(f"  Target CHs: {num_ch}")
    
    # Initialize population
    print(f"\nInitializing GA (Pop={POPULATION_SIZE}, Gen={NUM_GENERATIONS})...")
    population = [create_individual(num_sensors, num_ch) for _ in range(POPULATION_SIZE)]
    
    for ind in population:
        calculate_fitness_multi_objective(ind, sensors, gateways)
    
    stats = []
    best_ever = max(population, key=lambda ind: ind.fitness)
    
    print("Evolving...")
    
    for generation in range(NUM_GENERATIONS):
        new_population = []
        elite = max(population, key=lambda ind: ind.fitness)
        new_population.append(elite)
        
        while len(new_population) < POPULATION_SIZE:
            parent1 = tournament_selection(population)
            parent2 = tournament_selection(population)
            
            if random.random() < CROSSOVER_RATE:
                child1, child2 = crossover(parent1, parent2, num_ch)
            else:
                child1 = Individual(parent1.chromosome.copy())
                child2 = Individual(parent2.chromosome.copy())
            
            if random.random() < MUTATION_RATE:
                mutate(child1, num_ch)
            if random.random() < MUTATION_RATE:
                mutate(child2, num_ch)
            
            new_population.extend([child1, child2])
        
        population = new_population[:POPULATION_SIZE]
        
        for ind in population:
            calculate_fitness_multi_objective(ind, sensors, gateways)
        
        best_ind = max(population, key=lambda ind: ind.fitness)
        avg_fitness = sum(ind.fitness for ind in population) / len(population)
        
        if best_ind.fitness > best_ever.fitness:
            best_ever = best_ind
        
        stats.append({
            "generation": generation,
            "best_penalty": best_ind.penalty_score,
            "avg_penalty": -avg_fitness
        })
        
        if generation % 20 == 0:
            print(f"  Gen {generation:3d} | Penalty: {best_ind.penalty_score:10.4f} | "
                  f"Avg: {-avg_fitness:10.4f}")
    
    print(f"\nDone! Best penalty: {best_ever.penalty_score:.4f}")
    
    # Save topology
    topology = best_ever.topology
    ch_ids = topology["cluster_heads"]
    
    print(f"\nCluster Heads ({len(ch_ids)}):")
    print(f"  {', '.join(ch_ids[:5])}... (showing first 5)")
    
    # Build clusters (members per CH)
    clusters = {ch_id: [] for ch_id in ch_ids}
    for node_id, ch_id in topology["node_to_ch"].items():
        clusters[ch_id].append(node_id)
    
    print(f"\nCluster sizes:")
    for ch_id, members in sorted(clusters.items())[:5]:
        print(f"  {ch_id}: {len(members)} members")
    
    # Save
    output_data = {
        "summary": {
            "num_sensors": num_sensors,
            "num_gateways": len(gateways),
            "num_cluster_heads": len(ch_ids),
            "penalty_score": best_ever.penalty_score,
            "algorithm": "GA_MULTI_OBJECTIVE_CLUSTERING"
        },
        "cluster_heads": ch_ids,
        "node_to_ch_mapping": topology["node_to_ch"],
        "ch_to_gateway_mapping": topology["ch_to_gateway"],
        "clusters": clusters
    }
    
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    print(f"\nSaved to: {OUTPUT_FILE}")
    
    # Save stats
    with open(STATS_FILE, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=["generation", "best_penalty", "avg_penalty"])
        writer.writeheader()
        writer.writerows(stats)
    
    print(f"Stats saved: {STATS_FILE}")
    print("\n" + "=" * 70)
    print("CLUSTERING COMPLETED!")
    print("=" * 70)

if __name__ == "__main__":
    try:
        optimize_ga_clustering()
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
