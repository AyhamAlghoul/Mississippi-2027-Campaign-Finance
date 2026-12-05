from pathlib import Path
import cv2
import numpy as np
import pandas as pd

project_root = Path(__file__).resolve().parent.parent
processed_folder = project_root / "data" / "processed"
input_folder = processed_folder / "normalized_pages"
output_folder = processed_folder / "table_diagnostics_batch"

output_folder.mkdir(parents=True, exist_ok=True)

classification = pd.read_csv(
    processed_folder / "scanned_classification.csv"
)

selected_pages = classification.loc[
    (classification["page_type"] == "contributions") &
    (
        classification["image_file"].str.startswith(
            ("Lynn Fitch_", "Shad White_")
        )
    )
]

test_images = selected_pages["image_file"].tolist()

print(f"Contribution pages selected: {len(test_images)}")


def detect_gridlines(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    binary = cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_MEAN_C,
        cv2.THRESH_BINARY_INV,
        31,15)

    height, width = binary.shape

    horizontal_kernel = cv2.getStructuringElement(
        cv2.MORPH_RECT,(max(1, width // 30), 1))
    vertical_kernel = cv2.getStructuringElement(
        cv2.MORPH_RECT, (1, max(1, height // 30)))

    horizontal_lines = cv2.morphologyEx(
        binary, cv2.MORPH_OPEN, horizontal_kernel)

    vertical_lines = cv2.morphologyEx(
        binary, cv2.MORPH_OPEN, vertical_kernel)

    grid = cv2.bitwise_or(
        horizontal_lines,vertical_lines)
    return horizontal_lines, vertical_lines, grid

inventory= []
for filename in test_images:

    image_path = input_folder / filename
    image = cv2.imread(str(image_path))

    if image is None:
        print(f"Unable to read: {filename}")
        continue

    horizontal, vertical, grid = detect_gridlines(image)

    overlay = image.copy()

    overlay[horizontal > 0] = (0, 0, 255)
    overlay[vertical > 0] = (255, 0, 0)

    intersections = cv2.bitwise_and(horizontal,vertical)

    overlay[intersections > 0] = (0, 255, 0)

    stem = image_path.stem

    cv2.imwrite(str(output_folder / f"{stem}_horizontal.png"), horizontal)

    cv2.imwrite(str(output_folder / f"{stem}_vertical.png"),vertical)

    cv2.imwrite(str(output_folder / f"{stem}_grid.png"),grid)

    cv2.imwrite(str(output_folder / f"{stem}_overlay.png"),overlay)

    inventory.append({
    "image_file": filename,
    "status": "processed",
    "image_width": image.shape[1],
    "image_height": image.shape[0],
    "horizontal_pixels": np.count_nonzero(horizontal),
    "vertical_pixels": np.count_nonzero(vertical)})
    
    print(f"Processed: {filename}")
    print(f"Horizontal pixels: {np.count_nonzero(horizontal)}")
    print(f"Vertical pixels: {np.count_nonzero(vertical)}")
    print()

print("Table diagnostics completed.")

inventory_df = pd.DataFrame(inventory)

inventory_df.to_csv(
    output_folder / "gridline_inventory.csv",
    index=False
)

print("\nProcessing summary:")
print(inventory_df["status"].value_counts())

print(f"\nTotal selected pages: {len(test_images)}")
print(f"Total inventoried pages: {len(inventory_df)}")