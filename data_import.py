"""
Safe full-refresh importer for International Debt Analysis.

Workflow:
1. Read and prepare source metadata.
2. Load all six datasets into session-local staging tables.
3. Validate staging counts and foreign-key references.
4. Replace production rows in one InnoDB transaction.
5. Roll back the complete production replacement if anything fails.

Run from the project root:
    python data_import.py

This script does not drop, rename, or alter production tables.
"""

import re
import argparse
import sys
from pathlib import Path

import pandas as pd

from db_connection import create_connection


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
RAW_DATA = BASE_DIR / "data" / "raw"
PROCESSED_DATA = BASE_DIR / "data" / "processed"

BATCH_SIZE = 10000
MAIN_READ_CHUNK_SIZE = 500

FILES = {
    "main": PROCESSED_DATA / "international_debt_cleaned.csv",
    "countries": RAW_DATA / "IDS_CountryMetaData.csv",
    "indicators": RAW_DATA / "IDS_SeriesMetaData.csv",
    "country_series": RAW_DATA / "Country-Series - Metadata.csv",
    "footnotes": RAW_DATA / "IDS_FootNoteMetaData.csv",
}

STAGING_TABLES = [
    "stg_countries",
    "stg_counterpart_areas",
    "stg_debt_indicators",
    "stg_country_series_metadata",
    "stg_debt_footnotes",
    "stg_debt_observations",
]


# ============================================================
# 2. HELPER FUNCTIONS
# ============================================================

def clean_text(value):
    """Convert a value to trimmed text or None."""
    if pd.isna(value):
        return None

    value = str(value).strip()

    if value == "" or value.lower() in ("nan", "none", "null"):
        return None

    return value


def read_csv_file(file_path, **kwargs):
    """Read CSV using UTF-8 BOM, falling back to Windows encoding."""
    try:
        return pd.read_csv(file_path, encoding="utf-8-sig", **kwargs)
    except UnicodeDecodeError:
        return pd.read_csv(file_path, encoding="cp1252", **kwargs)


def extract_country_code(value):
    """Extract a three-letter country code from labels such as India (IND)."""
    value = clean_text(value)
    if value is None:
        return None

    match = re.search(r"\(([A-Za-z]{3})\)\s*$", value)
    if match:
        return match.group(1).upper()

    if re.fullmatch(r"[A-Za-z]{3}", value):
        return value.upper()

    return None


def extract_series_code(value):
    """Extract an indicator code from a metadata label."""
    value = clean_text(value)
    if value is None:
        return None

    match = re.search(r"\(([A-Z0-9]+(?:\.[A-Z0-9]+)+)\)\s*$", value)
    if match:
        return match.group(1)

    if re.fullmatch(r"[A-Z0-9]+(?:\.[A-Z0-9]+)+", value):
        return value

    return None


def batches(records, batch_size=BATCH_SIZE):
    """Yield fixed-size slices from a list."""
    for start in range(0, len(records), batch_size):
        yield records[start:start + batch_size]


def insert_batches(cursor, connection, query, records):
    """Insert staging records in batches and commit staging progress only."""
    inserted = 0
    for batch in batches(records):
        cursor.executemany(query, batch)
        connection.commit()
        inserted += len(batch)
    return inserted


def table_count(cursor, table_name):
    """Return a row count for a fixed internal table name."""
    cursor.execute(f"SELECT COUNT(*) FROM `{table_name}`")
    return int(cursor.fetchone()[0])


def require_columns(dataframe, required, label):
    """Fail early if a source CSV does not contain expected columns."""
    missing = [column for column in required if column not in dataframe.columns]
    if missing:
        raise ValueError(
            f"{label} is missing required columns: {', '.join(missing)}"
        )


def validate_zero(cursor, query, description):
    """Raise an error if a validation query returns a non-zero count."""
    cursor.execute(query)
    count = int(cursor.fetchone()[0])
    if count:
        raise ValueError(f"Staging validation failed: {description}: {count:,}")
    print(f"Validation passed: {description}")


