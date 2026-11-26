from pathlib import Path
from PIL import Image, ImageOps, ImageFilter
from decimal import Decimal
import pytesseract
import pandas as pd
import re

project_root = Path(__file__).resolve().parent.parent
image_folder = project_root / "data" / "processed" /"summary_images"
output_folder= project_root/"data"/"processed"
ocr_folder = output_folder / "ocr_text"
ocr_folder.mkdir(parents=True, exist_ok=True)

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe")

def extract_text(image_path):
    with Image.open(image_path) as image:
        original = image.copy()
        enhanced = ImageOps.grayscale(image)
        enhanced = ImageOps.autocontrast(enhanced)

        filtered = enhanced.filter(
            ImageFilter.MedianFilter(size=3))
        texts = { "original": pytesseract.image_to_string(original, config="--psm 6"),
            "enhanced": pytesseract.image_to_string( enhanced, config="--psm 6" ),
            "filtered": pytesseract.image_to_string( filtered, config="--psm 6"  ),
            "sparse": pytesseract.image_to_string( enhanced, config="--psm 11" ) }
    return texts

def extract_amounts(line):
    line = re.sub(r"(?<=\d)\s+(?=,\d{3})", "", line)
    line = re.sub(r"(?<=\d)\s+(?=\.\d{2})", "", line)
    line = re.sub(r"(?<=\d),(?=\d{2}\b)", ".", line)
    amounts = re.findall(r"\$?\s*([\d,]+\.\d{2})",line)
    return [ Decimal(amount.replace(",", ""))for amount in amounts]

def parse_summary(text):
    summary={}
    for line in text.splitlines():
        line= line.upper()

        if "JAN" in line and "CASH ON HAND" in line:
            amounts= extract_amounts(line)
            if len(amounts)==1:
                summary["beginning_cash"]= amounts[0]
        elif "TOTAL AMT OF CONTRIBUTIONS" in line:
            amounts= extract_amounts(line)
            if len(amounts)==3:
                summary["itemized_contributions"]= amounts[0]
                summary["nonitemized_contributions"]= amounts[1]
                summary["total_contributions"]= amounts[2]
        elif "TOTAL AMT OF DISBURSEMENTS" in line:
            amounts= extract_amounts(line)
            if len(amounts)==3:
                summary["itemized_disbursements"]= amounts[0]
                summary["nonitemized_disbursements"]= amounts[1]
                summary["total_disbursements"]= amounts[2]
        elif "DEC" in line and "CASH ON HAND" in line:
            amounts=extract_amounts(line)
            if len(amounts)==1:
                summary["ending_cash"]= amounts[0]
    return summary
def validate_summary(summary):
    required_fields= ["beginning_cash", "itemized_contributions",
                      "nonitemized_contributions", "total_contributions",
                      "itemized_disbursements", "nonitemized_disbursements",
                      "total_disbursements", "ending_cash"]
    if not all(field in summary for field in required_fields):
        return False
    contributions_valids= (summary["itemized_contributions"]
                           + summary["nonitemized_contributions"]
                          - summary["total_contributions"]==0)
    disbursements_valid= (summary["itemized_disbursements"]
                         + summary["nonitemized_disbursements"]
                        - summary["total_disbursements"]==0)
    cash_valid= (summary["beginning_cash"] + summary["total_contributions"]
                - summary["total_disbursements"] - summary["ending_cash"]==0)
    return contributions_valids and disbursements_valid and cash_valid

def score_summary(summary):
    score=len(summary)
    if validate_summary(summary):
        score+=10
    return score

def select_best_summary(texts):
    best_score=-1
    best_summary= {}
    best_method= None

    for method, text in texts.items():
        summary= parse_summary(text)
        score= score_summary(summary)

        if score> best_score:
            best_score= score
            best_summary= summary
            best_method= method
    return best_summary, best_method

results=[]
image_files= sorted(image_folder.glob("*.png"))
for image_path in image_files:
    candidate, year= image_path.stem.rsplit("_",1)
    texts= extract_text(image_path)
    for method, text in texts.items():
        ocr_path= (ocr_folder/f"{image_path.stem}_{method}.txt")
        ocr_path.write_text(text,encoding="utf-8")
    summary, method= select_best_summary(texts)
    summary["candidate"]= candidate
    summary["year"]= int(year)
    summary["valid"]=validate_summary(summary)
    summary["ocr_method"]= method
    summary["source_image"] = image_path.name
    results.append(summary)
    print(f"{candidate} | {year}|"
          f"Method: {method} |"
          f"Valid: {summary['valid']}")

df = pd.DataFrame(results)
df=df.sort_values(["candidate", "year"])

df.to_csv(output_folder/"filings.csv", index=False)

print(df.to_string(index=False))
print("\nReports processed:", len(df))
print("Reports Validated:", df["valid"].sum())
