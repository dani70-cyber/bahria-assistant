import pymupdf #used for working with pdf files 
import json #help to work with json datass
from pathlib import Path #helps to work with paths


def extract_pdf(path): #fucntion is used to exract text from pdf files using the above libraries
    doc = pymupdf.open(path)  #this opnes up the pdf files for extraction
    doc_name = Path(path).stem  #gives the name of the required pdf file
    pages = []

    for page_num, page in enumerate(doc, start=1): # loops goes thru the entire pdf (page by page collection chunks of content)
        text = page.get_text() #extracts tthe text from each page
        entry = {
            "doc": doc_name, #the name of the pdf 
            "page": page_num,  #the page number
            "text": text,  # the text extracted from the page ,
        }
        pages.append(entry)

    return pages

all_pages = []   #create an empty list to store all the pages 

for pdf_path in sorted(Path("data/raw").glob("*.pdf")): #this will go thru all the pdf files in our raw folder(our data source)
    pages = extract_pdf(pdf_path)
    all_pages.extend(pages) #why append here becuz append sabko eik single list ke andar fill krdeta instead of a list inside a list
    print(pdf_path.name, len(pages))

    Path("data/processed").mkdir(parents=True, exist_ok=True)

with open("data/processed/pages.json", "w", encoding="utf-8") as f:
    json.dump(all_pages, f, ensure_ascii=False, indent=2)
    short = 0
for entry in all_pages:
    if len(entry["text"].strip()) < 50:
        short += 1
        print("Chhota page:", entry["doc"], entry["page"])

print("Total pages:", len(all_pages))
print("Chhote pages:", short)
short = 0
for entry in all_pages:
    if len(entry["text"].strip()) < 50:
        short += 1
        if short % 5 == 0:
            print(entry["doc"], entry["page"], repr(entry["text"].strip()))

print("Total pages:", len(all_pages))
print("Chhote pages:", short)