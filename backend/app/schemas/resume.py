from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.services.ai.types import ParsedResume


class ResumeOut(BaseModel):
    id: str
    candidateId: str
    version: int
    fileName: str
    fileType: str
    sizeBytes: int
    uploadedAt: datetime
    parsed: ParsedResume
    textPreview: str = ""


class ResumeDetail(ResumeOut):
    extractedText: str = ""
