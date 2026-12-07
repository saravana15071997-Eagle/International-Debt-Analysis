-- QUERY 1: Top 10 Countries by External Debt (2024)

SELECT
    c.country_name AS Country,
    ROUND(obs.value / 1000000000, 2)
        AS External_Debt_Billion_USD
FROM debt_observations obs
JOIN countries c
    ON obs.country_code = c.country_code
WHERE obs.series_code = 'DT.DOD.DECT.CD'
  AND obs.year = 2024
  AND obs.value IS NOT NULL
  AND c.region IS NOT NULL
  AND c.income_group IS NOT NULL
ORDER BY obs.value DESC
LIMIT 10;
-- QUERY 2: India's External Debt Trend (2000–2024)

SELECT
    c.country_name AS Country,
    obs.year AS Year,
    ROUND(obs.value / 1000000000, 2)
        AS External_Debt_Billion_USD
FROM debt_observations obs
JOIN countries c
    ON obs.country_code = c.country_code
WHERE c.country_name = 'Republic of India'
  AND obs.series_code = 'DT.DOD.DECT.CD'
  AND obs.year BETWEEN 2000 AND 2024
  AND obs.value IS NOT NULL
ORDER BY obs.year;

-- QUERY 3: Top 10 Countries by External Debt as % of GNI (2024)

SELECT
    c.country_name AS Country,
    ROUND(obs.value, 2) AS External_Debt_Percentage_GNI
FROM debt_observations obs
JOIN countries c
    ON obs.country_code = c.country_code
WHERE obs.series_code = 'DT.DOD.DECT.GN.ZS'
  AND obs.year = 2024
  AND obs.value IS NOT NULL
  AND c.region IS NOT NULL
  AND c.income_group IS NOT NULL
ORDER BY obs.value DESC
LIMIT 10;

-- QUERY 4: Top 10 Countries by Debt Service as % of Exports (2024)

SELECT
    c.country_name AS Country,
    ROUND(obs.value, 2) AS Debt_Service_Percentage_Exports
FROM debt_observations obs
JOIN countries c
    ON obs.country_code = c.country_code
WHERE obs.series_code = 'DT.TDS.DECT.EX.ZS'
  AND obs.year = 2024
  AND obs.value IS NOT NULL
  AND c.region IS NOT NULL
  AND c.income_group IS NOT NULL
ORDER BY obs.value DESC
LIMIT 10;

-- QUERY 5: Top 10 Countries by Interest Payments as % of GNI (2024)

SELECT
    c.country_name AS Country,
    ROUND(obs.value, 2) AS Interest_Payments_Percentage_GNI
FROM debt_observations obs
JOIN countries c
    ON obs.country_code = c.country_code
WHERE obs.series_code = 'DT.INT.DECT.GN.ZS'
  AND obs.year = 2024
  AND obs.value IS NOT NULL
  AND c.region IS NOT NULL
  AND c.income_group IS NOT NULL
ORDER BY obs.value DESC
LIMIT 10;