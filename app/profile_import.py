import csv
import io

from fastapi import HTTPException, UploadFile


async def parse_google_forms_csv(file: UploadFile, response_index: int) -> tuple[dict[str, str], list[str]]:
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Upload the Google Forms response export as a .csv file.")
    raw = await file.read()
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="CSV files must be 5 MB or smaller.")
    try:
        decoded = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="CSV must use UTF-8 encoding.") from exc
    reader = csv.DictReader(io.StringIO(decoded))
    if not reader.fieldnames:
        raise HTTPException(status_code=400, detail="CSV must include a header row.")
    rows = list(reader)
    if response_index < 0 or response_index >= len(rows):
        raise HTTPException(status_code=400, detail=f"response_index must be between 0 and {max(len(rows) - 1, 0)}.")
    row = rows[response_index]
    answers = {
        (key or "").strip(): (value or "").strip()
        for key, value in row.items()
        if key and value and value.strip()
    }
    return answers, [header.strip() for header in reader.fieldnames if header]

