
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
RAW_DATA = BASE_DIR / "data" / "raw"

files = [
    "Country-Series - Metadata.csv",
    "IDS_FootNoteMetaData.csv"
]

for filename in files:

    print("\n" + "=" * 70)
    print("FILE:", filename)
    print("=" * 70)

    file_path = RAW_DATA / filename

    try:
        df = pd.read_csv(file_path, encoding="utf-8-sig", dtype=str)
    except UnicodeDecodeError:
        df = pd.read_csv(file_path, encoding="cp1252", dtype=str)

    df["Series Code"] = df["Series Code"].fillna("").str.strip()

    df["Code Length"] = df["Series Code"].str.len()

    print("Total rows:", len(df))
    print("Maximum Series Code length:", df["Code Length"].max())

    print("\nSeries codes longer than 100 characters:")

    long_codes = df[df["Code Length"] > 100]

    if long_codes.empty:
        print("No codes longer than 100 characters.")
    else:
        print(
            long_codes[
                ["Country Code", "Series Code", "Code Length"]
            ].to_string(index=False)
        )

    print("\nLongest 15 Series Codes:")

    print(
        df.nlargest(15, "Code Length")[
            ["Country Code", "Series Code", "Code Length"]
        ].to_string(index=False)
    )
