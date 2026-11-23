from pathlib import Path
import fitz

project_root = Path(__file__).resolve().parent.parent
raw_folder = project_root / "data" / "raw"
output_folder = project_root / "data" / "processed" / "summary_images"
output_folder.mkdir(parents=True, exist_ok=True)

pdf_files = sorted(raw_folder.rglob("*.pdf"))

for pdf_path in pdf_files:
    candidate = pdf_path.parent.name
    year="2024" if "2024" in pdf_path.stem else "2025"
    output_path= output_folder / f"{candidate}_{year}.png"

    with fitz.open(pdf_path) as document:
        page = document[1]
        pixmap= page.get_pixmap(matrix=fitz.Matrix(2,2))
        pixmap.save(output_path)

print(f"Saved: {output_path.name}")