# ============================================================
# 3. CHECK SOURCE FILES
# ============================================================

def check_files():
    print("\nChecking project CSV files...")
    missing = []

    for name, path in FILES.items():
        if path.exists():
            print(f"Found {name}: {path.name}")
        else:
            print(f"Missing {name}: {path}")
            missing.append(str(path))

    if missing:
        raise FileNotFoundError(
            "Required source files are missing:\n" + "\n".join(missing)
        )


# ============================================================
# 4. PREPARE SOURCE DATA
# ============================================================

def prepare_source_data():
    print("\nReading metadata CSV files...")

    countries_df = read_csv_file(FILES["countries"], dtype=str)
    indicators_df = read_csv_file(FILES["indicators"], dtype=str)
    country_series_df = read_csv_file(FILES["country_series"], dtype=str)
    footnotes_df = read_csv_file(FILES["footnotes"], dtype=str)

    require_columns(
        countries_df, ["Code", "Long Name", "Region", "Income Group"],
        "Country metadata"
    )
    require_columns(
        indicators_df, ["Code", "Indicator Name"],
        "Indicator metadata"
    )
    require_columns(
        country_series_df, ["Country Code", "Series Code", "Type", "Description"],
        "Country-series metadata"
    )
    require_columns(
        footnotes_df,
        ["Country Code", "Series Code", "Type", "Time Code", "Description"],
        "Footnote metadata"
    )

    print("Country metadata rows:", len(countries_df))
    print("Indicator metadata rows:", len(indicators_df))
    print("Country-series metadata rows:", len(country_series_df))
    print("Footnote metadata rows:", len(footnotes_df))

    print("\nReading main dataset identifiers...")
    main_identifiers = read_csv_file(
        FILES["main"],
        usecols=[
            "Country Name",
            "Country Code",
            "Counterpart-Area Name",
            "Counterpart-Area Code",
            "Series Name",
            "Series Code",
        ],
        dtype=str,
    ).drop_duplicates()

    print("Unique identifier combinations:", len(main_identifiers))

    # Build country dimension. Keep the same source priority as the original:
    # official country metadata, then main dataset, then metadata references.
    country_records = {}

    for _, row in countries_df.iterrows():
        code = clean_text(row.get("Code"))
        name = clean_text(row.get("Long Name"))
        if code and name:
            code = code.upper()
            country_records[code] = (
                code,
                name,
                clean_text(row.get("Region")),
                clean_text(row.get("Income Group")),
            )

    for _, row in main_identifiers.iterrows():
        code = clean_text(row.get("Country Code"))
        name = clean_text(row.get("Country Name"))
        if code and code not in country_records:
            country_records[code] = (code, name or code, None, None)

    for dataframe in (country_series_df, footnotes_df):
        for value in dataframe["Country Code"].dropna():
            code = extract_country_code(value)
            if code and code not in country_records:
                original = clean_text(value)
                match = re.match(r"^(.*?)\s*\([A-Za-z]{3}\)\s*$", original or "")
                name = match.group(1).strip() if match else code
                country_records[code] = (code, name, None, None)

    # Build indicator dimension.
    indicator_records = {}

    for _, row in indicators_df.iterrows():
        code = clean_text(row.get("Code"))
        name = clean_text(row.get("Indicator Name"))
        if code:
            indicator_records[code] = (code, name or code)

    for _, row in main_identifiers.iterrows():
        code = clean_text(row.get("Series Code"))
        name = clean_text(row.get("Series Name"))
        if code and code not in indicator_records:
            indicator_records[code] = (code, name or code)

    for dataframe in (country_series_df, footnotes_df):
        for value in dataframe["Series Code"].dropna():
            code = extract_series_code(value)
            if code and code not in indicator_records:
                indicator_records[code] = (code, code)

    # Build counterpart dimension.
    counterpart_records = {}

    for _, row in main_identifiers.iterrows():
        code = clean_text(row.get("Counterpart-Area Code"))
        name = clean_text(row.get("Counterpart-Area Name"))
        if code and name:
            counterpart_records[code] = (code, name)

    # Normalize metadata references exactly once before staging.
    country_series_df["Country Code"] = (
        country_series_df["Country Code"].apply(extract_country_code)
    )
    country_series_df["Series Code"] = (
        country_series_df["Series Code"].apply(extract_series_code)
    )
    footnotes_df["Country Code"] = (
        footnotes_df["Country Code"].apply(extract_country_code)
    )
    footnotes_df["Series Code"] = (
        footnotes_df["Series Code"].apply(extract_series_code)
    )

    country_series_valid = country_series_df.dropna(
        subset=["Country Code", "Series Code"]
    )
    footnotes_valid = footnotes_df.dropna(
        subset=["Country Code", "Series Code"]
    )

    print("\nPrepared dimension records:")
    print("Countries:", len(country_records))
    print("Debt indicators:", len(indicator_records))
    print("Counterpart areas:", len(counterpart_records))
    print("Valid country-series metadata:", len(country_series_valid))
    print("Valid footnotes:", len(footnotes_valid))

    return {
        "countries": list(country_records.values()),
        "indicators": list(indicator_records.values()),
        "counterparts": list(counterpart_records.values()),
        "country_series": country_series_valid,
        "footnotes": footnotes_valid,
    }


