"""
Daily source/destination suggestions.

Learns from the user's own past trips (searches as a passenger,
published rides as a driver) which routes they usually take at this
time of the week, and suggests the most likely ones for today.

New users with no history yet get a fallback based on their home
location: home -> campus in the morning, campus -> home later.

Pure Python (no Streamlit / database imports) so it is easy to test.
"""

from datetime import date, datetime
from math import asin, cos, radians, sin, sqrt
from statistics import median


# =========================================================
# SETTINGS
# =========================================================

CAMPUS_NAME = "SIES GST Campus, Nerul"
CAMPUS_LAT = 19.0368
CAMPUS_LNG = 73.0158

# Two trips are "the same route" if both their start and end are
# within this distance of each other (map clicks are never exact).
CLUSTER_KM = 0.4

# A coordinate this close to a known place is shown with its name.
NAME_MATCH_KM = 0.3

# A trip's influence halves every this many days.
HALF_LIFE_DAYS = 21

# Routes scoring below this are not worth suggesting.
MIN_SCORE = 0.3

MAX_SUGGESTIONS = 3

# Before this hour the fallback is home -> campus, after it campus -> home.
MORNING_UNTIL_HOUR = 14

WEEKDAY_NAMES = [
    "Monday", "Tuesday", "Wednesday", "Thursday",
    "Friday", "Saturday", "Sunday"
]


# =========================================================
# HELPERS
# =========================================================

def distance_km(lat1, lng1, lat2, lng2):
    """Great-circle (haversine) distance in km."""

    lat1, lng1, lat2, lng2 = map(radians, (lat1, lng1, lat2, lng2))

    a = (
        sin((lat2 - lat1) / 2) ** 2
        + cos(lat1) * cos(lat2) * sin((lng2 - lng1) / 2) ** 2
    )

    return 6371.0 * 2 * asin(sqrt(a))


def label_for(name, lat, lng, places=None):
    """
    A readable name for a location.

    Uses the saved name if there is one, otherwise the campus or a
    known place (from `places`, a {name: (lat, lng)} dict) if the
    point is next to it, otherwise the raw coordinates.
    """

    if name and name.strip():
        return name.strip()

    if distance_km(lat, lng, CAMPUS_LAT, CAMPUS_LNG) <= NAME_MATCH_KM:
        return CAMPUS_NAME

    nearest_name, nearest_km = None, NAME_MATCH_KM

    for place_name, (p_lat, p_lng) in (places or {}).items():
        km = distance_km(lat, lng, p_lat, p_lng)
        if km <= nearest_km:
            nearest_name, nearest_km = place_name, km

    if nearest_name:
        return nearest_name

    return f"{lat:.4f}, {lng:.4f}"


def _weekday_factor(trip_day, today):
    """Same weekday counts most; weekday vs weekend counts least."""

    if trip_day.weekday() == today.weekday():
        return 2.0

    if (trip_day.weekday() < 5) == (today.weekday() < 5):
        return 1.0

    return 0.4


def _time_factor(trip_minutes, now_minutes):
    """Trips around the current time of day count more."""

    gap = abs(trip_minutes - now_minutes)
    gap = min(gap, 1440 - gap)  # wrap around midnight

    if gap <= 120:
        return 1.5

    if gap <= 300:
        return 1.0

    return 0.6


def _same_route(a, b):
    return (
        distance_km(a["source_lat"], a["source_lng"],
                    b["source_lat"], b["source_lng"]) <= CLUSTER_KM
        and distance_km(a["dest_lat"], a["dest_lng"],
                        b["dest_lat"], b["dest_lng"]) <= CLUSTER_KM
    )


def _parse_trip(row):
    """Turn a history row into a plain dict, or None if it is unusable."""

    try:
        hour, minute = str(row["trip_time"]).split(":")[:2]

        return {
            "day": date.fromisoformat(row["trip_date"]),
            "minutes": int(hour) * 60 + int(minute),
            "source_name": row["source_name"],
            "source_lat": row["source_lat"],
            "source_lng": row["source_lng"],
            "dest_name": row["dest_name"],
            "dest_lat": row["dest_lat"],
            "dest_lng": row["dest_lng"],
        }

    except (KeyError, ValueError, TypeError):
        return None


def _format_minutes(minutes):
    return f"{int(minutes) // 60:02d}:{int(minutes) % 60:02d}"


