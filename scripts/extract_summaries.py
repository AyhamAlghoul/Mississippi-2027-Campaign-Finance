from pathlib import Path
from PIL import Image
from decimal import Decimal
import pytesseract
import pandas as pd
import re

project_root = Path(__file__).resolve().parent.parent
image_folder = project_root / "data" / "processed" /"summary_images"
output_folder= project_root/"data"/"processed"

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe")

def extract_text(image_path):
    with Image.open(image_path) as image:
        text = pytesseract.image_to_string(image, config="--psm 6")
    return text

def extract_amounts(line):
    amounts= re.findall(r"\$\s*([\d,]+\.\d{2})", line)
    return [Decimal(amount.replace(",", "")) for amount in amounts]

def parse_summary(text):
    summary={}
    for line in text.splitlines():
        line= line.upper()

        if "JAN" in line and "CASH ON HAND" in line:
            amounts= extract_amounts(line)
            if len(amounts)==1:
                summary["beginning_balance"]= amounts[0]
        elif "TOTAL AMT OF CONTRIBUTIONS" in line:
            amounts= extract_amounts(line)
            if len(amounts)==3:
                summary["itemized_contributions"]= amounts[0]
                summary["nonitemized_contributions"]= amounts[1]
                summary["total_contributions"]= amounts[2]
        elif "TOTAL AMT OF DISBURSEMENTS" in line:
            amounts= extract_amounts(line)
            if len(amounts)==3:
                summary["itemized_disembursements"]= amounts[0]
                summary["nonitemized_disembursements"]= amounts[1]
                summary["total_disembursements"]= amounts[2]
        elif "DEC" in line and "CASH ON HAND" in line:
            amounts=extract_amounts(line)
            if len(amounts)==1:
                summary["ending_cash"]= amounts[0]
    return summary