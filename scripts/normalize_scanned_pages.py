from pathlib import Path
from PIL import Image
import pytesseract
import pandas as pd
import re

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe")

project_root = Path(__file__).resolve().parent.parent
processed_folder = project_root / "data" / "processed"
input_folder = processed_folder / "scanned_pages"
output_folder = processed_folder / "normalized_pages"

output_folder.mkdir(parents=True, exist_ok=True)

def normalize_orientation(image):

    osd = pytesseract.image_to_osd(image)
    rotation = int(re.search(r"Rotate:\s*(\d+)", osd).group(1))
    confidence = float(
        re.search(r"Orientation confidence:\s*([\d.]+)", osd).group(1))
    corrected = image.rotate( -rotation, expand=True)

    return corrected, rotation, confidence

manual_rotations = {
    "Lynn Fitch_2024_page_10.png": 90,
    "Lynn Fitch_2024_page_13.png": 90,
    "Lynn Fitch_2024_page_16.png": 90,
    "Lynn Fitch_2024_page_17.png": 90}

inventory = []

for image_path in sorted(input_folder.glob("*.png")):
    with Image.open(image_path) as image:
        try:
           print(f"Checking: {image_path.name}")
           if image_path.name in manual_rotations:
                print(f"Applying manual rotation: {image_path.name}")
                rotation = manual_rotations[image_path.name]
                corrected = image.rotate(-rotation, expand=True)
                confidence = None
                status = "manual_rotation"

           else:
                 corrected, rotation, confidence = normalize_orientation(image)

                 status = ("normalized"
                            if confidence >= 15
                            else "review_required")

        except (pytesseract.TesseractError, AttributeError, ValueError):
            corrected= image.copy()
            rotation = None
            confidence = None
            status = "orientation_detection_failed"
        corrected.save(output_folder/image_path.name)
        inventory.append({
             "image_file": image_path.name,
             "rotation": rotation,
             "orientation_confidence": confidence,
             "status": status,
             "original_width": image.width,
             "original_height": image.height,
             "corrected_width": corrected.width,
             "corrected_height": corrected.height})

        print(
            f"{image_path.name}: "  f"rotation={rotation}, "
            f"confidence={confidence}, "  f"status={status}")

inventory_df = pd.DataFrame(inventory)

inventory_df.to_csv(
    processed_folder / "orientation_inventory.csv", index=False)

print("\nRotation summary:")
print(inventory_df["rotation"].value_counts(dropna=False))

print("\nStatus summary:")
print(inventory_df["status"].value_counts())