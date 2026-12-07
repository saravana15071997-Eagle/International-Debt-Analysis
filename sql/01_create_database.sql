CREATE DATABASE IF NOT EXISTS international_debt_analysis;

USE international_debt_analysis;

-- 1. Countries
CREATE TABLE IF NOT EXISTS countries (
    country_code VARCHAR(10) PRIMARY KEY,
    country_name VARCHAR(255),
    region VARCHAR(100),
    income_group VARCHAR(100)
);

-- 2. Counterpart areas
CREATE TABLE IF NOT EXISTS counterpart_areas (
    counterpart_area_code VARCHAR(10) PRIMARY KEY,
    counterpart_area_name VARCHAR(255)
);

-- 3. Debt indicators
CREATE TABLE IF NOT EXISTS debt_indicators (
    series_code VARCHAR(100) PRIMARY KEY,
    series_name TEXT
);

-- 4. Yearly debt observations
CREATE TABLE IF NOT EXISTS debt_observations (
    observation_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    country_code VARCHAR(10) NOT NULL,
    counterpart_area_code VARCHAR(10),
    series_code VARCHAR(100) NOT NULL,
    year SMALLINT NOT NULL,
    value DECIMAL(30, 6) NULL,

    FOREIGN KEY (country_code)
        REFERENCES countries(country_code),

    FOREIGN KEY (counterpart_area_code)
        REFERENCES counterpart_areas(counterpart_area_code),

    FOREIGN KEY (series_code)
        REFERENCES debt_indicators(series_code),

    INDEX idx_country_year (country_code, year),
    INDEX idx_series_year (series_code, year)
);