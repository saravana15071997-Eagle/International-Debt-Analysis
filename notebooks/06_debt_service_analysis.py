import pandas as pd
from pathlib import Path

# --------------------------------
# 1. Project paths
# --------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_FILE = BASE_DIR / "data" / "processed" / "international_debt_cleaned.csv"
META_FILE = BASE_DIR / "data" / "raw" / "IDS_CountryMetaData.csv"
REPORTS_DIR = BASE_DIR / "reports"

REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------
# 2. Load datasets
# --------------------------------

df = pd.read_csv(DATA_FILE)
meta = pd.read_csv(META_FILE, encoding="cp1252")

df["Country Code"] = df["Country Code"].astype("string").str.strip()
meta["Code"] = meta["Code"].astype("string").str.strip()

# --------------------------------
# 3. Select three main indicators
# --------------------------------

indicators = {
    "Total Debt Service":
        "Debt service on external debt, total (TDS, current US$)",

    "Total Interest Payments":
        "Interest payments on external debt, total (INT, current US$)",

    "Long-term Principal Repayments":
        "Principal repayments on external debt, long-term (AMT, current US$)"
}

# Check available indicators
available = set(df["Series Name"].dropna().unique())

for label, indicator in indicators.items():
    if indicator not in available:
        raise ValueError(f"Indicator not found: {indicator}")

# --------------------------------
# 4. Prepare country metadata
# --------------------------------

country_meta = meta[
    ["Code", "Region"]
].drop_duplicates(subset=["Code"])

# Historical years: 2000-2024
years = [
    str(year)
    for year in range(2000, 2025)
    if str(year) in df.columns
]

# Projected years: 2025-2032
future_years = [
    str(year)
    for year in range(2025, 2033)
    if str(year) in df.columns
]

# --------------------------------
# 5. Country-wise historical analysis for 2024
# --------------------------------

if "2024" not in df.columns:
    raise ValueError("2024 column not found in dataset.")

top_10_results = []

for label, indicator in indicators.items():

    data = df[
        df["Series Name"] == indicator
    ].copy()

    data["2024"] = pd.to_numeric(
        data["2024"], errors="coerce"
    )

    data = data.merge(
        country_meta,
        left_on="Country Code",
        right_on="Code",
        how="left"
    )

    # Exclude regional and income-group aggregates
    data = data[data["Region"].notna()]

    data = data.dropna(subset=["2024"])

    top_10 = data.sort_values(
        "2024", ascending=False
    ).head(10)

    top_10["Indicator"] = label

    top_10_results.append(
        top_10[
            [
                "Country Name",
                "Country Code",
                "Region",
                "Indicator",
                "2024"
            ]
        ]
    )

    print("\n" + "=" * 60)
    print("TOP 10 COUNTRIES:", label.upper())
    print("=" * 60)

    display_data = top_10[
        ["Country Name", "2024"]
    ].copy()

    display_data["2024 (Billion US$)"] = (
        display_data["2024"] / 1e9
    ).round(2)

    print(
        display_data[
            ["Country Name", "2024 (Billion US$)"]
        ].to_string(index=False)
    )

# Combine all top 10 results
top_10_final = pd.concat(
    top_10_results, ignore_index=True
)

top_10_file = (
    REPORTS_DIR / "debt_service_2024_country_analysis.csv"
)

top_10_final.to_csv(top_10_file, index=False)

# --------------------------------
# 6. India's historical trend (2000-2024)
# --------------------------------

india_results = []

for label, indicator in indicators.items():

    india = df[
        (df["Country Code"] == "IND") &
        (df["Series Name"] == indicator)
    ].copy()

    if india.empty:
        print(f"WARNING: India data not found for {label}")
        continue

    india_long = india.melt(
        id_vars=["Country Name", "Country Code"],
        value_vars=years,
        var_name="Year",
        value_name="Amount"
    )

    india_long["Year"] = pd.to_numeric(
        india_long["Year"], errors="coerce"
    )

    india_long["Amount"] = pd.to_numeric(
        india_long["Amount"], errors="coerce"
    )

    india_long["Indicator"] = label
    india_long["Data Type"] = "Historical"

    india_results.append(india_long)

if india_results:

    india_final = pd.concat(
        india_results, ignore_index=True
    )

    india_final = india_final.dropna(
        subset=["Amount"]
    )

else:
    india_final = pd.DataFrame(
        columns=[
            "Country Name",
            "Country Code",
            "Year",
            "Amount",
            "Indicator",
            "Data Type"
        ]
    )

india_file = (
    REPORTS_DIR / "india_debt_service_trend.csv"
)

india_final.to_csv(india_file, index=False)

# --------------------------------
# 7. India's projected debt service (2025-2032)
# --------------------------------

projected_indicators = {
    "Total Debt Service":
        indicators["Total Debt Service"],

    "Long-term Principal Repayments":
        indicators["Long-term Principal Repayments"]
}

projected_results = []

for label, indicator in projected_indicators.items():

    india = df[
        (df["Country Code"] == "IND") &
        (df["Series Name"] == indicator)
    ].copy()

    if india.empty or not future_years:
        print(f"WARNING: Projected data unavailable for {label}")
        continue

    projected_long = india.melt(
        id_vars=["Country Name", "Country Code"],
        value_vars=future_years,
        var_name="Year",
        value_name="Amount"
    )

    projected_long["Year"] = pd.to_numeric(
        projected_long["Year"], errors="coerce"
    )

    projected_long["Amount"] = pd.to_numeric(
        projected_long["Amount"], errors="coerce"
    )

    projected_long["Indicator"] = label
    projected_long["Data Type"] = "Projected"

    projected_results.append(projected_long)

if projected_results:

    projected_final = pd.concat(
        projected_results, ignore_index=True
    )

    projected_final = projected_final.dropna(
        subset=["Amount"]
    )

else:
    projected_final = pd.DataFrame(
        columns=[
            "Country Name",
            "Country Code",
            "Year",
            "Amount",
            "Indicator",
            "Data Type"
        ]
    )

projected_file = (
    REPORTS_DIR / "india_projected_debt_service_2025_2032.csv"
)

projected_final.to_csv(
    projected_file, index=False
)

# --------------------------------
# 8. Final output
# --------------------------------

print("\n" + "=" * 60)
print("DEBT SERVICE ANALYSIS COMPLETED")
print("=" * 60)

print("\nGenerated reports:")
print("Top 10 country analysis:", top_10_file)
print("India historical trend:", india_file)
print("India projected debt service:", projected_file)

print("\nIndia historical latest available values:")

if not india_final.empty:

    latest_india = india_final.sort_values("Year").groupby(
        "Indicator"
    ).tail(1)

    print(
        latest_india[
            ["Indicator", "Year", "Amount", "Data Type"]
        ].to_string(index=False)
    )

print("\nIndia projected debt service values:")

if not projected_final.empty:

    print(
        projected_final[
            ["Indicator", "Year", "Amount", "Data Type"]
        ].to_string(index=False)
    )

else:
    print("No projected values found.")

print("\nHistorical records:", len(india_final))
print("Projected records:", len(projected_final))