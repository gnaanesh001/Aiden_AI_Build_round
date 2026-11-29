"""CSV contract specification, column definitions, and header aliases."""

from __future__ import annotations

# Base required columns
CORE_REQUIRED_COLUMNS = {"member_id", "event_id", "event_date"}
# At least one of these two must also be present
METRIC_REQUIRED_COLUMNS = {"attended", "interaction_count"}

# Header alias mappings: raw/lowercased header -> canonical field name
HEADER_ALIASES: dict[str, str] = {
    "user_id": "member_id",
    "member": "member_id",
    "participant_id": "member_id",
    "activity_id": "event_id",
    "session_id": "event_id",
    "date": "event_date",
    "activity_date": "event_date",
    "timestamp": "event_date",
    "interactions": "interaction_count",
    "num_interactions": "interaction_count",
    "engagement_count": "interaction_count",
    "is_attended": "attended",
    "present": "attended",
    "is_registered": "registered",
    "rsvp": "registered",
    "type": "event_type",
    "category": "event_type",
    "duration": "duration_minutes",
    "minutes": "duration_minutes",
}

ALL_KNOWN_COLUMNS = {
    "member_id",
    "event_id",
    "event_name",
    "event_type",
    "event_date",
    "registered",
    "attended",
    "interaction_count",
    "interaction_type",
    "channel",
    "duration_minutes",
}
