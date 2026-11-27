from pathlib import Path
import fitz
import pandas as pd

project_root = Path(__file__).resolve().parent.parent

raw_folder = project_root / "data" / "raw"
processed_folder = project_root / "data" / "processed"
output_folder = processed_folder / "scanned_pages"

output_folder.mkdir(parents=True, exist_ok=True)

reconciliation = pd.read_csv(processed_folder / "contribution_reconciliation.csv")

pending = reconciliation.loc[reconciliation["status"] == "not_extracted"]

pending_reports = set( zip(pending["candidate"], pending["report_year"]))

inventory = []

for pdf_path in sorted(raw_folder.rglob("*.pdf")):
    candidate = pdf_path.parent.name
    year = int(pdf_path.stem[-4:])

    if (candidate, year) not in pending_reports:
        continue
    with fitz.open(pdf_path) as document:
        for page_number in range(3, len(document) + 1):
            page = document[page_number - 1]
            pixmap = page.get_pixmap(matrix=fitz.Matrix(4, 4))

            filename = ( f"{candidate}_{year}_page_{page_number}.png")
            pixmap.save(output_folder / filename)
    
            inventory.append({
                "candidate": candidate, "report_year": year,"source_file": pdf_path.name,
                "source_page": page_number,"image_file": filename,
                "width": pixmap.width, "height": pixmap.height})
            print(f"Rendered: {filename}")

inventory_df = pd.DataFrame(inventory)

inventory_df.to_csv(
    processed_folder / "scanned_page_inventory.csv",
    index=False)

print(f"\nTotal pages rendered: {len(inventory_df)}")