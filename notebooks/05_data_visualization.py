
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# Project folder paths
BASE_DIR = Path(__file__).resolve().parents[1]
REPORTS_DIR = BASE_DIR / "reports"

REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# Load analysis output files
top_10 = pd.read_csv(
    REPORTS_DIR / "top_10_external_debt_2024.csv"
)

india = pd.read_csv(
    REPORTS_DIR / "india_external_debt_trend.csv"
)

# Convert columns to numeric
top_10["2024"] = pd.to_numeric(
    top_10["2024"], errors="coerce"
)

india["Year"] = pd.to_numeric(
    india["Year"], errors="coerce"
)

india["External Debt"] = pd.to_numeric(
    india["External Debt"], errors="coerce"
)

# Remove missing values
top_10 = top_10.dropna(subset=["2024"])
india = india.dropna(subset=["Year", "External Debt"])

# Sort data
top_10 = top_10.sort_values("2024", ascending=True)
india = india.sort_values("Year")

# -----------------------------------
# 1. Top 10 Countries by External Debt
# -----------------------------------

fig1, ax1 = plt.subplots(figsize=(12, 7))

ax1.barh(
    top_10["Country Name"],
    top_10["2024"] / 1e12
)

ax1.set_title("Top 10 Countries by External Debt - 2024")
ax1.set_xlabel("External Debt (Trillion US$)")
ax1.set_ylabel("Country")
ax1.grid(axis="x", alpha=0.3)

fig1.tight_layout()

file1 = REPORTS_DIR / "top_10_external_debt_2024.png"
fig1.savefig(file1, dpi=300, bbox_inches="tight")

plt.close(fig1)

print("Chart 1 saved:", file1)

# -----------------------------------
# 2. India's External Debt Trend
# -----------------------------------

fig2, ax2 = plt.subplots(figsize=(12, 6))

ax2.plot(
    india["Year"],
    india["External Debt"] / 1e9,
    marker="o"
)

ax2.set_title("India External Debt Trend (2000-2024)")
ax2.set_xlabel("Year")
ax2.set_ylabel("External Debt (Billion US$)")
ax2.grid(True, alpha=0.3)

fig2.tight_layout()

file2 = REPORTS_DIR / "india_external_debt_trend.png"
fig2.savefig(file2, dpi=300, bbox_inches="tight")

plt.close(fig2)

print("Chart 2 saved:", file2)

# -----------------------------------
# 3. Verify both chart files
# -----------------------------------

print("\nVISUALIZATION COMPLETED")
print("-----------------------")

for file in [file1, file2]:
    if file.exists():
        print(f"SUCCESS: {file.name} ({file.stat().st_size} bytes)")
    else:
        print(f"FAILED: {file.name}")

