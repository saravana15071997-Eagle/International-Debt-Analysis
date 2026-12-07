
import pandas as pd

# Load cleaned debt dataset
df = pd.read_csv("data/processed/international_debt_cleaned.csv")

# Load country metadata
meta = pd.read_csv(
    "data/raw/IDS_CountryMetaData.csv",
    encoding="cp1252"
)

print("COUNTRY METADATA COLUMNS")
print(meta.columns.tolist())

print("\nRECORDS CONTAINING INDIA")
india = df[
    df["Country Name"].astype(str).str.contains(
        "India", case=False, na=False
    )
]

print(india[["Country Name", "Country Code"]].drop_duplicates())

print("\nCOUNTRY METADATA FOR INDIA")
print(
    meta[
        meta.astype(str).apply(
            lambda col: col.str.contains(
                "India", case=False, na=False
            )
        ).any(axis=1)
    ].to_string(index=False)
)

print("\nREGION VALUES IN METADATA")
if "Region" in meta.columns:
    print(meta["Region"].value_counts(dropna=False))
