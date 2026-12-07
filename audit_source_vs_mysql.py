from pathlib import Path
import pandas as pd
from db_connection import create_connection

# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
CSV_FILE = BASE_DIR / "data" / "raw" / "IDS_ALLCountries_Data.csv"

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

YEAR = "2024"
TOLERANCE = 0.000001

# ==========================================
# 1. LOAD ORIGINAL CSV
# ==========================================

print("\nLoading original World Bank CSV...")

if not CSV_FILE.exists():
    raise FileNotFoundError(f"CSV not found: {CSV_FILE}")

source = pd.read_csv(
    CSV_FILE,
    encoding="cp1252",
    low_memory=False
)

required = ["Country Code", "Series Code", YEAR]

for col in required:
    if col not in source.columns:
        raise ValueError(f"Missing CSV column: {col}")

source["Country Code"] = source["Country Code"].astype("string").str.strip()
source["Series Code"] = source["Series Code"].astype("string").str.strip()
source[YEAR] = pd.to_numeric(source[YEAR], errors="coerce")

source = source[
    source["Country Code"].isin(COUNTRIES)
    & source["Series Code"].isin(INDICATORS)
].copy()

source_result = (
    source.groupby(["Country Code", "Series Code"])[YEAR]
    .sum(min_count=1)
    .reset_index(name="Source_Value")
)

# Convert source values to consistent numeric type.
source_result["Source_Value"] = pd.to_numeric(
    source_result["Source_Value"], errors="coerce"
).astype("float64")

# ==========================================
# 2. LOAD MYSQL VALUES
# ==========================================

print("Connecting to MySQL...")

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
            SUM(value) AS MySQL_Value
        FROM debt_observations
        WHERE country_code IN ({country_marks})
          AND series_code IN ({indicator_marks})
          AND year = %s
        GROUP BY country_code, series_code
    """

    cursor = connection.cursor()
    cursor.execute(
        query,
        tuple(COUNTRIES + INDICATORS + [int(YEAR)])
    )

    mysql_rows = cursor.fetchall()

    mysql_result = pd.DataFrame(
        mysql_rows,
        columns=["Country Code", "Series Code", "MySQL_Value"]
    )

    cursor.close()

finally:
    connection.close()

# Convert Decimal values from MySQL to float.
mysql_result["MySQL_Value"] = pd.to_numeric(
    mysql_result["MySQL_Value"], errors="coerce"
).astype("float64")

# ==========================================
# 3. COMPARE BOTH DATASETS
# ==========================================

comparison = source_result.merge(
    mysql_result,
    on=["Country Code", "Series Code"],
    how="outer",
    indicator=True
)

comparison["Difference"] = (
    comparison["MySQL_Value"] - comparison["Source_Value"]
)

def check_result(row):

    if row["_merge"] == "left_only":
        return "MISSING IN MYSQL"

    if row["_merge"] == "right_only":
        return "MISSING IN SOURCE"

    if pd.isna(row["Source_Value"]) and pd.isna(row["MySQL_Value"]):
        return "BOTH NULL"

    if pd.isna(row["Source_Value"]) or pd.isna(row["MySQL_Value"]):
        return "NULL MISMATCH"

    if abs(row["Difference"]) <= TOLERANCE:
        return "MATCH"

    return "VALUE MISMATCH"


comparison["Status"] = comparison.apply(check_result, axis=1)

# ==========================================
# 4. DISPLAY RESULTS
# ==========================================

print("\n" + "=" * 90)
print("WORLD BANK SOURCE VS MYSQL AUDIT — 2024")
print("=" * 90)

print(
    comparison[
        [
            "Country Code",
            "Series Code",
            "Source_Value",
            "MySQL_Value",
            "Difference",
            "Status"
        ]
    ].to_string(index=False)
)

print("\n" + "=" * 90)
print("AUDIT SUMMARY")
print("=" * 90)

print(comparison["Status"].value_counts(dropna=False).to_string())

print("\nTotal comparisons:", len(comparison))

# ==========================================
# 5. SAVE REPORT
# ==========================================

report_path = (
    BASE_DIR / "reports" / "source_vs_mysql_audit_2024.csv"
)

report_path.parent.mkdir(parents=True, exist_ok=True)

comparison.to_csv(
    report_path,
    index=False,
    encoding="utf-8-sig"
)

print(f"\nAudit report saved: {report_path}")
print("\nAudit completed successfully.")