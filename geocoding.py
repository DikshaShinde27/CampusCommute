from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
from geopy.exc import GeopyError


class GeocodingError(Exception):
    """Raised when the location search service cannot be reached."""


# Nominatim requires an identifying user agent
_geolocator = Nominatim(user_agent="smart_campus_commute_app", timeout=10)

# Nominatim allows at most 1 request per second.
# swallow_exceptions=False so real errors are visible instead of
# looking like "no results found".
_geocode = RateLimiter(
    _geolocator.geocode,
    min_delay_seconds=1,
    swallow_exceptions=False,
)


# Offline fallback: approximate coordinates of common spots around
# the campus. Used when the online search fails or finds nothing.
# (lat, lng) values are approximate - click the map to fine-tune.
LOCAL_PLACES = {
    "SIES Graduate School of Technology, Nerul": (19.0368, 73.0158),
    "Nerul Railway Station": (19.0334, 73.0187),
    "Vashi Railway Station": (19.0771, 72.9987),
    "Sanpada Railway Station": (19.0660, 73.0090),
    "Juinagar Railway Station": (19.0553, 73.0178),
    "Seawoods-Darave Railway Station": (19.0225, 73.0186),
    "CBD Belapur Railway Station": (19.0235, 73.0397),
    "Kharghar Railway Station": (19.0247, 73.0663),
    "Panvel Railway Station": (18.9894, 73.1175),
    "Thane Railway Station": (19.1860, 72.9750),
}


def _short_name(display_name: str) -> str:
    """Keep only the first 3 parts of a long OpenStreetMap address."""
    parts = [p.strip() for p in display_name.split(",")]
    return ", ".join(parts[:3])


def _search_local(query: str) -> list:
    """Match the query against the offline list."""
    words = [
        w for w in query.lower().replace(",", " ").split()
        if w not in ("railway", "station", "rly", "stn")
    ]

    if not words:
        return []

    results = []

    for name, (lat, lng) in LOCAL_PLACES.items():
        if all(w in name.lower() for w in words):
            results.append(
                {
                    "label": f"{name} (approx.)",
                    "short_name": name,
                    "lat": lat,
                    "lng": lng,
                }
            )

    return results


def _query_variants(query: str) -> list:
    """Different phrasings, because Nominatim is picky about wording."""
    variants = [query]

    simple = (
        query.replace("railway station", "station")
        .replace("Railway Station", "station")
    )
    if simple != query:
        variants.append(simple)

    variants.append(f"{query}, Navi Mumbai")
    variants.append(f"{query}, Maharashtra, India")

    # remove duplicates, keep order
    return list(dict.fromkeys(variants))


def search_places(query: str, limit: int = 5) -> list:
    """
    Search for a place by name.

    Returns a list of dicts:
        {"label": full address, "short_name": short name,
         "lat": float, "lng": float}

    Returns an empty list if nothing is found.
    Raises GeocodingError (with the real reason) only if the online
    service failed AND the offline list has no match either.
    """

    query = query.strip()

    if not query:
        return []

    local_results = _search_local(query)
    last_error = None

    for variant in _query_variants(query):

        try:
            locations = _geocode(
                variant,
                exactly_one=False,
                limit=limit,
                country_codes="in",
            )
        except Exception as error:  # network, SSL, HTTP 403/429...
            last_error = error
            break  # service problem - retrying variants won't help

        if locations:
            online_results = [
                {
                    "label": loc.address,
                    "short_name": _short_name(loc.address),
                    "lat": loc.latitude,
                    "lng": loc.longitude,
                }
                for loc in locations
            ]
            return online_results + local_results

    if local_results:
        return local_results

    if last_error is not None:
        raise GeocodingError(
            "Location search service failed: "
            f"{type(last_error).__name__}: {last_error}"
        ) from last_error

    return []
