import csv
import random
import os

# Configuration
NUM_NODES = 100
GRID_cols = 10
SPACING_X = 60  # meters
SPACING_Y = 40  # meters
OFFSET_X = 100
OFFSET_Y = 100
NOISE_LEVEL = 0  # Set to >0 for random jitter (e.g. 5.0)

# Output path
OUTPUT_FILE = r'd:\HeThongDoXe\source_code\data\parking_positions.csv'

def generate_grid():
    nodes = []
    
    # Generate 10x10 grid
    for i in range(NUM_NODES):
        # Calculate grid position
        col = i % GRID_cols
        row = i // GRID_cols
        
        # Calculate coordinates
        x = OFFSET_X + (col * SPACING_X)
        y = OFFSET_Y + (row * SPACING_Y)
        
        # Add noise?
        if NOISE_LEVEL > 0:
            x += random.uniform(-NOISE_LEVEL, NOISE_LEVEL)
            y += random.uniform(-NOISE_LEVEL, NOISE_LEVEL)
            
        nodes.append({
            'parking_id': f'P{i+1}',
            'x': round(x, 2),
            'y': round(y, 2)
        })
        
    return nodes

def save_csv(nodes):
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    
    with open(OUTPUT_FILE, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['parking_id', 'x', 'y'])
        
        for node in nodes:
            writer.writerow([node['parking_id'], node['x'], node['y']])
            
    print(f"Generated {len(nodes)} nodes in grid layout.")
    print(f"Saved to: {OUTPUT_FILE}")

if __name__ == "__main__":
    nodes = generate_grid()
    save_csv(nodes)
