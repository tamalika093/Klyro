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
    "with", "would", "you", "your", "not",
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
    "because",
    "return", "returned", "returns",
    "endpoint",
    "register", "registration",
    "agent",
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

        scored: list[tuple[Any, float, list[str]]] = []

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

            else:
                # Unverified solutions and other memory types are context,
                # not automatically actionable recommendations.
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
            query_summary=self._build_query_summary(request),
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
        """
        Retrieve candidates through two semantic searches and one
        project-wide listing pass. This helps retain relevant memories
        that semantic search may not rank highly.
        """
        collected: dict[str, Any] = {}

        async def collect_results(query: str | None) -> None:
            results = await self.memory_service.list(
                project=request.project,
                query=query,
                limit=MAX_CANDIDATES_PER_QUERY,
                offset=0,
            )

            if isinstance(results, list):
                memories = results
            elif isinstance(results, dict):
                memories = (
                    results.get("items")
                    or results.get("memories")
                    or results.get("results")
                    or []
                )
            else:
                memories = getattr(results, "items", None)

                if memories is None:
                    memories = getattr(results, "memories", [])

            for memory in memories:
                collected[str(memory.id)] = memory

                if len(collected) >= MAX_TOTAL_CANDIDATES:
                    break

        # First two calls: targeted semantic retrieval.
        queries = self._build_search_queries(request)

        for query in queries[:MAX_SEARCH_QUERIES - 1]:
            await collect_results(query)

            if len(collected) >= MAX_TOTAL_CANDIDATES:
                return list(collected.values())

        # Final call: retrieve recent memories from the same project.
        # This provides a fallback when semantic search misses a match.
        await collect_results(None)

        return list(collected.values())


    def _build_search_queries(
        self,
        request: IntelligenceRequest,
    ) -> list[str]:
        """Build focused search queries from the problem context."""
        queries = []

        if request.problem and request.problem.strip():
            queries.append(request.problem.strip())

        if request.error_message and request.error_message.strip():
            queries.append(request.error_message.strip())

        if request.task and request.task.strip():
            queries.append(request.task.strip())

        return list(dict.fromkeys(queries))

    def _build_query_summary(
        self,
        request: IntelligenceRequest,
    ) -> str:
        """Create a concise description of the analyzed problem."""
        summary = request.problem.strip()

        if request.error_message:
            summary += f" | Error: {request.error_message.strip()}"

        return summary[:2000]

    def _score_memory(
        self,
        request: IntelligenceRequest,
        memory: Any,
    ) -> tuple[float, list[str]]:
        """Score a memory using meaningful technical overlap."""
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

        # A memory must match the actual problem or error.
        # Generic task overlap alone is insufficient.
        if not problem_overlap and not error_overlap:
            return 0.0, []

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
            score += 15
            reasons.append(
                "Shares technical terms with the reported error."
            )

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
        created_at = getattr(memory, "created_at", None)
        if not isinstance(created_at, datetime):
            return 0.0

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
            memory.memory_type.value in {"failed_attempt", "regression"}
            and memory.status.value not in {"rejected", "archived"}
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
            memory_id=str(memory.id),
            memory_type=memory.memory_type.value,
            title=memory.title,
            status=memory.status.value,
            relevance_score=score,
            confidence=round(score / 100, 2),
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
        if kind == RecommendationKind.AVOID:
            description = (
                "Avoid repeating this failed approach. "
                "Review the recorded failure and its evidence."
            )
        elif kind == RecommendationKind.TRY:
            description = (
                "Consider this previously verified solution. "
                "Check that its environment and assumptions still apply."
            )
        else:
            description = (
                "Review this memory before using it. "
                "Its current evidence does not justify an automatic action."
            )

        return IntelligenceRecommendation(
            kind=kind,
            memory_id=str(memory.id),
            title=memory.title,
            recommendation=description,
            confidence=round(score / 100, 2),
            evidence=memory.evidence,
        )

    def _detect_potential_conflicts(
        self,
        scored: list[tuple[Any, float, list[str]]],
    ) -> list[PotentialConflict]:
        """Find similar failed attempts and solutions with different outcomes."""
        conflicts = []

        failed = [
            item[0]
            for item in scored
            if item[0].memory_type.value in {"failed_attempt", "regression"}
        ]

        solutions = [
            item[0]
            for item in scored
            if item[0].memory_type.value == "verified_solution"
        ]

        for failed_memory in failed:
            failed_text = (
                f"{failed_memory.title} {failed_memory.content}"
            ).lower()

            for solution_memory in solutions:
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
                            memory_ids=[
                                str(failed_memory.id),
                                str(solution_memory.id),
                            ],
                            titles=[
                                failed_memory.title,
                                solution_memory.title,
                            ],
                            explanation=(
                                "A failed attempt and a solution appear "
                                "related but describe different outcomes. "
                                "Review both records before reusing either."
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
                "Potentially conflicting outcomes were found. "
                "Review the related failures and solutions."
            )

        return warnings

    def _calculate_confidence(
        self,
        scored: list[tuple[Any, float, list[str]]],
        try_recommendations: list[Any],
        avoid: list[Any],
    ) -> float:
        """Calculate confidence from relevance and actionable evidence."""
        if not scored:
            return 0.0

        best_score = max(score for _, score, _ in scored)
        confidence = best_score / 100

        if try_recommendations or avoid:
            confidence = min(1.0, confidence + 0.15)
        else:
            confidence *= 0.5

        return round(confidence, 2)
