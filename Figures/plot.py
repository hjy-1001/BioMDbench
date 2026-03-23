import json
import os
import glob
import argparse
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

def main():
    # Setup argument parser
    parser = argparse.ArgumentParser(description="Plot SPONGE Benchmark Task Success Rates.")
    parser.add_argument('-i', '--inputs', nargs='+', required=True, 
                        help='Input JSON file paths (can specify multiple).')
    parser.add_argument('-o', '--output', required=True, 
                        help='Output image file name (e.g., result.png).')
    args = parser.parse_args()

    # Define target JSON files from command line
    target_files = args.inputs
    
    # Verify which files actually exist
    existing_files = [f for f in target_files if os.path.exists(f)]
    
    if not existing_files:
        print("Error: None of the target JSON files exist.")
        return
        
    print(f"Found {len(existing_files)} file(s) to process.")
    
    # Data aggregation structure: dict[level] -> list of boolean successes
    level_data = {}
    
    # Process files and merge data
    for file_path in existing_files:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            for task_id, task_info in data.items():
                # Extract level from task_id (e.g., "L4-task1-2" -> "L4")
                if "-" in task_id:
                    level = task_id.split("-")[0]
                    
                    # Ensure it matches L0-L6 pattern
                    if level.startswith("L") and level[1:].isdigit():
                        if level not in level_data:
                            level_data[level] = []
                            
                        # Extract success status (boolean)
                        success = task_info.get("success", False)
                        level_data[level].append(success)
        except Exception as e:
            print(f"Warning: Failed to process {file_path}. Error: {e}")
            
    if not level_data:
        print("Error: No valid L0-L6 task data found in the files.")
        return
        
    # Calculate statistics
    levels = sorted(level_data.keys(), key=lambda x: int(x[1:]))
    success_rates = []
    errors = []
    task_counts = []
    
    for level in levels:
        results = level_data[level]
        n = len(results)
        task_counts.append(n)
        
        # Calculate success rate
        rate = sum(results) / n if n > 0 else 0
        success_rates.append(rate * 100) # Convert to percentage
        
        # Calculate standard error of the proportion (95% CI)
        # SE = sqrt(p * (1-p) / n)
        # CI = 1.96 * SE
        if n > 1:
            se = np.sqrt((rate * (1 - rate)) / n)
            ci = 1.96 * se * 100
        else:
            ci = 0
            
        errors.append(ci)
        print(f"{level}: Rate = {rate*100:.1f}%, Error = ±{ci:.1f}% (N = {n})")
        
    # Use an available style safely
    styles = plt.style.available
    if 'seaborn-v0_8-whitegrid' in styles:
        plt.style.use('seaborn-v0_8-whitegrid')
    elif 'seaborn-whitegrid' in styles:
        plt.style.use('seaborn-whitegrid')
    elif 'ggplot' in styles:
        plt.style.use('ggplot')
        
    fig, ax = plt.subplots(figsize=(10, 6))
    
    # Define colors for different levels (using a colormap)
    cmap = plt.get_cmap('viridis')
    colors = cmap(np.linspace(0.2, 0.9, len(levels)))
    
    # Create bar chart with error bars
    bars = ax.bar(levels, success_rates, 
                 yerr=errors, capsize=8,
                 color=colors, edgecolor='black', linewidth=1.2,
                 alpha=0.85, error_kw={'elinewidth': 2, 'capthick': 2})
                 
    # Customizing the plot
    ax.set_title('SPONGE Benchmark Task Success Rates by Difficulty Level', 
                fontsize=16, fontweight='bold', pad=20)
    ax.set_xlabel('Difficulty Level (L0-L6)', fontsize=14, fontweight='bold')
    ax.set_ylabel('Success Rate (%)', fontsize=14, fontweight='bold')
    
    # Format y-axis as percentage
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(100))
    max_y = max(success_rates) + max(errors) + 10 if success_rates else 100
    ax.set_ylim(0, 100 if max_y <= 100 else max_y)
    
    # Add value labels on top of the bars
    for i, bar in enumerate(bars):
        height = bar.get_height()
        error = errors[i]
        n_count = task_counts[i]
        
        # Position text above error bar
        y_pos = height + error + 1.5
        if y_pos > 90 and ax.get_ylim()[1] <= 100: 
            y_pos = height - 12 if height > 20 else height + 2
            
        ax.text(bar.get_x() + bar.get_width()/2., y_pos,
                f'{height:.1f}%\n(N={n_count})',
                ha='center', va='bottom', fontsize=10, fontweight='bold',
                color='black')
                
    # Add gridlines behind bars
    ax.set_axisbelow(True)
    ax.grid(axis='y', linestyle='--', alpha=0.7)
    
    # Add a custom legend explaining the error bars
    from matplotlib.lines import Line2D
    legend_elements = [
        Line2D([0], [0], color='black', lw=2, marker='|', markersize=10, 
               label='95% Confidence Interval')
    ]
    ax.legend(handles=legend_elements, loc='upper left', fontsize=11, frameon=True)
    
    # Ensure output directory exists and save the plot
    output_dir = "/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/SPONGE_benchmark/Figures"
    os.makedirs(output_dir, exist_ok=True)
    
    # Use the output name provided in arguments
    output_filename = args.output
    if not (output_filename.endswith('.png') or output_filename.endswith('.pdf')):
        output_filename += '.png'  # Default to png if no extension provided
        
    output_path = os.path.join(output_dir, output_filename)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"\nPlot successfully saved to: {output_path}")

if __name__ == "__main__":
    main()
