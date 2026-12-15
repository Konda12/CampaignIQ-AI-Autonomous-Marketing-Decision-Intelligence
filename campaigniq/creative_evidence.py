"""Evidence-grounded A/B comparisons and video-segment recommendations.

This module uses only timestamped rows from the official ab_tests and
video_segment_metrics SQLite tables. It does not claim statistical significance
or infer visual content from a media path.
"""
from __future__ import annotations

import math
from collections import defaultdict
from datetime import date


def _day(value):
    return date.fromisoformat(str(value)[:10]) if value else None


def _visible(row, cutoff):
    reported = _day(row.get("reported_on"))
    settled = _day(row.get("settles_on"))
    return reported is not None and reported <= cutoff and (settled is None or settled <= cutoff)


def _authority(row):
    definition = (row.get("measurement_definition") or "").lower()
    score = 0
    if "signed review replacing" in definition:
        score += 100
    if "final unique qualifying" in definition or "final attributed outcome" in definition:
        score += 80
    if "signed" in definition:
        score += 40
    if "dashboard" in definition or "placeholder" in definition or "rolling" in definition:
        score -= 100
    if "review still open" in definition:
        score -= 50
    return score


def _final_count(rows, cutoff):
    visible = [row for row in rows if _visible(row, cutoff)]
    if not visible:
        return None, []
    visible.sort(
        key=lambda row: (_authority(row), str(row.get("reported_on") or "")),
        reverse=True,
    )
    selected = visible[0]
    return int(selected.get("count") or 0), [selected.get("report_id")]


def build_comparisons(request, deliveries, outcomes, ab_tests):
    """Compare randomized arms only when each arm has visible outcome evidence."""
    cutoff = _day(request["as_of"])
    delivery_by_id = {row["delivery_id"]: row for row in deliveries}
    groups = defaultdict(list)
    for row in ab_tests:
        if not _visible(row, cutoff):
            continue
        delivery_id = row.get("delivery_id")
        if delivery_id in delivery_by_id and row.get("comparison_id"):
            groups[row["comparison_id"]].append(row)

    results = []
    evidence = []
    objective = request.get("objective") or "cost_per_outcome"
    event = request.get("success_event")
    for comparison_id, arms in sorted(groups.items()):
        arms = sorted(arms, key=lambda row: str(row.get("arm_id") or ""))
        if len(arms) < 2:
            continue
        arm_results = []
        all_randomized = True
        for arm in arms:
            delivery_id = arm["delivery_id"]
            assignment = str(arm.get("assignment_method") or "")
            all_randomized = all_randomized and ("random" in assignment.lower())
            matching = [
                row for row in outcomes
                if row.get("delivery_id") == delivery_id
                and row.get("event") == event
                and row.get("stage") == "outcome"
            ]
            count, report_refs = _final_count(matching, cutoff)
            spend = round(float(delivery_by_id[delivery_id].get("spend_usd") or 0), 2)
            cpa = round(spend / count, 4) if count and count > 0 else None
            arm_results.append({
                "arm_id": arm.get("arm_id"),
                "delivery_id": delivery_id,
                "spend_usd": spend,
                "confirmed_outcomes": count,
                "cost_per_outcome_usd": cpa,
                "assignment_method": assignment,
                "changed_element": arm.get("changed_element"),
                "held_fixed": arm.get("held_fixed"),
                "outcome_report_refs": report_refs,
            })
            evidence.extend(
                {"source_id": ref, "detail": f"Outcome evidence for A/B {comparison_id}, arm {arm.get('arm_id')}."}
                for ref in report_refs if ref
            )

        winner = None
        interpretation = "Insufficient visible outcome evidence to compare every arm."
        comparable = all_randomized and all(a["confirmed_outcomes"] is not None for a in arm_results)
        if comparable and objective == "cost_per_outcome":
            ranked = [a for a in arm_results if a["cost_per_outcome_usd"] is not None]
            if ranked:
                ranked.sort(key=lambda a: (a["cost_per_outcome_usd"], a["arm_id"]))
                winner = ranked[0]["arm_id"]
                interpretation = (
                    f"{winner} has the lowest observed cost per confirmed outcome among "
                    "the randomized arms with non-zero outcomes."
                )
            else:
                interpretation = "All observed arms have zero confirmed outcomes; no winner assigned."
        elif comparable and objective in ("max_confirmed_outcomes", "maximize_outcomes"):
            ranked = sorted(arm_results, key=lambda a: (-a["confirmed_outcomes"], a["arm_id"]))
            winner = ranked[0]["arm_id"]
            interpretation = f"{winner} has the highest observed confirmed-outcome count."
        elif comparable and not all_randomized:
            interpretation = "Random assignment is not documented for every arm; no causal winner assigned."
        elif comparable:
            interpretation = "Visible arm outcomes are available, but this objective needs additional value evidence."

        results.append({
            "comparison_id": comparison_id,
            "objective": objective,
            "arms": arm_results,
            "observed_winner_arm_id": winner,
            "interpretation": interpretation,
            "statistical_significance": "not_assessed",
            "caveat": "Observed difference only; no significance test or causal lift estimate is claimed.",
        })
        for arm in arms:
            evidence.append({
                "source_id": comparison_id,
                "detail": f"Randomized A/B assignment and changed-element record for arm {arm.get('arm_id')}.",
            })
    return results, evidence


