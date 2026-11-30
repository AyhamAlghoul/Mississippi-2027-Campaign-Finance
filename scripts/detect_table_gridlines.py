from pathlib import Path
import cv2
import numpy as np

project_root = Path(__file__).resolve().parent.parent
processed_folder = project_root / "data" / "processed"
input_folder = processed_folder / "normalized_pages"
output_folder = processed_folder / "table_diagnostics"

output_folder.mkdir(parents=True, exist_ok=True)

test_images = [
    "Lynn Fitch_2024_page_3.png",  "Shad White_2024_page_3.png",
    "Philip Gunn_2024_page_5.png", "Philip Gunn_2025_page_5.png"]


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

    print(f"Processed: {filename}")
    print(f"Horizontal pixels: {np.count_nonzero(horizontal)}")
    print(f"Vertical pixels: {np.count_nonzero(vertical)}")
    print()

print("Table diagnostics completed.")