def _build(route, label_source, label_dest, typical_time,
           times, reason, score, origin):
    return {
        "source_name": route["source_name"],
        "source_lat": route["source_lat"],
        "source_lng": route["source_lng"],
        "source_label": label_source,
        "dest_name": route["dest_name"],
        "dest_lat": route["dest_lat"],
        "dest_lng": route["dest_lng"],
        "dest_label": label_dest,
        "typical_time": typical_time,
        "times": times,
        "reason": reason,
        "score": round(score, 2),
        "origin": origin,
    }


# =========================================================
# MAIN FUNCTION
# =========================================================

def get_suggestions(
    history,
    now=None,
    home=None,
    places=None,
    limit=MAX_SUGGESTIONS
):
    """
    Suggest routes for `now` (default: the current time).

    history -- the user's past trips for ONE role (rows or dicts with
               trip_date, trip_time, source_*, dest_*)
    home    -- optional (name, lat, lng) of the user's home
    places  -- optional {name: (lat, lng)} used to name map-click points

    Returns a list of suggestion dicts, best first (at most `limit`).
    Each has source_/dest_ name, lat, lng and label, typical_time
    ("HH:MM" or None), times (days this route was used), reason,
    score and origin ("history" or "home").
    """

    now = now or datetime.now()
    today = now.date()
    now_minutes = now.hour * 60 + now.minute

    # ---- group similar past trips into routes -------------------
    trips = [t for t in map(_parse_trip, history) if t is not None]
    trips.sort(key=lambda t: t["day"], reverse=True)  # newest first

    routes = []

    for trip in trips:

        age_days = (today - trip["day"]).days

        if age_days < 0:  # dated in the future: ignore
            continue

        weight = (
            0.5 ** (age_days / HALF_LIFE_DAYS)
            * _weekday_factor(trip["day"], today)
            * _time_factor(trip["minutes"], now_minutes)
        )

        for route in routes:
            if _same_route(route["rep"], trip):
                break
        else:
            # first (= most recent) trip is the route's representative
            route = {
                "rep": trip,
                "score": 0.0,
                "days": set(),
                "same_weekday_days": set(),
                "minutes": [],
            }
            routes.append(route)

        route["score"] += weight
        route["days"].add(trip["day"])
        route["minutes"].append(trip["minutes"])

        if trip["day"].weekday() == today.weekday():
            route["same_weekday_days"].add(trip["day"])

    routes = [r for r in routes if r["score"] >= MIN_SCORE]
    routes.sort(key=lambda r: r["score"], reverse=True)

    # ---- turn them into suggestions -----------------------------
    suggestions = []

    for route in routes[:limit]:

        rep = route["rep"]
        times = len(route["days"])
        weekday_times = len(route["same_weekday_days"])

        if weekday_times >= 2:
            reason = (
                "You usually take this route on "
                f"{WEEKDAY_NAMES[today.weekday()]}s"
            )
        elif times >= 3:
            reason = f"You've taken this route {times} times recently"
        else:
            reason = "Based on your recent trip"

        suggestions.append(
            _build(
                rep,
                label_for(rep["source_name"], rep["source_lat"],
                          rep["source_lng"], places),
                label_for(rep["dest_name"], rep["dest_lat"],
                          rep["dest_lng"], places),
                _format_minutes(median(route["minutes"])),
                times,
                reason,
                route["score"],
                "history",
            )
        )

    # ---- fallback from the home location ------------------------
    if home is not None and len(suggestions) < limit:

        home_name, home_lat, home_lng = home

        campus = {
            "name": CAMPUS_NAME, "lat": CAMPUS_LAT, "lng": CAMPUS_LNG
        }
        home_point = {
            "name": home_name or "Home", "lat": home_lat, "lng": home_lng
        }

        if now.hour < MORNING_UNTIL_HOUR:
            start, end = home_point, campus
            reason = "Your morning commute from home"
        else:
            start, end = campus, home_point
            reason = "Your trip back home"

        route = {
            "source_name": start["name"],
            "source_lat": start["lat"],
            "source_lng": start["lng"],
            "dest_name": end["name"],
            "dest_lat": end["lat"],
            "dest_lng": end["lng"],
        }

        already_suggested = any(
            _same_route(route, {
                "source_lat": s["source_lat"], "source_lng": s["source_lng"],
                "dest_lat": s["dest_lat"], "dest_lng": s["dest_lng"],
            })
            for s in suggestions
        )

        if not already_suggested:
            suggestions.append(
                _build(
                    route, start["name"], end["name"],
                    None, 0, reason, 0.0, "home"
                )
            )

    return suggestions
