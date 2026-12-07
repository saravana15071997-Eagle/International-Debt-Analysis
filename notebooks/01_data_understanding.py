
import pandas as pd
import os

# 1. Define the raw data folder
data_path = "data/raw"

# 2. Load the main international debt dataset
main_file = os.path.join(data_path, "IDS_ALLCountries_Data.csv")

df = pd.read_csv(main_file, encoding="cp1252")

# 3. Display basic dataset information
print("\nINTERNATIONAL DEBT DATASET")
print("=" * 60)

print("\n1. First 5 Rows:")
print(df.head())

print("\n2. Number of Rows and Columns:")
print(df.shape)

print("\n3. Column Names:")
print(df.columns.tolist())

print("\n4. Data Types:")
print(df.dtypes)

print("\n5. Missing Values:")
print(df.isnull().sum())

# 6. Inspect the last 10 rows
print("\n6. LAST 10 ROWS")
print("=" * 60)
print(df.tail(10).to_string())

# 7. Find rows with missing identification details
id_columns = [
    "Country Name",
    "Country Code",
    "Series Name",
    "Series Code"
]

missing_id_rows = df[df[id_columns].isnull().any(axis=1)]

print("\n7. ROWS WITH MISSING IDENTIFICATION DETAILS")
print("=" * 60)
print("Number of affected rows:", len(missing_id_rows))
print(missing_id_rows.to_string())

# 8. Check duplicate records
print("\n8. DUPLICATE ROW COUNT")
print("=" * 60)
print("Duplicate rows:", df.duplicated().sum())

# 9. Create a temporary dataset without the five footer rows
analysis_df = df.dropna(
    subset=["Country Code", "Series Code"]
).copy()

# 10. Remove unnecessary spaces from text columns
for column in analysis_df.select_dtypes(include=["str", "object"]).columns:
    analysis_df[column] = analysis_df[column].str.strip()

# 11. Check complete duplicate records
print("\n9. COMPLETE DUPLICATE RECORDS")
print("=" * 60)

duplicate_rows = analysis_df[
    analysis_df.duplicated(keep=False)
]

print("Number of rows involved:", len(duplicate_rows))
print(duplicate_rows.to_string(index=False))

# 12. Check duplicate country-indicator combinations
key_columns = [
    "Country Code",
    "Counterpart-Area Code",
    "Series Code"
]

business_duplicates = analysis_df[
    analysis_df.duplicated(subset=key_columns, keep=False)
]

print("\n10. DUPLICATE COUNTRY-INDICATOR COMBINATIONS")
print("=" * 60)

print("Number of rows involved:", len(business_duplicates))
print(business_duplicates[key_columns].to_string(index=False))


