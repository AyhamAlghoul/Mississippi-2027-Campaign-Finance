from pathlib import Path
from PIL import Image, ImageOps
from decimal import Decimal
import pytesseract
import re

project_root = Path(__file__).resolve().parent.parent

image_path = (
    project_root/ "data"/ "processed" / "summary_images" / "Shad White_2024.png")

crop_folder = ( project_root / "data" / "processed" / "cell_images")

crop_folder.mkdir(parents=True, exist_ok=True)

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe")

regions = {
    "beginning_cash": (1680, 420, 2000, 480),
    "itemized_contributions": (975, 580, 1290, 640),
    "nonitemized_contributions": (1320, 580, 1630, 640),
    "total_contributions": (1680, 575, 2000, 635),
    "itemized_disbursements": (975, 680, 1290, 735),
    "nonitemized_disbursements": (1320, 680, 1630, 735),
    "total_disbursements": (1680, 675, 2000, 730),
    "ending_cash": (1680, 770, 2000, 830)}

summary = {}

with Image.open(image_path) as image:
    for field, coordinates in regions.items():
        cell = image.crop(coordinates)
        cell = ImageOps.grayscale(cell)
        cell = ImageOps.autocontrast(cell)
        cell.save(crop_folder / f"{field}.png")

        text = pytesseract.image_to_string(
            cell, config="--psm 7 -c tessedit_char_whitelist=0123456789.,$")

        text = text.strip()

        print(f"{field}: {text}")

        amounts = re.findall( r"[\d,]+\.\d{2}", text)

        if len(amounts) == 1:
            summary[field] = Decimal(
                amounts[0].replace(",", ""))

print("\nExtracted summary:")
print(summary)
print("\nFields extracted:", len(summary), "/ 8")