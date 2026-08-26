from app.domain.scoring import CandidateScore


class RankingEngine:
    """Deterministic ranking by overall_score, then candidate_id for ties."""

    def rank(self, scores: list[CandidateScore]) -> list[CandidateScore]:
        ordered = sorted(
            scores,
            key=lambda item: (-item.overall_score, item.candidate_id),
        )
        ranked: list[CandidateScore] = []
        for index, score in enumerate(ordered, start=1):
            ranked.append(score.model_copy(update={"rank": index}))
        return ranked
