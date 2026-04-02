import pandas as pd
import re
# Replace 'file.csv' with the path to your CSV file
file_path = 'tempCheck.csv'

# Read the CSV file into a DataFrame
df = pd.read_csv(file_path, sep="|")

def round_nearest_range(x):
    if x < 10:
        return round(x)
    elif x <= 100:
        return round(round(x, -1))
    elif 100 < x < 1000:
        return round(round(x, -2))
    else:
        return round(round(x, -3))

df['Distance'] = df['Distance'].apply(lambda x: round_nearest_range(x))

def concatenate_rows(group):
    # Concatenate all values of columns C and D within the group
    return ','.join(group['NamedObjectID'])

# count of house numbers
grouped_df = df['Distance'].value_counts()
# Display the DataFrame
# df['E'] = df.groupby(['Distance']).apply(concatenate_rows).reset_index(level=[0, 1], drop=True)
"""
def concat_strings(x):
    i = 0
    res = ""
    for row in x:
        i+=1
        res = res + ":" + str(row)
        if i > 3:
            break
    return res

print("start")
grouped_df = df.groupby(['Distance']).aggregate({
    'LinkID_2': concat_strings,
    'LinkID_1': ['count']
})
print("done")

print(df)
"""

def concatenate_values(group):
    i = 0
    res = ""
    apHN = ""
    while i < 6 and i < len(group):
        res = res + ":[ (" +str(group.iloc[i]['HouseNumber']) + "):(" +str(group.iloc[i]['TileID_1']) \
              + "-"\
              +str(group.iloc[i]['LinkId_1'])+ "):(" +str(group.iloc[i]['TileID_2'])+ "-"+str(group.iloc[i]['LinkId_2']) + ") ]"
        i+=1
    return pd.Series({'Concatenated': res, 'Count': len(group)})

# Group by 'Category' column and apply the custom function to concatenate 'Value1' and 'Value2' within each group
grouped_df = df.groupby(['URID_1','URID_1','Distance','FRC_2', 'HN/AP_1', 'HN/AP_2']).apply(concatenate_values)

def data_grouping(grouped_df):
    grouped_df = df.groupby(['URID_1','URID_1','Distance','FRC_2', 'HN/AP_1', 'HN/AP_2']).apply(concatenate_values)
    print(grouped_df)
    grouped_df.to_csv('output.csv')

def custom_logic(row, df1):
    hn = row['HouseNumber']
    tile_id = row['TileID_1']
    label = row['Label']
    df_t = df1[(df1['HouseNumber'] == row['HouseNumber']) & (df1['NamedObjectID'] == row['NamedObjectID']) & (df1['TileID_1'] == row['TileID_1']) & (df1['Label'] == row['Label'])][['HN/AP_1','HN/AP_2']]
    df_t['strategy'] = df_t['HN/AP_1'] + ":" + df_t['HN/AP_2']
    strategy = set()
    for row in df_t['strategy'].values:
        strategy.add(row)
    return str(strategy)


def identify_HN_to_remove():
    file_path = '/Users/tewani/Downloads/newDHNProcessed_1712.csv'
    df1 = pd.read_csv(file_path, sep="|")

    df1['Startegy'] = df1.apply(lambda row: custom_logic(row, df1), axis=1)
    df1['removalOfHN'] = df1['HN Remove'].astype(bool) | df1['HN Remove.1'].astype(bool)
    df1.to_csv('/Users/tewani/Downloads/identify_HN_to_remove1712.csv')

    print()

def read_sql_data():
    file_path = 'tempCheck.csv'
    # Define input and output file paths
    input_file = 'input.txt'
    output_file = 'output.txt'

    # Open input file for reading and output file for writing
    with open('/Users/tewani/Downloads/newDHN_1712', 'r') as f_input, open('/Users/tewani/Downloads/newDHNProcessed_1712.csv', 'w') as f_output:
        # Read input file line by line, transform each line, and write to output file
        for line in f_input:
            line = line.replace('"', '')\
                .replace('(+)','[+]')\
                .replace('(-)','[-]')\
                .replace('[','|[')\
                .replace(',','|')\
                .replace(')|(','|')\
                .replace(')|','|')\
                .replace('|(','|')
            line = re.sub(r'ROUTING.*?\(','',line)
            prefix = '(' + '|'.join(line.split('|')[:2]) + '|'


# Replace '(' with the extracted prefix
            line = re.sub(r'\(', prefix, line)
            line = re.sub(r'\(', '\n', line)

            if len(line.strip()) == 0:
                continue
            f_output.write(line)

def transform_line(line):
    # Example transformation: convert each line to uppercase
    return line.upper()

# read_sql_data()
identify_HN_to_remove()