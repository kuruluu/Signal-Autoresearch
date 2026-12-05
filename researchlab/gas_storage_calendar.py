"""Freeze ordinary-week UNG study dates without viewing quote outcomes."""
import json
from pathlib import Path

import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

from paperlab.broker import Alpaca
from researchlab.research_review import read_records, require_review_complete

BASE = Path("research/replication_first")
DIRECTORY = BASE / "gas_storage_audit"
START, END = "2020-01-01", "2022-12-31"


def eligible_week_calendar(session_rows):
    sessions = {row["date"]: (row["open"], row["close"]) for row in session_rows}
    if len(sessions) != len(session_rows) or any(not START <= d <= END for d in sessions):
        raise ValueError("Invalid exchange calendar dates")
    holidays = set(USFederalHolidayCalendar().holidays(START, END))
    # Enacted June 17, 2021. Include the federal closure on June 18
    # regardless of the installed pandas holiday-rule vintage.
    holidays.add(pd.Timestamp("2021-06-18"))
    weeks = []
    for monday in pd.date_range(START, END, freq="W-MON"):
        weekdays = pd.date_range(monday, periods=5)
        if weekdays[-1] > pd.Timestamp(END):
            continue
        dates = weekdays.strftime("%Y-%m-%d").tolist()
        reason = None
        if any(day in holidays for day in weekdays):
            reason = "federal_holiday"
        elif any(sessions.get(day) != ("09:30", "16:00") for day in dates):
            reason = "missing_or_short_session"
        weeks.append(dict(wednesday=dates[2], thursday=dates[3], exclusion=reason))
    return weeks


if __name__ == "__main__":
    require_review_complete(BASE, read_records(BASE / "cycles.jsonl"))
    calendar = eligible_week_calendar(Alpaca().calendar(START, END))
    path = DIRECTORY / "eligible_weeks.json"
    canonical = json.dumps(calendar, indent=2) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") != canonical:
        raise ValueError("Frozen calendar differs from current capture")
    path.write_text(canonical, encoding="utf-8")
    print(dict(weeks=len(calendar), eligible=sum(not w["exclusion"] for w in calendar)))
