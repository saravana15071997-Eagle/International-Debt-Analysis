import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# --------------------------------
# 1. Project paths
# --------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]
REPORTS_DIR = BASE_DIR / "reports"

# --------------------------------
# 2. Load analysis files
# --------------------------------

top_10 = pd.read_csv(
    REPORTS_DIR / "debt_service_2024_country_analysis.csv"
)

india = pd.read_csv(
    REPORTS_DIR / "india_debt_service_trend.csv"
)

projected_file = (
    REPORTS_DIR / "india_projected_debt_service_2025_2032.csv"
)

if not projected_file.exists():
    raise FileNotFoundError(
        "Projected data file not found: "
        "india_projected_debt_service_2025_2032.csv"
    )

projected = pd.read_csv(projected_file)

# --------------------------------
# 3. Prepare data
# --------------------------------

top_10["2024"] = pd.to_numeric(
    top_10["2024"], errors="coerce"
)

india["Year"] = pd.to_numeric(
    india["Year"], errors="coerce"
)

india["Amount"] = pd.to_numeric(
    india["Amount"], errors="coerce"
)

projected["Year"] = pd.to_numeric(
    projected["Year"], errors="coerce"
)

projected["Amount"] = pd.to_numeric(
    projected["Amount"], errors="coerce"
)

# --------------------------------
# 4. Top 10 country visualizations
# --------------------------------

charts = {
    "Total Debt Service":
        "top_10_total_debt_service_2024.png",

    "Total Interest Payments":
        "top_10_interest_payments_2024.png",

    "Long-term Principal Repayments":
        "top_10_principal_repayments_2024.png"
}

for indicator, filename in charts.items():

    data = top_10[
        top_10["Indicator"] == indicator
    ].copy()

    data = data.dropna(subset=["2024"])

    data = data.sort_values(
        "2024", ascending=True
    )

    fig, ax = plt.subplots(figsize=(12, 7))

    ax.barh(
        data["Country Name"],
        data["2024"] / 1e9
    )

    ax.set_title(
        f"Top 10 Countries by {indicator} - 2024"
    )

    ax.set_xlabel("Amount (Billion US$)")
    ax.set_ylabel("Country")

    ax.grid(axis="x", alpha=0.3)

    fig.tight_layout()

    output_file = REPORTS_DIR / filename

    fig.savefig(
        output_file,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("Chart saved:", output_file.name)

# --------------------------------
# 5. India's historical trend (2000-2024)
# --------------------------------

fig, ax = plt.subplots(figsize=(13, 7))

for indicator in india["Indicator"].dropna().unique():

    data = india[
        india["Indicator"] == indicator
    ].sort_values("Year")

    ax.plot(
        data["Year"],
        data["Amount"] / 1e9,
        marker="o",
        label=indicator
    )

ax.set_title(
    "India Debt Service, Interest and Principal Repayments (2000-2024)"
)

ax.set_xlabel("Year")
ax.set_ylabel("Amount (Billion US$)")

ax.legend()
ax.grid(True, alpha=0.3)

fig.tight_layout()

india_chart = (
    REPORTS_DIR / "india_debt_service_trend.png"
)

fig.savefig(
    india_chart,
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

print("Chart saved:", india_chart.name)

# --------------------------------
# 6. India's projected total debt service
# --------------------------------

data = projected[
    projected["Indicator"] == "Total Debt Service"
].sort_values("Year")

fig, ax = plt.subplots(figsize=(12, 7))

ax.plot(
    data["Year"],
    data["Amount"] / 1e9,
    marker="o",
    linewidth=2,
    label="Projected Total Debt Service"
)

ax.set_title(
    "India Projected Total Debt Service (2025-2032)"
)

ax.set_xlabel("Year")
ax.set_ylabel("Amount (Billion US$)")

ax.set_xticks(range(2025, 2033))
ax.legend()
ax.grid(True, alpha=0.3)

fig.tight_layout()

projected_service_chart = (
    REPORTS_DIR / "india_projected_total_debt_service.png"
)

fig.savefig(
    projected_service_chart,
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

print("Chart saved:", projected_service_chart.name)

# --------------------------------
# 7. India's projected principal repayments
# --------------------------------

data = projected[
    projected["Indicator"] == "Long-term Principal Repayments"
].sort_values("Year")

fig, ax = plt.subplots(figsize=(12, 7))

ax.plot(
    data["Year"],
    data["Amount"] / 1e9,
    marker="o",
    linewidth=2,
    label="Projected Principal Repayments"
)

ax.set_title(
    "India Projected Long-term Principal Repayments (2025-2032)"
)

ax.set_xlabel("Year")
ax.set_ylabel("Amount (Billion US$)")

ax.set_xticks(range(2025, 2033))
ax.legend()
ax.grid(True, alpha=0.3)

fig.tight_layout()

projected_principal_chart = (
    REPORTS_DIR / "india_projected_principal_repayments.png"
)

fig.savefig(
    projected_principal_chart,
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

print("Chart saved:", projected_principal_chart.name)

# --------------------------------
# 8. Historical vs projected debt service
# --------------------------------

historical_service = india[
    india["Indicator"] == "Total Debt Service"
].copy()

projected_service = projected[
    projected["Indicator"] == "Total Debt Service"
].copy()

fig, ax = plt.subplots(figsize=(14, 7))

ax.plot(
    historical_service["Year"],
    historical_service["Amount"] / 1e9,
    marker="o",
    label="Historical (2000-2024)"
)

ax.plot(
    projected_service["Year"],
    projected_service["Amount"] / 1e9,
    marker="o",
    linestyle="--",
    label="Projected (2025-2032)"
)

ax.axvline(
    x=2024.5,
    linestyle=":",
    label="Historical / Projected Boundary"
)

ax.set_title(
    "India Total Debt Service: Historical vs Projected (2000-2032)"
)

ax.set_xlabel("Year")
ax.set_ylabel("Amount (Billion US$)")

ax.set_xticks(range(2000, 2033, 2))
ax.legend()
ax.grid(True, alpha=0.3)

fig.tight_layout()

combined_chart = (
    REPORTS_DIR / "india_historical_vs_projected_debt_service.png"
)

fig.savefig(
    combined_chart,
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

print("Chart saved:", combined_chart.name)

# --------------------------------
# 9. Final verification
# --------------------------------

all_charts = list(charts.values()) + [
    "india_debt_service_trend.png",
    "india_projected_total_debt_service.png",
    "india_projected_principal_repayments.png",
    "india_historical_vs_projected_debt_service.png"
]

print("\n" + "=" * 60)
print("DEBT SERVICE VISUALIZATION COMPLETED")
print("=" * 60)

success_count = 0

for filename in all_charts:

    file_path = REPORTS_DIR / filename

    if file_path.exists() and file_path.stat().st_size > 0:
        print("SUCCESS:", filename)
        success_count += 1
    else:
        print("FAILED:", filename)

print("\nTotal charts:", len(all_charts))
print("Successfully generated:", success_count)

if success_count == len(all_charts):
    print("ALL CHARTS GENERATED SUCCESSFULLY")
else:
    print("WARNING: SOME CHARTS FAILED")