# ============================================================
# 5. CREATE SESSION-LOCAL STAGING TABLES
# ============================================================

def create_staging_tables(cursor):
    print("\nCreating session-local staging tables...")

    source_to_stage = [
        ("countries", "stg_countries"),
        ("counterpart_areas", "stg_counterpart_areas"),
        ("debt_indicators", "stg_debt_indicators"),
        ("country_series_metadata", "stg_country_series_metadata"),
        ("debt_footnotes", "stg_debt_footnotes"),
        ("debt_observations", "stg_debt_observations"),
    ]

    for source_table, staging_table in source_to_stage:
        cursor.execute(f"DROP TEMPORARY TABLE IF EXISTS `{staging_table}`")
        cursor.execute(
            f"CREATE TEMPORARY TABLE `{staging_table}` LIKE `{source_table}`"
        )
        print(f"Created {staging_table}")


# ============================================================
# 6. LOAD DIMENSION AND METADATA STAGING TABLES
# ============================================================

def load_dimension_staging(cursor, connection, prepared):
    print("\nLoading parent-table staging data...")

    insert_batches(
        cursor, connection,
        """
        INSERT INTO stg_countries
            (country_code, country_name, region, income_group)
        VALUES (%s, %s, %s, %s)
        """,
        prepared["countries"],
    )

    insert_batches(
        cursor, connection,
        """
        INSERT INTO stg_debt_indicators (series_code, series_name)
        VALUES (%s, %s)
        """,
        prepared["indicators"],
    )

    insert_batches(
        cursor, connection,
        """
        INSERT INTO stg_counterpart_areas
            (counterpart_area_code, counterpart_area_name)
        VALUES (%s, %s)
        """,
        prepared["counterparts"],
    )

    print("\nLoading country-series metadata staging data...")
    country_series_records = []

    for _, row in prepared["country_series"].iterrows():
        country_series_records.append((
            clean_text(row.get("Type")),
            row["Country Code"],
            row["Series Code"],
            clean_text(row.get("Description")),
        ))

    insert_batches(
        cursor, connection,
        """
        INSERT INTO stg_country_series_metadata
            (metadata_type, country_code, series_code, description)
        VALUES (%s, %s, %s, %s)
        """,
        country_series_records,
    )

    print("\nLoading footnote staging data...")
    footnote_records = []

    for _, row in prepared["footnotes"].iterrows():
        footnote_records.append((
            clean_text(row.get("Type")),
            row["Country Code"],
            row["Series Code"],
            clean_text(row.get("Time Code")),
            clean_text(row.get("Description")),
        ))

    insert_batches(
        cursor, connection,
        """
        INSERT INTO stg_debt_footnotes
            (footnote_type, country_code, series_code, time_code, description)
        VALUES (%s, %s, %s, %s, %s)
        """,
        footnote_records,
    )

    print("Metadata staging load completed.")


