from pathlib import Path
from itertools import product

import pandas as pd
from db_connection import create_connection

# ==========================================
# 1. CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

CSV_FILE = (
    BASE_DIR
    / "data"
    / "raw"
    / "IDS_ALLCountries_Data.csv"
)

COUNTRIES = ["BRA", "CHN", "IND", "MEX", "TUR"]

INDICATORS = [
    "DT.DOD.DECT.CD",
    "DT.TDS.DECT.CD",
    "DT.INT.DECT.CD",
    "DT.AMT.DLXF.CD",
    "DT.DOD.DECT.GN.ZS",
    "DT.TDS.DECT.EX.ZS",
    "DT.INT.DECT.EX.ZS",
    "DT.INT.DECT.GN.ZS",
]

YEARS = list(range(2000, 2025))

TOLERANCE = 0.000001

# ==========================================
# 2. LOAD ORIGINAL WORLD BANK CSV
# ==========================================

print("\nLoading original World Bank CSV...")

if not CSV_FILE.exists():
    raise FileNotFoundError(f"CSV not found: {CSV_FILE}")

source = pd.read_csv(
    CSV_FILE,
    encoding="cp1252",
    low_memory=False
)

required_columns = [
    "Country Code",
    "Series Code"
] + [str(year) for year in YEARS]

missing_columns = [
    col for col in required_columns
    if col not in source.columns
]

if missing_columns:
    raise ValueError(
        f"Missing source columns: {missing_columns}"
    )

source["Country Code"] = (
    source["Country Code"].astype("string").str.strip()
)

source["Series Code"] = (
    source["Series Code"].astype("string").str.strip()
)

source = source[
    source["Country Code"].isin(COUNTRIES)
    & source["Series Code"].isin(INDICATORS)
].copy()

# Convert wide-format year columns to numeric.
year_columns = [str(year) for year in YEARS]

for col in year_columns:
    source[col] = pd.to_numeric(
        source[col], errors="coerce"
    )

# Convert wide data into long format.
source_long = source.melt(
    id_vars=["Country Code", "Series Code"],
    value_vars=year_columns,
    var_name="Year",
    value_name="Source_Value"
)

source_long["Year"] = source_long["Year"].astype(int)

# Sum duplicate source rows where applicable.
source_result = (
    source_long.groupby(
        ["Country Code", "Series Code", "Year"]
    )["Source_Value"]
    .sum(min_count=1)
    .reset_index()
)

source_result["Source_Value"] = pd.to_numeric(
    source_result["Source_Value"],
    errors="coerce"
)

print("Original source data loaded successfully.")

# ==========================================
# 3. LOAD MYSQL HISTORICAL VALUES
# ==========================================

print("\nConnecting to MySQL...")

connection = create_connection()

if connection is None:
    raise ConnectionError("MySQL connection failed.")

try:
    country_marks = ",".join(["%s"] * len(COUNTRIES))
    indicator_marks = ",".join(["%s"] * len(INDICATORS))

    query = f"""
        SELECT
            country_code,
            series_code,
            year,
            SUM(value) AS MySQL_Value
        FROM debt_observations
        WHERE country_code IN ({country_marks})
          AND series_code IN ({indicator_marks})
          AND year BETWEEN 2000 AND 2024
        GROUP BY
            country_code,
            series_code,
            year
    """

    cursor = connection.cursor()

    cursor.execute(
        query,
        tuple(COUNTRIES + INDICATORS)
    )

    mysql_rows = cursor.fetchall()

    mysql_result = pd.DataFrame(
        mysql_rows,
        columns=[
            "Country Code",
            "Series Code",
            "Year",
            "MySQL_Value"
        ]
    )

    cursor.close()

finally:
    connection.close()

mysql_result["Year"] = pd.to_numeric(
    mysql_result["Year"], errors="coerce"
).astype("Int64")

mysql_result["MySQL_Value"] = pd.to_numeric(
    mysql_result["MySQL_Value"], errors="coerce"
)

print("MySQL historical data loaded successfully.")

# ==========================================
# 4. CREATE COMPLETE EXPECTED COMPARISON GRID
# ==========================================

print("\nPreparing 1,000 comparison combinations...")

expected_grid = pd.DataFrame(
    product(COUNTRIES, INDICATORS, YEARS),
    columns=["Country Code", "Series Code", "Year"]
)

# Merge original source data.
comparison = expected_grid.merge(
    source_result,
    on=["Country Code", "Series Code", "Year"],
    how="left"
)

# Merge MySQL data.
comparison = comparison.merge(
    mysql_result,
    on=["Country Code", "Series Code", "Year"],
    how="left"
)

# ==========================================
# 5. COMPARE VALUES
# ==========================================

comparison["Difference"] = (
    comparison["MySQL_Value"]
    - comparison["Source_Value"]
)

def check_result(row):

    source_value = row["Source_Value"]
    mysql_value = row["MySQL_Value"]

    if pd.isna(source_value) and pd.isna(mysql_value):
        return "BOTH MISSING"

    if pd.notna(source_value) and pd.isna(mysql_value):
        return "MISSING IN MYSQL"

    if pd.isna(source_value) and pd.notna(mysql_value):
        return "EXTRA IN MYSQL"

    if abs(row["Difference"]) <= TOLERANCE:
        return "MATCH"

    return "VALUE MISMATCH"


comparison["Status"] = comparison.apply(
    check_result,
    axis=1
)

# ==========================================
# 6. DISPLAY AUDIT SUMMARY
# ==========================================

print("\n" + "=" * 90)
print("HISTORICAL WORLD BANK SOURCE VS MYSQL AUDIT")
print("PERIOD: 2000–2024")
print("=" * 90)

print("\nSTATUS SUMMARY")

summary = (
    comparison["Status"]
    .value_counts()
    .rename_axis("Status")
    .reset_index(name="Count")
)

print(summary.to_string(index=False))

print("\nTOTAL EXPECTED COMPARISONS:", len(comparison))

# ==========================================
# 7. COUNTRY-WISE SUMMARY
# ==========================================

print("\nCOUNTRY-WISE AUDIT")

country_summary = (
    comparison.groupby(
        ["Country Code", "Status"]
    )
    .size()
    .unstack(fill_value=0)
)

print(country_summary.to_string())

# ==========================================
# 8. DISPLAY DISCREPANCIES
# ==========================================

issues = comparison[
    comparison["Status"].isin([
        "MISSING IN MYSQL",
        "EXTRA IN MYSQL",
        "VALUE MISMATCH"
    ])
]

print("\n" + "=" * 90)
print("DISCREPANCIES")
print("=" * 90)

if issues.empty:
    print("No discrepancies found.")
else:
    print(
        issues[
            [
                "Country Code",
                "Series Code",
                "Year",
                "Source_Value",
                "MySQL_Value",
                "Difference",
                "Status"
            ]
        ].to_string(index=False)
    )

# ==========================================
# 9. SAVE COMPLETE AUDIT REPORT
# ==========================================

report_path = (
    BASE_DIR
    / "reports"
    / "historical_source_vs_mysql_audit_2000_2024.csv"
)

report_path.parent.mkdir(
    parents=True,
    exist_ok=True
)

comparison.to_csv(
    report_path,
    index=False,
    encoding="utf-8-sig"
)

print("\n" + "=" * 90)
print("HISTORICAL AUDIT COMPLETED")
print("=" * 90)

print(f"Report saved: {report_path}")