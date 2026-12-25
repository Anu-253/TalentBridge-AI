
"""PDF resume text extraction for TalentBridge AI."""

from pathlib import Path
from pypdf import PdfReader


class PDFExtractionError(Exception):
    """Raised when PDF resume text cannot be extracted."""


def extract_text_from_pdf(file_path: str) -> str:
    """Extract readable text from a PDF resume."""

    path = Path(file_path)

    if not path.exists():
        raise PDFExtractionError("PDF file not found.")

    if path.suffix.lower() != ".pdf":
        raise PDFExtractionError("Please provide a PDF file.")

    try:
        reader = PdfReader(str(path))

        if reader.is_encrypted:
            raise PDFExtractionError(
                "Encrypted PDFs are not supported."
            )

        extracted_pages = []

        for page in reader.pages:
            page_text = page.extract_text()

            if page_text:
                extracted_pages.append(page_text)

        text = "\n".join(extracted_pages).strip()

        if not text:
            raise PDFExtractionError(
                "No readable text found in this PDF. "
                "It may be a scanned document."
            )

        return text

    except PDFExtractionError:
        raise

    except Exception as error:
        raise PDFExtractionError(
            f"Unable to read PDF: {error}"
        ) from error
