import pymupdf #used to ocr pdfs
import pytesseract  #use for general ocrd 
from PIL import Image #f image processing
import io

import pymupdf
import pytesseract
from PIL import Image
import io

doc = pymupdf.open("data/raw/prospectus_2026.pdf")
page = doc[136]                       # page 137 ka index

pix = page.get_pixmap(dpi=300)        # photo kheencho
img = Image.open(io.BytesIO(pix.tobytes("png"))) #converts pdf to image/photo

text = pytesseract.image_to_string(img, config="--psm 6")        # photo se text parho
print(text)
