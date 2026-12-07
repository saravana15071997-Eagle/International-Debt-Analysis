
from pathlib import Path

import pandas as pd
import streamlit as st
import altair as alt
from mysql.connector import Error

from db_connection import create_connection


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="International Debt Analysis",
    page_icon="🌍",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
REPORTS_DIR = BASE_DIR / "reports"

st.title("🌍 International Debt Analysis")
st.caption("Global External Debt Insights | Historical coverage: 2000–2024")


# ============================================================
# REPORT FUNCTIONS
# ============================================================

@st.cache_data(ttl=300)
def load_report(filename):

    path = REPORTS_DIR / filename

    if not path.exists():
        return pd.DataFrame()

    try:
        return pd.read_csv(path)

    except Exception as exc:
        st.error(f"Could not read {filename}: {exc}")
        return pd.DataFrame()


def show_missing_report(filename):

    st.warning(
        f"Required report not found: reports/{filename}"
    )


# ============================================================
# DATABASE METRICS
# ============================================================

@st.cache_data(ttl=300)
def get_database_metrics():

    conn = create_connection()

    if conn is None:
        return None

    try:
        cur = conn.cursor()

        cur.execute("SELECT COUNT(*) FROM countries")
        countries = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM debt_indicators")
        indicators = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM debt_observations")
        observations = cur.fetchone()[0]

        cur.close()

        return countries, indicators, observations

    except Error as exc:
        st.error(f"Database query error: {exc}")
        return None

    finally:
        conn.close()


# ============================================================
# COUNTRY LIST
# ============================================================

@st.cache_data(ttl=300)
def get_country_list():

    conn = create_connection()

    if conn is None:
        return pd.DataFrame()

    try:
        return pd.read_sql(
            """
            SELECT country_code, country_name
            FROM countries
            WHERE country_name IS NOT NULL
              AND region IS NOT NULL
            ORDER BY country_name
            """,
            conn
        )

    except Exception as exc:
        st.error(f"Could not load countries: {exc}")
        return pd.DataFrame()

    finally:
        conn.close()


# ============================================================
# EXTERNAL DEBT VALUE
# ============================================================

@st.cache_data(ttl=300)
def get_external_debt_value(country_code, year):

    conn = create_connection()

    if conn is None:
        return None

    try:
        df = pd.read_sql(
            """
            SELECT SUM(value) AS debt_value
            FROM debt_observations
            WHERE country_code = %s
              AND year = %s
              AND series_code = 'DT.DOD.DECT.CD'
            """,
            conn,
            params=(country_code, int(year))
        )

        if df.empty or pd.isna(df.iloc[0]["debt_value"]):
            return None

        return float(df.iloc[0]["debt_value"])

    except Exception as exc:
        st.error(f"Could not retrieve external debt: {exc}")
        return None

    finally:
        conn.close()


# ============================================================
# EXTERNAL DEBT HISTORICAL DATA
# ============================================================

@st.cache_data(ttl=300)
def get_external_debt_history(country_code):

    conn = create_connection()

    if conn is None:
        return pd.DataFrame()

    try:
        return pd.read_sql(
            """
            SELECT
                year AS Year,
                SUM(value) AS External_Debt
            FROM debt_observations
            WHERE country_code = %s
              AND series_code = 'DT.DOD.DECT.CD'
              AND year BETWEEN 2000 AND 2024
            GROUP BY year
            ORDER BY year
            """,
            conn,
            params=(country_code,)
        )

    except Exception as exc:
        st.error(f"Could not retrieve debt history: {exc}")
        return pd.DataFrame()

    finally:
        conn.close()


# ============================================================
# TOP 10 COUNTRIES BY EXTERNAL DEBT
# EXCLUDES ALL 14 AGGREGATE GROUPS
# ============================================================

