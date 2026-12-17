from io import BytesIO

from docx import Document
from fastapi import HTTPException, UploadFile
from pypdf import PdfReader

MAX_FILES = 20
MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_TOTAL_CHARS = 180_000
SUPPORTED_SUFFIXES = {".pdf", ".docx", ".txt", ".md"}


def extract_text(filename: str, raw: bytes) -> str:
    suffix = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    try:
        if suffix == ".pdf":
            reader = PdfReader(BytesIO(raw))
            parts = [page.extract_text() or "" for page in reader.pages]
            return "\n\n".join(f"[Page {i + 1}]\n{text}" for i, text in enumerate(parts))
        if suffix == ".docx":
            doc = Document(BytesIO(raw))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    paragraphs.append(" | ".join(cell.text.strip() for cell in row.cells))
            return "\n".join(paragraphs)
        if suffix in {".txt", ".md"}:
            return raw.decode("utf-8-sig")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read {filename}: {exc}") from exc
    raise HTTPException(status_code=400, detail=f"Unsupported file type for {filename}. Use PDF, DOCX, TXT, or MD.")


async def extract_uploads(files: list[UploadFile], *, role: str) -> list[dict[str, str]]:
    if len(files) > MAX_FILES:
        raise HTTPException(status_code=413, detail=f"Upload no more than {MAX_FILES} {role} files at once.")
    results: list[dict[str, str]] = []
    total_chars = 0
    for upload in files:
        filename = upload.filename or f"{role}-document"
        suffix = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if suffix not in SUPPORTED_SUFFIXES:
            raise HTTPException(status_code=400, detail=f"Unsupported file type for {filename}.")
        raw = await upload.read(MAX_FILE_BYTES + 1)
        if len(raw) > MAX_FILE_BYTES:
            raise HTTPException(status_code=413, detail=f"{filename} exceeds the 20 MB file limit.")
        extracted = extract_text(filename, raw).strip()
        if not extracted:
            raise HTTPException(status_code=422, detail=f"No extractable text found in {filename}. Scanned image-only PDFs are not supported yet.")
        total_chars += len(extracted)
        if total_chars > MAX_TOTAL_CHARS:
            raise HTTPException(status_code=413, detail="Combined extracted document text exceeds the current limit.")
        results.append({"filename": filename, "text": extracted})
    return results

