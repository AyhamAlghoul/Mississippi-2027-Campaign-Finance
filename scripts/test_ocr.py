from pathlib import Path
from PIL import Image
import pytesseract

project_root = Path(__file__).resolve().parent.parent
image_path= (project_root / "data" / "processed"/ 
             "summary_images" / "Shad White_2025.png")

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe")

image = Image.open(image_path)
text= pytesseract.image_to_string(image, config="--psm 6")
print(text)