# Twin Tender AI Service

Standalone FastAPI service for importing company questionnaire responses, extracting text from tender and company documents, and returning Claude generated BNBD answer suggestions for a person to review.

## What this first version does

- Imports one selected response row from a Google Forms CSV and stores it as reusable company profile data.
- Extracts text from multiple PDF, DOCX, TXT, and Markdown files in memory.
- Accepts an optional company profile document and combines it with saved questionnaire answers.
- Uses Claude to suggest BNBD options, confidence, rationale, and quoted evidence.
- Returns `null` for an answer when the evidence is insufficient; it does not submit answers or calculate BNBD scores.

The service is a backend API, not a company-facing questionnaire UI. During development, use FastAPI's interactive API page at `/docs`. Emergent can call these endpoints later.

## Run locally

1. Create and activate a Python virtual environment.
2. Install dependencies with `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and set `ANTHROPIC_API_KEY` and `ANTHROPIC_MODEL` before requesting suggestions.
4. Start the API with `uvicorn app.main:app --reload`.
5. Open `http://127.0.0.1:8000/docs`.

The default database is a local SQLite file under `data/`. Set `DATABASE_URL` to a PostgreSQL connection string for hosted use. The tables are created automatically on startup for this prototype; introduce Alembic migrations before evolving a production database.

## API flow

### 1. Import a company profile

`POST /api/v1/company-profiles/import-csv`

Multipart fields:

- `company_id`: stable identifier for the company
- `company_name`: display name
- `response_index`: zero-based data row to import (defaults to the first response)
- `file`: Google Forms CSV export

The imported answers are stored by `company_id`, so a later import for that company updates its reusable profile. CSV headers are retained as question labels, and non-empty response cells become structured JSON entries. The profile endpoint returns the stored data for review.

### 2. Review the stored profile

`GET /api/v1/company-profiles/{company_id}`

### 3. Request BNBD suggestions

`POST /api/v1/bnbd/suggestions`

Multipart fields:

- `company_id`: profile to use
- `tender_files`: one or more tender documents
- `company_profile_file`: optional PDF, DOCX, TXT, or Markdown profile document
- `question_ids`: optional comma-separated BNBD question numbers, such as `1,3,6,18`

The response contains a suggestion for each requested question, including its selected option index (zero-based), option label and score, confidence, rationale, and evidence quotes. The endpoint only suggests answers. The eventual Emergent integration should let the user review and save answers through the existing app.

## Safety and deployment notes

- Never commit `.env` or an API key. Configure secrets in the deployment platform.
- Do not expose this prototype publicly without authentication, request size limits, rate limits, and company-level authorization. `AI_SERVICE_API_KEY` enables a simple shared bearer token for early server-to-server testing; replace it with suitable per-user or signed service authentication before production.
- Uploaded files are processed in memory and are not retained by the service. Company questionnaire answers are stored in the database.
- Text extraction does not perform OCR. Scanned image-only pages may yield no text. The response should be treated as a draft for human verification.
- Questionnaire CSV headers should remain stable, or be mapped explicitly if the Google Form changes.

