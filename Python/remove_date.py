import os
import glob

cache_dir = "cache"
files = glob.glob(os.path.join(cache_dir, "*.csv"))

removed_count = 0
for f in files:
    with open(f, 'r') as file:
        lines = file.readlines()
    
    new_lines = []
    modified = False
    for line in lines:
        if line.startswith("2026-05-13"):
            modified = True
        else:
            new_lines.append(line)
            
    if modified:
        with open(f, 'w') as file:
            file.writelines(new_lines)
        removed_count += 1

print(f"Removed 2026-05-13 from {removed_count} files.")