def build_creative_recommendations(request, deliveries, ads, video_segments):
    """Surface observed video-segment engagement without inventing visual descriptions."""
    cutoff = _day(request["as_of"])
    delivery_by_id = {row["delivery_id"]: row for row in deliveries}
    ad_by_id = {row["ad_id"]: row for row in ads}
    grouped = defaultdict(list)
    for row in video_segments:
        if not _visible(row, cutoff):
            continue
        delivery_id = row.get("delivery_id")
        if delivery_id in delivery_by_id:
            grouped[delivery_id].append(row)

    recommendations = []
    evidence = []
    for delivery_id, segments in sorted(grouped.items()):
        delivery = delivery_by_id[delivery_id]
        ad = ad_by_id.get(delivery.get("ad_id"), {})
        measured = []
        for segment in segments:
            start = int(segment.get("playbacks_at_start") or 0)
            end = int(segment.get("playbacks_at_end") or 0)
            clicks = int(segment.get("cta_clicks") or 0)
            if start <= 0:
                continue
            measured.append({
                "segment_report_id": segment.get("segment_report_id"),
                "start_ms": int(segment.get("segment_start_ms") or 0),
                "end_ms": int(segment.get("segment_end_ms") or 0),
                "playbacks_at_start": start,
                "playbacks_at_end": end,
                "cta_clicks": clicks,
                "retention_pct": round(100.0 * end / start, 2),
                "cta_clicks_per_start_playback_pct": round(100.0 * clicks / start, 2),
            })
        if not measured:
            continue
        best_cta = max(measured, key=lambda row: (row["cta_clicks_per_start_playback_pct"], row["segment_report_id"] or ""))
        weakest = min(measured, key=lambda row: (row["retention_pct"], row["segment_report_id"] or ""))
        recommendations.append({
            "ad_id": delivery.get("ad_id"),
            "brand": ad.get("brand"),
            "media_path": ad.get("media_path") or None,
            "basis": "reported video-segment playback and CTA-click counts",
            "best_observed_cta_segment": best_cta,
            "lowest_retention_segment": weakest,
            "recommendation": (
                f"Review the {best_cta['start_ms'] / 1000:.1f}–{best_cta['end_ms'] / 1000:.1f}s segment "
                "as a candidate CTA moment; inspect the lowest-retention segment before editing. "
                "These metrics do not identify the visual content."
            ),
        })
        for segment in measured:
            evidence.append({
                "source_id": segment["segment_report_id"],
                "detail": (
                    f"Video segment {segment['start_ms']}-{segment['end_ms']} ms: "
                    f"{segment['playbacks_at_start']} starts, {segment['playbacks_at_end']} ends, "
                    f"{segment['cta_clicks']} CTA clicks."
                ),
            })
    return recommendations, evidence

def propose_followup_test(request, recommendations):
    """Propose a bounded one-variable creative test from observed segment evidence."""
    question=(request.get("question") or "").lower()
    if not any(term in question for term in ("propose", "test next", "follow-up test", "what would you test")):
        return None
    if not recommendations:
        return None
    rec=recommendations[0]
    segment=rec.get("best_observed_cta_segment") or {}
    start=segment.get("start_ms"); end=segment.get("end_ms")
    if start is None or end is None:
        return None
    start_s=start/1000; end_s=end/1000
    primary=request.get("objective") or "client primary metric"
    secondary=request.get("secondary_metric") or "client secondary metric"
    operator=request.get("secondary_operator") or "<="
    limit=request.get("secondary_limit_pct")
    limit_text=f" {operator} {limit}%" if limit not in (None, "") else " within the stated client limit"
    return {
        "status":"proposed",
        "comparison_id":None,
        "arms":["current video opening",f"open with the observed {start_s:.1f}-{end_s:.1f}s segment"],
        "varied":["opening sequence only"],
        "held_fixed":["audience","market","placement","offer","CTA","spend","delivery window"],
        "decision_rule":f"Adopt the edit only if the {primary} improves and {secondary} remains{limit_text} after both arms' reports settle.",
        "design_note":"The segment is selected from reported CTA engagement, not inferred visual content. Inspect the source video before production.",
        "source_id":segment.get("segment_report_id"),
    }