@st.cache_data(ttl=300)
def get_top_external_debt(year=2024):

    conn = create_connection()

    if conn is None:
        return pd.DataFrame()

    try:
        return pd.read_sql(
            """
            SELECT
                c.country_name AS Country,
                SUM(d.value) AS External_Debt

            FROM debt_observations d

            JOIN countries c
                ON c.country_code = d.country_code

            WHERE
                d.series_code = 'DT.DOD.DECT.CD'
                AND d.year = %s
                AND c.region IS NOT NULL

                AND c.country_code NOT IN (
                    'EAP',
                    'ECA',
                    'IDX',
                    'IDA',
                    'LAC',
                    'LDC',
                    'LMY',
                    'LIC',
                    'LMC',
                    'MNA',
                    'MIC',
                    'SSA',
                    'UMC',
                    'SAS'
                )

            GROUP BY
                c.country_code,
                c.country_name

            ORDER BY External_Debt DESC

            LIMIT 10
            """,
            conn,
            params=(int(year),)
        )

    except Exception as exc:
        st.error(f"Could not retrieve top countries: {exc}")
        return pd.DataFrame()

    finally:
        conn.close()


# ============================================================
# DASHBOARD NAVIGATION
# ============================================================

page = st.sidebar.radio(
    "Dashboard Navigation",
    [
        "Overview",
        "External Debt",
        "Debt Service",
        "Debt Burden"
    ]
)


# ============================================================
# 1. OVERVIEW
# ============================================================

if page == "Overview":

    st.header("Project Overview")

    st.write(
        "Explore external debt, debt service and debt-burden "
        "indicators across countries using the project database "
        "and prepared reports."
    )

    metrics = get_database_metrics()

    if metrics:

        a, b, c = st.columns(3)

        a.metric("Countries", f"{metrics[0]:,}")
        b.metric("Debt Indicators", f"{metrics[1]:,}")
        c.metric("Observations", f"{metrics[2]:,}")

    else:

        st.warning(
            "Database metrics are unavailable. "
            "Check the MySQL connection."
        )

    st.subheader("Analysis Modules")

    a, b, c = st.columns(3)

    a.metric("Module 1", "External Debt")
    b.metric("Module 2", "Debt Service")
    c.metric("Module 3", "Debt Burden")

    st.subheader("Report Availability")

    files = [
        "debt_service_2024_country_analysis.csv",
        "india_external_debt_trend.csv",
        "india_debt_service_trend.csv",
        "india_projected_debt_service_2025_2032.csv",
        "debt_burden_indicators.csv",
        "debt_burden_historical_comparison.csv",
        "debt_burden_comparison_2024.csv",
    ]

    status = pd.DataFrame({
        "Report": files,
        "Status": [
            "Available" if (REPORTS_DIR / f).exists()
            else "Missing"
            for f in files
        ],
    })

    st.dataframe(
        status,
        use_container_width=True,
        hide_index=True
    )


# ============================================================
# 2. EXTERNAL DEBT
# ============================================================

elif page == "External Debt":

    st.header("External Debt Analysis")

    countries = get_country_list()

    if countries.empty:

        st.error(
            "Country list is unavailable. "
            "Check the MySQL database."
        )

        st.stop()

    names = countries["country_name"].tolist()

    codes = dict(
        zip(
            countries["country_name"],
            countries["country_code"]
        )
    )

    preferred = "Republic of India"

    default_index = (
        names.index(preferred)
        if preferred in names
        else 0
    )

    c1, c2 = st.columns(2)

    selected_country = c1.selectbox(
        "Select Country",
        names,
        index=default_index
    )

    selected_year = c2.selectbox(
        "Select Year",
        list(range(2024, 1999, -1))
    )

    code = codes[selected_country]

    debt = get_external_debt_value(
        code,
        selected_year
    )

    st.subheader(
        f"{selected_country} — {selected_year}"
    )

    st.metric(
        "External Debt",
        "N/A" if debt is None
        else f"${debt / 1e9:,.2f}B"
    )

    history = get_external_debt_history(code)

    if not history.empty:

        st.subheader(
            "Historical External Debt Trend (USD Billion, 2000–2024)"
        )

        # Convert chart values to USD billions to match the table.
        chart_data = history[["Year", "External_Debt"]].copy()
        chart_data["External Debt (USD Billion)"] = (
            pd.to_numeric(chart_data.pop("External_Debt"), errors="coerce") / 1e9
        )

        st.line_chart(
            chart_data.set_index("Year")[["External Debt (USD Billion)"]]
        )

        display = history[["Year", "External_Debt"]].copy()

        display["External Debt (USD Billion)"] = (
            display.pop("External_Debt") / 1e9
        )

        st.subheader("Historical Data")

        st.dataframe(
            display.round(2),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "No historical external-debt data found for this country."
        )

    st.divider()

    st.subheader(
        "Top 10 Countries by External Debt — 2024"
    )

    top10 = get_top_external_debt(2024)

    if not top10.empty:

        top10["External Debt (USD Billion)"] = (
            top10["External_Debt"] / 1e9
        )

        # Keep the chart in the same descending order as the ranked table.
        chart_data = top10.head(10).copy()
        ranked_countries = chart_data["Country"].tolist()

        debt_chart = (
            alt.Chart(chart_data)
            .mark_bar()
            .encode(
                x=alt.X(
                    "Country:N",
                    sort=ranked_countries,
                    title="Country",
                    axis=alt.Axis(labelAngle=-45)
                ),
                y=alt.Y(
                    "External Debt (USD Billion):Q",
                    title="External Debt (USD Billion)"
                ),
                tooltip=[
                    alt.Tooltip("Country:N", title="Country"),
                    alt.Tooltip(
                        "External Debt (USD Billion):Q",
                        title="External Debt (USD Billion)",
                        format=",.2f"
                    )
                ]
            )
            .properties(height=420)
        )

        st.altair_chart(
            debt_chart,
            use_container_width=True
        )

        st.dataframe(
            top10[
                ["Country", "External Debt (USD Billion)"]
            ].round(2),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "Top 10 external-debt data is unavailable."
        )


