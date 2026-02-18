"""
OCR POC - Extract text from PDFs and Images using PyMuPDF + Tesseract.
Poppler-free implementation (no pdf2image dependency).
"""

from pathlib import Path
from typing import Literal
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ---------------------------
# Optional Dependencies
# ---------------------------

try:
    import fitz  # PyMuPDF
    HAS_PYMUPDF = True
except ImportError:
    HAS_PYMUPDF = False

try:
    import pytesseract
    from PIL import Image
    HAS_TESSERACT = True
except ImportError:
    HAS_TESSERACT = False


# ---------------------------
# Digital PDF Extraction
# ---------------------------

def extract_pymupdf(pdf_path: Path) -> tuple[str, list[dict], int]:
    """
    Extract text via PyMuPDF (best for digital PDFs).
    Returns (full_text, word_blocks, page_count).
    """
    if not HAS_PYMUPDF:
        raise RuntimeError("Install PyMuPDF: pip install pymupdf")

    doc = fitz.open(pdf_path)
    parts = []
    words = []

    for i in range(len(doc)):
        page = doc[i]
        text = page.get_text()
        parts.append(text)

        for block in page.get_text("words"):
            x0, y0, x1, y1, word, *_ = block
            words.append({
                "text": word,
                "bbox": (x0, y0, x1, y1),
                "page": i + 1
            })

    page_count = len(doc)
    doc.close()

    return "\n".join(parts), words, page_count


# ---------------------------
# OCR for Scanned PDFs
# ---------------------------

def extract_pdf_tesseract(pdf_path: Path) -> tuple[str, int]:
    """
    OCR a scanned PDF using PyMuPDF to render pages as images.
    No Poppler required.
    """
    if not HAS_TESSERACT:
        raise RuntimeError("Install Tesseract: brew install tesseract")

    if not HAS_PYMUPDF:
        raise RuntimeError("PyMuPDF required for scanned PDF rendering")

    doc = fitz.open(pdf_path)
    texts = []

    for page in doc:
        pix = page.get_pixmap(dpi=300)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        text = pytesseract.image_to_string(img)
        texts.append(text)

    page_count = len(doc)
    doc.close()

    return "\n".join(texts), page_count


# ---------------------------
# OCR for Image Files
# ---------------------------

def extract_image_tesseract(image_path: Path) -> str:
    if not HAS_TESSERACT:
        raise RuntimeError("Install Tesseract: brew install tesseract")

    img = Image.open(image_path)
    return pytesseract.image_to_string(img)


# ---------------------------
# Unified Extraction API
# ---------------------------

def extract(
    file_path: str | Path,
    mode: Literal["auto", "pymupdf", "tesseract"] = "auto",
) -> dict:
    """
    Unified extraction function.

    Modes:
    - auto: Try PyMuPDF first, fallback to OCR if little text
    - pymupdf: Digital extraction only
    - tesseract: OCR only
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(str(path))

    suffix = path.suffix.lower().strip()
    logger.info(f"Detected file suffix: '{suffix}'")

    image_suffixes = {".png", ".jpg", ".jpeg"}
    pdf_suffix = ".pdf"

    # If it's an image, handle immediately
    if suffix in image_suffixes:
        text = extract_image_tesseract(path)
        return {
            "text": text,
            "words": [],
            "mode_used": "tesseract_image",
            "page_count": 1,
            "char_count": len(text),
        }

    # If not image and not PDF, attempt to treat as PDF anyway
    # (helps when extension is missing or uppercase issues)
    if suffix != pdf_suffix:
        logger.warning(
            f"Unknown extension '{suffix}'. Attempting to process as PDF."
        )

    # ---------------------------
    # PDF FILE
    # ---------------------------

    text = ""
    words = []
    page_count = 1
    used_mode = ""

    if mode in ("auto", "pymupdf"):
        try:
            text, words, page_count = extract_pymupdf(path)
            used_mode = "pymupdf"

            # If little text, assume scanned PDF
            if mode == "auto" and len(text.strip()) < 50 and HAS_TESSERACT:
                logger.info("Low digital text detected. Switching to OCR.")
                text, page_count = extract_pdf_tesseract(path)
                words = []
                used_mode = "tesseract"

        except Exception as e:
            logger.warning(f"PyMuPDF failed: {e}")
            if HAS_TESSERACT:
                text, page_count = extract_pdf_tesseract(path)
                used_mode = "tesseract"
            else:
                raise

    elif mode == "tesseract":
        text, page_count = extract_pdf_tesseract(path)
        used_mode = "tesseract"

    return {
        "text": text,
        "words": words[:500],  # limit size
        "mode_used": used_mode,
        "page_count": page_count,
        "char_count": len(text),
    }


# ---------------------------
# CLI ENTRY
# ---------------------------

if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python ocr.py <file_path> [auto|pymupdf|tesseract]")
        sys.exit(1)

    file_path = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else "auto"

    try:
        result = extract(file_path, mode=mode)

        print(
            f"Mode: {result['mode_used']} | "
            f"Pages: {result['page_count']} | "
            f"Characters: {result['char_count']}"
        )
        print("-" * 60)
        print(result["text"][:2000])

        if len(result["text"]) > 2000:
            print("\n... [truncated]")

    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)