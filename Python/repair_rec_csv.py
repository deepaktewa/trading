import shutil

src = 'cached_results/recommendations.csv'
shutil.copy2(src, src + '.bak_corrupt')

with open(src, 'r', encoding='utf-8') as f:
    lines = f.readlines()

header_fields = len(lines[0].split(','))
print('Header fields:', header_fields)
print('Total lines before repair:', len(lines))

new_lines = []
for idx, line in enumerate(lines):
    fields = line.rstrip('\n').split(',')
    if len(fields) <= header_fields:
        new_lines.append(line)
        continue
    # Find all NSE: ticker positions
    ticker_positions = [i for i in range(len(fields)) if fields[i].strip().startswith('NSE:')]
    if len(ticker_positions) < 2:
        # Odd over-length but only one ticker — just keep as-is
        new_lines.append(line)
        continue
    # Split into multiple rows at each NSE: boundary
    split_points = ticker_positions + [len(fields)]
    for j in range(len(ticker_positions)):
        chunk = fields[split_points[j]:split_points[j+1]]
        # Pad to header_fields
        while len(chunk) < header_fields:
            chunk.append('')
        # Trim if somehow longer
        chunk = chunk[:header_fields]
        new_lines.append(','.join(chunk) + '\n')
    print('Line', idx + 1, '-> split into', len(ticker_positions), 'rows:', [fields[p].strip() for p in ticker_positions])

with open(src, 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print('Total lines after repair:', len(new_lines))

# Quick verify
import pandas as pd
df = pd.read_csv(src, dtype=str)
print('pandas read OK, shape:', df.shape)