# ============================================================
# 3. DEBT SERVICE
# ============================================================

elif page == "Debt Service":

    st.header("Debt Service Analysis")

    st.caption(
        "Total debt service, interest payments and "
        "long-term principal repayments."
    )

    service = load_report(
        "debt_service_2024_country_analysis.csv"
    )

    trend = load_report(
        "india_debt_service_trend.csv"
    )

    projected = load_report(
        "india_projected_debt_service_2025_2032.csv"
    )

    # 2024 COUNTRY COMPARISON

    if service.empty:

        show_missing_report(
            "debt_service_2024_country_analysis.csv"
        )

    else:

        indicators = sorted(
            service["Indicator"].dropna().unique().tolist()
        )

        chosen = st.selectbox(
            "Select Debt Service Indicator",
            indicators
        )

        data = service[
            service["Indicator"] == chosen
        ].copy()

        data["Amount (USD Billion)"] = (
            pd.to_numeric(
                data["2024"],
                errors="coerce"
            ) / 1e9
        )

        data = data.sort_values(
            "Amount (USD Billion)",
            ascending=False
        )

        st.subheader(
            f"Top Countries — {chosen} (2024)"
        )

        chart_data = data.head(10).copy()

        debt_service_chart = (
            alt.Chart(chart_data)
            .mark_bar()
            .encode(
                x=alt.X(
                    "Amount (USD Billion):Q",
                    title="Amount (USD Billion)"
                ),
                y=alt.Y(
                    "Country Name:N",
                    sort=alt.SortField(
                        field="Amount (USD Billion)",
                        order="descending"
                    ),
                    title="Country"
                ),
                tooltip=[
                    alt.Tooltip("Country Name:N"),
                    alt.Tooltip(
                        "Amount (USD Billion):Q",
                        format=",.2f"
                    )
                ]
            )
            .properties(height=420)
        )

        st.altair_chart(
            debt_service_chart,
            use_container_width=True
        )

        st.dataframe(
            data[
                [
                    "Country Name",
                    "Region",
                    "Amount (USD Billion)"
                ]
            ].round(2),
            use_container_width=True,
            hide_index=True
        )

    # INDIA HISTORICAL DEBT SERVICE

    st.divider()

    st.subheader(
        "India — Historical Debt Service Trend"
    )

    if trend.empty:

        show_missing_report(
            "india_debt_service_trend.csv"
        )

    else:

        options = sorted(
            trend["Indicator"].dropna().unique().tolist()
        )

        chosen_trend = st.selectbox(
            "Historical Indicator",
            options,
            key="service_history"
        )

        data = trend[
            trend["Indicator"] == chosen_trend
        ].copy()

        data["Amount (USD Billion)"] = (
            pd.to_numeric(
                data["Amount"],
                errors="coerce"
            ) / 1e9
        )

        st.line_chart(
            data.set_index("Year")[
                ["Amount (USD Billion)"]
            ]
        )

        st.dataframe(
            data[
                [
                    "Year",
                    "Amount (USD Billion)",
                    "Data Type"
                ]
            ].round(2),
            use_container_width=True,
            hide_index=True
        )

    # INDIA FUTURE-YEAR DATA

    st.divider()

    st.subheader(
        "India — 2025–2032 Future-Year Data"
    )
    st.caption(
        "Values and Data Type labels are displayed from the prepared report; "
        "the dashboard does not independently classify or forecast these figures."
    )

    if projected.empty:

        show_missing_report(
            "india_projected_debt_service_2025_2032.csv"
        )

    else:

        options = sorted(
            projected["Indicator"].dropna().unique().tolist()
        )

        chosen_projected = st.selectbox(
            "Future-Year Indicator",
            options,
            key="service_projected"
        )

        data = projected[
            projected["Indicator"] == chosen_projected
        ].copy()

        data["Amount (USD Billion)"] = (
            pd.to_numeric(
                data["Amount"],
                errors="coerce"
            ) / 1e9
        )

        st.line_chart(
            data.set_index("Year")[
                ["Amount (USD Billion)"]
            ]
        )

        st.dataframe(
            data[
                [
                    "Year",
                    "Amount (USD Billion)",
                    "Data Type"
                ]
            ].round(2),
            use_container_width=True,
            hide_index=True
        )


