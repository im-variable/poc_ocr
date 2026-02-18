 OCR POC

Minimal proof-of-concept for extracting text from PDFs.

## Setup

```bash
cd poc_ocr
pip install -r requirements.txt
```

**Optional** (for scanned PDFs): Install Tesseract  
- macOS: `brew install tesseract`  
- Ubuntu: `sudo apt install tesseract-ocr`  
- Windows: Download from [GitHub](https://github.com/UB-Mannheim/tesseract/wiki)

## Usage

**CLI:**
```bash
python ocr.py path/to/document.pdf          # auto (PyMuPDF, fallback to Tesseract)
python ocr.py path/to/document.pdf pymupdf  # PyMuPDF only
python ocr.py path/to/document.pdf tesseract # Tesseract OCR only
```

**Python:**
```python
from ocr import extract

result = extract("document.pdf", mode="auto")
print(result["text"])
print(result["mode_used"])  # "pymupdf" or "tesseract"
```

## Modes

| Mode      | Use case                    |
|-----------|-----------------------------|
| `auto`    | Digital PDFs → PyMuPDF; scanned → Tesseract |
| `pymupdf` | Digital / text-layer PDFs only |
| `tesseract` | Scanned / image-based PDFs |

## Output

```python
{
    "text": "extracted full text",
    "words": [{"text": "...", "bbox": (x0,y0,x1,y1), "page": 1}, ...],
    "mode_used": "pymupdf" | "tesseract",
    "page_count": 3,
    "char_count": 1234
}
```