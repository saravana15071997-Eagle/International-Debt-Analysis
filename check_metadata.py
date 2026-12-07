
import pandas as pd

file_path = "data/raw/Country-Series - Metadata.csv"

df = pd.read_csv(file_path, encoding="cp1252")

print("File shape:", df.shape)
print("\nColumn names:")
print(df.columns.tolist())

print("\nCountry Code length:")
df["Country Code"] = df["Country Code"].astype(str)

df["Code Length"] = df["Country Code"].str.len()

print(
    df[df["Code Length"] > 10][
        ["Country Code", "Series Code", "Description", "Code Length"]
    ].head(20).to_string(index=False)
)

print("\nMaximum country code length:")
print(df["Code Length"].max())