# ============================================================
# 4. DEBT BURDEN
# ============================================================

elif page == "Debt Burden":

    st.header("Debt Burden Analysis")

    st.caption(
        "Debt-service and interest-payment ratios, "
        "plus external debt relative to GNI."
    )

    history = load_report(
        "debt_burden_historical_comparison.csv"
    )

    comparison_2024 = load_report(
        "debt_burden_comparison_2024.csv"
    )

    # HISTORICAL COMPARISON

    if history.empty:

        show_missing_report(
            "debt_burden_historical_comparison.csv"
        )

    else:

        indicators = sorted(
            history["Indicator"].dropna().unique().tolist()
        )

        selected_indicator = st.selectbox(
            "Select Debt Burden Indicator",
            indicators
        )

        data = history[
            history["Indicator"] == selected_indicator
        ].copy()

        countries_available = sorted(
            data["Country"].dropna().unique().tolist()
        )

        selected_countries = st.multiselect(
            "Compare Countries",
            countries_available,
            default=countries_available
        )

        if selected_countries:

            filtered = data[
                data["Country"].isin(selected_countries)
            ]

            # Each country/year/indicator should have one prepared value.
            # Use pivot rather than silently averaging duplicate rows.
            try:
                pivot = filtered.pivot(
                    index="Year",
                    columns="Country",
                    values="Percentage"
                ).sort_index()
            except ValueError:
                st.error(
                    "Duplicate country/year rows were found in the historical "
                    "debt-burden report. Please correct the report before "
                    "interpreting this chart."
                )
                st.stop()

            st.subheader(
                f"Historical Trend — {selected_indicator}"
            )

            st.line_chart(pivot)

        else:

            st.info(
                "Select at least one country "
                "to display the historical trend."
            )

    # 2024 COUNTRY COMPARISON

    st.divider()

    st.subheader(
        "Country Comparison — 2024"
    )

    if comparison_2024.empty:

        show_missing_report(
            "debt_burden_comparison_2024.csv"
        )

    else:

        columns = [
            "Debt Service (% of Exports)",
            "External Debt Stock (% of GNI)",
            "Interest Payments (% of Exports)",
            "Interest Payments (% of GNI)",
        ]

        selected_column = st.selectbox(
            "Select 2024 Comparison Indicator",
            columns,
            key="burden_2024"
        )

        data = comparison_2024[
            ["Country", selected_column]
        ].copy()

        data[selected_column] = pd.to_numeric(
            data[selected_column],
            errors="coerce"
        )

        data = data.sort_values(
            selected_column,
            ascending=False
        )

        st.bar_chart(
            data.set_index("Country")[
                [selected_column]
            ]
        )

        st.dataframe(
            data.round(2),
            use_container_width=True,
            hide_index=True
        )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "International Debt Analysis | "
    "Data is loaded from the project database and reports folder."
)
