"""Read-only full comparison of the processed CSV against MySQL observations.
Run from the project root: python audit_full_source_vs_mysql.py
The only database object created is a session-local TEMPORARY TABLE.
"""
from pathlib import Path
import sys
import pandas as pd
from db_connection import create_connection

BASE_DIR = Path(__file__).resolve().parent
SOURCE_FILE = BASE_DIR / "data" / "processed" / "international_debt_cleaned.csv"
CHUNK_SIZE = 500
BATCH_SIZE = 5000


def main():
    if not SOURCE_FILE.exists():
        raise FileNotFoundError(f"Processed CSV not found: {SOURCE_FILE}")

    header = pd.read_csv(SOURCE_FILE, encoding="cp1252", nrows=0)
    id_cols = [
        "Country Code", "Counterpart-Area Code", "Series Code"
    ]
    year_cols = sorted([c for c in header.columns if str(c).isdigit()], key=int)
    if not year_cols:
        raise ValueError("No year columns found in processed CSV.")

    conn = create_connection()
    if conn is None:
        raise ConnectionError("Could not connect to MySQL. Check db_connection.py.")
    cur = conn.cursor()

    try:
        print("Creating session-local temporary comparison table...")
        cur.execute("""
            CREATE TEMPORARY TABLE source_audit (
                country_code VARCHAR(10) NOT NULL,
                counterpart_area_code VARCHAR(10) NOT NULL,
                series_code VARCHAR(100) NOT NULL,
                year SMALLINT NOT NULL,
                value DECIMAL(30,6) NULL,
                PRIMARY KEY (country_code, counterpart_area_code, series_code, year)
            ) ENGINE=InnoDB
        """)

        insert_sql = """
            INSERT INTO source_audit
            (country_code, counterpart_area_code, series_code, year, value)
            VALUES (%s, %s, %s, %s, %s)
        """
        total = 0
        pending = []
        print("Reading processed CSV and loading temporary comparison rows...")

        for chunk in pd.read_csv(
            SOURCE_FILE, encoding="cp1252", dtype={c: "string" for c in id_cols},
            chunksize=CHUNK_SIZE, low_memory=False
        ):
            long_df = chunk.melt(
                id_vars=id_cols, value_vars=year_cols,
                var_name="year", value_name="value"
            )
            for col in id_cols:
                long_df[col] = long_df[col].astype("string").str.strip()
            long_df["year"] = pd.to_numeric(long_df["year"], errors="raise").astype(int)
            long_df["value"] = pd.to_numeric(long_df["value"], errors="coerce")
            long_df = long_df.dropna(subset=id_cols + ["year"])

            for row in long_df.itertuples(index=False, name=None):
                country, counterpart, series, year, value = row
                pending.append((
                    str(country), str(counterpart), str(series), int(year),
                    None if pd.isna(value) else float(value)
                ))
                if len(pending) >= BATCH_SIZE:
                    cur.executemany(insert_sql, pending)
                    total += len(pending)
                    pending.clear()
            if total and total % 100000 == 0:
                print(f"Loaded approximately {total:,} rows...")

        if pending:
            cur.executemany(insert_sql, pending)
            total += len(pending)
            pending.clear()

        conn.commit()
        print(f"Source rows staged: {total:,}")

        checks = [
            ("Source rows", "SELECT COUNT(*) FROM source_audit"),
            ("Database observation rows", "SELECT COUNT(*) FROM debt_observations"),
            ("Source rows missing in database", """
                SELECT COUNT(*) FROM source_audit s
                LEFT JOIN debt_observations d
                  ON d.country_code=s.country_code
                 AND d.counterpart_area_code=s.counterpart_area_code
                 AND d.series_code=s.series_code AND d.year=s.year
                WHERE d.observation_id IS NULL
            """),
            ("Database rows missing in source", """
                SELECT COUNT(*) FROM debt_observations d
                LEFT JOIN source_audit s
                  ON s.country_code=d.country_code
                 AND s.counterpart_area_code=d.counterpart_area_code
                 AND s.series_code=d.series_code AND s.year=d.year
                WHERE s.country_code IS NULL
            """),
            ("Value mismatches (including NULL differences)", """
                SELECT COUNT(*) FROM source_audit s
                JOIN debt_observations d
                  ON d.country_code=s.country_code
                 AND d.counterpart_area_code=s.counterpart_area_code
                 AND d.series_code=s.series_code AND d.year=s.year
                WHERE NOT (s.value <=> d.value)
            """),
        ]
        print("\nFULL SOURCE-TO-MYSQL AUDIT")
        print("=" * 58)
        results = {}
        for label, sql in checks:
            cur.execute(sql)
            value = cur.fetchone()[0]
            results[label] = value
            print(f"{label}: {value:,}")

        if (results["Source rows"] == results["Database observation rows"]
            and results["Source rows missing in database"] == 0
            and results["Database rows missing in source"] == 0
            and results["Value mismatches (including NULL differences)"] == 0):
            print("\nRESULT: PASS — all source keys and values match MySQL.")
        else:
            print("\nRESULT: REVIEW REQUIRED — differences were found.")

    finally:
        cur.close()
        conn.close()
        print("\nMySQL connection closed. Temporary table is automatically removed.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\nAUDIT FAILED: {exc}")
        sys.exit(1)
