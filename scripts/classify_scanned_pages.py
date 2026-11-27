from pathlib import Path
from PIL import Image, ImageOps
import pytesseract
import pandas as pd
import re

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe")

project_root = Path(__file__).resolve().parent.parent
processed_folder = project_root / "data" / "processed"
input_folder = processed_folder / "normalized_pages"


def classify_page(image):

    width, height = image.size
    header = image.crop((0, 0, width, int(height * 0.20)))

    header = ImageOps.grayscale(header)
    header = ImageOps.autocontrast(header)

    text = pytesseract.image_to_string(header, config="--psm 6")

    cleaned_text = re.sub(
        r"\s+", " ", text.lower()).strip()

    contribution_match = any(
        phrase in cleaned_text
        for phrase in [
            "itemized receipts",
            "itemized contributions"])

    expenditure_match = any(
        phrase in cleaned_text
        for phrase in [
            "itemized disbursements",
            "itemized expenditures",
            "date of disbursement" ])

    if contribution_match and expenditure_match:
        page_type = "ambiguous"

    elif contribution_match:
        page_type = "contributions"

    elif expenditure_match:
        page_type = "disbursements"

    else:
        page_type = "unclassified"

    return page_type, text

manual_classifications = {
    "Philip Gunn_2024_page_4.png": "disbursements",
    "Philip Gunn_2025_page_4.png": "disbursements",
    "Philip Gunn_2025_page_5.png": "contributions",
    "Shad White_2024_page_17.png": "contributions",
    "Shad White_2024_page_23.png": "disbursements"}

inventory = []

for image_path in sorted(input_folder.glob("*.png")):

    with Image.open(image_path) as image:

        try:
            page_type, text = classify_page(image)

        except pytesseract.TesseractError:
            page_type = "ocr_failed"
            text = ""
        automatic_classification = page_type

        if image_path.name in manual_classifications:
            page_type = manual_classifications[image_path.name]
            classification_method = "manual"
        else:
            classification_method = "automatic"
        inventory.append({
            "image_file": image_path.name,
            "page_type": page_type,
            "automatic_classification": automatic_classification,
            "classification_method": classification_method,
            "header_text": text
        })

        print(f"{image_path.name}: {page_type}")

inventory_df = pd.DataFrame(inventory)

inventory_df.to_csv(
    processed_folder / "scanned_classification.csv",
    index=False
)

print("\nClassification summary:")
print(inventory_df["page_type"].value_counts())

print("\nPages requiring review:")

print(
    inventory_df.loc[
        inventory_df["page_type"].isin(
            ["unclassified", "ocr_failed", "ambiguous"]
        ),
        ["image_file", "page_type"]
    ].to_string(index=False)
)

print(f"\nTotal pages classified: {len(inventory_df)}")