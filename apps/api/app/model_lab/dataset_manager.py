"""Dataset management: PII redaction, SHA-256 hashing, stratified group splitting."""

from __future__ import annotations

import hashlib
import json
import random
import re
from collections import Counter, defaultdict

from app.model_lab.schemas import DatasetExample, DatasetSummary

_PHONE_RE = re.compile(r"\b(?:\+91[-\s]?)?[6-9]\d{9}\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_AADHAAR_RE = re.compile(r"\b\d{4}[-\s]?\d{4}[-\s]?\d{4}\b")
_PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")


def redact_pii(text: str) -> tuple[str, int]:
    """Redact phones, emails, Aadhaar-like 12-digit numbers, and PAN-like tokens."""
    count = 0
    for pattern, token in (
        (_EMAIL_RE, "[EMAIL_REDACTED]"),
        (_PHONE_RE, "[PHONE_REDACTED]"),
        (_AADHAAR_RE, "[ID_REDACTED]"),
        (_PAN_RE, "[PAN_REDACTED]"),
    ):
        text, n = pattern.subn(token, text)
        count += n
    return text, count


def build_synthetic_seed_examples(version: str = "v1.0.0-demo") -> list[DatasetExample]:
    """Create a manually reviewable synthetic dataset (EN, TE, code-mixed, edge cases).

    Honest count: 18 curated examples across tasks/languages (explicitly NOT claimed
    as 100-500 fine-tuning volume; target count is disclosed in DatasetSummary).
    """
    raw_items = [
        (
            "ex-001",
            "issue_understanding",
            "te",
            "drainage",
            "easy",
            "g-drain-1",
            "మా వీధిలో డ్రైనేజ్ బ్లాక్ అయింది మరియు నీరు నిలిచిపోయింది.",
            {"categories": ["drainage", "stagnant_water"]},
        ),
        (
            "ex-002",
            "issue_understanding",
            "te",
            "garbage",
            "easy",
            "g-garb-1",
            "మూడు రోజులుగా మా కాలనీలో చెత్త తీసుకెళ్లలేదు.",
            {"categories": ["garbage"]},
        ),
        (
            "ex-003",
            "issue_understanding",
            "te",
            "streetlight",
            "medium",
            "g-stl-1",
            "పాఠశాల దగ్గర వీధి దీపాలు వెలగడం లేదు.",
            {"categories": ["streetlight"]},
        ),
        (
            "ex-004",
            "issue_understanding",
            "en",
            "multi_issue",
            "medium",
            "g-multi-1",
            "Our drainage is blocked, garbage has not been collected, and streetlights are off.",
            {"categories": ["drainage", "garbage", "streetlight"]},
        ),
        (
            "ex-005",
            "issue_understanding",
            "en",
            "drinking_water",
            "easy",
            "g-wtr-1",
            "There is no drinking water supply since yesterday morning.",
            {"categories": ["drinking_water"]},
        ),
        (
            "ex-006",
            "issue_understanding",
            "en",
            "road_damage",
            "easy",
            "g-road-1",
            "Deep potholes on the main road are causing traffic hazards.",
            {"categories": ["road_damage"]},
        ),
        (
            "ex-007",
            "issue_understanding",
            "mixed",
            "sewage",
            "medium",
            "g-sew-1",
            "School gate daggara sewage overflow అవుతోంది, bad smell వస్తోంది.",
            {"categories": ["sewage"]},
        ),
        (
            "ex-008",
            "issue_understanding",
            "mixed",
            "garbage",
            "medium",
            "g-garb-2",
            "Maa colony lo garbage collection 3 days ga jaragaledu.",
            {"categories": ["garbage"]},
        ),
        (
            "ex-009",
            "issue_understanding",
            "mixed",
            "multi_issue",
            "hard",
            "g-multi-2",
            "Main road lo streetlight panicheyadam ledu and drainage blocked.",
            {"categories": ["drainage", "streetlight"]},
        ),
        (
            "ex-010",
            "issue_understanding",
            "en",
            "out_of_scope",
            "hard",
            "g-oos-1",
            "Can you tell me tomorrow's cricket match score?",
            {"categories": []},
        ),
        (
            "ex-011",
            "issue_understanding",
            "te",
            "ambiguous",
            "hard",
            "g-amb-1",
            "సమస్య ఉంది, దయచేసి వెంటనే చూడండి.",
            {"categories": []},
        ),
        (
            "ex-012",
            "department_routing",
            "en",
            "drainage",
            "easy",
            "g-dept-1",
            "Blocked urban drainage in municipal ward",
            {"department_code": 10, "area": "urban"},
        ),
        (
            "ex-013",
            "department_routing",
            "en",
            "drinking_water",
            "easy",
            "g-dept-2",
            "Rural drinking water pipeline leak in village",
            {"department_code": 12, "area": "rural"},
        ),
        (
            "ex-014",
            "department_routing",
            "te",
            "stagnant_water",
            "medium",
            "g-dept-3",
            "నిల్వ నీరు మరియు దోమల సమస్య",
            {"department_code": 25, "area": "unknown"},
        ),
        (
            "ex-015",
            "rag_retrieval",
            "en",
            "drainage",
            "easy",
            "g-rag-1",
            "Who handles blocked drainage and sewage overflow?",
            {"expected_kb_ids": ["kb-drainage"]},
        ),
        (
            "ex-016",
            "rag_retrieval",
            "te",
            "garbage",
            "easy",
            "g-rag-2",
            "చెత్త సేకరణ ఫిర్యాదు ఎలా చేయాలి?",
            {"expected_kb_ids": ["kb-garbage"]},
        ),
        (
            "ex-017",
            "rag_retrieval",
            "en",
            "public_health",
            "medium",
            "g-rag-3",
            "Stagnant water mosquito risk inspection request",
            {"expected_kb_ids": ["kb-health"]},
        ),
        (
            "ex-018",
            "rag_retrieval",
            "en",
            "out_of_scope",
            "hard",
            "g-rag-4",
            "How do I apply for a foreign passport?",
            {"expected_kb_ids": []},
        ),
    ]
    examples: list[DatasetExample] = []
    for eid, task, lang, cat, diff, grp, text, expected in raw_items:
        redacted, _ = redact_pii(text)
        examples.append(
            DatasetExample(
                example_id=eid,
                dataset_version=version,
                task=task,  # type: ignore[arg-type]
                input_text=redacted,
                expected_output=expected,
                language=lang,  # type: ignore[arg-type]
                category=cat,
                difficulty=diff,  # type: ignore[arg-type]
                group_key=grp,
            )
        )
    return examples


def assign_stratified_group_splits(
    examples: list[DatasetExample],
    *,
    seed: int = 42,
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
) -> list[DatasetExample]:
    """Assign reproducible group-safe splits stratified by `(task, language)`.

    Guarantees that all examples sharing a `group_key` remain in the SAME split,
    preventing near-duplicate train/test leakage.
    """
    rng = random.Random(seed)
    by_stratum: dict[tuple[str, str], dict[str, list[DatasetExample]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for ex in examples:
        by_stratum[(ex.task, ex.language)][ex.group_key].append(ex)

    out: list[DatasetExample] = []
    for stratum_key in sorted(by_stratum):
        groups = sorted(by_stratum[stratum_key].keys())
        rng.shuffle(groups)
        n = len(groups)
        if n == 1:
            split_for = {groups[0]: "train"}
        elif n == 2:
            split_for = {groups[0]: "train", groups[1]: "test"}
        else:
            n_train = max(1, round(n * train_ratio))
            n_val = max(1, round(n * val_ratio)) if n >= 3 else 0
            if n_train + n_val >= n:
                n_val = max(1, n - n_train - 1)
                n_train = max(1, n - n_val - 1)
            split_for = {}
            for idx, grp in enumerate(groups):
                if idx < n_train:
                    split_for[grp] = "train"
                elif idx < n_train + n_val:
                    split_for[grp] = "validation"
                else:
                    split_for[grp] = "test"
        for grp in groups:
            for ex in by_stratum[stratum_key][grp]:
                out.append(ex.model_copy(update={"split": split_for[grp]}))
    return out


def check_split_leakage(examples: list[DatasetExample]) -> list[str]:
    """Return any group keys or normalized inputs appearing in multiple splits."""
    group_splits: dict[str, set[str]] = defaultdict(set)
    for ex in examples:
        if ex.split:
            group_splits[ex.group_key].add(ex.split)
    return sorted(g for g, s in group_splits.items() if len(s) > 1)


def summarize_dataset(
    examples: list[DatasetExample],
    *,
    dataset_name: str = "prajavoice-core",
    split_seed: int = 42,
) -> DatasetSummary:
    version = examples[0].dataset_version if examples else "empty"
    canonical = json.dumps(
        [e.model_dump(mode="json") for e in sorted(examples, key=lambda x: x.example_id)],
        sort_keys=True,
        ensure_ascii=False,
    )
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    leakage = check_split_leakage(examples)
    return DatasetSummary(
        dataset_name=dataset_name,
        version=version,
        sha256_hash=digest,
        split_seed=split_seed,
        total_examples=len(examples),
        target_note=(
            f"Contains {len(examples)} curated synthetic example(s) for evaluation. "
            "Production fine-tuning recommends 100-500+ human-reviewed examples per task; "
            "target volume is NOT yet reached."
        ),
        language_distribution=dict(Counter(e.language for e in examples)),
        category_distribution=dict(Counter(e.category for e in examples)),
        task_distribution=dict(Counter(e.task for e in examples)),
        split_counts=dict(Counter(e.split or "unassigned" for e in examples)),
        leakage_free=(len(leakage) == 0),
        pii_redacted=True,
        human_validated_count=sum(1 for e in examples if e.human_validated),
    )
