from datetime import datetime, timezone

from sqlalchemy import DateTime, String
from sqlalchemy.types import JSON
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class CompanyProfile(Base):
    __tablename__ = "company_profiles"

    company_id: Mapped[str] = mapped_column(String(160), primary_key=True)
    company_name: Mapped[str] = mapped_column(String(300), index=True)
    questionnaire_answers: Mapped[dict] = mapped_column(JSON, default=dict)
    source_headers: Mapped[list] = mapped_column(JSON, default=list)
    source_filename: Mapped[str | None] = mapped_column(String(500), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

