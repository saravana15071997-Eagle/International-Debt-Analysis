
USE international_debt_analysis;

-- ============================================================
-- INTERNATIONAL DEBT ANALYSIS
-- STEP 10: SQL DATA ANALYSIS
-- Historical analysis period: 2000-2024
-- Latest comparison year: 2024
-- ============================================================


-- ============================================================
-- QUERY 1: DATABASE OVERVIEW
-- Check the number of records in all six tables
-- ============================================================

SELECT 'countries' AS table_name, COUNT(*) AS total_records
FROM countries

UNION ALL

SELECT 'counterpart_areas', COUNT(*)
FROM counterpart_areas

UNION ALL

SELECT 'debt_indicators', COUNT(*)
FROM debt_indicators

UNION ALL

SELECT 'country_series_metadata', COUNT(*)
FROM country_series_metadata

UNION ALL

SELECT 'debt_footnotes', COUNT(*)
FROM debt_footnotes

UNION ALL

SELECT 'debt_observations', COUNT(*)
FROM debt_observations;


-- ============================================================
-- QUERY 2: TOP 10 COUNTRIES BY EXTERNAL DEBT - 2024
-- Amount displayed in billion US dollars
-- ============================================================

SELECT
    c.country_name AS Country,
    ROUND(o.value / 1000000000, 2) AS External_Debt_Billion_USD
FROM debt_observations o
JOIN countries c
    ON o.country_code = c.country_code
JOIN debt_indicators d
    ON o.series_code = d.series_code
WHERE d.series_name =
    'External debt stocks, total (DOD, current US$)'
    AND o.year = 2024
    AND o.value IS NOT NULL
    AND c.region IS NOT NULL
ORDER BY o.value DESC
LIMIT 10;


-- ============================================================
-- QUERY 3: INDIA'S EXTERNAL DEBT TREND (2000-2024)
-- Amount displayed in billion US dollars
-- ============================================================

SELECT
    o.year AS Year,
    ROUND(o.value / 1000000000, 2) AS External_Debt_Billion_USD
FROM debt_observations o
JOIN countries c
    ON o.country_code = c.country_code
JOIN debt_indicators d
    ON o.series_code = d.series_code
WHERE c.country_code = 'IND'
    AND d.series_name =
        'External debt stocks, total (DOD, current US$)'
    AND o.year BETWEEN 2000 AND 2024
    AND o.value IS NOT NULL
ORDER BY o.year;


-- ============================================================
-- QUERY 4: TOP 10 COUNTRIES BY TOTAL DEBT SERVICE - 2024
-- Amount displayed in billion US dollars
-- ============================================================

SELECT
    c.country_name AS Country,
    ROUND(o.value / 1000000000, 2) AS Debt_Service_Billion_USD
FROM debt_observations o
JOIN countries c
    ON o.country_code = c.country_code
JOIN debt_indicators d
    ON o.series_code = d.series_code
WHERE d.series_name =
    'Debt service on external debt, total (TDS, current US$)'
    AND o.year = 2024
    AND o.value IS NOT NULL
    AND c.region IS NOT NULL
ORDER BY o.value DESC
LIMIT 10;


-- ============================================================
-- QUERY 5: INDIA'S DEBT SERVICE, INTEREST AND PRINCIPAL
-- Historical trend from 2000 to 2024
-- Amount displayed in billion US dollars
-- ============================================================

SELECT
    o.year AS Year,

    ROUND(MAX(CASE
        WHEN d.series_name =
        'Debt service on external debt, total (TDS, current US$)'
        THEN o.value
    END) / 1000000000, 2) AS Total_Debt_Service_Billion_USD,

    ROUND(MAX(CASE
        WHEN d.series_name =
        'Interest payments on external debt, total (INT, current US$)'
        THEN o.value
    END) / 1000000000, 2) AS Interest_Payments_Billion_USD,

    ROUND(MAX(CASE
        WHEN d.series_name =
        'Principal repayments on external debt, long-term (AMT, current US$)'
        THEN o.value
    END) / 1000000000, 2) AS Principal_Repayments_Billion_USD

FROM debt_observations o
JOIN countries c
    ON o.country_code = c.country_code
JOIN debt_indicators d
    ON o.series_code = d.series_code

WHERE c.country_code = 'IND'
    AND o.year BETWEEN 2000 AND 2024
    AND d.series_name IN (
        'Debt service on external debt, total (TDS, current US$)',
        'Interest payments on external debt, total (INT, current US$)',
        'Principal repayments on external debt, long-term (AMT, current US$)'
    )

