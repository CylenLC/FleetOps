from calendar import monthrange
from datetime import date, timedelta

DAY = timedelta(days=1)


def month_offset(day: date, months: int) -> date:
    index = day.year * 12 + day.month - 1 + months
    year, month = divmod(index, 12)
    return date(year, month + 1, 1)


def report_dates(period, today, start=None, end=None):
    """Return the selected range and the preceding comparable range."""
    if period == "all":
        return None, None, None
    if period == "custom":
        length = end - start + DAY
        previous = (start - length, start - DAY) if start - date.min >= length else None
        return start, end, previous
    if period == "today":
        return today, today, (today - DAY, today - DAY)
    if period == "week":
        start = today - timedelta(days=today.weekday())
        return start, today, (start - timedelta(days=7), today - timedelta(days=7))

    month = today.replace(day=1)
    if period == "last_month":
        start = month_offset(month, -1)
        return start, month - DAY, (month_offset(start, -1), start - DAY)

    months = {"month": 1, "quarter": 3, "year": 12}[period]
    start = month_offset(month, -((month.month - 1) % months))
    previous_start = month_offset(start, -months)
    previous_end = start - DAY
    elapsed = today - start
    if previous_start + elapsed > previous_end:
        # Preserve equal day counts when the previous calendar period is shorter.
        previous_start = previous_end - elapsed
    return start, today, (previous_start, previous_start + elapsed)


def bucket_start(day: date, grain: str) -> date:
    if grain == "month":
        return day.replace(day=1)
    if grain == "week":
        return day - timedelta(days=day.weekday())
    return day


def next_bucket(day: date, grain: str) -> date:
    if grain == "month":
        return day + timedelta(days=monthrange(day.year, day.month)[1])
    return day + timedelta(days=7 if grain == "week" else 1)
