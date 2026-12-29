"""Resume upload validation, text extraction and storage."""
import io
import os
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

ALLOWED = {".pdf": "application/pdf",
           ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}


def _magic_ok(ext: str, data: bytes) -> bool:
    if ext == ".pdf":
        return data[:5] == b"%PDF-"
    if ext == ".docx":
        return data[:2] == b"PK"
    return False


def read_and_validate(file: UploadFile, max_bytes: int) -> tuple[str, str, bytes]:
    """Returns (safe_filename, extension, bytes). Raises HTTPException on bad input."""
    name = os.path.basename(file.filename or "").strip()
    if not name:
        raise HTTPException(422, "A file name is required")
    ext = Path(name).suffix.lower()
    if ext == ".doc":
        raise HTTPException(415, "Legacy .doc files are not supported. Please upload a PDF or .docx file.")
    if ext not in ALLOWED:
        raise HTTPException(415, "Unsupported file type. Allowed: .pdf, .docx")
    data = file.file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(413, f"File too large. Maximum size is {max_bytes // (1024 * 1024)} MB")
    if len(data) == 0:
        raise HTTPException(422, "The uploaded file is empty")
    if not _magic_ok(ext, data):
        raise HTTPException(415, f"File content does not look like a valid {ext} file")
    return name, ext, data


def extract_text(ext: str, data: bytes) -> str:
    try:
        if ext == ".pdf":
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted:
                raise HTTPException(422, "Encrypted PDFs are not supported")
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
        else:
            import docx
            document = docx.Document(io.BytesIO(data))
            parts = [p.text for p in document.paragraphs]
            parts.extend(cell.text for table in document.tables for row in table.rows for cell in row.cells)
            text = "\n".join(parts)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "Could not read this file. It may be corrupted.")
    text = text.strip()
    if not text:
        raise HTTPException(422, "No text could be extracted. Scanned/image-only resumes are not supported yet.")
    return text


def store_file(upload_dir: str, data: bytes, ext: str) -> str:
    Path(upload_dir).mkdir(parents=True, exist_ok=True)
    stored = f"{uuid.uuid4().hex}{ext}"
    (Path(upload_dir) / stored).write_bytes(data)
    return stored