# ============================================================
# 7. LOAD OBSERVATION STAGING TABLE IN CHUNKS
# ============================================================

def load_observation_staging(cursor, connection):
    print("\nPreparing observation staging import...")

    header_df = read_csv_file(FILES["main"], nrows=0)
    required_id_columns = [
        "Country Code", "Counterpart-Area Code", "Series Code"
    ]
    require_columns(header_df, required_id_columns, "Main cleaned dataset")

    year_columns = sorted(
        [column for column in header_df.columns if str(column).isdigit()],
        key=int,
    )

    if not year_columns:
        raise ValueError("No numeric year columns were found in the main dataset.")

    print("Year columns found:", len(year_columns))
    print("Years:", year_columns[0], "to", year_columns[-1])

    insert_query = """
        INSERT INTO stg_debt_observations
            (country_code, counterpart_area_code, series_code, year, value)
        VALUES (%s, %s, %s, %s, %s)
    """

    total_observations = 0
    total_chunks = 0

    for chunk in read_csv_file(
        FILES["main"],
        chunksize=MAIN_READ_CHUNK_SIZE,
        dtype={column: "string" for column in required_id_columns},
        low_memory=False,
    ):
        total_chunks += 1

        long_df = chunk.melt(
            id_vars=required_id_columns,
            value_vars=year_columns,
            var_name="year",
            value_name="value",
        )

        for column in required_id_columns:
            long_df[column] = long_df[column].apply(clean_text)

        long_df["year"] = pd.to_numeric(long_df["year"], errors="coerce")
        long_df["value"] = pd.to_numeric(long_df["value"], errors="coerce")

        long_df = long_df.dropna(
            subset=["Country Code", "Series Code", "year"]
        )

        records = []
        for country_code, counterpart_code, series_code, year, value in (
            long_df[
                [
                    "Country Code",
                    "Counterpart-Area Code",
                    "Series Code",
                    "year",
                    "value",
                ]
            ].itertuples(index=False, name=None)
        ):
            records.append((
                country_code,
                counterpart_code,
                series_code,
                int(year),
                None if pd.isna(value) else float(value),
            ))

        for batch in batches(records):
            cursor.executemany(insert_query, batch)
            connection.commit()
            total_observations += len(batch)

        print(
            f"Staged source chunk {total_chunks} | "
            f"staged observations: {total_observations:,}"
        )

    print(f"Total observation rows staged: {total_observations:,}")
    return total_observations


# ============================================================
# 8. VALIDATE STAGING TABLES
# ============================================================

