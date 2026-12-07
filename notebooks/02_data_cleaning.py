
import pandas as pd
import os

# Load dataset
df = pd.read_csv(
    "data/raw/IDS_ALLCountries_Data.csv",
    encoding="cp1252"
)

print("Original Shape:", df.shape)

# 1. Remove completely empty rows
df = df.dropna(how="all")

# 2. Remove metadata/footer rows
df = df[
    df["Country Code"].notna() &
    df["Series Code"].notna()
].copy()

# 3. Remove duplicate records
df = df.drop_duplicates()

# 4. Check duplicate country-indicator combinations
duplicate_check = df.duplicated(
    subset=[
        "Country Code",
        "Counterpart-Area Code",
        "Series Code"
    ]
).sum()

# 5. Convert year columns to numeric
year_columns = [
    col for col in df.columns
    if col.isdigit()
]

df[year_columns] = df[year_columns].apply(
    pd.to_numeric, errors="coerce"
)

# 6. Display cleaned dataset information
print("\nCLEANED DATASET")
print("=" * 50)
print("Shape:", df.shape)
print("Missing Values:", df.isnull().sum().sum())
print("Duplicate Rows:", df.duplicated().sum())
print("Duplicate Country-Indicator Combinations:", duplicate_check)

# 7. Save cleaned dataset
os.makedirs("data/processed", exist_ok=True)

df.to_csv(
    "data/processed/international_debt_cleaned.csv",
    index=False
)

print("\nCleaned dataset saved successfully!")
