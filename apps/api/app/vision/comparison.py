"""Before-and-after visual evidence comparison (never auto-resolves complaints)."""

from __future__ import annotations

from app.vision.schemas import BeforeAfterComparison, VisionAssessment


def compare_before_after_assessments(
    *,
    complaint_id: str,
    before: VisionAssessment,
    after: VisionAssessment,
    officer_confirmed: bool = False,
) -> BeforeAfterComparison:
    """Compare structured vision outputs between before and after photographs."""
    before_cats = set(before.detected_categories)
    after_cats = set(after.detected_categories)

    resolved_candidates = sorted(before_cats - after_cats)
    persistent_candidates = sorted(before_cats & after_cats)

    can_resolve = bool(officer_confirmed)
    summary_en = (
        f"Before photo showed {sorted(before_cats) or ['no clear issues']}; "
        f"after photo shows {sorted(after_cats) or ['no clear issues']}. "
        + (
            "Officer confirmation recorded — resolution eligible."
            if officer_confirmed
            else "Automated comparison cannot mark a complaint resolved without officer approval."
        )
    )
    summary_te = "ముందు మరియు తర్వాత ఫోటోల పోలిక సిద్ధమైంది. " + (
        "అధికారి నిర్ధారణ నమోదైంది."
        if officer_confirmed
        else "అధికారి ఆమోదం లేకుండా ఫిర్యాదును పరిష్కరించబడినట్లు గుర్తించలేము."
    )

    return BeforeAfterComparison(
        complaint_id=complaint_id,
        before_analysis_id=before.analysis_id,
        after_analysis_id=after.analysis_id,
        before_categories=sorted(before_cats),
        after_categories=sorted(after_cats),
        resolved_category_candidates=resolved_candidates,
        persistent_category_candidates=persistent_candidates,
        summary_en=summary_en,
        summary_te=summary_te,
        can_mark_resolved=can_resolve,
        human_review_required=True,
        officer_confirmed=officer_confirmed,
        limitations=[
            "Automated visual comparison cannot prove hidden repairs or water quality.",
            "Different camera angles or lighting conditions can change detected categories.",
            "Human officer confirmation is mandatory before closing a complaint.",
        ],
    )
