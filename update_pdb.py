import os

pdb_ids = ['1E6I', '1JST', '1KNA', '1LM8', '9GD6', '1R2Y', '329D', '3H8X', '4PWM', '5DEU']

def process_pdb(filepath):
    with open(filepath, 'r') as f:
        lines = f.readlines()
        
    modres_names = set()
    for line in lines:
        if line.startswith('MODRES'):
            # Columns 13-15 (12:15) is resName
            resName = line[12:15].strip()
            if resName:
                modres_names.add(resName)
                
    if not modres_names:
        return False
        
    changed = False
    new_lines = []
    for line in lines:
        if line.startswith('HETATM'):
            resName = line[17:20].strip()
            if resName in modres_names:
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
            if pdb_id in pdb_ids:
                filepath = os.path.join(root, file)
                if process_pdb(filepath):
                    print(f"Updated {filepath}")
