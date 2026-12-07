
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# --------------------------------
# 1. Project paths
# --------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]
REPORTS_DIR = BASE_DIR / "reports"

historical_file = (
    REPORTS_DIR / "country_comparison_trends.csv"
)

comparison_file = (
    REPORTS_DIR / "country_comparison_2024.csv"
)

# Load datasets
historical = pd.read_csv(historical_file)
comparison = pd.read_csv(comparison_file)

# --------------------------------
# 2. Prepare data
# --------------------------------

historical["Year"] = pd.to_numeric(
    historical["Year"], errors="coerce"
)

historical["Amount"] = pd.to_numeric(
    historical["Amount"], errors="coerce"
)

indicators = [
    "External Debt Stock",
    "Total Debt Service",
    "Interest Payments",
    "Principal Repayments"
]

# --------------------------------
# 3. Historical trend charts
# --------------------------------

historical_filenames = {
    "External Debt Stock":
        "country_external_debt_trend.png",

    "Total Debt Service":
        "country_debt_service_trend.png",

    "Interest Payments":
        "country_interest_payments_trend.png",

    "Principal Repayments":
        "country_principal_repayments_trend.png"
}

for indicator in indicators:

    data = historical[
        historical["Indicator"] == indicator
    ].copy()

    fig, ax = plt.subplots(figsize=(13, 7))

    for country in data["Country"].dropna().unique():

        country_data = data[
            data["Country"] == country
        ].sort_values("Year")

        ax.plot(
            country_data["Year"],
            country_data["Amount"] / 1e9,
            marker="o",
            label=country
        )

    ax.set_title(
        f"{indicator} - Country Comparison (2000-2024)"
    )

    ax.set_xlabel("Year")
    ax.set_ylabel("Amount (Billion US$)")

    ax.legend()
    ax.grid(True, alpha=0.3)

    fig.tight_layout()

    filename = historical_filenames[indicator]

    fig.savefig(
        REPORTS_DIR / filename,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("Historical chart saved:", filename)

# --------------------------------
# 4. 2024 country comparison charts
# --------------------------------

comparison_filenames = {
    "External Debt Stock":
        "country_external_debt_2024.png",

    "Total Debt Service":
        "country_debt_service_2024.png",

    "Interest Payments":
        "country_interest_payments_2024.png",

    "Principal Repayments":
        "country_principal_repayments_2024.png"
}

for indicator in indicators:

    if indicator not in comparison.columns:
        raise ValueError(
            f"Column not found: {indicator}"
        )

    data = comparison[
        ["Country", indicator]
    ].dropna().sort_values(
        indicator, ascending=True
    )

    fig, ax = plt.subplots(figsize=(12, 7))

    ax.barh(
        data["Country"],
        data[indicator]
    )

    ax.set_title(
        f"{indicator} - Country Comparison (2024)"
    )

    ax.set_xlabel("Amount (Billion US$)")
    ax.set_ylabel("Country")

    ax.grid(axis="x", alpha=0.3)

    fig.tight_layout()

    filename = comparison_filenames[indicator]

    fig.savefig(
        REPORTS_DIR / filename,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("2024 comparison chart saved:", filename)

# --------------------------------
# 5. Verify all charts
# --------------------------------

all_files = (
    list(historical_filenames.values()) +
    list(comparison_filenames.values())
)

print("\nCOUNTRY COMPARISON VISUALIZATION")
print("=" * 55)

for filename in all_files:

    file_path = REPORTS_DIR / filename

    if file_path.exists():
        print("SUCCESS:", filename)
    else:
        print("FAILED:", filename)

print("\nTotal charts created:", len(all_files))
