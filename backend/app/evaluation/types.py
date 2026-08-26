from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class RankedCandidate:
    candidate_id: str
    score: float | None
    rank: int | None = None
    status: str = "scored"
    detail: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class SystemRanking:
    system: str
    job_id: str
    rankings: list[RankedCandidate]
    available: bool = True
    unavailable_reason: str | None = None
    metadata: dict = field(default_factory=dict)

    @property
    def ranked_ids(self) -> list[str]:
        ordered = sorted(
            [item for item in self.rankings if item.score is not None],
            key=lambda item: (-(item.score or 0.0), item.candidate_id),
        )
        return [item.candidate_id for item in ordered]

    def to_dict(self) -> dict:
        return {
            "system": self.system,
            "job_id": self.job_id,
            "available": self.available,
            "unavailable_reason": self.unavailable_reason,
            "metadata": self.metadata,
            "rankings": [item.to_dict() for item in self.rankings],
            "ranked_ids": self.ranked_ids,
        }


def assign_ranks(rankings: list[RankedCandidate]) -> list[RankedCandidate]:
    scored = [item for item in rankings if item.score is not None]
    unscored = [item for item in rankings if item.score is None]
    ordered = sorted(scored, key=lambda item: (-(item.score or 0.0), item.candidate_id))
    ranked = [
        RankedCandidate(
            candidate_id=item.candidate_id,
            score=item.score,
            rank=index,
            status=item.status,
            detail=item.detail,
        )
        for index, item in enumerate(ordered, start=1)
    ]
    ranked.extend(
        RankedCandidate(
            candidate_id=item.candidate_id,
            score=None,
            rank=None,
            status=item.status,
            detail=item.detail,
        )
        for item in unscored
    )
    return ranked
