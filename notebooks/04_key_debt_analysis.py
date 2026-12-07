
import pandas as pd
import os

# 1. Load datasets
df = pd.read_csv(
    "data/processed/international_debt_cleaned.csv"
)

meta = pd.read_csv(
    "data/raw/IDS_CountryMetaData.csv",
    encoding="cp1252"
)

# 2. Clean country codes
df["Country Code"] = df["Country Code"].astype(
    "string"
).str.strip()

meta["Code"] = meta["Code"].astype(
    "string"
).str.strip()

# 3. Select debt indicator
indicator = "External debt stocks, total (DOD, current US$)"

debt_data = df[
    df["Series Name"].astype(str).str.strip() == indicator
].copy()

debt_data["2024"] = pd.to_numeric(
    debt_data["2024"], errors="coerce"
)

print("KEY DEBT ANALYSIS")
print("=" * 60)
print("Selected Indicator:", indicator)
print("Total records:", len(debt_data))

# 4. Identify actual countries using metadata
country_meta = meta[
    ["Code", "Region"]
].drop_duplicates(subset=["Code"])

country_data = debt_data.merge(
    country_meta,
    left_on="Country Code",
    right_on="Code",
    how="left"
)

# Keep only entries with a recognised geographic region
actual_countries = country_data[
    country_data["Region"].notna()
].copy()

actual_countries = actual_countries.dropna(
    subset=["2024"]
)

# 5. Top 10 actual countries in 2024
top_10 = actual_countries.sort_values(
    "2024", ascending=False
).head(10)

print("\nTOP 10 COUNTRIES BY EXTERNAL DEBT - 2024")
print("=" * 60)

print(
    top_10[
        ["Country Name", "Country Code", "Region", "2024"]
    ].to_string(index=False)
)

# 6. Check India's selected indicator record
india = debt_data[
    debt_data["Country Code"] == "IND"
].copy()

print("\nINDIA DEBT RECORD CHECK")
print("=" * 60)

if india.empty:
    print("India has no record for this debt indicator.")
else:
    print(india[["Country Name", "Country Code", "2024"]])

    # India trend from 2000 to 2024
    year_columns = [
        str(year) for year in range(2000, 2025)
    ]

    india_trend = india[
        ["Country Name"] + year_columns
    ].melt(
        id_vars="Country Name",
        var_name="Year",
        value_name="External Debt"
    )

    india_trend["External Debt"] = pd.to_numeric(
        india_trend["External Debt"],
        errors="coerce"
    )

    india_trend = india_trend.dropna(
        subset=["External Debt"]
    )

    print("\nINDIA EXTERNAL DEBT TREND (2000-2024)")
    print("=" * 60)
    print(india_trend.to_string(index=False))

# 7. Save results
os.makedirs("reports", exist_ok=True)

top_10.to_csv(
    "reports/top_10_external_debt_2024.csv",
    index=False
)

if not india.empty:
    india_trend.to_csv(
        "reports/india_external_debt_trend.csv",
        index=False
    )

print("\nAnalysis completed!")
print("Results saved in reports folder.")

