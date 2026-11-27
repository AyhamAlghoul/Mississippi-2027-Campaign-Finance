from pathlib import Path
from decimal import Decimal
import pandas as pd

project_root = Path(__file__).resolve().parent.parent
processed_folder = project_root / "data" / "processed"

contributions = pd.read_csv( processed_folder / "native_contributions.csv",dtype=str)

filings = pd.read_csv( processed_folder / "filings.csv", dtype=str)

contributions["amount"] = contributions["amount"].apply(Decimal)
filings["itemized_contributions"] = ( filings["itemized_contributions"].apply(Decimal))

extracted_totals = (
    contributions
    .groupby(["candidate", "report_year"])["amount"]
    .agg(["count", "sum"])
    .reset_index())

extracted_totals = extracted_totals.rename(columns={
    "count": "transaction_count", "sum": "extracted_contributions"})

filings = filings.rename(columns={
    "year": "report_year","itemized_contributions": "reported_contributions"})

reconciliation = filings[["candidate", "report_year", "reported_contributions"]
].merge( extracted_totals,on=["candidate", "report_year"], how="left",
    validate="one_to_one")

reconciliation["difference"] = (
    reconciliation["extracted_contributions"] - reconciliation["reported_contributions"])

reconciliation["status"] = "discrepancy"

reconciliation.loc[ reconciliation["difference"] == 0, "status"] = "reconciled"

reconciliation.loc[
    reconciliation["extracted_contributions"].isna(), "status"] = "not_extracted"

reconciliation.to_csv(processed_folder / "contribution_reconciliation.csv",
    index=False)

print(reconciliation.to_string(index=False))
print("\nReconciliation summary:")
print(reconciliation["status"].value_counts())