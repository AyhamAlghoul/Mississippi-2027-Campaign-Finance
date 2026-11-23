from pathlib import Path
import fitz

project_root=Path(__file__).resolve().parent.parent
raw_folder=project_root / "data"/ "raw"

pdf_files=sorted(raw_folder.rglob("*.pdf"))
print(f"Found {len(pdf_files)} PDF files.\n")

for pdf_path in pdf_files:
    candidate=pdf_path.parent.name
    print(f"Candidate: {candidate}")
    print(f"File: {pdf_path.name}")

    try:
        with fitz.open(pdf_path) as document:
            print(f"Number of pages: {len(document)}")

            if len(document)<2:
                print("No second page available.")
                continue
            page=document[1]
            text= page.get_text("text")

            if text.strip():
                print(text[:1200])
            else:
                print("Scanned PDF: no extractable text found.")
    except Exception as error:
        print(f"Error: [{error}]")
    print("-"*50)