from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.memory import MemoryStatus, MemoryType


class MemoryCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    memory_type: MemoryType
    title: str = Field(min_length=3, max_length=200)
    content: str = Field(min_length=5, max_length=20000)

    project: str = Field(default="Memo", min_length=1, max_length=100)
    agent_id: str = Field(default="unknown", max_length=100)
    session_id: str | None = Field(default=None, max_length=150)

    status: MemoryStatus = MemoryStatus.PENDING

    evidence: list[str] = Field(default_factory=list, max_length=20)
    tags: list[str] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def validate_verified_solution(self):
        if self.memory_type == MemoryType.VERIFIED_SOLUTION:
            if self.status == MemoryStatus.VERIFIED and not self.evidence:
                raise ValueError(
                    "A verified solution must include at least one evidence item."
                )
        return self



class MemoryUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    status: MemoryStatus | None = None
    evidence: list[str] | None = Field(default=None, max_length=20)
    tags: list[str] | None = Field(default=None, max_length=20)

    @model_validator(mode="after")
    def validate_update(self):
        supplied = self.model_dump(exclude_unset=True)

        if not any(value is not None for value in supplied.values()):
            raise ValueError("Provide at least one field to update.")

        return self

class MemoryResponse(BaseModel):
    id: UUID
    memory_type: MemoryType
    title: str
    content: str

    project: str
    agent_id: str
    session_id: str | None

    status: MemoryStatus
    evidence: list[str]
    tags: list[str]

    created_at: datetime
    updated_at: datetime


class MemoryListResponse(BaseModel):
    items: list[MemoryResponse]
    total: int
    limit: int
    offset: int


class CorrectionRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    text: str = Field(min_length=5, max_length=20000)


class BriefingResponse(BaseModel):
    cue: str
    project: str | None
    briefing: str


class ContextResponse(BaseModel):
    question: str
    context: str


class CorrectionResponse(BaseModel):
    memory_id: UUID
    status: MemoryStatus
    corrected: bool
