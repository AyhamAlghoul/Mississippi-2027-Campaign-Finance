from pathlib import Path
from decimal import Decimal
import pandas as pd
import re

project_root = Path(__file__).resolve().parent.parent
input_folder= project_root / "data"/ "processed" / "native_tables"
output_folder= project_root/"data"/"processed"

def clean_amount(value):
    if pd.isna(value):
        return None
    value = str(value).strip()
    if re.fullmatch(r"\d+\s*[,.\s]+", value):
        digits = re.sub(r"\D","",value)
        return Decimal(digits)/Decimal(100)
    if re.fullmatch(r"\$?[\d,]+\.\d{2}", value):
        return Decimal(value.replace(",", "").replace("$", ""))
    raise ValueError(f"Unrecognized monetary value: {value}")

def clean_gipson(df,year):
    df= df.copy()
    if year==2024:
        df=df.rename(columns={"Source": "occupation_employer",
                              "OccupationorEmployer": "contributor_type"})
    else:
        df= df.rename(columns={"Source": "contributor_type",
                               "OccupationorEmployer": "occupation_employer"})
    df= df.rename(columns={"ReportingName": "donor_name",
                           "City": "city", "State": "state", "Zip": "zip_code",
                           "Date": "contribution_date", "Donation": "amount",
                           "YTD": "aggregate_ytd"})
    return df

def clean_fitch_white(df):

    df = df.copy()

    df.columns = [
        "contributor_type","first_name", "last_name",  "company",
        "street_address", "city","state", "zip_code", "occupation_employer",
        "contribution_date", "amount", "aggregate_ytd"]

    df = df.iloc[1:].copy()

    individual_names = (
        df["first_name"].fillna("") + " "+ df["last_name"].fillna("")).str.strip()

    df["donor_name"] = df["company"].fillna(individual_names)
    return df

def standardize_contributions(df, candidate, year):

    if candidate == "Andy Gipson":
        df = clean_gipson(df, year)
    else:
        df = clean_fitch_white(df)
    df["contribution_date"] = df["contribution_date"].str.strip()

    valid_dates = df["contribution_date"].str.fullmatch( r"\d{1,2}/\d{1,2}/\d{4}", na=False)

    df = df.loc[valid_dates].copy()

    df["candidate"] = candidate
    df["report_year"] = year

    df["amount"] = df["amount"].apply(clean_amount)

    df["aggregate_ytd"] = df["aggregate_ytd"].apply(clean_amount)

    df["contribution_date"] = pd.to_datetime(
        df["contribution_date"],
        format="%m/%d/%Y",
        errors="raise" )

    df["contributor_type"] = (
        df["contributor_type"]
        .str.replace(r"\s+", " ", regex=True)
        .str.strip() )
    df["contributor_type_raw"] = df["contributor_type"]

    df["contributor_type"] = df["contributor_type"].replace({
    "Indidivual": "Individual", "Corp": "Corporation","InKind": "In-Kind" })

    columns = [
        "candidate", "report_year", "contribution_date",
        "donor_name", "contributor_type", "contributor_type_raw", "city", "state",
        "zip_code", "occupation_employer", "amount", "aggregate_ytd"]

    return df[columns]

results = []

for csv_path in sorted(input_folder.glob("*.csv")):

    match = re.fullmatch(
        r"(.+) Annual (\d{4})_page_(\d+)_table_(\d+)",csv_path.stem)

    if match is None:
        raise ValueError(f"Unexpected filename: {csv_path.name}")
    candidate = match.group(1)
    year = int(match.group(2))
    page_number = int(match.group(3))
    table_number = int(match.group(4))

    df = pd.read_csv(csv_path, dtype=str)
    df = standardize_contributions(df, candidate, year)

    df["source_file"] = f"{candidate} Annual {year}.pdf"
    df["source_page"] = page_number
    df["source_table"] = table_number

    results.append(df)

    print(f"\n{candidate} {year}, Page {page_number}")
    print(f"Transactions: {len(df)}")
    print(f"Total amount: ${df['amount'].sum():,.2f}")

combined = pd.concat(results, ignore_index=True)
combined = combined.sort_values(
    ["candidate", "report_year", "source_page", "source_table"])

combined.to_csv(  output_folder / "native_contributions.csv", index=False)

print(f"\nTotal transactions: {len(combined)}")
print("\nTransactions by report:")
print( combined.groupby(["candidate", "report_year"])["amount"] .agg(["count", "sum"]))
