
import pandas as pd
from pathlib import Path

# --------------------------------
# 1. Project paths
# --------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_FILE = (
    BASE_DIR / "data" / "processed"
    / "international_debt_cleaned.csv"
)

REPORTS_DIR = BASE_DIR / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------
# 2. Load dataset
# --------------------------------

df = pd.read_csv(DATA_FILE)

df["Country Code"] = (
    df["Country Code"].astype("string").str.strip()
)

# --------------------------------
# 3. Select countries
# --------------------------------

countries = {
    "IND": "India",
    "CHN": "China",
    "BRA": "Brazil",
    "MEX": "Mexico",
    "TUR": "Turkiye"
}

# --------------------------------
# 4. Select debt burden indicators
# --------------------------------

indicators = {
    "Debt Service (% of Exports)":
        "Total debt service (% of exports of goods, services and primary income)",

    "Interest Payments (% of Exports)":
        "Interest payments on external debt (% of exports of goods, services and primary income)",

    "Interest Payments (% of GNI)":
        "Interest payments on external debt (% of GNI)",

    "External Debt Stock (% of GNI)":
        "External debt stocks (% of GNI)"
}

# --------------------------------
# 5. Check indicators
# --------------------------------

available = set(df["Series Name"].dropna().unique())

for label, indicator in indicators.items():

    if indicator not in available:
        raise ValueError(
            f"Indicator not found: {indicator}"
        )

print("All four indicators found successfully.")

# --------------------------------
# 6. Select years
# --------------------------------

years = [
    str(year)
    for year in range(2000, 2025)
    if str(year) in df.columns
]

# --------------------------------
# 7. Filter countries and indicators
# --------------------------------

selected_data = df[
    df["Country Code"].isin(countries.keys()) &
    df["Series Name"].isin(indicators.values())
].copy()

# --------------------------------
# 8. Convert to historical format
# --------------------------------

comparison = selected_data.melt(
    id_vars=[
        "Country Name",
        "Country Code",
        "Series Name"
    ],
    value_vars=years,
    var_name="Year",
    value_name="Percentage"
)

comparison["Year"] = pd.to_numeric(
    comparison["Year"], errors="coerce"
)

comparison["Percentage"] = pd.to_numeric(
    comparison["Percentage"], errors="coerce"
)

comparison["Country"] = comparison[
    "Country Code"
].map(countries)

comparison["Indicator"] = comparison[
    "Series Name"
].map({v: k for k, v in indicators.items()})

comparison = comparison.dropna(
    subset=["Year", "Percentage"]
)

# --------------------------------
# 9. Save historical comparison
# --------------------------------

historical_file = (
    REPORTS_DIR / "debt_burden_historical_comparison.csv"
)

comparison.to_csv(
    historical_file,
    index=False
)

# --------------------------------
# 10. Compare countries in 2024
# --------------------------------

data_2024 = comparison[
    comparison["Year"] == 2024
].copy()

comparison_2024 = data_2024.pivot_table(
    index="Country",
    columns="Indicator",
    values="Percentage",
    aggfunc="first"
)

comparison_2024 = comparison_2024.round(2)

comparison_2024 = comparison_2024.reset_index()

comparison_file = (
    REPORTS_DIR / "debt_burden_comparison_2024.csv"
)

comparison_2024.to_csv(
    comparison_file,
    index=False
)

# --------------------------------
# 11. Display 2024 results
# --------------------------------

print("\n" + "=" * 75)
print("DEBT BURDEN COMPARISON - 2024")
print("Values in percentage (%)")
print("=" * 75)

print(comparison_2024.to_string(index=False))

# --------------------------------
# 12. Display India's results
# --------------------------------

print("\n" + "=" * 75)
print("INDIA DEBT BURDEN - 2024")
print("=" * 75)

india_data = comparison_2024[
    comparison_2024["Country"] == "India"
]

print(india_data.to_string(index=False))

# --------------------------------
# 13. Final summary
# --------------------------------

print("\n" + "=" * 75)
print("DEBT BURDEN ANALYSIS COMPLETED")
print("=" * 75)

print("Countries:", comparison["Country"].nunique())
print("Indicators:", comparison["Indicator"].nunique())

print(
    "Year range:",
    int(comparison["Year"].min()),
    "to",
    int(comparison["Year"].max())
)

print("\nSaved files:")
print(historical_file)
print(comparison_file)
