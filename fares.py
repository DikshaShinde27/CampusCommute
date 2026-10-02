def calculate_fuel_cost(distance_km, mileage, fuel_price):
    """
    Calculate the total fuel cost for a given distance.

    Formula:
        Fuel consumed = distance / mileage
        Fuel cost = fuel consumed × fuel price
    """

    if distance_km < 0:
        raise ValueError("Distance cannot be negative.")

    if mileage <= 0:
        raise ValueError("Mileage must be greater than zero.")

    if fuel_price < 0:
        raise ValueError("Fuel price cannot be negative.")

    fuel_consumed = distance_km / mileage
    fuel_cost = fuel_consumed * fuel_price

    return round(fuel_cost, 2)


def calculate_cost_per_passenger(
    distance_km,
    mileage,
    fuel_price,
    passengers
):
    """
    Calculate fuel cost per passenger.

    The total fuel cost is divided equally among passengers.
    """

    if passengers <= 0:
        raise ValueError("Number of passengers must be greater than zero.")

    total_cost = calculate_fuel_cost(
        distance_km,
        mileage,
        fuel_price
    )

    cost_per_passenger = total_cost / passengers

    return round(cost_per_passenger, 2)