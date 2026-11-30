from pathlib import Path
import cv2
import numpy as np
import pandas as pd
import pytesseract

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

project_root = Path(__file__).resolve().parent.parent
processed_folder = project_root / "data" / "processed"

image_folder = processed_folder / "normalized_pages"
boundary_folder = processed_folder / "table_boundaries"
input_folder = processed_folder / "grid_transactions_v2"
output_folder = processed_folder / "grid_transactions_v3"

output_folder.mkdir(parents=True, exist_ok=True)

boundaries = pd.read_csv(
    boundary_folder / "boundary_coordinates.csv"
)

test_pages = [
    "Lynn Fitch_2024_page_3",
    "Shad White_2024_page_3"
]

financial_fields = [
    "contribution_date",
    "amount",
    "aggregate_ytd"
]


def get_boundaries(stem, boundary_type):

    selected = boundaries.loc[
        (boundaries["image"] == stem) &
        (boundaries["boundary_type"] == boundary_type)
    ]

    return sorted(
        selected["pixel_coordinate"].astype(int).tolist()
    )


def extract_cell(image, rows, columns,
                 row_index, column_index):

    padding = 3

    y1 = rows[row_index] + padding
    y2 = rows[row_index + 1] - padding

    x1 = columns[column_index] + padding
    x2 = columns[column_index + 1] - padding

    cell = image[y1:y2, x1:x2]

    if cell.size == 0:
        raise ValueError("Empty cell crop")

    return cell


def recognize_cell(cell, field):

    gray = cv2.cvtColor(
        cell, cv2.COLOR_BGR2GRAY
    )

    dark_ratio = np.mean(gray < 60)

    if dark_ratio > 0.70:
        return "", "blacked_out"

    enlarged = cv2.resize(
        gray,
        None,
        fx=3,
        fy=3,
        interpolation=cv2.INTER_CUBIC
    )

    enhanced = cv2.copyMakeBorder(
        enlarged,
        15, 15, 15, 15,
        cv2.BORDER_CONSTANT,
        value=255
    )

    if field == "contribution_date":

        whitelist = "0123456789/"

    else:

        whitelist = "0123456789.,$-()"

    config = (
        "--psm 7 "
        f"-c tessedit_char_whitelist={whitelist}"
    )

    text = pytesseract.image_to_string(
        enhanced,
        config=config
    ).strip()

    if not text:
        return "", "no_text_detected"

    return text, "recognized"


audit = []

for stem in test_pages:

    image = cv2.imread(
        str(image_folder / f"{stem}.png")
    )

    if image is None:
        raise FileNotFoundError(stem)

    df = pd.read_csv(
        input_folder / f"{stem}_raw.csv",
        dtype=str,
        keep_default_na=False
    )

    rows = get_boundaries(stem, "row")
    columns = get_boundaries(stem, "column")

    if len(df) != len(rows) - 1:
        raise ValueError(
            f"Row count mismatch: {stem}"
        )

    for field in financial_fields:

        column_index = df.columns.get_loc(field)

        df[f"{field}_refined"] = ""
        df[f"{field}_ocr_status"] = ""

        for index in df.index:

            if df.at[index, "row_type"] == "header":
                continue

            row_index = int(
                df.at[index, "source_row"]
            ) - 1

            cell = extract_cell(
                image,
                rows,
                columns,
                row_index,
                column_index
            )

            original_value = df.at[index, field]

            refined_value, status = recognize_cell(
                cell, field
            )

            df.at[
                index, f"{field}_refined"
            ] = refined_value

            df.at[
                index, f"{field}_ocr_status"
            ] = status

            audit.append({
                "source_image": f"{stem}.png",
                "source_row": row_index + 1,
                "field": field,
                "original_value": original_value,
                "refined_value": refined_value,
                "changed": original_value != refined_value,
                "status": status
            })

    df.to_csv(
        output_folder / f"{stem}_refined.csv",
        index=False
    )

    print(f"Completed: {stem}")

audit_df = pd.DataFrame(audit)

audit_df.to_csv(
    output_folder / "financial_ocr_audit.csv",
    index=False
)

print("\nOCR status summary:")
print(audit_df["status"].value_counts())

print("\nTotal cells processed:", len(audit_df))
print("Changed values:", audit_df["changed"].sum())

print("\nFinancial cell refinement completed.")