def validate_staging(cursor, expected_observations):
    print("\nValidating staging tables...")

    expected_tables = [
        ("stg_countries", "countries"),
        ("stg_counterpart_areas", "counterpart_areas"),
        ("stg_debt_indicators", "debt_indicators"),
        ("stg_country_series_metadata", "country_series_metadata"),
        ("stg_debt_footnotes", "debt_footnotes"),
        ("stg_debt_observations", "debt_observations"),
    ]

    for staging, production in expected_tables:
        count = table_count(cursor, staging)
        print(f"{staging}: {count:,} rows")
        if count < 1:
            raise ValueError(
                f"{staging} is empty. Production data will not be replaced."
            )

    staged_observations = table_count(cursor, "stg_debt_observations")
    if staged_observations != expected_observations:
        raise ValueError(
            "Observation staging count mismatch: "
            f"expected {expected_observations:,}, got {staged_observations:,}"
        )

    validate_zero(
        cursor,
        """
        SELECT COUNT(*)
        FROM stg_country_series_metadata s
        LEFT JOIN stg_countries c ON c.country_code = s.country_code
        WHERE c.country_code IS NULL
        """,
        "country-series rows reference existing staged countries",
    )

    validate_zero(
        cursor,
        """
        SELECT COUNT(*)
        FROM stg_country_series_metadata s
        LEFT JOIN stg_debt_indicators d ON d.series_code = s.series_code
        WHERE d.series_code IS NULL
        """,
        "country-series rows reference existing staged indicators",
    )

    validate_zero(
        cursor,
        """
        SELECT COUNT(*)
        FROM stg_debt_footnotes s
        LEFT JOIN stg_countries c ON c.country_code = s.country_code
        WHERE c.country_code IS NULL
        """,
        "footnote rows reference existing staged countries",
    )

    validate_zero(
        cursor,
        """
        SELECT COUNT(*)
        FROM stg_debt_footnotes s
        LEFT JOIN stg_debt_indicators d ON d.series_code = s.series_code
        WHERE d.series_code IS NULL
        """,
        "footnote rows reference existing staged indicators",
    )

    validate_zero(
        cursor,
        """
        SELECT COUNT(*)
        FROM stg_debt_observations s
        LEFT JOIN stg_countries c ON c.country_code = s.country_code
        WHERE c.country_code IS NULL
        """,
        "observations reference existing staged countries",
    )

    validate_zero(
        cursor,
        """
        SELECT COUNT(*)
        FROM stg_debt_observations s
        LEFT JOIN stg_debt_indicators d ON d.series_code = s.series_code
        WHERE d.series_code IS NULL
        """,
        "observations reference existing staged indicators",
    )

    validate_zero(
        cursor,
        """
        SELECT COUNT(*)
        FROM stg_debt_observations s
        LEFT JOIN stg_counterpart_areas c
          ON c.counterpart_area_code = s.counterpart_area_code
        WHERE s.counterpart_area_code IS NOT NULL
          AND c.counterpart_area_code IS NULL
        """,
        "observations reference existing staged counterpart areas",
    )

    validate_zero(
        cursor,
        """
        SELECT COUNT(*)
        FROM (
            SELECT country_code, counterpart_area_code, series_code, year
            FROM stg_debt_observations
            GROUP BY country_code, counterpart_area_code, series_code, year
            HAVING COUNT(*) > 1
        ) duplicates
        """,
        "observation business keys are unique",
    )

    print("All staging validations passed.")


# ============================================================
# 9. ATOMIC PRODUCTION REPLACEMENT
# ============================================================

def replace_production_data(cursor, connection):
    """
    Replace all six production tables in one transaction.
    All staging tables are already loaded and validated.
    """

    print("\nStarting production replacement transaction...")

    # Finish any transaction opened by staging validation.
    # With autocommit disabled, the first DELETE below starts the InnoDB
    # replacement transaction implicitly.
    connection.commit()
    connection.autocommit = False

    try:
        # Delete child rows first, then parent rows.
        delete_order = [
            "debt_observations",
            "debt_footnotes",
            "country_series_metadata",
            "counterpart_areas",
            "debt_indicators",
            "countries",
        ]

        for table in delete_order:
            cursor.execute(f"DELETE FROM `{table}`")
            print(f"Cleared production table: {table}")

        # Insert parent tables first.
        copy_statements = [
            (
                "countries",
                """
                INSERT INTO countries
                    (country_code, country_name, region, income_group)
                SELECT country_code, country_name, region, income_group
                FROM stg_countries
                """,
            ),
            (
                "counterpart_areas",
                """
                INSERT INTO counterpart_areas
                    (counterpart_area_code, counterpart_area_name)
                SELECT counterpart_area_code, counterpart_area_name
                FROM stg_counterpart_areas
                """,
            ),
            (
                "debt_indicators",
                """
                INSERT INTO debt_indicators (series_code, series_name)
                SELECT series_code, series_name
                FROM stg_debt_indicators
                """,
            ),
            (
                "country_series_metadata",
                """
                INSERT INTO country_series_metadata
                    (metadata_type, country_code, series_code, description)
                SELECT metadata_type, country_code, series_code, description
                FROM stg_country_series_metadata
                """,
            ),
            (
                "debt_footnotes",
                """
                INSERT INTO debt_footnotes
                    (footnote_type, country_code, series_code, time_code, description)
                SELECT footnote_type, country_code, series_code, time_code, description
                FROM stg_debt_footnotes
                """,
            ),
            (
                "debt_observations",
                """
                INSERT INTO debt_observations
                    (country_code, counterpart_area_code, series_code, year, value)
                SELECT country_code, counterpart_area_code, series_code, year, value
                FROM stg_debt_observations
                """,
            ),
        ]

        for table, statement in copy_statements:
            cursor.execute(statement)
            print(
                f"Replaced {table}: "
                f"{cursor.rowcount:,} rows inserted"
            )

        # Verify production counts before committing.
        pairs = [
            ("countries", "stg_countries"),
            ("counterpart_areas", "stg_counterpart_areas"),
            ("debt_indicators", "stg_debt_indicators"),
            ("country_series_metadata", "stg_country_series_metadata"),
            ("debt_footnotes", "stg_debt_footnotes"),
            ("debt_observations", "stg_debt_observations"),
        ]

        for production, staging in pairs:
            production_count = table_count(cursor, production)
            staging_count = table_count(cursor, staging)

            if production_count != staging_count:
                raise ValueError(
                    f"Count mismatch for {production}: "
                    f"production={production_count:,}, "
                    f"staging={staging_count:,}"
                )

            print(f"Verified {production}: {production_count:,} rows")

        connection.commit()
        print("\nProduction replacement committed successfully.")

    except Exception:
        connection.rollback()
        print(
            "\nPRODUCTION REPLACEMENT FAILED. "
            "The transaction was rolled back."
        )
        raise


