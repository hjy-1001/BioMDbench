import os
import csv
import numpy as np
import matplotlib.pyplot as plt
import matplotlib as mpl
import matplotlib.patheffects as path_effects

def main():
    # -----------------------------
    # 1. Configuration & Data Extraction
    # -----------------------------
    base_dir = "/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/SPONGE_benchmark"
    out_dir = os.path.join(base_dir, "Figures")
    os.makedirs(out_dir, exist_ok=True)
    
    levels = ["L0", "L1", "L2", "L3", "L4", "L5", "L6"]
    counts = []
    
    # Scan directories to count subtasks
    for lvl in levels:
        lvl_dir = os.path.join(base_dir, lvl)
        if os.path.exists(lvl_dir):
            # Count only subdirectories that don't start with '_' (like __pycache__)
            subdirs = [d for d in os.listdir(lvl_dir) 
                       if os.path.isdir(os.path.join(lvl_dir, d)) and not d.startswith('_')]
            counts.append(len(subdirs))
        else:
            counts.append(0)
            
    total_tasks = sum(counts)
    
    # -----------------------------
    # 2. Export Statistics to CSV
    # -----------------------------
    csv_path = os.path.join(out_dir, "task_distribution.csv")
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["Level", "Subtask_Count", "Percentage(%)"])
        for lvl, count in zip(levels, counts):
            pct = (count / total_tasks * 100) if total_tasks > 0 else 0
            writer.writerow([lvl, count, f"{pct:.2f}"])
            
    print(f"CSV saved to: {csv_path}")
    
    # -----------------------------
    # 3. Plotting Setup (SCI Style)
    # -----------------------------
    # Set font to Arial globally
    mpl.rcParams['font.sans-serif'] = ['Arial']
    mpl.rcParams['font.family'] = 'sans-serif'
    mpl.rcParams['pdf.fonttype'] = 42  # Ensure TrueType fonts for PDF
    
    # Physical size: 5cm x 4cm -> convert to inches (1 inch = 2.54 cm)
    fig_w = 5 / 2.54
    fig_h = 3 / 2.54
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=600)
    
    # Transparent background to adapt to gray paper seamlessly
    fig.patch.set_facecolor('none')
    ax.set_facecolor('none')
    
    # Cold-tone, colorblind-friendly palette (Blue-Green gradient, low saturation)
    cmap = plt.get_cmap('GnBu')
    # Avoid the very lightest colors (so they don't blend into white/gray)
    colors = cmap(np.linspace(0.4, 0.95, len(levels)))
    
    # -----------------------------
    # 4. Draw Pie Chart
    # -----------------------------
    wedges, _ = ax.pie(
        counts,
        colors=colors,
        startangle=140,
        wedgeprops={'edgecolor': 'white', 'linewidth': 0.8}
    )
    
    # Add text labels directly to the pie
    for i, p in enumerate(wedges):
        count = counts[i]
        if count == 0:
            continue
            
        # Calculate angle and position
        ang = (p.theta2 - p.theta1) / 2. + p.theta1
        y = np.sin(np.deg2rad(ang))
        x = np.cos(np.deg2rad(ang))
        
        lvl = levels[i]
        pct = count / total_tasks
        
        # Determine colors based on slice darkness
        text_color = 'white' if i >= 4 else 'black'
        stroke_color = 'black' if i >= 4 else 'white'
        
        # Labels for large slices stay inside
        if pct > 0.15:
            txt = ax.text(x * 0.65, y * 0.65, f"{lvl}\nN={count}", 
                          ha='center', va='center', fontsize=6, 
                          fontweight='bold', color=text_color)
            txt.set_path_effects([path_effects.withStroke(linewidth=1.2, foreground=stroke_color)])
        # Labels for small slices (L0, L4, L5, L6) go outside with connecting lines
        else:
            connectionstyle = f"angle,angleA=0,angleB={ang}"
            kw = dict(arrowprops=dict(arrowstyle="-", color="black", lw=0.6, connectionstyle=connectionstyle),
                      zorder=0, va="center")
            
            # Position the text outside
            x_pos = 1.25 * np.sign(x)  # more compact
            y_pos = 1.15 * y
            
            # Adjust specific labels if they might overlap
            if lvl == "L0":
                y_pos -= 0.2  # Move L0 down
                x_pos -= 0.05
            elif lvl == "L6":
                y_pos += 0.1  # Move L6 up slightly
                x_pos -= 0.05
            elif lvl == "L5":
                y_pos += 0.35  # Move L5 further up
                x_pos -= 0.05
            elif lvl == "L4":
                y_pos += 0.3  # Move L4 up
                x_pos += 0.05  # Move L4 right slightly
                
            ha = 'left' if x > 0 else 'right'
            
            txt = ax.annotate(f"{lvl}: N={count}", xy=(x * 0.85, y * 0.85), xytext=(x_pos, y_pos),
                              fontsize=6, fontweight='bold', color='black', ha=ha, **kw)
            txt.set_path_effects([path_effects.withStroke(linewidth=1.2, foreground='white')])
            
    # -----------------------------
    # 5. Legend
    # -----------------------------
    legend_labels = [f"{l} ({c/total_tasks*100:.1f}%)" for l, c in zip(levels, counts)]
    ax.legend(wedges, legend_labels, title="Task Level", 
              loc="center left", bbox_to_anchor=(1.25, 0.5), 
              fontsize=8, title_fontsize=8, frameon=False, labelspacing=0.4)
              
    # -----------------------------
    # 6. Save Outputs
    # -----------------------------
    pdf_path = os.path.join(out_dir, "task_distribution.pdf")
    png_path = os.path.join(out_dir, "task_distribution.png")
    
    # Save as high-fidelity bitmap (PNG) and vector (PDF)
    plt.savefig(pdf_path, dpi=600, bbox_inches='tight', transparent=True)
    plt.savefig(png_path, dpi=600, bbox_inches='tight', transparent=True)
    
    print(f"PDF saved to: {pdf_path}")
    print(f"PNG saved to: {png_path}")

if __name__ == "__main__":
    main()
