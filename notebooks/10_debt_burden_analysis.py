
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

# --------------------------------
# 3. Debt burden indicators
# --------------------------------

keywords = [
    "debt service (% of exports",
    "interest payments on external debt (% of exports",
    "interest payments on external debt (% of gni",
    "external debt stocks (% of gni"
]

print("=" * 65)
print("DEBT BURDEN AND SUSTAINABILITY INDICATORS")
print("=" * 65)

all_results = []

for keyword in keywords:

    results = df[
        df["Series Name"].str.contains(
            keyword,
            case=False,
            na=False,
            regex=False
        )
    ]["Series Name"].drop_duplicates()

    print(f"\nSEARCH: {keyword.upper()}")

    if results.empty:
        print("No matching indicator found.")

    for indicator in results:
        print("-", indicator)
        all_results.append(indicator)

# --------------------------------
# 4. Save indicator list
# --------------------------------

indicator_df = pd.DataFrame({
    "Debt Burden Indicator": sorted(set(all_results))
})

output_file = REPORTS_DIR / "debt_burden_indicators.csv"

indicator_df.to_csv(output_file, index=False)

print("\n" + "=" * 65)
print("INDICATOR IDENTIFICATION COMPLETED")
print("=" * 65)

print("Total indicators found:", len(indicator_df))
print("Saved:", output_file)
