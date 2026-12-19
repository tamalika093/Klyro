from enum import Enum


class MemoryType(str, Enum):
    FAILED_ATTEMPT = "failed_attempt"
    VERIFIED_SOLUTION = "verified_solution"
    ARCHITECTURE_DECISION = "architecture_decision"
    PROJECT_CONSTRAINT = "project_constraint"
    REGRESSION = "regression"
    SESSION_HANDOFF = "session_handoff"


class MemoryStatus(str, Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"
    ARCHIVED = "archived"