# ============================================================
# 10. MAIN
# ============================================================

def main():
    parser = argparse.ArgumentParser(description='Safely refresh the international debt database.')
    parser.add_argument(
        '--stage-only',
        action='store_true',
        help='Load and validate staging tables without changing production tables.',
    )
    parser.add_argument(
        '--confirm-replace',
        action='store_true',
        help='After staging validation, replace all six production tables.',
    )
    args = parser.parse_args()

    connection = None
    cursor = None

    try:
        check_files()
        prepared = prepare_source_data()

        connection = create_connection()
        if connection is None:
            raise ConnectionError(
                "MySQL connection failed. Check db_connection.py and .env."
            )

        cursor = connection.cursor()
        print("\nConnected to MySQL.")

        create_staging_tables(cursor)
        connection.commit()

        load_dimension_staging(cursor, connection, prepared)
        expected_observations = load_observation_staging(
            cursor, connection
        )

        validate_staging(cursor, expected_observations)

        print("\nStaging is complete and validated.")
        print("Existing production tables have not yet been changed.")

        if args.stage_only:
            print("\nSTAGE-ONLY CHECK PASSED: production tables were not changed.")
            return

        if not args.confirm_replace:
            print(
                "\nSTAGING VALIDATION PASSED. Production tables were NOT changed."
                "\nTo authorize the full refresh, run:"
                "\npython .\\data_import.py --confirm-replace"
            )
            return

        replace_production_data(cursor, connection)

        print("\n" + "=" * 65)
        print("SAFE FULL REFRESH COMPLETED SUCCESSFULLY")
        print("=" * 65)

        for table in [
            "countries",
            "counterpart_areas",
            "debt_indicators",
            "country_series_metadata",
            "debt_footnotes",
            "debt_observations",
        ]:
            print(f"{table}: {table_count(cursor, table):,}")

    except Exception as error:
        if connection is not None:
            try:
                connection.rollback()
            except Exception:
                pass

        print("\nDATA IMPORT FAILED:")
        print(f"{type(error).__name__}: {error}")
        raise

    finally:
        if cursor is not None:
            try:
                cursor.close()
            except Exception:
                pass

        if connection is not None:
            try:
                # Temporary tables disappear when the session closes.
                connection.close()
            except Exception:
                pass

        print("\nMySQL connection closed.")


if __name__ == "__main__":
    main()
