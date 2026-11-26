from pathlib import Path
from decimal import Decimal
import pandas as pd
import re

project_root = Path(__file__).resolve().parent.parent
input_folder= project_root / "data"/ "processed" / "test_tables"
output_folder= project_root/"data"/"processed"

def clean_amount(value):
    if pd.isna(value):
        return None
    value = str(value).strip()
    if re.fullmatch(r"\d+\s*[,.\s]", value):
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