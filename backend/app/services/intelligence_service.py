import re
from datetime import datetime, timezone
from difflib import SequenceMatcher

from app.schemas.intelligence import (
    IntelligenceRecommendation,
    IntelligenceRequest,
    IntelligenceResponse,
    MemoryMatch,
    PotentialConflict,
    RecommendationKind,
)
from app.services.memory_service import MemoryService


MAX_CANDIDATES_PER_QUERY = 50
MAX_TOTAL_CANDIDATES = 100
MAX_SEARCH_QUERIES = 3
MIN_RELEVANCE_SCORE = 30.0
MIN_ACTIONABLE_RECOMMENDATION_SCORE = 45.0

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "but",
    "by", "can", "could", "did", "do", "does", "for", "from",
    "had", "has", "have", "how", "i", "if", "in", "into", "is",
    "it", "its", "may", "might", "my", "of", "on", "or", "our",
    "should", "so", "than", "that", "the", "their", "them",
    "then", "there", "this", "to", "try", "using", "was", "we",
    "were", "what", "when", "where", "which", "while", "will",
    "with", "would", "you", "your",
}

GENERIC_RELEVANCE_WORDS = {
    "api", "apis",
    "test", "tests", "testing",
    "integration",
    "memo", "project",
    "backend", "frontend",
    "application", "app",
    "code",
    "run", "running",
    "successfully",
    "fix", "fixed",
    "issue", "problem",
    "error", "failed", "failure",
    "attempt",
    "working", "works",
    "correct", "incorrect",
    "current",
    "using",
    "implementation",
    "development",
}


def relevance_tokens(value: str | None) -> set[str]:
    return tokenize(value) - GENERIC_RELEVANCE_WORDS


def normalize_text(value: str | None) -> str:
    if not value:
        return ""

    return re.sub(r"\s+", " ", value.lower()).strip()


def tokenize(value: str | None) -> set[str]:
    normalized = normalize_text(value)
    words = re.findall(r"[a-zA-Z0-9_.+#-]+", normalized)

    return {
        word
        for word in words
        if len(word) > 1 and word not in STOP_WORDS
    }


def safe_string(value) -> str:
    if value is None:
        return ""

    return str(value).strip()


