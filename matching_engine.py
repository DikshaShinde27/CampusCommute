from geopy.distance import geodesic
from shapely.geometry import Point, LineString

def calculate_distance_km(coord1: tuple, coord2: tuple) -> float:
    """Calculates geodesic distance in KM between two (lat, lng) tuples."""
    return round(geodesic(coord1, coord2).km, 2)

def is_pickup_on_route(driver_start: tuple, driver_end: tuple, passenger_pickup: tuple, buffer_km: float = 0.5) -> bool:
    """
    Checks if passenger pickup falls within a buffer zone around the driver's route line.
    Note: 1 degree latitude roughly equals 111 km.
    """
    # Convert lat/lng tuples to Shapely Points (lng, lat) for spatial operations
    p_driver_start = Point(driver_start[1], driver_start[0])
    p_driver_end = Point(driver_end[1], driver_end[0])
    p_passenger = Point(passenger_pickup[1], passenger_pickup[0])
    
    # Create route line
    route_line = LineString([p_driver_start, p_driver_end])
    
    # Convert buffer KM to approximate coordinate degrees (~111km per degree)
    buffer_degrees = buffer_km / 111.0
    
    # Create spatial buffer around route
    route_buffer = route_line.buffer(buffer_degrees)
    
    # Check if passenger pickup point lies inside the buffer
    return route_buffer.contains(p_passenger)