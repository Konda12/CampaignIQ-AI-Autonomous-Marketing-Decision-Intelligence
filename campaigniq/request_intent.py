"""Deterministic extraction of explicit client instructions from each request.

This is a guardrail/parser layer, not an LLM substitute. It preserves exact
question text and exposes directives that the planner/evaluator must enforce.
Unknown instructions remain visible for manual/model review rather than being
silently discarded.
"""
from __future__ import annotations
import re

MONEY = re.compile(r"\$(\d+(?:,\d{3})*(?:\.\d+)?)")
AD_VALUE = re.compile(r"(ad_\d+)\s*(?:(?:is|:|and)\s*)?\$(\d+(?:\.\d+)?)", re.I)
MIN_OUTCOMES = re.compile(r"(?:at least|minimum of)\s+(\d+)\s+confirmed outcomes?", re.I)
REFERENCE = re.compile(r"\b(delivery_\d+)\b", re.I)
DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")

def parse_request_intent(request: dict) -> dict:
    question = str(request.get("question") or "")
    lower = question.lower()
    signed_terms = {}
    matches = list(re.finditer(r"(ad_\d+)", question, re.I))
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(question)
        segment = question[match.end():end]
        amount = MONEY.search(segment)
        if amount:
            signed_terms[match.group(1).lower()] = float(amount.group(1).replace(",", ""))
    amounts = [float(x.replace(",", "")) for x in MONEY.findall(question)]
    minimum = MIN_OUTCOMES.search(question)
    refs = sorted(set(x.lower() for x in REFERENCE.findall(question)))
    dates = sorted(set(DATE.findall(question)))
    directives = {
        "requires_visual_inspection": any(x in lower for x in (
            "actual clips", "actual art", "actual image", "image detail",
            "visual cue", "what appears on screen", "inspect the video",
            "inspect the image", "visual frame", "frame content")),
        "requires_completed_ab_review": any(x in lower for x in (
            "completed trial", "completed test", "both arms", "assignment audit",
            "treatment", "comparison", "what changed")),
        "requires_future_test_proposal": any(x in lower for x in (
            "propose", "test next", "follow-up test", "what should happen to the test",
            "how would you test")),
        "requires_peer_benchmark": any(x in lower for x in (
            "peer creative", "set an engagement target", "past campaign report",
            "usable benchmark", "reference extract")),
        "requires_reference_delivery_reconciliation": bool(refs),
        "requires_signed_booking_or_quote": any(x in lower for x in (
            "signed booking", "signed block", "signed placement", "signed quote",
            "reservation price", "booking supports")),
        "no_partial_blocks": "no partial blocks" in lower or "complete block" in lower,
        "one_full_budget_alternative": "full-budget alternatives" in lower or "use at most one" in lower,
        "leave_unallocated_if_no_positive_net_value": "leave the budget unallocated" in lower,
        "requires_product_or_unit_level_value": bool(signed_terms) or "contribution per qualifying" in lower,
        "requires_return_window": "return window" in lower or "kept through the return" in lower,
        "requires_fulfillment_confirmation": "fulfilled" in lower or "confirmed" in lower,
    }
    return {
        "case_id": request.get("case_id"),
        "campaign_id": request.get("campaign_id"),
        "question": question,
        "directives": directives,
        "signed_contribution_per_unit_usd_by_ad": signed_terms,
        "minimum_confirmed_outcomes": int(minimum.group(1)) if minimum else None,
        "referenced_delivery_ids": refs,
        "mentioned_dates": dates,
        "mentioned_amounts_usd": amounts,
        "objective": request.get("objective"),
        "success_event": request.get("success_event"),
        "secondary_metric": request.get("secondary_metric"),
        "secondary_operator": request.get("secondary_operator"),
        "secondary_limit_pct": request.get("secondary_limit_pct"),
    }
