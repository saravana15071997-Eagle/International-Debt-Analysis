
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# --------------------------------
# 1. Project paths
# --------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]
REPORTS_DIR = BASE_DIR / "reports"

historical_file = (
    REPORTS_DIR / "debt_burden_historical_comparison.csv"
)

comparison_file = (
    REPORTS_DIR / "debt_burden_comparison_2024.csv"
)

# --------------------------------
# 2. Load datasets
# --------------------------------

historical = pd.read_csv(historical_file)
comparison = pd.read_csv(comparison_file)

historical["Year"] = pd.to_numeric(
    historical["Year"], errors="coerce"
)

historical["Percentage"] = pd.to_numeric(
    historical["Percentage"], errors="coerce"
)

# --------------------------------
# 3. Indicator names and filenames
# --------------------------------

indicators = [
    "Debt Service (% of Exports)",
    "Interest Payments (% of Exports)",
    "Interest Payments (% of GNI)",
    "External Debt Stock (% of GNI)"
]

# --------------------------------
# 4. Historical trend charts
# --------------------------------

historical_files = {
    "Debt Service (% of Exports)":
        "debt_service_exports_trend.png",

    "Interest Payments (% of Exports)":
        "interest_exports_trend.png",

    "Interest Payments (% of GNI)":
        "interest_gni_trend.png",

    "External Debt Stock (% of GNI)":
        "external_debt_gni_trend.png"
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
            country_data["Percentage"],
            marker="o",
            label=country
        )

    ax.set_title(
        f"{indicator} - Country Trend (2000-2024)"
    )

    ax.set_xlabel("Year")
    ax.set_ylabel("Percentage (%)")

    ax.legend()
    ax.grid(True, alpha=0.3)

    fig.tight_layout()

    filename = historical_files[indicator]

    fig.savefig(
        REPORTS_DIR / filename,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("Historical chart saved:", filename)

# --------------------------------
# 5. 2024 country comparison charts
# --------------------------------

comparison_files = {
    "Debt Service (% of Exports)":
        "debt_service_exports_2024.png",

    "Interest Payments (% of Exports)":
        "interest_exports_2024.png",

    "Interest Payments (% of GNI)":
        "interest_gni_2024.png",

    "External Debt Stock (% of GNI)":
        "external_debt_gni_2024.png"
}

for indicator in indicators:

    if indicator not in comparison.columns:
        raise ValueError(
            f"Indicator not found: {indicator}"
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

    ax.set_xlabel("Percentage (%)")
    ax.set_ylabel("Country")

    ax.grid(axis="x", alpha=0.3)

    fig.tight_layout()

    filename = comparison_files[indicator]

    fig.savefig(
        REPORTS_DIR / filename,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("2024 comparison chart saved:", filename)

# --------------------------------
# 6. Verify all charts
# --------------------------------

all_files = (
    list(historical_files.values()) +
    list(comparison_files.values())
)

print("\nDEBT BURDEN VISUALIZATION COMPLETED")
print("=" * 55)

success_count = 0

for filename in all_files:

    file_path = REPORTS_DIR / filename

    if file_path.exists() and file_path.stat().st_size > 0:
        print("SUCCESS:", filename)
        success_count += 1
    else:
        print("FAILED:", filename)

print("\nTotal charts created:", success_count)
