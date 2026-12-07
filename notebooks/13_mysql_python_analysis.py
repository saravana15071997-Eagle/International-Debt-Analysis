
from pathlib import Path
import sys

import pandas as pd
import matplotlib.pyplot as plt

# --------------------------------------------------
# 1. PROJECT PATH AND DATABASE CONNECTION
# --------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parents[1]
REPORTS_DIR = PROJECT_DIR / "reports"

REPORTS_DIR.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(PROJECT_DIR))

from db_connection import create_connection


# --------------------------------------------------
# 2. FUNCTIONS
# --------------------------------------------------

def fetch_dataframe(connection, query, params=None):
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(query, params or ())
        rows = cursor.fetchall()
        return pd.DataFrame(rows)

    finally:
        cursor.close()


def save_csv(dataframe, filename):
    file_path = REPORTS_DIR / filename
    dataframe.to_csv(file_path, index=False)
    print(f"CSV saved: {file_path}")


# --------------------------------------------------
# 3. SQL QUERIES
# --------------------------------------------------

# QUERY 1: Top 10 external debt countries (2024)

TOP_EXTERNAL_DEBT_QUERY = """
SELECT
    c.country_name AS Country,
    ROUND(o.value / 1000000000, 2)
        AS External_Debt_Billion_USD
FROM debt_observations o
JOIN countries c
    ON o.country_code = c.country_code
WHERE o.series_code = 'DT.DOD.DECT.CD'
    AND o.year = 2024
    AND c.region IS NOT NULL
    AND o.value IS NOT NULL
ORDER BY o.value DESC
LIMIT 10;
"""


# QUERY 2: India's external debt trend (2000-2024)

INDIA_EXTERNAL_DEBT_QUERY = """
SELECT
    o.year AS Year,
    ROUND(o.value / 1000000000, 2)
        AS External_Debt_Billion_USD
FROM debt_observations o
WHERE o.country_code = 'IND'
    AND o.series_code = 'DT.DOD.DECT.CD'
    AND o.year BETWEEN 2000 AND 2024
    AND o.value IS NOT NULL
ORDER BY o.year;
"""


# QUERY 3: Top 10 total debt service (2024)

TOP_DEBT_SERVICE_QUERY = """
SELECT
    c.country_name AS Country,
    ROUND(o.value / 1000000000, 2)
        AS Debt_Service_Billion_USD
FROM debt_observations o
JOIN countries c
    ON o.country_code = c.country_code
JOIN debt_indicators d
    ON o.series_code = d.series_code
WHERE d.series_name =
    'Debt service on external debt, total (TDS, current US$)'
    AND o.year = 2024
    AND c.region IS NOT NULL
    AND o.value IS NOT NULL
ORDER BY o.value DESC
LIMIT 10;
"""


# QUERY 4: India's debt service, interest and principal trend

INDIA_DEBT_SERVICE_QUERY = """
SELECT
    o.year AS Year,

    ROUND(MAX(
        CASE WHEN d.series_name =
        'Debt service on external debt, total (TDS, current US$)'
        THEN o.value END
    ) / 1000000000, 2)
        AS Total_Debt_Service_Billion_USD,

    ROUND(MAX(
        CASE WHEN d.series_name =
        'Interest payments on external debt, total (INT, current US$)'
        THEN o.value END
    ) / 1000000000, 2)
        AS Interest_Payments_Billion_USD,

    ROUND(MAX(
        CASE WHEN d.series_name =
        'Principal repayments on external debt, long-term (AMT, current US$)'
        THEN o.value END
    ) / 1000000000, 2)
        AS Principal_Repayments_Billion_USD

FROM debt_observations o
JOIN debt_indicators d
    ON o.series_code = d.series_code
WHERE o.country_code = 'IND'
    AND o.year BETWEEN 2000 AND 2024
    AND d.series_name IN (
        'Debt service on external debt, total (TDS, current US$)',
        'Interest payments on external debt, total (INT, current US$)',
        'Principal repayments on external debt, long-term (AMT, current US$)'
    )
GROUP BY o.year
ORDER BY o.year;
"""


# QUERY 5: Five-country comparison (2024)