class IntelligenceService:
    def __init__(self, memory_service: MemoryService):
        self.memory_service = memory_service

    @staticmethod
    def _build_search_queries(
        request: IntelligenceRequest,
    ) -> list[str]:
        queries = []

        problem_query = " ".join(
            part
            for part in [
                request.problem,
                request.error_message or "",
            ]
            if part
        )

        technology_query = " ".join(request.technologies)

        task_query = " ".join(
            part
            for part in [
                request.task or "",
                technology_query,
                request.error_message or "",
            ]
            if part
        )

        for query in [problem_query, task_query, technology_query]:
            query = re.sub(r"\s+", " ", query).strip()
            query = query[:500]

            if len(query) >= 3 and query not in queries:
                queries.append(query)

        return queries[:MAX_SEARCH_QUERIES]

    async def _retrieve_candidates(
        self,
        request: IntelligenceRequest,
    ):
        queries = self._build_search_queries(request)
        candidates = {}

        for query in queries:
            result = await self.memory_service.list(
                project=request.project or None,
                query=query,
                limit=MAX_CANDIDATES_PER_QUERY,
                offset=0,
            )

            for memory in result.items:
                candidates[str(memory.id)] = memory

            if len(candidates) >= MAX_TOTAL_CANDIDATES:
                break

        return list(candidates.values())[:MAX_TOTAL_CANDIDATES]

    @staticmethod
    def _memory_text(memory) -> str:
        parts = [
            safe_string(memory.title),
            safe_string(memory.content),
            " ".join(memory.tags or []),
            " ".join(memory.evidence or []),
        ]

        return " ".join(part for part in parts if part)

    @staticmethod
    def _age_in_days(memory) -> float:
        now = datetime.now(timezone.utc)
        created_at = memory.updated_at or memory.created_at

        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)

        age = now - created_at
        return max(0.0, age.total_seconds() / 86400)

    def _score_memory(
        self,
        request: IntelligenceRequest,
        memory,
    ) -> tuple[float, list[str]]:

        reasons = []

        problem_tokens = relevance_tokens(request.problem)
        error_tokens = relevance_tokens(request.error_message)
        task_tokens = relevance_tokens(request.task)

        primary_text = (
            safe_string(memory.title)
            + " "
            + safe_string(memory.content)
        )

        primary_tokens = relevance_tokens(primary_text)

        if not primary_tokens:
            return 0.0, reasons

        # A match must exist in the actual problem or error.
        # Task-only overlap is not sufficient.
        problem_overlap = problem_tokens & primary_tokens
        error_overlap = error_tokens & primary_tokens
        task_overlap = task_tokens & primary_tokens

        if not problem_overlap and not error_overlap:
            return 0.0, reasons

        problem_coverage = (
            len(problem_overlap) / len(problem_tokens)
            if problem_tokens else 0.0
        )

        error_coverage = (
            len(error_overlap) / len(error_tokens)
            if error_tokens else 0.0
        )

        task_coverage = (
            len(task_overlap) / len(task_tokens)
            if task_tokens else 0.0
        )

        # Primary relevance comes from problem and error matching.
        score = (
            problem_coverage * 45.0
            + error_coverage * 35.0
            + task_coverage * 10.0
        )

        reasons.append(
            "Shares meaningful technical terms with the reported problem."
        )

        if error_overlap:
            score += 15.0
            reasons.append(
                "Contains terms matching the reported error."
            )

        if task_overlap:
            reasons.append(
                "Contains terms related to the requested debugging task."
            )

        # Technology is a supporting signal, never a relevance gate.
        technology_tokens = set()

        for technology in request.technologies:
            technology_tokens.update(
                relevance_tokens(technology)
            )

        technology_overlap = technology_tokens & primary_tokens

        if technology_overlap:
            score += min(5.0, len(technology_overlap) * 2.5)
            reasons.append(
                "Matches one or more specified technologies."
            )

        # Project match provides only a small supporting bonus.
        if (
            normalize_text(memory.project)
            == normalize_text(request.project)
        ):
            score += 3.0
            reasons.append("Belongs to the same project.")

        if memory.status.value == "verified":
            score += 5.0
            reasons.append("Marked as verified.")

        evidence_count = len(memory.evidence or [])

        if evidence_count:
            score += min(3.0, evidence_count * 1.5)
            reasons.append("Contains supporting evidence.")

        # Freshness is supporting information, not relevance.
        age_days = self._age_in_days(memory)

        if age_days <= 30:
            score += 2.0
            reasons.append("Updated within the last 30 days.")

        elif age_days <= 180:
            score += 1.0
            reasons.append("Updated within the last 180 days.")

        elif age_days > 730:
            score -= 5.0
            reasons.append(
                "Older memory; its relevance may have changed."
            )

        score = max(0.0, min(100.0, score))

        return round(score, 2), reasons

    @staticmethod
    def _is_usable_verified_solution(memory) -> bool:
        return (
            memory.memory_type.value == "verified_solution"
            and memory.status.value == "verified"
            and bool(memory.evidence)
        )

    @staticmethod
    def _is_usable_failed_attempt(memory) -> bool:
        return (
            memory.memory_type.value == "failed_attempt"
            and memory.status.value not in {"rejected", "archived"}
        )

    @staticmethod
    def _confidence(score: float) -> float:
        return round(min(1.0, max(0.0, score / 100.0)), 2)

    def _find_potential_conflicts(self, memories):
        failures = [
            memory
            for memory in memories
            if self._is_usable_failed_attempt(memory)
        ]

        solutions = [
            memory
            for memory in memories
            if self._is_usable_verified_solution(memory)
        ]

        conflicts = []

        for failure in failures:
            failure_text = normalize_text(
                failure.title + " " + failure.content
            )

            for solution in solutions:
                solution_text = normalize_text(
                    solution.title + " " + solution.content
                )

                similarity = SequenceMatcher(
                    None,
                    failure_text,
                    solution_text,
                ).ratio()

                failure_tokens = tokenize(failure_text)
                solution_tokens = tokenize(solution_text)

                union = failure_tokens | solution_tokens
                intersection = failure_tokens & solution_tokens

                jaccard = (
                    len(intersection) / len(union)
                    if union
                    else 0.0
                )

                if similarity >= 0.45 or jaccard >= 0.30:
                    conflicts.append(
                        PotentialConflict(
                            memory_ids=[
                                str(failure.id),
                                str(solution.id),
                            ],
                            titles=[
                                failure.title,
                                solution.title,
                            ],
                            explanation=(
                                "These memories appear to concern "
                                "similar work but record different "
                                "outcomes. The failed attempt and "
                                "verified solution are both shown "
                                "for review; this is not proof of a "
                                "true contradiction."
                            ),
                        )
                    )

        return conflicts[:10]

    def _build_recommendation(
        self,
        kind: RecommendationKind,
        memory,
        score: float,
    ) -> IntelligenceRecommendation:
        if kind == RecommendationKind.AVOID:
            recommendation = (
                "Avoid repeating this recorded failed approach. "
                "Check whether the current environment matches "
                "the original failure before applying this warning."
            )

        elif kind == RecommendationKind.TRY:
            recommendation = (
                "Consider this previously verified solution. "
                "Review its evidence and confirm that the current "
                "environment is comparable."
            )

        else:
            recommendation = (
                "Review this related memory manually. It is not "
                "strong enough to recommend as a proven solution."
            )

        return IntelligenceRecommendation(
            kind=kind,
            memory_id=str(memory.id),
            title=memory.title,
            recommendation=recommendation,
            confidence=self._confidence(score),
            evidence=memory.evidence or [],
        )

    async def analyze(
        self,
        request: IntelligenceRequest,
    ) -> IntelligenceResponse:
        candidates = await self._retrieve_candidates(request)

        scored = []

        for memory in candidates:
            score, reasons = self._score_memory(request, memory)

            if score < MIN_RELEVANCE_SCORE:
                continue

            scored.append((memory, score, reasons))

        scored.sort(
            key=lambda item: item[1],
            reverse=True,
        )

        avoid = []
        try_recommendations = []
        review = []
        matches = []

        for memory, score, reasons in scored:
            confidence = self._confidence(score)

            matches.append(
                MemoryMatch(
                    memory_id=str(memory.id),
                    memory_type=memory.memory_type.value,
                    title=memory.title,
                    status=memory.status.value,
                    relevance_score=score,
                    confidence=confidence,
                    reasons=reasons,
                    evidence=memory.evidence or [],
                )
            )

            if self._is_usable_failed_attempt(memory):

                if score >= MIN_ACTIONABLE_RECOMMENDATION_SCORE:
                    avoid.append(
                        self._build_recommendation(
                            RecommendationKind.AVOID,
                            memory,
                            score,
                        )
                    )
                else:
                    review.append(
                        self._build_recommendation(
                            RecommendationKind.REVIEW,
                            memory,
                            score,
                        )
                    )

            elif self._is_usable_verified_solution(memory):

                if score >= MIN_ACTIONABLE_RECOMMENDATION_SCORE:
                    try_recommendations.append(
                        self._build_recommendation(
                            RecommendationKind.TRY,
                            memory,
                            score,
                        )
                    )
                else:
                    review.append(
                        self._build_recommendation(
                            RecommendationKind.REVIEW,
                            memory,
                            score,
                        )
                    )

            elif memory.memory_type.value == "verified_solution":
                review.append(
                    self._build_recommendation(
                        RecommendationKind.REVIEW,
                        memory,
                        score,
                    )
                )

            elif memory.memory_type.value in {
                "architecture_decision",
                "project_constraint",
                "regression",
                "session_handoff",
            }:
                review.append(
                    self._build_recommendation(
                        RecommendationKind.REVIEW,
                        memory,
                        score,
                    )
                )

            elif self._is_usable_verified_solution(memory):
                try_recommendations.append(
                    self._build_recommendation(
                        RecommendationKind.TRY,
                        memory,
                        score,
                    )
                )

            elif memory.memory_type.value == "verified_solution":
                review.append(
                    self._build_recommendation(
                        RecommendationKind.REVIEW,
                        memory,
                        score,
                    )
                )

            elif memory.memory_type.value in {
                "architecture_decision",
                "project_constraint",
                "regression",
                "session_handoff",
            }:
                review.append(
                    self._build_recommendation(
                        RecommendationKind.REVIEW,
                        memory,
                        score,
                    )
                )

        conflicts = self._find_potential_conflicts(
            [item[0] for item in scored]
        )

        warnings = []

        if not candidates:
            warnings.append(
                "No candidate memories were retrieved. "
                "The engine cannot make a memory-based recommendation."
            )

        elif not scored:
            warnings.append(
                "Memories were retrieved, but none met the "
                "minimum relevance threshold."
            )

        if conflicts:
            warnings.append(
                "Potentially conflicting outcomes were found. "
                "Review the linked memory records before acting."
            )

        if not try_recommendations:
            warnings.append(
                "No evidence-backed verified solution was found. "
                "Memo will not invent or label a proposed fix as verified."
            )

        if not avoid and not try_recommendations and not review:
            warnings.append(
                "Treat this analysis as a retrieval result only; "
                "no actionable recommendation is supported."
            )

        overall_confidence = (
            round(
                sum(item[1] for item in scored[:5])
                / (100.0 * min(5, len(scored))),
                2,
            )
            if scored
            else 0.0
        )

        summary_parts = [
            request.problem,
            request.error_message or "",
            request.task or "",
        ]

        query_summary = " ".join(
            part.strip()
            for part in summary_parts
            if part and part.strip()
        )[:1000]

        return IntelligenceResponse(
            project=request.project,
            query_summary=query_summary,
            memories_analyzed=len(candidates),
            relevant_memories=len(scored),
            confidence=overall_confidence,
            avoid=avoid,
            try_recommendations=try_recommendations,
            review=review,
            matches=matches,
            potential_conflicts=conflicts,
            warnings=warnings,
        )