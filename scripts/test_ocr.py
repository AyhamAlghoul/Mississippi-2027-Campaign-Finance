from pathlib import Path
from PIL import Image
import pytesseract
import re

project_root = Path(__file__).resolve().parent.parent
image_path= (project_root / "data" / "processed"/ 
             "summary_images" / "Shad White_2025.png")

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe")

image = Image.open(image_path)
text= pytesseract.image_to_string(image, config="--psm 6")
print(text)

amounts = re.findall(r"\$\s*([\d,]+\.\d{2})", text)
numeric_amounts = []
for amount in amounts:
    numeric_amounts.append(float(amount.replace(",", "")))
    print(numeric_amounts)

beginning_balance=numeric_amounts[0]
itemized_contributions= numeric_amounts[1]
nonitemized_contributions= numeric_amounts[2]
total_contributions = numeric_amounts[3]
itemized_disembursements = numeric_amounts[4]
nonitemized_disembursements = numeric_amounts[5]
total_disembursements= numeric_amounts[6]
ending_cash= numeric_amounts[7]

summary= {
    "candidate": "Shad White",
    "year": "2025",
    "beginning_balance": beginning_balance,
    "itemized_contributions": itemized_contributions,
    "nonitemized_contributions": nonitemized_contributions,
    "total_contributions": total_contributions,
    "itemized_disembursements": itemized_disembursements,
    "nonitemized_disembursements": nonitemized_disembursements,
    "total_disembursements": total_disembursements,
    "ending_cash": ending_cash
}
print(summary)

contribution_valid= round(itemized_contributions + nonitemized_contributions
                          -total_contributions,2)==0
disembursements_valid= round(itemized_disembursements+nonitemized_disembursements
                             -total_disembursements,2)==0
cash_valid= round(beginning_balance + total_contributions-total_disembursements
                  -ending_cash,2)==0
print(contribution_valid, disembursements_valid, cash_valid)