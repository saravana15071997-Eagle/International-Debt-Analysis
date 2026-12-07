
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
# 4. Select debt indicators
# --------------------------------

indicators = {
    "External Debt Stock":
        "External debt stocks, total (DOD, current US$)",

    "Total Debt Service":
        "Debt service on external debt, total (TDS, current US$)",

    "Interest Payments":
        "Interest payments on external debt, total (INT, current US$)",

    "Principal Repayments":
        "Principal repayments on external debt, long-term (AMT, current US$)"
}

# --------------------------------
# 5. Select historical years
# --------------------------------

years = [
    str(year)
    for year in range(2000, 2025)
    if str(year) in df.columns
]

# --------------------------------
# 6. Filter selected countries
# --------------------------------

selected_data = df[
    df["Country Code"].isin(countries.keys()) &
    df["Series Name"].isin(indicators.values())
].copy()

# Check missing indicators
available = set(selected_data["Series Name"].unique())

for indicator in indicators.values():
    if indicator not in available:
        raise ValueError(
            f"Missing indicator: {indicator}"
        )

# --------------------------------
# 7. Convert to historical format
# --------------------------------

comparison = selected_data.melt(
    id_vars=[
        "Country Name",
        "Country Code",
        "Series Name"
    ],
    value_vars=years,
    var_name="Year",
    value_name="Amount"
)

comparison["Year"] = pd.to_numeric(
    comparison["Year"], errors="coerce"
)

comparison["Amount"] = pd.to_numeric(
    comparison["Amount"], errors="coerce"
)

comparison["Country"] = comparison["Country Code"].map(
    countries
)

comparison["Indicator"] = comparison["Series Name"].map(
    {v: k for k, v in indicators.items()}
)

comparison = comparison.dropna(
    subset=["Year", "Amount"]
)

# --------------------------------
# 8. Save historical comparison
# --------------------------------

historical_file = (
    REPORTS_DIR / "country_comparison_trends.csv"
)

comparison.to_csv(
    historical_file,
    index=False
)

# --------------------------------
# 9. Compare countries in 2024
# --------------------------------

data_2024 = comparison[
    comparison["Year"] == 2024
].copy()

comparison_2024 = data_2024.pivot_table(
    index="Country",
    columns="Indicator",
    values="Amount",
    aggfunc="first"
)

# Convert US dollars to billion US dollars
comparison_2024 = comparison_2024 / 1e9

comparison_2024 = comparison_2024.round(2)

comparison_2024 = comparison_2024.reset_index()

comparison_2024_file = (
    REPORTS_DIR / "country_comparison_2024.csv"
)

comparison_2024.to_csv(
    comparison_2024_file,
    index=False
)

# --------------------------------
# 10. Display results
# --------------------------------

print("=" * 65)
print("COUNTRY-WISE DEBT COMPARISON - 2024")
print("Values in Billion US$")
print("=" * 65)

print(
    comparison_2024.to_string(index=False)
)

print("\nHISTORICAL DATA SUMMARY")
print("=" * 65)

print("Countries:", comparison["Country"].nunique())
print("Indicators:", comparison["Indicator"].nunique())
print(
    "Year Range:",
    int(comparison["Year"].min()),
    "to",
    int(comparison["Year"].max())
)

print("\nOUTPUT FILES")
print("=" * 65)

print("Historical comparison:", historical_file)
print("2024 comparison:", comparison_2024_file)

print("\nCountry-wise comparison completed successfully!")