COUNTRY_COMPARISON_QUERY = """
SELECT
    c.country_name AS Country,

    ROUND(MAX(CASE WHEN d.series_name =
        'External debt stocks, total (DOD, current US$)'
        THEN o.value END) / 1000000000, 2)
        AS External_Debt_Billion_USD,

    ROUND(MAX(CASE WHEN d.series_name =
        'Interest payments on external debt, total (INT, current US$)'
        THEN o.value END) / 1000000000, 2)
        AS Interest_Payments_Billion_USD,

    ROUND(MAX(CASE WHEN d.series_name =
        'Principal repayments on external debt, long-term (AMT, current US$)'
        THEN o.value END) / 1000000000, 2)
        AS Principal_Repayments_Billion_USD,

    ROUND(MAX(CASE WHEN d.series_name =
        'Debt service on external debt, total (TDS, current US$)'
        THEN o.value END) / 1000000000, 2)
        AS Total_Debt_Service_Billion_USD

FROM debt_observations o
JOIN countries c
    ON o.country_code = c.country_code
JOIN debt_indicators d
    ON o.series_code = d.series_code
WHERE o.country_code IN ('IND', 'CHN', 'BRA', 'MEX', 'TUR')
    AND o.year = 2024
    AND d.series_name IN (
        'External debt stocks, total (DOD, current US$)',
        'Interest payments on external debt, total (INT, current US$)',
        'Principal repayments on external debt, long-term (AMT, current US$)',
        'Debt service on external debt, total (TDS, current US$)'
    )
GROUP BY c.country_name
ORDER BY c.country_name;
"""


# QUERY 6: Five-country debt burden comparison (2024)

DEBT_BURDEN_QUERY = """
SELECT
    c.country_name AS Country,

    ROUND(MAX(CASE WHEN d.series_name =
        'Total debt service (% of exports of goods, services and primary income)'
        THEN o.value END), 2)
        AS Debt_Service_Percent_Exports,

    ROUND(MAX(CASE WHEN d.series_name =
        'External debt stocks (% of GNI)'
        THEN o.value END), 2)
        AS External_Debt_Percent_GNI,

    ROUND(MAX(CASE WHEN d.series_name =
        'Interest payments on external debt (% of exports of goods, services and primary income)'
        THEN o.value END), 2)
        AS Interest_Percent_Exports,

    ROUND(MAX(CASE WHEN d.series_name =
        'Interest payments on external debt (% of GNI)'
        THEN o.value END), 2)
        AS Interest_Percent_GNI

FROM debt_observations o
JOIN countries c
    ON o.country_code = c.country_code
JOIN debt_indicators d
    ON o.series_code = d.series_code
WHERE o.country_code IN ('IND', 'CHN', 'BRA', 'MEX', 'TUR')
    AND o.year = 2024
    AND d.series_name IN (
        'Total debt service (% of exports of goods, services and primary income)',
        'External debt stocks (% of GNI)',
        'Interest payments on external debt (% of exports of goods, services and primary income)',
        'Interest payments on external debt (% of GNI)'
    )
GROUP BY c.country_name
ORDER BY c.country_name;
"""


# QUERY 7: Top 10 external debt as % of GNI (2024)

TOP_EXTERNAL_DEBT_GNI_QUERY = """
SELECT
    c.country_name AS Country,
    ROUND(o.value, 2)
        AS External_Debt_Percentage_GNI
FROM debt_observations o
JOIN countries c
    ON o.country_code = c.country_code
WHERE o.series_code = 'DT.DOD.DECT.GN.ZS'
    AND o.year = 2024
    AND o.value IS NOT NULL
    AND c.region IS NOT NULL
ORDER BY o.value DESC
LIMIT 10;
"""


# QUERY 8: Top 10 debt service as % of exports (2024)

TOP_DEBT_SERVICE_EXPORTS_QUERY = """
SELECT
    c.country_name AS Country,
    ROUND(o.value, 2)
        AS Debt_Service_Percentage_Exports
FROM debt_observations o
JOIN countries c
    ON o.country_code = c.country_code
WHERE o.series_code = 'DT.TDS.DECT.EX.ZS'
    AND o.year = 2024
    AND o.value IS NOT NULL
    AND c.region IS NOT NULL
ORDER BY o.value DESC
LIMIT 10;
"""


# QUERY 9: Top 10 interest payments as % of GNI (2024)

TOP_INTEREST_GNI_QUERY = """
SELECT
    c.country_name AS Country,
    ROUND(o.value, 2)
        AS Interest_Payments_Percentage_GNI
FROM debt_observations o
JOIN countries c
    ON o.country_code = c.country_code
WHERE o.series_code = 'DT.INT.DECT.GN.ZS'
    AND o.year = 2024
    AND o.value IS NOT NULL
    AND c.region IS NOT NULL
ORDER BY o.value DESC
LIMIT 10;
"""