GROUP BY o.year
ORDER BY o.year;


-- ============================================================
-- QUERY 6: FIVE-COUNTRY EXTERNAL DEBT COMPARISON - 2024
-- India, China, Brazil, Mexico and Turkiye
-- Amount displayed in billion US dollars
-- ============================================================

SELECT
    c.country_name AS Country,

    ROUND(MAX(CASE
        WHEN d.series_name =
        'External debt stocks, total (DOD, current US$)'
        THEN o.value
    END) / 1000000000, 2) AS External_Debt_Billion_USD,

    ROUND(MAX(CASE
        WHEN d.series_name =
        'Debt service on external debt, total (TDS, current US$)'
        THEN o.value
    END) / 1000000000, 2) AS Debt_Service_Billion_USD,

    ROUND(MAX(CASE
        WHEN d.series_name =
        'Interest payments on external debt, total (INT, current US$)'
        THEN o.value
    END) / 1000000000, 2) AS Interest_Payments_Billion_USD,

    ROUND(MAX(CASE
        WHEN d.series_name =
        'Principal repayments on external debt, long-term (AMT, current US$)'
        THEN o.value
    END) / 1000000000, 2) AS Principal_Repayments_Billion_USD

FROM debt_observations o
JOIN countries c
    ON o.country_code = c.country_code
JOIN debt_indicators d
    ON o.series_code = d.series_code

WHERE c.country_code IN ('IND', 'CHN', 'BRA', 'MEX', 'TUR')
    AND o.year = 2024
    AND d.series_name IN (
        'External debt stocks, total (DOD, current US$)',
        'Debt service on external debt, total (TDS, current US$)',
        'Interest payments on external debt, total (INT, current US$)',
        'Principal repayments on external debt, long-term (AMT, current US$)'
    )

GROUP BY c.country_code, c.country_name
ORDER BY External_Debt_Billion_USD DESC;


-- ============================================================
-- QUERY 7: DEBT BURDEN COMPARISON - 2024
-- India, China, Brazil, Mexico and Turkiye
-- All results displayed as percentages
-- ============================================================

SELECT
    c.country_name AS Country,

    ROUND(MAX(CASE
        WHEN d.series_name =
        'Total debt service (% of exports of goods, services and primary income)'
        THEN o.value
    END), 2) AS Debt_Service_Percent_Of_Exports,

    ROUND(MAX(CASE
        WHEN d.series_name =
        'External debt stocks (% of GNI)'
        THEN o.value
    END), 2) AS External_Debt_Percent_Of_GNI,

    ROUND(MAX(CASE
        WHEN d.series_name =
        'Interest payments on external debt (% of exports of goods, services and primary income)'
        THEN o.value
    END), 2) AS Interest_Percent_Of_Exports,

    ROUND(MAX(CASE
        WHEN d.series_name =
        'Interest payments on external debt (% of GNI)'
        THEN o.value
    END), 2) AS Interest_Percent_Of_GNI

FROM debt_observations o
JOIN countries c
    ON o.country_code = c.country_code
JOIN debt_indicators d
    ON o.series_code = d.series_code

WHERE c.country_code IN ('IND', 'CHN', 'BRA', 'MEX', 'TUR')
    AND o.year = 2024
    AND d.series_name IN (
        'Total debt service (% of exports of goods, services and primary income)',
        'External debt stocks (% of GNI)',
        'Interest payments on external debt (% of exports of goods, services and primary income)',
        'Interest payments on external debt (% of GNI)'
    )

GROUP BY c.country_code, c.country_name
ORDER BY Debt_Service_Percent_Of_Exports DESC;


-- ============================================================
-- QUERY 8: DATA QUALITY CHECK
-- Check available and missing observations by year
-- ============================================================

SELECT
    year AS Year,
    COUNT(*) AS Total_Records,
    COUNT(value) AS Available_Values,
    SUM(CASE WHEN value IS NULL THEN 1 ELSE 0 END) AS Missing_Values
FROM debt_observations
GROUP BY year
ORDER BY year;


-- ============================================================
-- QUERY 9: CHECK DUPLICATE OBSERVATIONS
-- Expected result: zero rows
-- ============================================================

SELECT
    country_code,
    counterpart_area_code,
    series_code,
    year,
    COUNT(*) AS Duplicate_Count
FROM debt_observations
GROUP BY
    country_code,
    counterpart_area_code,
    series_code,
    year
HAVING COUNT(*) > 1;


-- ============================================================
-- END OF SQL DATA ANALYSIS
-- ============================================================
