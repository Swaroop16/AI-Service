import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from sqlalchemy.orm import Session

from .bnbd_schema import BNBD_QUESTIONS
from .claude_service import suggest_answers
from .database import Base, engine, get_db
from .document_extraction import extract_uploads
from .models import CompanyProfile
from .profile_import import parse_google_forms_csv
from .schemas import CompanyProfileResponse, SuggestionResponse


@asynccontextmanager
async def lifespan(_: FastAPI):
    Path("data").mkdir(exist_ok=True)
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Twin Tender AI Service",
    description="Imports company questionnaire answers, extracts tender text, and suggests BNBD answers for review.",
    version="0.1.0",
    lifespan=lifespan,
)


def verify_service_key(authorization: str | None = Header(default=None)) -> None:
    expected = os.getenv("AI_SERVICE_API_KEY")
    if not expected:
        return
    if authorization != f"Bearer {expected}":
        raise HTTPException(status_code=401, detail="Missing or invalid service API key.")


@app.get("/health")
def health():
    return {"status": "ok", "service": "twin-tender-ai"}


@app.post("/api/v1/company-profiles/import-csv", response_model=CompanyProfileResponse, dependencies=[Depends(verify_service_key)])
async def import_company_profile_csv(
    company_id: str = Form(min_length=1, max_length=160),
    company_name: str = Form(min_length=1, max_length=300),
    response_index: int = Form(default=0, ge=0),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    answers, headers = await parse_google_forms_csv(file, response_index)
    if not answers:
        raise HTTPException(status_code=422, detail="The selected CSV row contains no questionnaire answers.")
    profile = db.get(CompanyProfile, company_id)
    if profile is None:
        profile = CompanyProfile(company_id=company_id, company_name=company_name)
        db.add(profile)
    profile.company_name = company_name
    profile.questionnaire_answers = answers
    profile.source_headers = headers
    profile.source_filename = file.filename
    db.commit()
    db.refresh(profile)
    return profile


@app.get("/api/v1/company-profiles/{company_id}", response_model=CompanyProfileResponse, dependencies=[Depends(verify_service_key)])
def get_company_profile(company_id: str, db: Session = Depends(get_db)):
    profile = db.get(CompanyProfile, company_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Company profile not found.")
    return profile


@app.post("/api/v1/bnbd/suggestions", response_model=SuggestionResponse, dependencies=[Depends(verify_service_key)])
async def create_bnbd_suggestions(
    company_id: str = Form(min_length=1),
    question_ids: str = Form(default=""),
    tender_files: list[UploadFile] = File(...),
    company_profile_file: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
):
    profile = db.get(CompanyProfile, company_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Import a company questionnaire response before requesting suggestions.")
    try:
        requested_ids = {int(part.strip()) for part in question_ids.split(",") if part.strip()}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="question_ids must be comma-separated integers.") from exc
    known_ids = {question["id"] for question in BNBD_QUESTIONS}
    if requested_ids - known_ids:
        raise HTTPException(status_code=400, detail=f"Unknown BNBD question ids: {sorted(requested_ids - known_ids)}")
    selected_questions = [q for q in BNBD_QUESTIONS if not requested_ids or q["id"] in requested_ids]
    tender_docs = await extract_uploads(tender_files, role="tender")
    profile_docs = await extract_uploads([company_profile_file], role="company profile") if company_profile_file else []
    suggestions = suggest_answers(profile.questionnaire_answers, profile_docs, tender_docs, selected_questions)
    return SuggestionResponse(company_id=company_id, suggestions=suggestions)

