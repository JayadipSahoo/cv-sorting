from __future__ import annotations

import math
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class RankingMetrics:
    """Ranking metrics for one query or macro-averaged across queries.

    Values are floats when measurable; None means unavailable.
    """

    precision: float | None
    recall: float | None
    precision_at_k: dict[int, float | None]
    recall_at_k: dict[int, float | None]
    map: float | None
    ndcg: float | None
    ndcg_at_k: dict[int, float | None]
    relevant_count: int
    ranked_count: int
    notes: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        payload = asdict(self)
        payload["notes"] = list(self.notes)
        payload["precision_at_k"] = {
            str(k): v for k, v in self.precision_at_k.items()
        }
        payload["recall_at_k"] = {str(k): v for k, v in self.recall_at_k.items()}
        payload["ndcg_at_k"] = {str(k): v for k, v in self.ndcg_at_k.items()}
        return payload


def _unavailable(
    *,
    ks: list[int],
    relevant_count: int,
    ranked_count: int,
    note: str,
) -> RankingMetrics:
    return RankingMetrics(
        precision=None,
        recall=None,
        precision_at_k={k: None for k in ks},
        recall_at_k={k: None for k in ks},
        map=None,
        ndcg=None,
        ndcg_at_k={k: None for k in ks},
        relevant_count=relevant_count,
        ranked_count=ranked_count,
        notes=(note,),
    )


def precision_recall(
    ranked_ids: list[str],
    relevant_ids: set[str],
) -> tuple[float | None, float | None]:
    if not ranked_ids and not relevant_ids:
        return None, None
    if not ranked_ids:
        return None, 0.0 if relevant_ids else None
    predicted_relevant = sum(1 for cid in ranked_ids if cid in relevant_ids)
    precision = predicted_relevant / len(ranked_ids)
    recall = (
        predicted_relevant / len(relevant_ids) if relevant_ids else None
    )
    return precision, recall


def precision_at_k(
    ranked_ids: list[str],
    relevant_ids: set[str],
    k: int,
) -> float | None:
    if k <= 0:
        return None
    if not ranked_ids:
        return None
    top = ranked_ids[:k]
    hits = sum(1 for cid in top if cid in relevant_ids)
    return hits / min(k, len(top))


def recall_at_k(
    ranked_ids: list[str],
    relevant_ids: set[str],
    k: int,
) -> float | None:
    if k <= 0:
        return None
    if not relevant_ids:
        return None
    top = ranked_ids[:k]
    hits = sum(1 for cid in top if cid in relevant_ids)
    return hits / len(relevant_ids)


def average_precision(
    ranked_ids: list[str],
    relevant_ids: set[str],
) -> float | None:
    if not relevant_ids:
        return None
    if not ranked_ids:
        return 0.0
    hits = 0
    sum_precisions = 0.0
    for index, cid in enumerate(ranked_ids, start=1):
        if cid in relevant_ids:
            hits += 1
            sum_precisions += hits / index
    if hits == 0:
        return 0.0
    return sum_precisions / len(relevant_ids)


def dcg_at_k(relevances: list[float], k: int) -> float:
    total = 0.0
    for index, rel in enumerate(relevances[:k], start=1):
        total += (2**rel - 1) / math.log2(index + 1)
    return total


def ndcg_at_k(
    ranked_ids: list[str],
    graded_relevance: dict[str, float],
    k: int,
) -> float | None:
    if k <= 0:
        return None
    if not graded_relevance:
        return None
    gains = [float(graded_relevance.get(cid, 0.0)) for cid in ranked_ids[:k]]
    ideal = sorted(graded_relevance.values(), reverse=True)[:k]
    ideal_dcg = dcg_at_k([float(v) for v in ideal], k)
    if ideal_dcg == 0:
        return None
    return dcg_at_k(gains, k) / ideal_dcg


def compute_ranking_metrics(
    ranked_ids: list[str],
    graded_relevance: dict[str, float],
    *,
    relevance_threshold: float = 2.0,
    ks: list[int] | None = None,
) -> RankingMetrics:
    """Compute ranking metrics for one query.

    Binary relevance: grade >= relevance_threshold.
    NDCG uses graded labels. Missing grades default to 0 for ranked items;
    unranked labeled candidates still count toward ideal DCG / recall.
    """
    ks = ks or [1, 3, 5]
    relevant_ids = {
        cid for cid, grade in graded_relevance.items() if grade >= relevance_threshold
    }
    if not ranked_ids:
        return _unavailable(
            ks=ks,
            relevant_count=len(relevant_ids),
            ranked_count=0,
            note="No ranked candidates; metrics unavailable",
        )

    precision, recall = precision_recall(ranked_ids, relevant_ids)
    p_at_k = {k: precision_at_k(ranked_ids, relevant_ids, k) for k in ks}
    r_at_k = {k: recall_at_k(ranked_ids, relevant_ids, k) for k in ks}
    map_score = average_precision(ranked_ids, relevant_ids)
    full_ndcg = ndcg_at_k(ranked_ids, graded_relevance, k=len(ranked_ids))
    n_at_k = {k: ndcg_at_k(ranked_ids, graded_relevance, k) for k in ks}

    notes: list[str] = []
    if not relevant_ids:
        notes.append(
            f"No candidates meet relevance_threshold={relevance_threshold}; "
            "binary metrics may be zero or unavailable"
        )

    return RankingMetrics(
        precision=precision,
        recall=recall,
        precision_at_k=p_at_k,
        recall_at_k=r_at_k,
        map=map_score,
        ndcg=full_ndcg,
        ndcg_at_k=n_at_k,
        relevant_count=len(relevant_ids),
        ranked_count=len(ranked_ids),
        notes=tuple(notes),
    )


def macro_average_metrics(
    metrics_list: list[RankingMetrics],
    *,
    ks: list[int],
) -> RankingMetrics:
    """Macro-average measurable query metrics. All-None → unavailable."""
    if not metrics_list:
        return _unavailable(
            ks=ks,
            relevant_count=0,
            ranked_count=0,
            note="No queries evaluated",
        )

    def avg(values: list[float | None]) -> float | None:
        present = [v for v in values if v is not None]
        if not present:
            return None
        return sum(present) / len(present)

    notes: list[str] = []
    unavailable_queries = sum(
        1 for item in metrics_list if item.precision is None and item.map is None
    )
    if unavailable_queries:
        notes.append(
            f"{unavailable_queries}/{len(metrics_list)} queries had unavailable metrics"
        )

    return RankingMetrics(
        precision=avg([m.precision for m in metrics_list]),
        recall=avg([m.recall for m in metrics_list]),
        precision_at_k={k: avg([m.precision_at_k.get(k) for m in metrics_list]) for k in ks},
        recall_at_k={k: avg([m.recall_at_k.get(k) for m in metrics_list]) for k in ks},
        map=avg([m.map for m in metrics_list]),
        ndcg=avg([m.ndcg for m in metrics_list]),
        ndcg_at_k={k: avg([m.ndcg_at_k.get(k) for m in metrics_list]) for k in ks},
        relevant_count=sum(m.relevant_count for m in metrics_list),
        ranked_count=sum(m.ranked_count for m in metrics_list),
        notes=tuple(notes),
    )
