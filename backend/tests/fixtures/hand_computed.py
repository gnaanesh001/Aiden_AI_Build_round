"""Hand-computed dataset fixture for statistical cross-checking.

10 records across 3 events and 4 members:
Event 1 (workshop):
  - M1: attended=True,  reg=True, interactions=10
  - M2: attended=True,  reg=True, interactions=5
  - M3: attended=False, reg=True, interactions=0
  -> Event 1 rate = 2/3 = 0.6667

Event 2 (meetup):
  - M1: attended=True,  reg=True, interactions=8
  - M4: attended=True,  reg=True, interactions=2
  -> Event 2 rate = 2/2 = 1.0

Event 3 (standup):
  - M2: attended=False, reg=True, interactions=0
  - M3: attended=True,  reg=True, interactions=4
  - M4: attended=False, reg=True, interactions=0
  -> Event 3 rate = 1/3 = 0.3333

Attendance rates = [0.33, 0.67, 1.0] (rounded 2 decimals)
  mean = (1/3 + 2/3 + 1)/3 = 2/3 = 0.6667
  median = 0.6667
  modes = [] (all unique)

Interactions per member:
  M1: 10 + 8 = 18
  M2: 5 + 0 = 5
  M3: 0 + 4 = 4
  M4: 2 + 0 = 2
  values: [2, 4, 5, 18]
  mean = 29/4 = 7.25
  median = (4 + 5)/2 = 4.5
  modes = []
"""

HAND_COMPUTED_CSV = (
    "member_id,event_id,event_name,event_type,event_date,registered,attended,interaction_count\n"
    "M1,E1,Python Workshop,workshop,2026-01-10,true,true,10\n"
    "M2,E1,Python Workshop,workshop,2026-01-10,true,true,5\n"
    "M3,E1,Python Workshop,workshop,2026-01-10,true,false,0\n"
    "M1,E2,Monthly Meetup,meetup,2026-01-17,true,true,8\n"
    "M4,E2,Monthly Meetup,meetup,2026-01-17,true,true,2\n"
    "M2,E3,Weekly Standup,standup,2026-01-24,true,false,0\n"
    "M3,E3,Weekly Standup,standup,2026-01-24,true,true,4\n"
    "M4,E3,Weekly Standup,standup,2026-01-24,true,false,0\n"
)
