import math
from geopy.distance import geodesic
from shapely.geometry import LineString, Point

# Radius threshold in meters for pickup/dropoff deviation
DEFAULT_BUFFER_THRESHOLD_METERS = 250.0


def calculate_haversine_distance(coord1: tuple, coord2: tuple) -> float:
    """
    Calculates point-to-point geodesic distance in meters between two (lat, lng) tuples.
    Concept: Haversine Equation / Geodesic Distance
    """
    return geodesic(coord1, coord2).meters


def is_point_near_route(
    route_coords: list, target_coord: tuple, threshold_meters: float = DEFAULT_BUFFER_THRESHOLD_METERS
) -> bool:
    """
    Verifies if a target coordinate (pickup/dropoff) falls within the spatial
    corridor of the driver's route polyline.
    """
    if len(route_coords) < 2:
        return False

    # Convert coordinates to Shapely Points and LineString
    route_line = LineString([(lng, lat) for lat, lng in route_coords])
    target_point = Point(target_coord[1], target_coord[0])

    # Find closest point on line to target
    nearest_point_on_line = route_line.interpolate(route_line.project(target_point))

    # Calculate actual distance in meters between target and line projection
    closest_coord = (nearest_point_on_line.y, nearest_point_on_line.x)
    deviation_distance = calculate_haversine_distance(target_coord, closest_coord)

    return deviation_distance <= threshold_meters


def evaluate_ride_match(
    driver_route: list,
    rider_pickup: tuple,
    rider_dropoff: tuple,
    threshold_meters: float = DEFAULT_BUFFER_THRESHOLD_METERS
) -> dict:
    """
    Evaluates complete ride validity:
    1. Is pickup near route corridor?
    2. Is dropoff near route corridor?
    3. Does pickup happen BEFORE dropoff along travel vector?
    """
    route_line = LineString([(lng, lat) for lat, lng in driver_route])
    
    pickup_point = Point(rider_pickup[1], rider_pickup[0])
    dropoff_point = Point(rider_dropoff[1], rider_dropoff[0])

    # Check 1 & 2: Buffer Corridor Proximity
    pickup_valid = is_point_near_route(driver_route, rider_pickup, threshold_meters)
    dropoff_valid = is_point_near_route(driver_route, rider_dropoff, threshold_meters)

    if not (pickup_valid and dropoff_valid):
        return {"is_match": False, "reason": "Pickup or Drop-off lies outside route buffer corridor."}

    # Check 3: Direction Vector Ordering
    pickup_pos = route_line.project(pickup_point)
    dropoff_pos = route_line.project(dropoff_point)

    if pickup_pos >= dropoff_pos:
        return {"is_match": False, "reason": "Direction Conflict: Drop-off precedes pickup along route."}

    # Calculate extra detour distance added for the driver
    total_direct_distance = calculate_haversine_distance(driver_route[0], driver_route[-1])
    pickup_detour = calculate_haversine_distance(rider_pickup, (route_line.interpolate(pickup_pos).y, route_line.interpolate(pickup_pos).x))

    return {
        "is_match": True,
        "reason": "Valid Match Found!",
        "pickup_distance_meters": round(pickup_detour, 2),
        "total_route_distance_km": round(total_direct_distance / 1000.0, 2)
    }