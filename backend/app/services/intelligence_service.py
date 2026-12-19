import re
from datetime import datetime, timezone
from difflib import SequenceMatcher
from typing import Any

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

# Words that are too common to establish meaningful technical relevance.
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
    "because",
    "return", "returned", "returns",
    "endpoint",
}


def tokenize(value: str | None) -> set[str]:
    """Convert text into normalized tokens."""
    if not value:
        return set()

    words = re.findall(r"[a-zA-Z0-9_]+", value.lower())

    return {
        word
        for word in words
        if len(word) > 1 and word not in STOP_WORDS
    }


def relevance_tokens(value: str | None) -> set[str]:
    """Remove generic words before comparing technical relevance."""
    return tokenize(value) - GENERIC_RELEVANCE_WORDS


class IntelligenceService:
    def __init__(self, memory_service: MemoryService):
        self.memory_service = memory_service

    async def analyze(
        self,
        request: IntelligenceRequest,
    ) -> IntelligenceResponse:
        candidates = await self._retrieve_candidates(request)

        scored = []

        for memory in candidates:
            score, reasons = self._score_memory(request, memory)

            if score >= MIN_RELEVANCE_SCORE:
                scored.append((memory, score, reasons))

        scored.sort(
            key=lambda item: item[1],
            reverse=True,
        )

        matches = [
            self._to_memory_match(memory, score, reasons)
            for memory, score, reasons in scored
        ]

        avoid_recommendations = []
        try_recommendations = []
        review_recommendations = []

        for memory, score, reasons in scored:

            # Failed attempts are useful as warnings only when relevant.
            if self._is_usable_failed_attempt(memory):
                recommendation = self._make_recommendation(
                    memory=memory,
                    score=score,
                    reasons=reasons,
                    kind=RecommendationKind.AVOID,
                )

                if score >= MIN_ACTIONABLE_RECOMMENDATION_SCORE:
                    avoid_recommendations.append(recommendation)
                else:
                    review_recommendations.append(
                        self._make_recommendation(
                            memory=memory,
                            score=score,
                            reasons=reasons,
                            kind=RecommendationKind.REVIEW,
                        )
                    )

            # Check verified solutions BEFORE the generic verified-solution
            # branch. Otherwise this condition would never be reached.
            elif self._is_usable_verified_solution(memory):

                recommendation = self._make_recommendation(
                    memory=memory,
                    score=score,
                    reasons=reasons,
                    kind=RecommendationKind.TRY,
                )

                if score >= MIN_ACTIONABLE_RECOMMENDATION_SCORE:
                    try_recommendations.append(recommendation)
                else:
                    review_recommendations.append(
                        self._make_recommendation(
                            memory=memory,
                            score=score,
                            reasons=reasons,
                            kind=RecommendationKind.REVIEW,
                        )
                    )

            # A verified-solution record without sufficient verification
            # or evidence must never be recommended as something to try.
            elif memory.memory_type.value == "verified_solution":
                review_recommendations.append(
                    self._make_recommendation(
                        memory=memory,
                        score=score,
                        reasons=reasons,
                        kind=RecommendationKind.REVIEW,
                    )
                )

            # Architecture decisions, constraints, regressions and handoffs
            # can provide context, but are not automatically solutions.
            else:
                review_recommendations.append(
                    self._make_recommendation(
                        memory=memory,
                        score=score,
                        reasons=reasons,
                        kind=RecommendationKind.REVIEW,
                    )
                )

        conflicts = self._detect_potential_conflicts(scored)

        warnings = self._build_warnings(
            candidates=candidates,
            scored=scored,
            avoid=avoid_recommendations,
            try_recommendations=try_recommendations,
            review=review_recommendations,
            conflicts=conflicts,
        )

        confidence = self._calculate_confidence(
            scored=scored,
            try_recommendations=try_recommendations,
            avoid=avoid_recommendations,
        )

        return IntelligenceResponse(
            project=request.project,
            memories_analyzed=len(candidates),
            relevant_memories=len(scored),
            confidence=confidence,
            matches=matches,
            avoid=avoid_recommendations,
            try_recommendations=try_recommendations,
            review=review_recommendations,
            potential_conflicts=conflicts,
            warnings=warnings,
        )

    
    async def _retrieve_candidates(
        self,
        request: IntelligenceRequest,
    ) -> list[Any]:
        """Retrieve candidates using multiple parts of the problem context."""
        queries = self._build_search_queries(request)

        collected = {}

        for query in queries[:MAX_SEARCH_QUERIES]:
            try:
                results = await self.memory_service.list(
                    project=request.project,
                    query=query,
                    limit=MAX_CANDIDATES_PER_QUERY,
                    offset=0,
                )
            except Exception:
                continue

            # Support both a plain list and response objects used by
            # the production service and test doubles.
            if isinstance(results, list):
                memories = results
            elif isinstance(results, dict):
                memories = (
                    results.get("items")
                    or results.get("memories")
                    or results.get("results")
                    or results.get("data")
                    or []
                )
            else:
                memories = None

                for attribute in ("items", "memories", "results", "data"):
                    value = getattr(results, attribute, None)

                    if value is not None:
                        memories = value
                        break

                if memories is None:
                    memories = []

            for memory in memories:
                collected[str(memory.id)] = memory

                if len(collected) >= MAX_TOTAL_CANDIDATES:
                    break

            if len(collected) >= MAX_TOTAL_CANDIDATES:
                break

        return list(collected.values())


    def _build_search_queries(
        self,
        request: IntelligenceRequest,
    ) -> list[str]:
        """Build focused search queries from the problem context."""
        queries = []

        if request.problem.strip():
            queries.append(request.problem.strip())

        if request.error_message and request.error_message.strip():
            queries.append(request.error_message.strip())

        if request.task and request.task.strip():
            queries.append(request.task.strip())

        # Remove duplicate queries while preserving their order.
        return list(dict.fromkeys(queries))

    def _score_memory(
        self,
        request: IntelligenceRequest,
        memory: Any,
    ) -> tuple[float, list[str]]:
        """
        Score a memory using meaningful technical overlap.

        Generic words, project names and evidence bonuses must not make
        an unrelated memory relevant by themselves.
        """
        problem_tokens = relevance_tokens(request.problem)
        error_tokens = relevance_tokens(request.error_message)
        task_tokens = relevance_tokens(request.task)

        primary_tokens = (
            relevance_tokens(memory.title)
            | relevance_tokens(memory.content)
        )

        problem_overlap = problem_tokens & primary_tokens
        error_overlap = error_tokens & primary_tokens
        task_overlap = task_tokens & primary_tokens

        # A memory must match the problem or the error itself.
        # Matching only a generic task description is insufficient.
        if not problem_overlap and not error_overlap:
            return 0.0, []

        problem_coverage = (
            len(problem_overlap) / len(problem_tokens)
            if problem_tokens
            else 0.0
        )

        error_coverage = (
            len(error_overlap) / len(error_tokens)
            if error_tokens
            else 0.0
        )

        task_coverage = (
            len(task_overlap) / len(task_tokens)
            if task_tokens
            else 0.0
        )

        score = (
            problem_coverage * 45
            + error_coverage * 35
            + task_coverage * 10
        )

        reasons = []

        if problem_overlap:
            reasons.append(
                "Shares technical terms with the reported problem."
            )

        if error_overlap:
            reasons.append(
                "Shares technical terms with the reported error."
            )
            score += 15

        technology_tokens = set()

        for technology in request.technologies or []:
            technology_tokens |= relevance_tokens(technology)

        technology_overlap = technology_tokens & primary_tokens

        if technology_overlap:
            score += min(5, len(technology_overlap) * 2)
            reasons.append(
                "Matches one or more specified technologies."
            )

        if memory.project.lower() == request.project.lower():
            score += 3
            reasons.append("Belongs to the same project.")

        if memory.status.value == "verified":
            score += 5
            reasons.append("Marked as verified.")

        if memory.evidence:
            score += 3
            reasons.append("Contains supporting evidence.")

        freshness_score = self._freshness_score(memory)

        if freshness_score > 0:
            score += freshness_score
            reasons.append("Memory is relatively recent.")
        elif freshness_score < 0:
            score += freshness_score
            reasons.append("Older memory may need revalidation.")

        score = max(0.0, min(100.0, score))

        return round(score, 2), reasons

    def _freshness_score(self, memory: Any) -> float:
        """Give newer memories a small advantage."""
        created_at = memory.created_at

        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)

        age_days = (
            datetime.now(timezone.utc) - created_at
        ).days

        if age_days <= 30:
            return 2.0

        if age_days <= 90:
            return 1.0

        if age_days > 365:
            return -5.0

        return 0.0

    def _is_usable_failed_attempt(self, memory: Any) -> bool:
        return (
            memory.memory_type.value == "failed_attempt"
            and memory.status.value != "rejected"
            and memory.status.value != "archived"
        )

    def _is_usable_verified_solution(self, memory: Any) -> bool:
        return (
            memory.memory_type.value == "verified_solution"
            and memory.status.value == "verified"
            and bool(memory.evidence)
        )

    def _to_memory_match(
        self,
        memory: Any,
        score: float,
        reasons: list[str],
    ) -> MemoryMatch:
        return MemoryMatch(
            memory_id=memory.id,
            memory_type=memory.memory_type,
            title=memory.title,
            status=memory.status,
            relevance_score=score,
            reasons=reasons,
            evidence=memory.evidence,
        )

    def _make_recommendation(
        self,
        memory: Any,
        score: float,
        reasons: list[str],
        kind: RecommendationKind,
    ) -> IntelligenceRecommendation:
        return IntelligenceRecommendation(
            memory_id=memory.id,
            memory_type=memory.memory_type,
            title=memory.title,
            recommendation=kind,
            relevance_score=score,
            reasons=reasons,
            evidence=memory.evidence,
        )

    def _detect_potential_conflicts(
        self,
        scored: list[tuple[Any, float, list[str]]],
    ) -> list[PotentialConflict]:
        """Flag related failed attempts and verified solutions for review."""
        conflicts = []

        failed = [
            item for item in scored
            if item[0].memory_type.value == "failed_attempt"
        ]

        solutions = [
            item for item in scored
            if item[0].memory_type.value == "verified_solution"
        ]

        for failed_memory, _, _ in failed:
            failed_text = (
                f"{failed_memory.title} {failed_memory.content}"
            ).lower()

            for solution_memory, _, _ in solutions:
                solution_text = (
                    f"{solution_memory.title} {solution_memory.content}"
                ).lower()

                similarity = SequenceMatcher(
                    None,
                    failed_text,
                    solution_text,
                ).ratio()

                if similarity >= 0.25:
                    conflicts.append(
                        PotentialConflict(
                            failed_memory_id=failed_memory.id,
                            solution_memory_id=solution_memory.id,
                            explanation=(
                                "A failed attempt and a solution appear "
                                "related. Review both records before "
                                "reusing either recommendation."
                            ),
                        )
                    )

        return conflicts

    def _build_warnings(
        self,
        candidates: list[Any],
        scored: list[tuple[Any, float, list[str]]],
        avoid: list[Any],
        try_recommendations: list[Any],
        review: list[Any],
        conflicts: list[Any],
    ) -> list[str]:
        warnings = []

        if not candidates:
            warnings.append(
                "No memories were retrieved for this project."
            )

        elif not scored:
            warnings.append(
                "Retrieved memories did not have enough meaningful "
                "technical overlap with the current problem."
            )

        if not try_recommendations:
            warnings.append(
                "No evidence-backed verified solution was found."
            )

        if not avoid and not try_recommendations:
            warnings.append(
                "No actionable recommendation can be made from "
                "the available memories."
            )

        if review:
            warnings.append(
                "Some relevant memories require manual review."
            )

        if conflicts:
            warnings.append(
                "Potentially related failures and solutions were found. "
                "Review them before taking action."
            )

        return warnings

    def _calculate_confidence(
        self,
        scored: list[tuple[Any, float, list[str]]],
        try_recommendations: list[Any],
        avoid: list[Any],
    ) -> float:
        """Calculate confidence from relevance and usable recommendations."""
        if not scored:
            return 0.0

        best_score = max(score for _, score, _ in scored)

        confidence = best_score / 100

        if try_recommendations or avoid:
            confidence = min(1.0, confidence + 0.15)
        else:
            confidence *= 0.5

        return round(confidence, 2)
