from pathlib import Path
import cv2
import numpy as np
import pandas as pd

project_root = Path(__file__).resolve().parent.parent
processed_folder = project_root / "data" / "processed"
input_folder = processed_folder / "table_diagnostics_batch"
image_folder = processed_folder / "normalized_pages"
output_folder = processed_folder / "table_boundaries_batch"

output_folder.mkdir(parents=True, exist_ok=True)

inventory = pd.read_csv(
    input_folder / "gridline_inventory.csv"
)

successful_pages = inventory.loc[
    inventory["status"] == "processed"
]

test_images = [
    Path(filename).stem
    for filename in successful_pages["image_file"]
]

print(f"Pages selected: {len(test_images)}")

expected_columns = {"Lynn Fitch": 13, "Shad White": 12}
manual_boundaries = {
    "Lynn Fitch_2024_page_18": {
        "rows": [
            108, 132, 156, 181, 206, 231,
            255, 278, 302, 326, 350, 375,
            399, 423, 448, 472, 496, 520
        ],
        "columns": [
            99, 246, 388, 520, 604, 689,
            773, 946, 1076, 1160, 1241, 1318
        ],
        "expected_columns": 11
    },

    "Shad White_2024_page_21": {
        "rows": [
            89, 125, 140, 170, 185, 200,
            215, 230, 259, 274, 289, 333,
            348, 362, 380, 398
        ],
        "columns": [
            58, 131, 207, 304, 486, 672,
            764, 802, 847, 1109, 1175,
            1262, 1352
        ],
        "expected_columns": 12
    }
}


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
boundary_inventory =[]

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

        boundary_inventory.append({
        "image": stem,
        "status": "read_failed"
        })

        print(f"Unable to read: {stem}")
        continue

    rows, columns = detect_boundaries(
        horizontal, vertical)
    boundary_method = "automatic"

    if stem in manual_boundaries:

        override = manual_boundaries[stem]

        height, width = image.shape[:2]

        rows = [
        round(y * height / 1087)
        for y in override["rows"]
        ]

        columns = [
        round(x * width / 1408)
        for x in override["columns"]
        ]

        boundary_method = "manual"    
    candidate = stem.split("_")[0]

    detected_rows = max(0, len(rows) - 1)
    detected_columns = max(0, len(columns) - 1)

    if stem in manual_boundaries:

        expected = manual_boundaries[stem]["expected_columns"]

    else:

        expected = expected_columns[candidate]

    if detected_rows == 0:

        status = "no_rows_detected"

    elif detected_columns != expected:

        status = "column_count_mismatch"

    else:

        status = "passed_structure_check"

    boundary_inventory.append({
    "image": stem,
    "candidate": candidate,
    "row_boundaries": len(rows),
    "column_boundaries": len(columns),
    "detected_rows": detected_rows,
    "detected_columns": detected_columns,
    "expected_columns": expected,
    "boundary_method": boundary_method,
    "status": status})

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

inventory_df = pd.DataFrame(boundary_inventory)

inventory_df.to_csv(
    output_folder / "boundary_inventory.csv",
    index=False
)

print("\nBoundary detection summary:")
print(inventory_df["status"].value_counts())

print("\nPages requiring review:")

print(
    inventory_df.loc[
        inventory_df["status"] != "passed_structure_check"
    ].to_string(index=False)
)

print("\nTotal pages:", len(inventory_df))