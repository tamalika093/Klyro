from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class RecommendationKind(str, Enum):
    AVOID = "avoid"
    TRY = "try"
    REVIEW = "review"


class IntelligenceRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    problem: str = Field(min_length=5, max_length=2000)
    error_message: str | None = Field(default=None, max_length=3000)
    task: str | None = Field(default=None, max_length=1000)

    project: str = Field(default="Memo", min_length=1, max_length=100)
    technologies: list[str] = Field(default_factory=list, max_length=20)
    environment: dict[str, str] = Field(default_factory=dict)

    agent_id: str = Field(default="unknown", max_length=100)
    session_id: str | None = Field(default=None, max_length=150)


class MemoryMatch(BaseModel):
    memory_id: str
    memory_type: str
    title: str
    status: str

    relevance_score: float = Field(ge=0, le=100)
    confidence: float = Field(ge=0, le=1)

    reasons: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)


class IntelligenceRecommendation(BaseModel):
    kind: RecommendationKind
    memory_id: str
    title: str
    recommendation: str
    confidence: float = Field(ge=0, le=1)
    evidence: list[str] = Field(default_factory=list)


class PotentialConflict(BaseModel):
    memory_ids: list[str]
    titles: list[str]
    explanation: str


class IntelligenceResponse(BaseModel):
    project: str
    query_summary: str

    memories_analyzed: int
    relevant_memories: int

    confidence: float = Field(ge=0, le=1)

    avoid: list[IntelligenceRecommendation] = Field(default_factory=list)
    try_recommendations: list[IntelligenceRecommendation] = Field(
        default_factory=list
    )
    review: list[IntelligenceRecommendation] = Field(default_factory=list)

    matches: list[MemoryMatch] = Field(default_factory=list)
    potential_conflicts: list[PotentialConflict] = Field(
        default_factory=list
    )

    warnings: list[str] = Field(default_factory=list)