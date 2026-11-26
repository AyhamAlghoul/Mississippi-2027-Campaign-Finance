from pathlib import Path
import fitz
import pandas as pd

project_root = Path(__file__).resolve().parent.parent
raw_folder = project_root / "data" / "raw"
output_folder = project_root / "data" / "processed"
pdf_files = sorted(raw_folder.rglob("*.pdf"))

results = []

for pdf_path in pdf_files:
    with fitz.open(pdf_path) as document:
        for page_number in range(len(document)):
            page = document[page_number]
            text = page.get_text("text")

            results.append({
                "candidate": pdf_path.parent.name,
                "source_file": pdf_path.name,
                "page_number": page_number + 1,
                "character_count": len(text.strip()),
                "text_preview": text[:300]
 })

df = pd.DataFrame(results)
df.to_csv(output_folder / "page_inventory.csv", index=False)

print(df.to_string(index=False))
print("\nTotal pages inspected:", len(df))