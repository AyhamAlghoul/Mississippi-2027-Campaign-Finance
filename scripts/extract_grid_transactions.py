from pathlib import Path
import cv2
import numpy as np
import pandas as pd
import pytesseract
from pytesseract import Output
from bisect import bisect_right

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

project_root = Path(__file__).resolve().parent.parent
processed_folder = project_root / "data" / "processed"
image_folder = processed_folder / "normalized_pages"
boundary_folder = processed_folder / "table_boundaries_batch"
output_folder = processed_folder / "grid_transactions_batch"

output_folder.mkdir(parents=True, exist_ok=True)

boundaries = pd.read_csv(
    boundary_folder / "boundary_coordinates.csv"
)

fitch_columns = [
    "contributor_type",
    "first_name",
    "last_name",
    "company",
    "street_address",
    "city",
    "state",
    "zip_code",
    "occupation",
    "employer",
    "contribution_date",
    "amount",
    "aggregate_ytd"
]

white_columns = [
    "contributor_type",
    "first_name",
    "last_name",
    "company",
    "street_address",
    "city",
    "state",
    "zip_code",
    "occupation_employer",
    "contribution_date",
    "amount",
    "aggregate_ytd"
]
exceptional_columns = [
    "contributor_type",
    "donor_name",
    "street_address",
    "city",
    "state",
    "zip_code",
    "occupation_employer",
    "contribution_date",
    "amount",
    "aggregate_ytd",
    "receipt_type"
]

inventory = pd.read_csv(
    boundary_folder / "boundary_inventory.csv"
)

test_pages = {}

for row in inventory.itertuples(index=False):

    if row.status != "passed_structure_check":
        raise ValueError(
            f"Unresolved boundaries: {row.image}"
        )

    if row.image == "Lynn Fitch_2024_page_18":

        test_pages[row.image] = exceptional_columns

    elif row.candidate == "Lynn Fitch":

        test_pages[row.image] = fitch_columns

    elif row.candidate == "Shad White":

        test_pages[row.image] = white_columns

    else:

        raise ValueError(
            f"Unknown layout: {row.image}"
        )

print(f"Pages selected: {len(test_pages)}")


def get_boundaries(stem, boundary_type):

    selected = boundaries.loc[
        (boundaries["image"] == stem) &
        (boundaries["boundary_type"] == boundary_type)
    ]

    return sorted(
        selected["pixel_coordinate"].astype(int).tolist()
    )

def order_cell_words(cell, tolerance=10):

    if not cell:
        return ""

    cell = sorted(cell, key=lambda item: item[0])

    lines = [[cell[0]]]

    for word in cell[1:]:

        reference_y = np.mean(
            [item[0] for item in lines[-1]]
        )

        if abs(word[0] - reference_y) <= tolerance:
            lines[-1].append(word)

        else:
            lines.append([word])

    ordered_words = []

    for line in lines:

        line.sort(key=lambda item: item[1])

        ordered_words.extend(
            item[2] for item in line
        )

    return " ".join(ordered_words)
def extract_transactions(image, rows, columns):

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    cleaned = gray.copy()

    for y in rows:
        cleaned[max(0, y - 3):y + 4, :] = 255

    for x in columns:
        cleaned[:, max(0, x - 3):x + 4] = 255

    words = pytesseract.image_to_data(
        cleaned,
        config="--psm 11",
        output_type=Output.DATAFRAME
    )

    words = words.dropna(subset=["text"]).copy()
    words["text"] = words["text"].astype(str)
    words = words.loc[words["text"].str.strip() != ""]

    cells = [
        [[] for _ in range(len(columns) - 1)]
        for _ in range(len(rows) - 1)
    ]

    for word in words.itertuples(index=False):

        x = word.left + word.width / 2
        y = word.top + word.height / 2

        row_index = bisect_right(rows, y) - 1
        column_index = bisect_right(columns, x) - 1

        if (
            0 <= row_index < len(rows) - 1
            and 0 <= column_index < len(columns) - 1
        ):

            cells[row_index][column_index].append(
                (word.top, word.left, word.text)
            )

    records = []

    for row in cells:

        record = []

        for cell in row:

            text = order_cell_words(cell)

            record.append(text)

        records.append(record)

    return records, cleaned, words


for stem, field_names in test_pages.items():

    image = cv2.imread(
        str(image_folder / f"{stem}.png")
    )

    if image is None:
        raise FileNotFoundError(stem)

    rows = get_boundaries(stem, "row")
    columns = get_boundaries(stem, "column")

    if len(columns) - 1 != len(field_names):
        raise ValueError(
            f"Unexpected column count: {stem}"
        )

    records, cleaned, words = extract_transactions(
        image, rows, columns
    )

    df = pd.DataFrame(
        records,
        columns=field_names
    )

    df["source_row"] = range(1, len(df) + 1)
    df["source_image"] = f"{stem}.png"

    df["row_type"] = "unverified"
    df.loc[df.index[0], "row_type"] = "header"

    df.to_csv(
        output_folder / f"{stem}_raw.csv",
        index=False
    )

    words.to_csv(
        output_folder / f"{stem}_words.csv",
        index=False
    )

    cv2.imwrite(
        str(output_folder / f"{stem}_cleaned.png"),
        cleaned
    )

    print(f"\nProcessed: {stem}")
    print(f"Extracted row intervals: {len(df)}")
    print(f"Data row intervals: {len(df) - 1}")
    print(f"Recognized words: {len(words)}")

print("\nTest extraction completed.")