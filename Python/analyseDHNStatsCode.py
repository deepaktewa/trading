import pandas as pd

file_path = 'analyseDHNStats.csv'

# Read the CSV file into a DataFrame
df = pd.read_csv(file_path,sep="|")

# Calculate the sum of counts for common UpdateRegionId, Distance, and Case
df['countForURWithDistance'] = df.groupby(['UpdateRegionId', 'Distance'])['Count'].transform('sum')
df['countForURWithFRC'] = df.groupby(['UpdateRegionId', 'FRC'])['Count'].transform('sum')
df['countForURWithCASE'] = df.groupby(['UpdateRegionId', 'Case'])['Count'].transform('sum')
df['countForDistance'] = df.groupby(['Distance'])['Count'].transform('sum')
df['countForFRC'] = df.groupby(['FRC'])['Count'].transform('sum')
df['countForCASE'] = df.groupby([ 'Case'])['Count'].transform('sum')

# Display the updated DataFrame
print(df)

df.to_csv('analyseDHNStatsOutput.csv')