# QUERY 10: Data quality by year (2000-2024)

DATA_QUALITY_QUERY = """
SELECT
    year AS Year,
    COUNT(*) AS Total_Records,
    COUNT(value) AS Available_Values,
    COUNT(*) - COUNT(value) AS Missing_Values
FROM debt_observations
WHERE year BETWEEN 2000 AND 2024
GROUP BY year
ORDER BY year;
"""


# --------------------------------------------------
# 4. CHART GENERATION FUNCTIONS
# --------------------------------------------------

def create_bar_chart(
    dataframe,
    x_column,
    y_column,
    title,
    filename,
    x_label="Billion US Dollars"
):
    if dataframe.empty:
        print(f"No data available for chart: {title}")
        return

    chart_data = dataframe.sort_values(y_column)

    plt.figure(figsize=(12, 6))
    plt.barh(chart_data[x_column], chart_data[y_column])

    plt.xlabel(x_label)
    plt.title(title)
    plt.tight_layout()

    output_path = REPORTS_DIR / filename
    plt.savefig(output_path, dpi=300)
    plt.close()

    print(f"Chart saved: {output_path}")


def create_line_chart(
    dataframe,
    x_column,
    y_columns,
    labels,
    title,
    filename
):
    if dataframe.empty:
        print(f"No data available for chart: {title}")
        return

    plt.figure(figsize=(12, 6))

    for column, label in zip(y_columns, labels):
        plt.plot(
            dataframe[x_column],
            dataframe[column],
            marker="o",
            label=label
        )

    plt.xlabel("Year")
    plt.ylabel("Billion US Dollars")
    plt.title(title)
    plt.legend()
    plt.grid(True)
    plt.tight_layout()

    output_path = REPORTS_DIR / filename
    plt.savefig(REPORTS_DIR / filename, dpi=300)
    plt.close()

    print(f"Chart saved: {output_path}")


# --------------------------------------------------
# 5. MAIN PROGRAM
# --------------------------------------------------

