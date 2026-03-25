import json

with open('/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/SPONGE_benchmark/result/benchmark_test_results_20260320_110252.json', 'r') as f:
    data = json.load(f)

l5_failures = []
l6_failures = []

for task_id, details in data.items():
    if task_id.startswith('L5'):
        if not details.get('success', True) or details.get('status') != 'SUCCESS' or not details.get('judge_success', True):
            l5_failures.append({
                'task_id': task_id,
                'status': details.get('status'),
                'success': details.get('success'),
                'judge_success': details.get('judge_success'),
                'checker_all_passed': details.get('checker_all_passed'),
                'error_msg': details.get('error_msg', ''),
                'agent_response': details.get('agent_response', '')[:200]
            })
    elif task_id.startswith('L6'):
        if not details.get('success', True) or details.get('status') != 'SUCCESS' or not details.get('judge_success', True):
            l6_failures.append({
                'task_id': task_id,
                'status': details.get('status'),
                'success': details.get('success'),
                'judge_success': details.get('judge_success'),
                'checker_all_passed': details.get('checker_all_passed'),
                'error_msg': details.get('error_msg', ''),
                'agent_response': details.get('agent_response', '')[:200]
            })

print("=== L5 Failures ===")
for f in l5_failures:
    print(json.dumps(f, indent=2))

print("\n=== L6 Failures ===")
for f in l6_failures:
    print(json.dumps(f, indent=2))
