import json

with open('/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/SPONGE_benchmark/result/benchmark_test_results_20260320_110252.json', 'r') as f:
    data = json.load(f)

for task_id, details in data.items():
    if (task_id.startswith('L5') or task_id.startswith('L6')) and not details.get('success', True):
        print(f"\n--- {task_id} ---")
        print(f"Status: {details.get('status')} | Judge: {details.get('judge_success')} | Checker: {details.get('checker_all_passed')}")
        resp = details.get('agent_response', 'No response')
        if resp is None: resp = 'None'
        print(f"Agent Response:\n{resp}")
