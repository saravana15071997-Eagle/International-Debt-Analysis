
import pandas as pd
import os

# Load cleaned dataset
df = pd.read_csv("data/processed/international_debt_cleaned.csv")

print("DATASET OVERVIEW")
print("=" * 50)

print("Shape:", df.shape)
print("\nCountries:", df["Country Name"].nunique())
print("Debt Indicators:", df["Series Name"].nunique())

# Identify year columns
year_columns = [col for col in df.columns if col.isdigit()]

print("\nYear Range:")
print(min(year_columns), "to", max(year_columns))

# Top 10 debt indicators by number of records
print("\nTOP 10 DEBT INDICATORS")
print("=" * 50)

print(
    df["Series Name"]
    .value_counts()
    .head(10)
)

# Missing values by year
print("\nMISSING VALUES BY YEAR")
print("=" * 50)

print(df[year_columns].isnull().sum())

# Summary statistics
print("\nSUMMARY STATISTICS")
print("=" * 50)

print(df[year_columns].describe())

# Save EDA output
os.makedirs("reports", exist_ok=True)

with open("reports/eda_summary.txt", "w", encoding="utf-8") as file:
    file.write("DATASET OVERVIEW\n")
    file.write(str(df.shape))
    file.write("\n\nCOUNTRY COUNT\n")
    file.write(str(df["Country Name"].nunique()))
    file.write("\n\nTOP DEBT INDICATORS\n")
    file.write(str(df["Series Name"].value_counts().head(10)))
    file.write("\n\nSUMMARY STATISTICS\n")
    file.write(str(df[year_columns].describe()))

print("\nEDA analysis completed successfully!")

print("\nIMPORTANT DEBT INDICATORS")
print("=" * 60)

keywords = [
    "External debt stocks",
    "Debt service",
    "Interest payments",
    "Principal repayments",
    "Net flows"
]

for keyword in keywords:
    print(f"\n{keyword}:")
    
    matching = df[
        df["Series Name"].str.contains(
            keyword,
            case=False,
            na=False
        )
    ]["Series Name"].drop_duplicates()

    for indicator in matching.head(15):
        print("-", indicator)
