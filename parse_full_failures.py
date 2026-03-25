import json

with open('/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/SPONGE_benchmark/result/benchmark_test_results_20260320_110252.json', 'r') as f:
    data = json.load(f)

l5_failures = []
l6_failures = []

for task_id, details in data.items():
    if task_id.startswith('L5'):
        if not details.get('success', True) or details.get('status') != 'SUCCESS' or not details.get('judge_success', True) or not details.get('checker_all_passed', True):
            l5_failures.append((task_id, details))
    elif task_id.startswith('L6'):
        if not details.get('success', True) or details.get('status') != 'SUCCESS' or not details.get('judge_success', True) or not details.get('checker_all_passed', True):
            l6_failures.append((task_id, details))

with open('/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/SPONGE_benchmark/failure_analysis.md', 'w') as out:
    out.write("# L5 and L6 Failure Analysis\n\n")
    
    out.write("## L5 Tasks\n")
    for tid, details in l5_failures:
        out.write(f"### {tid}\n")
        out.write(f"- Status: {details.get('status')}\n")
        out.write(f"- Success flag: {details.get('success')}\n")
        out.write(f"- Judge success: {details.get('judge_success')}\n")
        out.write(f"- Checker passed: {details.get('checker_all_passed')}\n")
        out.write(f"- Error Msg: {details.get('error_msg')}\n")
        resp = details.get('agent_response', 'No agent response')
        if resp is None: resp = 'None'
        out.write(f"#### Agent Response Snippet:\n```\n{resp[:500]}\n```\n\n")

    out.write("## L6 Tasks\n")
    for tid, details in l6_failures:
        out.write(f"### {tid}\n")
        out.write(f"- Status: {details.get('status')}\n")
        out.write(f"- Success flag: {details.get('success')}\n")
        out.write(f"- Judge success: {details.get('judge_success')}\n")
        out.write(f"- Checker passed: {details.get('checker_all_passed')}\n")
        out.write(f"- Error Msg: {details.get('error_msg')}\n")
        resp = details.get('agent_response', 'No agent response')
        if resp is None: resp = 'None'
        out.write(f"#### Agent Response Snippet:\n```\n{resp[:500]}\n```\n\n")
