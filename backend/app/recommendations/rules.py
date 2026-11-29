"""Deterministic rule catalog for community engagement optimization.

Evaluates signals against configurable thresholds.
Guarantees at least 3 actionable recommendations across all datasets.
"""

from __future__ import annotations

from app.core.config import get_settings
from app.recommendations.schemas import EvidenceItem, RecommendationItem
from app.recommendations.signals import Signal


def evaluate_rules(signals: list[Signal]) -> list[RecommendationItem]:
    """Evaluate signals against business rules and return candidate recommendations."""
    settings = get_settings()
    sig_map: dict[str, Signal] = {s.id: s for s in signals}

    candidates: list[RecommendationItem] = []

    # Helper to safely retrieve numeric signal value
    def get_num(sig_id: str, default: float = 0.0) -> float:
        sig = sig_map.get(sig_id)
        if sig is None or sig.value is None:
            return default
        try:
            return float(sig.value)
        except (ValueError, TypeError):
            return default

    # Helper to retrieve string signal value
    def get_str(sig_id: str) -> str | None:
        sig = sig_map.get(sig_id)
        return str(sig.value) if sig and sig.value is not None else None

    # R01: DATA_QUALITY_CHECK
    rows = get_num("S21", default=0)
    weeks = get_num("S22", default=0)
    if rows < settings.RULE_MIN_ROWS or weeks < settings.RULE_MIN_WEEKS:
        candidates.append(
            RecommendationItem(
                id="REC_DATA_QUALITY",
                title="Expand data collection window for reliable statistical patterns",
                category="data_quality",
                priority="high",
                confidence=0.90,
                confidence_reason="Dataset sample size is thin.",
                rationale=f"Dataset contains only {int(rows)} rows across {int(weeks)} weeks, limiting trend statistical confidence.",
                evidence=[
                    EvidenceItem(signal_id="S21", value_as_cited=rows),
                    EvidenceItem(signal_id="S22", value_as_cited=weeks),
                ],
                action_steps=[
                    "Continue recording event attendance for at least 4 full calendar weeks",
                    "Ensure all virtual meetups and messaging channels are logging interaction counts",
                    "Re-run engagement analysis after gathering at least 50 member touchpoints",
                ],
                expected_impact="High-confidence trend detection and reliable predictive modeling",
                success_metric="Dataset reaches >= 4 weeks and >= 50 engagement rows",
                source="rule",
            )
        )

    # R02: LOW_OVERALL_ATTENDANCE
    att_rate = get_num("S01", default=1.0)
    if (
        sig_map.get("S01")
        and sig_map["S01"].value is not None
        and att_rate < settings.RULE_LOW_ATTENDANCE_THRESHOLD
    ):
        candidates.append(
            RecommendationItem(
                id="REC_LOW_ATTENDANCE",
                title="Improve event show-up rate with automated calendar reminders",
                category="retention",
                priority="high",
                confidence=0.85,
                confidence_reason="Overall attendance is significantly below healthy 75% benchmark.",
                rationale=f"Mean event attendance rate is {att_rate * 100:.1f}%, indicating over {(1 - att_rate) * 100:.1f}% no-shows from registered members.",
                evidence=[EvidenceItem(signal_id="S01", value_as_cited=round(att_rate, 4))],
                action_steps=[
                    "Send calendar invites with direct 1-click meeting links upon RSVP",
                    "Trigger an automated 24-hour and 1-hour pre-event SMS or email reminder",
                    "Require RSVP confirmation 48 hours prior for limited-seat workshops",
                ],
                expected_impact="Reduce event no-shows by 15–20% within 30 days",
                success_metric="Average event attendance rate exceeds 65%",
                source="rule",
            )
        )

    # R03: HIGH_NO_SHOW_EVENT_TYPE
    worst_et = get_str("S12")
    et_spread = get_num("S15", default=0.0)
    if worst_et and et_spread > settings.RULE_NO_SHOW_SPREAD_THRESHOLD:
        candidates.append(
            RecommendationItem(
                id="REC_WORST_EVENT_TYPE",
                title=f"Rethink format and scheduling for '{worst_et}' events",
                category="optimization",
                priority="medium",
                confidence=0.80,
                confidence_reason=f"Significant {et_spread * 100:.1f}% gap between best and worst event categories.",
                rationale=f"'{worst_et}' events lag other formats with a {et_spread * 100:.1f}% lower attendance rate.",
                evidence=[
                    EvidenceItem(signal_id="S12", value_as_cited=worst_et),
                    EvidenceItem(signal_id="S15", value_as_cited=round(et_spread, 4)),
                ],
                action_steps=[
                    f"Survey attendees who RSVPed for '{worst_et}' on why they did not attend",
                    f"Test shortening '{worst_et}' duration or switching from lecture to interactive format",
                    f"Co-host the next '{worst_et}' session with a recognized community Champion",
                ],
                expected_impact="Close the attendance gap across formats by 10 percentage points",
                success_metric=f"Attendance rate for '{worst_et}' reaches within 10% of overall mean",
                source="rule",
            )
        )

    # R04: DECLINING_TREND
    slope = get_num("S03", default=0.0)
    direction = get_str("S04")
    has_trend_data = sig_map.get("S05") and sig_map["S05"].value is True
    if has_trend_data and direction == "declining":
        candidates.append(
            RecommendationItem(
                id="REC_DECLINING_TREND",
                title="Reverse multi-week decline in community interactions",
                category="retention",
                priority="high",
                confidence=0.88,
                confidence_reason="Robust linear regression slope demonstrates sustained decline.",
                rationale=f"Weekly interactions have been decreasing at {slope:.2f} actions per week.",
                evidence=[
                    EvidenceItem(signal_id="S03", value_as_cited=round(slope, 2)),
                    EvidenceItem(signal_id="S04", value_as_cited=direction or "declining"),
                ],
                action_steps=[
                    "Launch a high-impact 'Ask Me Anything' (AMA) or showcase week to reignite discussions",
                    "Directly message the top 15 most active Champions asking them to start discussions",
                    "Introduce weekly discussion prompts or technical challenges on the most active day",
                ],
                expected_impact="Stabilize weekly interaction velocity within 2–3 weeks",
                success_metric="Trend slope turns positive (> 0.0 interactions/week)",
                source="rule",
            )
        )

    # R05: HIGH_CONCENTRATION
    top10_share = get_num("S07", default=0.0)
    gini = get_num("S06", default=0.0)
    if (
        top10_share > settings.RULE_HIGH_CONCENTRATION_TOP10
        or gini > settings.RULE_HIGH_CONCENTRATION_GINI
    ):
        candidates.append(
            RecommendationItem(
                id="REC_HIGH_CONCENTRATION",
                title="Diversify community contributions to reduce dependency on power users",
                category="growth",
                priority="medium",
                confidence=0.82,
                confidence_reason="High concentration risks community burnout and single-point-of-failure.",
                rationale=f"The top 10% of members produce {top10_share * 100:.1f}% of all interactions (Gini: {gini:.2f}).",
                evidence=[
                    EvidenceItem(signal_id="S07", value_as_cited=round(top10_share, 4)),
                    EvidenceItem(signal_id="S06", value_as_cited=round(gini, 4)),
                ],
                action_steps=[
                    "Create 'Beginner-Friendly' or 'First-Time Contributor' channels and threads",
                    "Pair quiet Regular members with Champions for collaborative projects",
                    "Spotlight contributions from newer members in weekly community roundups",
                ],
                expected_impact="Broader organic participation and reduced reliance on power users",
                success_metric="Top 10% contribution share drops below 50% without lowering overall volume",
                source="rule",
            )
        )

    # R06: HIGH_DORMANT_SHARE
    dormant_share = get_num("S08", default=0.0)
    if dormant_share > settings.RULE_HIGH_DORMANT_THRESHOLD:
        candidates.append(
            RecommendationItem(
                id="REC_HIGH_DORMANT",
                title="Launch targeted win-back outreach for dormant members",
                category="retention",
                priority="medium",
                confidence=0.80,
                confidence_reason="Over 30% of members are currently inactive.",
                rationale=f"Dormant members represent {dormant_share * 100:.1f}% of the community, representing significant untapped value.",
                evidence=[EvidenceItem(signal_id="S08", value_as_cited=round(dormant_share, 4))],
                action_steps=[
                    "Send a personalized 'We missed you' re-engagement email with highlights of recent discussions",
                    "Offer an exclusive invitation to an upcoming milestone event or AMA",
                    "Conduct a 1-question pulse poll to understand reasons for disengagement",
                ],
                expected_impact="Re-activate 10–15% of dormant members within 30 days",
                success_metric="Dormant member percentage drops below 25%",
                source="rule",
            )
        )

    # R07: HIGH_ONE_AND_DONE
    one_done_share = get_num("S09", default=0.0)
    if one_done_share > settings.RULE_HIGH_ONE_AND_DONE_THRESHOLD:
        candidates.append(
            RecommendationItem(
                id="REC_ONE_AND_DONE",
                title="Strengthen first-time member onboarding to boost second-event return rate",
                category="growth",
                priority="medium",
                confidence=0.78,
                confidence_reason="High percentage of members leave after attending a single event.",
                rationale=f"{one_done_share * 100:.1f}% of community members are 'One-and-Done', attending once and never returning.",
                evidence=[EvidenceItem(signal_id="S09", value_as_cited=round(one_done_share, 4))],
                action_steps=[
                    "Send an automated thank-you note within 24 hours of a new member's first event",
                    "Highlight the next upcoming relevant event and recommend 1 channel to join",
                    "Assign community hosts to greet and welcome first-time attendees in chat",
                ],
                expected_impact="Increase second-event retention rate from ~20% to > 40%",
                success_metric="One-and-Done share decreases below 30%",
                source="rule",
            )
        )

    # R08: WEEKDAY_OPTIMIZATION
    best_day = get_str("S13")
    worst_day = get_str("S14")
    w_spread = get_num("S16", default=0.0)
    if best_day and worst_day and w_spread > settings.RULE_WEEKDAY_SPREAD_THRESHOLD:
        candidates.append(
            RecommendationItem(
                id="REC_WEEKDAY_TIMING",
                title=f"Shift event calendar toward peak engagement days ({best_day})",
                category="scheduling",
                priority="low",
                confidence=0.75,
                confidence_reason="Clear weekday skew in community activity.",
                rationale=f"Engagement drops by {w_spread * 100:.1f}% between {best_day} (peak) and {worst_day} (lowest).",
                evidence=[
                    EvidenceItem(signal_id="S13", value_as_cited=best_day),
                    EvidenceItem(signal_id="S14", value_as_cited=worst_day),
                    EvidenceItem(signal_id="S16", value_as_cited=round(w_spread, 4)),
                ],
                action_steps=[
                    f"Schedule core presentations and major announcements on {best_day}s",
                    f"Avoid hosting critical live sessions on {worst_day}s",
                    "Experiment with asynchronous interaction options for off-peak days",
                ],
                expected_impact="15% higher average live event turnout across all events",
                success_metric="Attendance and interaction spread between peak and trough days drops under 20%",
                source="rule",
            )
        )

    # --- GUARANTEE >= 3 RECOMMENDATIONS ---
    # Baseline groundings using real dataset signals
    best_et = get_str("S11") or "flagship"
    best_weekday = get_str("S13") or "mid-week"
    total_mem = int(get_num("S19", default=10))

    fallback_baselines: list[RecommendationItem] = [
        RecommendationItem(
            id="REC_BASELINE_EXPAND_BEST",
            title=f"Double down on high-performing '{best_et}' sessions",
            category="growth",
            priority="medium",
            confidence=0.65,
            confidence_reason="Grounds recommendations in highest-performing format.",
            rationale=f"'{best_et}' is currently your highest-performing format. Increasing its frequency will drive steady engagement.",
            evidence=[EvidenceItem(signal_id="S11", value_as_cited=best_et)],
            action_steps=[
                f"Schedule a bi-weekly recurring series of '{best_et}' events",
                "Create a dedicated discussion space to follow up on topics raised during sessions",
                "Feature attendee feedback testimonials in the event registration page",
            ],
            expected_impact="Sustain high attendance consistency and member satisfaction",
            success_metric="Maintain or exceed current high attendance rates across all sessions",
            source="baseline",
        ),
        RecommendationItem(
            id="REC_BASELINE_CHAMPIONS",
            title=f"Establish a formal Ambassador program for your {total_mem} community members",
            category="retention",
            priority="low",
            confidence=0.60,
            confidence_reason="Baseline retention strategy tailored to community scale.",
            rationale="Recognizing top contributors early prevents churn and scales community management capacity.",
            evidence=[EvidenceItem(signal_id="S19", value_as_cited=total_mem)],
            action_steps=[
                "Identify top 5 most frequent event participants and invite them to an advisory group",
                "Grant early access to new projects or special badge recognition in community forums",
                "Host a monthly 30-minute sync to solicit their direct feedback on community health",
            ],
            expected_impact="Organic leadership development and 20% higher core member retention",
            success_metric="At least 3 community members lead or co-host an event in the next quarter",
            source="baseline",
        ),
        RecommendationItem(
            id="REC_BASELINE_CADENCE",
            title=f"Standardize communication cadence around {best_weekday}s",
            category="scheduling",
            priority="low",
            confidence=0.55,
            confidence_reason="Baseline scheduling practice leveraging peak activity days.",
            rationale=f"Community activity naturally clusters around {best_weekday}s. Aligning weekly digest emails with this rhythm maximizes open and click rates.",
            evidence=[EvidenceItem(signal_id="S13", value_as_cited=best_weekday)],
            action_steps=[
                f"Send weekly event digests on {best_weekday} mornings",
                "Post interactive discussion prompts 2 hours prior to peak active hours",
                "Consolidate announcements into a single predictable weekly dispatch",
            ],
            expected_impact="Higher response velocity and predictable member engagement rhythm",
            success_metric="Open rates and initial reply times improve by 15%",
            source="baseline",
        ),
    ]

    # Ensure >= 3 by appending baselines
    existing_ids = {r.id for r in candidates}
    for fb in fallback_baselines:
        if len(candidates) >= 3:
            break
        if fb.id not in existing_ids:
            candidates.append(fb)
            existing_ids.add(fb.id)

    # Priority sorting (high=3, medium=2, low=1) * confidence
    priority_weights = {"high": 3.0, "medium": 2.0, "low": 1.0}
    candidates.sort(
        key=lambda r: priority_weights.get(r.priority, 1.0) * r.confidence,
        reverse=True,
    )

    return candidates
