
USE international_debt_analysis;

-- Country and series descriptions
CREATE TABLE IF NOT EXISTS country_series_metadata (
    metadata_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    metadata_type VARCHAR(100),
    country_code VARCHAR(10),
    series_code VARCHAR(100),
    description TEXT,

    FOREIGN KEY (country_code)
        REFERENCES countries(country_code),

    FOREIGN KEY (series_code)
        REFERENCES debt_indicators(series_code),

    INDEX idx_country_series (
        country_code,
        series_code
    )
);

-- Debt footnote information
CREATE TABLE IF NOT EXISTS debt_footnotes (
    footnote_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    footnote_type VARCHAR(100),
    country_code VARCHAR(10),
    series_code VARCHAR(100),
    time_code VARCHAR(20),
    description TEXT,

    FOREIGN KEY (country_code)
        REFERENCES countries(country_code),

    FOREIGN KEY (series_code)
        REFERENCES debt_indicators(series_code),

    INDEX idx_footnote_country_year (
        country_code,
        time_code
    )
);
