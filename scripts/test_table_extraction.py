from pathlib import Path
import fitz

project_root = Path(__file__).resolve().parent.parent
raw_folder = project_root / "data" / "raw"
output_folder = project_root / "data" / "processed" / "test_tables"
output_folder.mkdir(parents=True, exist_ok=True)

test_files = ["Andy Gipson Annual 2024.pdf",
    "Andy Gipson Annual 2025.pdf","Lynn Fitch Annual 2025.pdf",
    "Shad White Annual 2025.pdf"]

for pdf_path in sorted(raw_folder.rglob("*.pdf")):
    if pdf_path.name not in test_files:
        continue
    with fitz.open(pdf_path) as document:
        page = document[2]

        print(f"\nFile: {pdf_path.name}")

        tables = page.find_tables()

        print(f"Tables detected: {len(tables.tables)}")

        for i, table in enumerate(tables.tables):
            df = table.to_pandas()

            print(f"\nTable {i + 1}")
            print(f"Rows: {table.row_count}")
            print(f"Columns: {table.col_count}")
            print(df.head().to_string(index=False))

            output_path = (
                output_folder /
                f"{pdf_path.stem}_table_{i + 1}.csv"
        )

            df.to_csv(output_path, index=False)