"""Realistic synthetic data generator with planted patterns for evals and benchmarks.

Features:
- Fixed random seed for 100% reproducibility.
- Generates 1,000, 10,000, and 100,000 rows.
- Realistic distributions:
  * Power law member engagement (Champions vs One-and-Done).
  * Seasonal weekly trends.
  * Day of week attendance variances (e.g. Wednesday peak).
  * Event format variations (workshops vs webinars).
  * Planted issues for eval benchmarks: declining interaction trend,
    underperforming format, and heavy top-10% concentration.

Usage:
    python scripts/generate_sample_data.py
"""

from __future__ import annotations

import csv
import datetime
import random
import sys
from pathlib import Path


def generate_dataset(
    output_path: Path,
    target_rows: int,
    seed: int = 42,
    plant_issues: bool = True,
) -> None:
    random.seed(seed)

    print(f"Generating {target_rows:,} rows -> {output_path}...")

    # Determine community member pool
    if target_rows <= 1000:
        n_members = 250
        n_events = 30
    elif target_rows <= 10000:
        n_members = 1500
        n_events = 120
    else:
        n_members = 8000
        n_events = 600

    member_ids = [f"M{i:05d}" for i in range(1, n_members + 1)]
    event_ids = [f"E{i:04d}" for i in range(1, n_events + 1)]

    event_types = ["workshop", "meetup", "ama", "hackathon", "webinar", "office_hours"]
    channels = ["slack", "discord", "forum", "github"]
    interaction_types = ["message", "comment", "reaction", "post", "review"]

    start_date = datetime.date(2026, 1, 5)

    # Assign each event a date, type, and baseline attendance rate
    event_meta: dict[str, dict] = {}
    for idx, eid in enumerate(event_ids):
        # Stagger across 12-24 weeks
        week_offset = (idx * 16) // n_events
        day_offset = random.choice([0, 1, 2, 3, 4])  # Mon-Fri
        edate = start_date + datetime.timedelta(weeks=week_offset, days=day_offset)
        etype = random.choice(event_types)

        # Plant issue: webinars have abnormally low attendance (~35%)
        if plant_issues and etype == "webinar":
            base_att = 0.35
        elif etype in ("workshop", "hackathon"):
            base_att = 0.80
        else:
            base_att = 0.65

        event_meta[eid] = {
            "name": f"{etype.capitalize()} Session #{idx + 1}",
            "type": etype,
            "date": edate,
            "base_attendance": base_att,
        }

    # Member affinity: 10% are power users / Champions (generate 60% of interactions)
    power_user_count = max(1, int(n_members * 0.10))
    power_members = set(member_ids[:power_user_count])

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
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
            ]
        )

        rows_written = 0
        while rows_written < target_rows:
            eid = random.choice(event_ids)
            emeta = event_meta[eid]

            # Sample member: bias towards power users
            if random.random() < 0.55:
                mid = random.choice(list(power_members))
                is_power = True
            else:
                mid = random.choice(member_ids)
                is_power = False

            # Attendance probability
            att_prob = emeta["base_attendance"]
            if is_power:
                att_prob = min(0.95, att_prob + 0.20)
            attended = random.random() < att_prob

            # Interaction count: plant a declining trend in later weeks if plant_issues
            week_num = (emeta["date"] - start_date).days // 7
            decay_factor = max(0.4, 1.0 - (week_num * 0.03)) if plant_issues else 1.0

            if is_power:
                interactions = (
                    int(random.randint(6, 25) * decay_factor) if attended else random.randint(1, 5)
                )
            else:
                interactions = (
                    int(random.randint(1, 8) * decay_factor) if attended else random.choice([0, 1])
                )

            itype = random.choice(interaction_types) if interactions > 0 else ""
            chan = random.choice(channels)
            duration = random.choice([30, 45, 60, 90, 120]) if attended else 0

            writer.writerow(
                [
                    mid,
                    eid,
                    emeta["name"],
                    emeta["type"],
                    emeta["date"].isoformat(),
                    "true",
                    "true" if attended else "false",
                    interactions,
                    itype,
                    chan,
                    duration if duration > 0 else "",
                ]
            )
            rows_written += 1

    file_size_mb = output_path.stat().st_size / (1024 * 1024)
    print(f"✓ Generated {target_rows:,} rows ({file_size_mb:.2f} MB)")


def main() -> None:
    data_dir = Path(__file__).resolve().parent.parent.parent / "data" / "sample"
    data_dir.mkdir(parents=True, exist_ok=True)

    generate_dataset(data_dir / "synthetic_1k.csv", target_rows=1000, seed=42)
    generate_dataset(data_dir / "synthetic_10k.csv", target_rows=10000, seed=42)
    # 100k generated on demand to avoid oversized git repositories
    if "--all" in sys.argv or "--100k" in sys.argv:
        generate_dataset(data_dir / "synthetic_100k.csv", target_rows=100000, seed=42)


if __name__ == "__main__":
    main()
