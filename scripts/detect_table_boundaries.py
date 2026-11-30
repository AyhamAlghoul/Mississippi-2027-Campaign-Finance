from pathlib import Path
import cv2
import numpy as np
import pandas as pd

project_root = Path(__file__).resolve().parent.parent
processed_folder = project_root / "data" / "processed"
input_folder = processed_folder / "table_diagnostics"
image_folder = processed_folder / "normalized_pages"
output_folder = processed_folder / "table_boundaries"

output_folder.mkdir(parents=True, exist_ok=True)

test_images = [
    "Lynn Fitch_2024_page_3",
    "Shad White_2024_page_3"]


def group_positions(positions, tolerance=8):

    if len(positions) == 0:
        return []

    groups = [[positions[0]]]

    for position in positions[1:]:

        if position - groups[-1][-1] <= tolerance:
            groups[-1].append(position)

        else:
            groups.append([position])

    return [
        int(np.mean(group))
        for group in groups]


def detect_boundaries(horizontal, vertical):

    height, width = horizontal.shape

    horizontal_projection = np.count_nonzero(
        horizontal, axis=1)

    vertical_projection = np.count_nonzero(
        vertical, axis=0)

    row_positions = np.where(
        horizontal_projection > width * 0.50)[0]

    column_positions = np.where(
        vertical_projection > height * 0.30)[0]

    row_positions = row_positions[
        (row_positions > height * 0.06) &
        (row_positions < height * 0.95)]

    row_boundaries = group_positions(row_positions)
    column_boundaries = group_positions(column_positions)

    return row_boundaries, column_boundaries


results = []

for stem in test_images:

    horizontal = cv2.imread(
        str(input_folder / f"{stem}_horizontal.png"),
        cv2.IMREAD_GRAYSCALE)

    vertical = cv2.imread(
        str(input_folder / f"{stem}_vertical.png"),
        cv2.IMREAD_GRAYSCALE)

    image = cv2.imread(
        str(image_folder / f"{stem}.png"))

    if horizontal is None or vertical is None or image is None:
        raise FileNotFoundError(stem)

    rows, columns = detect_boundaries(
        horizontal, vertical)

    print(f"\n{stem}")
    print(f"Row boundaries: {len(rows)}")
    print(f"Column boundaries: {len(columns)}")
    print(f"Detected rows: {max(0, len(rows) - 1)}")
    print(f"Detected columns: {max(0, len(columns) - 1)}")
    print(f"Row coordinates: {rows}")
    print(f"Column coordinates: {columns}")

    height, width = image.shape[:2]

    for i, y in enumerate(rows):

        cv2.line(
            image, (0, y), (width - 1, y),
            (0, 0, 255), 2)

        results.append({
            "image": stem,
            "boundary_type": "row",
            "boundary_number": i + 1,
            "pixel_coordinate": y,
            "relative_coordinate": y / height})

    for i, x in enumerate(columns):

        cv2.line(
            image, (x, 0), (x, height - 1),
            (255, 0, 0), 2)

        results.append({
            "image": stem,
            "boundary_type": "column",
            "boundary_number": i + 1,
            "pixel_coordinate": x,
            "relative_coordinate": x / width})

    cv2.imwrite(
        str(output_folder / f"{stem}_boundaries.png"),
        image)

pd.DataFrame(results).to_csv(
    output_folder / "boundary_coordinates.csv",
    index=False)

print("\nBoundary detection completed.")