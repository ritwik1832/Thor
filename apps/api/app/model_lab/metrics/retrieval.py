"""RAG retrieval & citation metrics: Recall@K, MRR, citation precision, abstention."""

from __future__ import annotations


def compute_retrieval_metrics(
    relevant_ids: list[set[str]],
    retrieved_lists: list[list[str]],
    *,
    k: int = 3,
    abstained_flags: list[bool] | None = None,
) -> dict[str, float]:
    if not relevant_ids or len(relevant_ids) != len(retrieved_lists):
        return {"recall_at_k": 0.0, "mrr": 0.0, "citation_precision": 0.0, "abstention_rate": 0.0}
    recalls: list[float] = []
    rrs: list[float] = []
    cit_ps: list[float] = []
    for rel, ret in zip(relevant_ids, retrieved_lists, strict=True):
        top_k = ret[:k]
        if not rel:
            recalls.append(1.0 if not top_k else 0.0)
            rrs.append(1.0 if not top_k else 0.0)
            cit_ps.append(1.0 if not top_k else 0.0)
            continue
        hits = len(rel & set(top_k))
        recalls.append(hits / len(rel))
        rr = 0.0
        for idx, item in enumerate(ret, start=1):
            if item in rel:
                rr = 1.0 / idx
                break
        rrs.append(rr)
        cit_ps.append(hits / len(top_k) if top_k else 0.0)
    n = len(relevant_ids)
    abst_rate = (
        round(sum(1 for f in abstained_flags if f) / len(abstained_flags), 4)
        if abstained_flags
        else 0.0
    )
    return {
        "recall_at_k": round(sum(recalls) / n, 4),
        "mrr": round(sum(rrs) / n, 4),
        "citation_precision": round(sum(cit_ps) / n, 4),
        "abstention_rate": abst_rate,
    }
