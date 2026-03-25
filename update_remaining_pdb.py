import os

targets = {
    '9GD6': ['SEP'],
    '5DEU': ['5HC']
}

def process_pdb_hardcoded(filepath, target_resnames):
    with open(filepath, 'r') as f:
        lines = f.readlines()
        
    changed = False
    new_lines = []
    for line in lines:
        if line.startswith('HETATM'):
            resName = line[17:20].strip()
            if resName in target_resnames:
                line = 'ATOM  ' + line[6:]
                changed = True
        new_lines.append(line)
        
    if changed:
        with open(filepath, 'w') as f:
            f.writelines(new_lines)
        return True
    return False

root_dir = '/Users/jyhu/Desktop/HJY/2025-2026/Semaster2/sidereus/SPONGE_benchmark'
for root, dirs, files in os.walk(root_dir):
    for file in files:
        if file.endswith('.pdb'):
            pdb_id = file[:4].upper()
            if pdb_id in targets:
                filepath = os.path.join(root, file)
                if process_pdb_hardcoded(filepath, targets[pdb_id]):
                    print(f"Updated {filepath}")
