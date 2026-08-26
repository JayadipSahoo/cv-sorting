from app.evaluation.metrics import (
    average_precision,
    compute_ranking_metrics,
    macro_average_metrics,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
)


def test_precision_recall_at_k():
    ranked = ["a", "b", "c", "d"]
    relevant = {"a", "c", "e"}
    assert precision_at_k(ranked, relevant, 2) == 0.5
    assert recall_at_k(ranked, relevant, 2) == 1 / 3
    assert precision_at_k([], relevant, 3) is None
    assert recall_at_k(ranked, set(), 3) is None


def test_average_precision():
    ranked = ["a", "x", "b"]
    relevant = {"a", "b"}
    # hit at 1 → 1/1; hit at 3 → 2/3; AP = (1 + 2/3) / 2
    assert average_precision(ranked, relevant) == (1 + 2 / 3) / 2
    assert average_precision([], relevant) == 0.0
    assert average_precision(ranked, set()) is None


def test_ndcg_prefers_correct_order():
    graded = {"a": 3.0, "b": 2.0, "c": 0.0}
    good = ndcg_at_k(["a", "b", "c"], graded, k=3)
    bad = ndcg_at_k(["c", "b", "a"], graded, k=3)
    assert good is not None and bad is not None
    assert good > bad


def test_compute_ranking_metrics_and_macro_average():
    graded = {"a": 3.0, "b": 2.0, "c": 0.0}
    metrics = compute_ranking_metrics(
        ["a", "c", "b"],
        graded,
        relevance_threshold=2.0,
        ks=[1, 2],
    )
    assert metrics.precision is not None
    assert metrics.map is not None
    assert metrics.ndcg_at_k[1] is not None

    empty = compute_ranking_metrics([], graded, ks=[1, 3])
    assert empty.map is None
    assert empty.precision is None
    assert "unavailable" in empty.notes[0].lower()

    macro = macro_average_metrics([metrics, empty], ks=[1, 2])
    assert macro.precision is not None
    assert any("unavailable" in note for note in macro.notes)
