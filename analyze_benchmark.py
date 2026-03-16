import json
import os
import re

files = [
    "/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/SPONGE_benchmark/result/benchmark_test_results_20260307_010400.json",
    "/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/SPONGE_benchmark/result/benchmark_test_results_20260311_204402.json",
    "/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/SPONGE_benchmark/result/benchmark_test_results_20260312_132913.json"
]

def analyze_failure(response):
    if not response:
        return "Unknown Error (Empty Response)"
    
    if "local variable 'server_task_id' referenced before assignment" in response:
        return "Internal Agent Error (Missing Task ID)"
    
    if "UnboundLocalError" in response and "ratio_str" in response:
        return "Infrastructure Error (Biopolymer_modelling Bug)"
    
    if "spongeErrorOverflow" in response or "NEIGHBOR_LIST" in response:
        return "Scientific Error (Simulation Instability/Overflow)"
        
    if "IndexError" in response:
        return "Tool Error (Analysis Script Failure)"
    
    if "AttributeError" in response or "KeyError" in response:
        return "Tool Error (Script Exception)"
        
    if "Membrane" in response and "Internal" in response:
        return "Infrastructure Error (Membrane Builder)"

    # Fallback: check if it's a JSON response that indicates failure but was actually successful in terms of execution but failed scientifically
    # (Actually the prompt asks for task failure reasons, so if success=False, we analyze it)
    
    return "Other Error"

results = []

for file_path in files:
    filename = os.path.basename(file_path)
    try:
        with open(file_path, 'r') as f:
            data = json.load(f)
            
        for task_name, task_data in data.items():
            success = task_data.get("success", False)
            status = task_data.get("status", "UNKNOWN")
            
            # Check if task failed
            if not success or status in ["FAILED", "ERROR"]:
                agent_response = task_data.get("agent_response", "")
                server_task_id = task_data.get("server_task_id", "N/A")
                
                error_category = analyze_failure(agent_response)
                
                # Clean up agent response for display (take first few lines if long)
                response_snippet = agent_response[:200].replace("\n", " ") + "..." if len(agent_response) > 200 else agent_response.replace("\n", " ")
                
                results.append({
                    "file": filename,
                    "task": task_name,
                    "server_id": server_task_id,
                    "category": error_category,
                    "detail": response_snippet
                })
                
    except Exception as e:
        print(f"Error reading {filename}: {e}")

# Group by category
grouped = {}
for r in results:
    cat = r["category"]
    if cat not in grouped:
        grouped[cat] = []
    grouped[cat].append(r)

# Print Report
print(f"Found {len(results)} failed tasks across {len(files)} files.\n")

for cat, items in grouped.items():
    print(f"=== {cat} ({len(items)} tasks) ===")
    for item in items:
        print(f"  Task: {item['task']}")
        print(f"  Server ID: {item['server_id']}")
        print(f"  File: {item['file']}")
        print(f"  Detail: {item['detail']}")
        print("-" * 40)
    print("\n")