def main():

    connection = None

    try:
        print("\nConnecting to MySQL database...")

        connection = create_connection()

        if connection is None:
            print("Database connection failed.")
            return

        print("\nMySQL Database Connected Successfully!")
        print("\nMySQL connection established.")
        print("\nRetrieving analysis results...\n")

        # ------------------------------------------
        # EXECUTE ALL 10 SQL QUERIES
        # ------------------------------------------

        top_external_debt = fetch_dataframe(
            connection, TOP_EXTERNAL_DEBT_QUERY
        )

        india_external_debt = fetch_dataframe(
            connection, INDIA_EXTERNAL_DEBT_QUERY
        )

        top_debt_service = fetch_dataframe(
            connection, TOP_DEBT_SERVICE_QUERY
        )

        india_debt_service = fetch_dataframe(
            connection, INDIA_DEBT_SERVICE_QUERY
        )

        country_comparison = fetch_dataframe(
            connection, COUNTRY_COMPARISON_QUERY
        )

        debt_burden = fetch_dataframe(
            connection, DEBT_BURDEN_QUERY
        )

        top_external_debt_gni = fetch_dataframe(
            connection, TOP_EXTERNAL_DEBT_GNI_QUERY
        )

        top_debt_service_exports = fetch_dataframe(
            connection, TOP_DEBT_SERVICE_EXPORTS_QUERY
        )

        top_interest_gni = fetch_dataframe(
            connection, TOP_INTEREST_GNI_QUERY
        )

        data_quality = fetch_dataframe(
            connection, DATA_QUALITY_QUERY
        )

        # ------------------------------------------
        # DISPLAY RESULTS
        # ------------------------------------------

        datasets = {
            "Top 10 External Debt - 2024":
                top_external_debt,

            "India External Debt Trend (2000-2024)":
                india_external_debt,

            "Top 10 Debt Service - 2024":
                top_debt_service,

            "India Debt Service Trend (2000-2024)":
                india_debt_service,

            "Country Comparison - 2024":
                country_comparison,

            "Debt Burden Comparison - 2024":
                debt_burden,

            "Top 10 External Debt as % of GNI - 2024":
                top_external_debt_gni,

            "Top 10 Debt Service as % of Exports - 2024":
                top_debt_service_exports,

            "Top 10 Interest Payments as % of GNI - 2024":
                top_interest_gni,

            "Data Quality by Year (2000-2024)":
                data_quality
        }

        for title, dataframe in datasets.items():

            print("\n" + "=" * 65)
            print(title)
            print("=" * 65)

            if dataframe.empty:
                print("No records found.")
            else:
                print(dataframe.to_string(index=False))

        # ------------------------------------------
        # SAVE 10 CSV REPORTS
        # ------------------------------------------

        print("\nSaving CSV reports...\n")

        

        # Use explicit saves for each report.
        save_csv(
            top_external_debt,
            "mysql_top_10_external_debt_2024.csv"
        )

        save_csv(
            india_external_debt,
            "mysql_india_external_debt_trend.csv"
        )

        save_csv(
            top_debt_service,
            "mysql_top_10_debt_service_2024.csv"
        )

        save_csv(
            india_debt_service,
            "mysql_india_debt_service_trend.csv"
        )

        save_csv(
            country_comparison,
            "mysql_country_comparison_2024.csv"
        )

        save_csv(
            debt_burden,
            "mysql_debt_burden_comparison_2024.csv"
        )

        save_csv(
            top_external_debt_gni,
            "mysql_top_10_external_debt_gni_2024.csv"
        )

        save_csv(
            top_debt_service_exports,
            "mysql_top_10_debt_service_exports_2024.csv"
        )

        save_csv(
            top_interest_gni,
            "mysql_top_10_interest_gni_2024.csv"
        )

        save_csv(
            data_quality,
            "mysql_data_quality_by_year.csv"
        )

        # ------------------------------------------
        # GENERATE 7 CHARTS
        # ------------------------------------------

        print("\nGenerating charts...\n")

        create_bar_chart(
            top_external_debt,
            "Country",
            "External_Debt_Billion_USD",
            "Top 10 Countries by External Debt - 2024",
            "mysql_top_10_external_debt_2024.png"
        )

        create_line_chart(
            india_external_debt,
            "Year",
            ["External_Debt_Billion_USD"],
            ["External Debt"],
            "India External Debt Trend (2000-2024)",
            "mysql_india_external_debt_trend.png"
        )

        create_bar_chart(
            top_debt_service,
            "Country",
            "Debt_Service_Billion_USD",
            "Top 10 Countries by Total Debt Service - 2024",
            "mysql_top_10_debt_service_2024.png"
        )

        create_line_chart(
            india_debt_service,
            "Year",
            [
                "Total_Debt_Service_Billion_USD",
                "Interest_Payments_Billion_USD",
                "Principal_Repayments_Billion_USD"
            ],
            [
                "Total Debt Service",
                "Interest Payments",
                "Principal Repayments"
            ],
            "India Debt Service Trend (2000-2024)",
            "mysql_india_debt_service_trend.png"
        )

        create_bar_chart(
            top_external_debt_gni,
            "Country",
            "External_Debt_Percentage_GNI",
            "Top 10 Countries by External Debt as % of GNI - 2024",
            "mysql_top_10_external_debt_gni_2024.png",
            x_label="Percentage of GNI (%)"
        )

        create_bar_chart(
            top_debt_service_exports,
            "Country",
            "Debt_Service_Percentage_Exports",
            "Top 10 Countries by Debt Service as % of Exports - 2024",
            "mysql_top_10_debt_service_exports_2024.png",
            x_label="Percentage of Exports (%)"
        )

        create_bar_chart(
            top_interest_gni,
            "Country",
            "Interest_Payments_Percentage_GNI",
            "Top 10 Countries by Interest Payments as % of GNI - 2024",
            "mysql_top_10_interest_gni_2024.png",
            x_label="Percentage of GNI (%)"
        )

        # ------------------------------------------
        # COMPLETION MESSAGE
        # ------------------------------------------

        print("\n" + "=" * 65)
        print("PYTHON + MYSQL INTEGRATION COMPLETED SUCCESSFULLY!")
        print("=" * 65)

        print("\nTotal SQL analyses executed: 10")
        print("CSV reports generated: 10")
        print("Charts generated: 7")

        print(f"\nAll reports are available in:\n{REPORTS_DIR}")

    except Exception as error:

        print("\nERROR OCCURRED:")
        print(error)

    finally:

        if connection is not None:
            try:
                if connection.is_connected():
                    connection.close()
                    print("\nMySQL connection closed.")
            except Exception as close_error:
                print(f"\nDatabase closing issue: {close_error}")


# --------------------------------------------------
# 6. RUN MAIN PROGRAM
# --------------------------------------------------

if __name__ == "__main__":
    main()
