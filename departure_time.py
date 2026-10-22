"""
Departure-time matching.

A passenger says when they want to leave (and how flexible they are).
A ride only matches if it leaves within that window and has not already
left.

Pure Python (no Streamlit / database imports) so it is easy to test.
It accepts ride dates and times either as text ("2026-10-22",
"08:00:00") or as Python date / time objects, so it works with both
SQLite and PostgreSQL rows.
"""

from datetime import date, datetime, time, timedelta


# =========================================================
# SETTINGS
# =========================================================

# Choices shown to the passenger: "leave within +/- N minutes"
WINDOW_CHOICES = [15, 30, 60, 120]

DEFAULT_WINDOW_MINUTES = 30


# =========================================================
# PARSING
# =========================================================

def parse_ride_departure(ride_date, ride_time):
    """
    Combine a ride's date and time into one datetime.

    Returns None if either value is missing or unreadable.
    """

    try:

        # datetime is a subclass of date, so check it first
        if isinstance(ride_date, datetime):
            day = ride_date.date()
        elif isinstance(ride_date, date):
            day = ride_date
        else:
            day = date.fromisoformat(str(ride_date)[:10])

        if isinstance(ride_time, datetime):
            clock = ride_time.time()
        elif isinstance(ride_time, time):
            clock = ride_time
        else:
            parts = str(ride_time).split(":")
            clock = time(
                int(parts[0]),
                int(parts[1]),
                int(float(parts[2])) if len(parts) > 2 else 0
            )

        return datetime.combine(day, clock.replace(tzinfo=None))

    except (ValueError, TypeError, IndexError):
        return None


# =========================================================
# MATCHING
# =========================================================

def departure_offset(ride_date, ride_time, preferred_time, now):
    """
    How far the ride's departure is from the passenger's preferred
    time today, in minutes (negative = earlier, positive = later).

    Returns None if the ride is unreadable or has already left.
    """

    departure = parse_ride_departure(ride_date, ride_time)

    if departure is None or departure < now:
        return None

    wanted = datetime.combine(now.date(), preferred_time)

    return round((departure - wanted).total_seconds() / 60)


def match_departure(
    ride_date,
    ride_time,
    preferred_time,
    now,
    window_minutes=DEFAULT_WINDOW_MINUTES
):
    """
    Returns the offset in minutes (see departure_offset) if the ride
    leaves within +/- `window_minutes` of the preferred time and has
    not left yet, otherwise None.
    """

    offset = departure_offset(ride_date, ride_time, preferred_time, now)

    if offset is None or abs(offset) > window_minutes:
        return None

    return offset


# =========================================================
# DISPLAY
# =========================================================

def describe_offset(offset):
    """Plain-language text for an offset in minutes."""

    if offset == 0:
        return "Leaves at your preferred time"

    minutes = abs(offset)

    if minutes >= 60:
        hours, rest = divmod(minutes, 60)
        amount = f"{hours} h {rest} min" if rest else f"{hours} h"
    else:
        amount = f"{minutes} min"

    if offset < 0:
        return f"{amount} earlier than your preferred time"

    return f"{amount} later than your preferred time"