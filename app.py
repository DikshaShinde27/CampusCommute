import streamlit as st
import folium
from streamlit_folium import st_folium
from datetime import date

from db import (
    add_user,
    get_user_by_email,
    add_ride,
    get_available_rides
)

from matching_engine import (
    calculate_distance_km,
    is_pickup_on_route
)

from fares import (
    calculate_fuel_cost,
    calculate_cost_per_passenger
)

from geocoding import (
    search_places,
    GeocodingError
)


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Smart Campus Commute",
    page_icon="🚗",
    layout="wide"
)


# =========================================================
# CONSTANTS
# =========================================================

SIES_GST_LAT = 19.0368
SIES_GST_LON = 73.0158

# Maximum destination difference allowed for matching
DESTINATION_THRESHOLD_KM = 2.0


# =========================================================
# SESSION STATE
# =========================================================

if "pickup_coords" not in st.session_state:
    st.session_state["pickup_coords"] = None

if "dropoff_coords" not in st.session_state:
    st.session_state["dropoff_coords"] = None

if "driver_start_coords" not in st.session_state:
    st.session_state["driver_start_coords"] = None

if "driver_destination_coords" not in st.session_state:
    st.session_state["driver_destination_coords"] = None

if "last_rider_click" not in st.session_state:
    st.session_state["last_rider_click"] = None

if "last_destination_click" not in st.session_state:
    st.session_state["last_destination_click"] = None

if "last_driver_click" not in st.session_state:
    st.session_state["last_driver_click"] = None

if "pickup_name" not in st.session_state:
    st.session_state["pickup_name"] = None

if "dropoff_name" not in st.session_state:
    st.session_state["dropoff_name"] = None


# =========================================================
# LOCATION SEARCH HELPERS
# =========================================================

def cached_search(query):
    """Search for places (not cached, so failed lookups are never remembered)."""
    return search_places(query)


def apply_search_result(key, coords_key, name_key, text_widget_key):
    """
    Button callback: copy the chosen search result into session state.
    Runs before the next rerun, so it may also update text-input values.
    """

    results = st.session_state.get(f"{key}_results", [])
    index = st.session_state.get(f"{key}_choice")

    if index is None or index >= len(results):
        return

    place = results[index]

    st.session_state[coords_key] = (place["lat"], place["lng"])

    if name_key:
        st.session_state[name_key] = place["short_name"]

    if text_widget_key:
        st.session_state[text_widget_key] = place["short_name"]


def location_search(
    label,
    key,
    coords_key,
    name_key=None,
    text_widget_key=None
):
    """
    Reusable search box: type a place, pick a result,
    and store it as the selected location.
    """

    query = st.text_input(
        f"🔎 Search {label}",
        placeholder="e.g. Vashi Railway Station",
        key=f"{key}_query"
    )

    if st.button(
        f"Search {label}",
        key=f"{key}_search_btn",
        use_container_width=True
    ):

        st.session_state.pop(f"{key}_choice", None)

        if not query.strip():

            st.session_state[f"{key}_results"] = []
            st.warning("Type a place name to search.")

        else:

            try:
                with st.spinner("Searching..."):
                    st.session_state[f"{key}_results"] = (
                        cached_search(query.strip())
                    )

                if not st.session_state[f"{key}_results"]:
                    st.info(
                        "No places found. Try a more specific "
                        "name or click on the map instead."
                    )

            except GeocodingError as error:
                st.session_state[f"{key}_results"] = []
                st.error(str(error))

    results = st.session_state.get(f"{key}_results", [])

    if results:

        st.selectbox(
            "Matching places",
            options=list(range(len(results))),
            format_func=lambda i: results[i]["label"],
            key=f"{key}_choice"
        )

        st.button(
            "📍 Use this location",
            key=f"{key}_use_btn",
            on_click=apply_search_result,
            args=(key, coords_key, name_key, text_widget_key),
            use_container_width=True
        )


# =========================================================
# TITLE
# =========================================================

st.title("🚗 Smart Campus Commute")
st.caption("Institutional Carpooling & Fuel Cost Optimizer")


# =========================================================
# TABS
# =========================================================

tab_rider, tab_driver = st.tabs(
    [
        "🔍 Find a Ride (Passenger)",
        "🚘 Offer a Ride (Driver)"
    ]
)


# =========================================================
# PASSENGER TAB
# =========================================================

with tab_rider:

    st.subheader("Passenger Route Matching")

    col_map, col_form = st.columns([2, 1])

    # -----------------------------------------------------
    # PASSENGER PICKUP MAP
    # -----------------------------------------------------

    with col_map:

        location_search(
            "pickup location",
            key="pickup_search",
            coords_key="pickup_coords",
            name_key="pickup_name"
        )

        st.write(
            "**...or click on the map to select your pickup location:**"
        )

        if st.session_state["pickup_coords"]:
            rider_center = list(st.session_state["pickup_coords"])
            rider_zoom = 15
        else:
            rider_center = [SIES_GST_LAT, SIES_GST_LON]
            rider_zoom = 14

        rider_map = folium.Map(
            location=rider_center,
            zoom_start=rider_zoom,
            tiles="OpenStreetMap"
        )

        folium.Marker(
            [
                SIES_GST_LAT,
                SIES_GST_LON
            ],
            popup="SIES GST, Nerul Campus",
            icon=folium.Icon(
                color="green",
                icon="university",
                prefix="fa"
            )
        ).add_to(rider_map)

        if st.session_state["pickup_coords"]:

            folium.Marker(
                st.session_state["pickup_coords"],
                popup="Selected Pickup Location",
                icon=folium.Icon(
                    color="blue",
                    icon="car",
                    prefix="fa"
                )
            ).add_to(rider_map)

        rider_map_out = st_folium(
            rider_map,
            width="100%",
            height=450,
            key="rider_map_canvas"
        )

        # Process new pickup click
        if rider_map_out and rider_map_out.get("last_clicked"):

            lat = rider_map_out["last_clicked"]["lat"]
            lon = rider_map_out["last_clicked"]["lng"]

            clicked = (lat, lon)

            if clicked != st.session_state["last_rider_click"]:

                st.session_state["pickup_coords"] = clicked
                st.session_state["pickup_name"] = None
                st.session_state["last_rider_click"] = clicked

                st.rerun()


    # -----------------------------------------------------
    # PASSENGER FORM
    # -----------------------------------------------------

    with col_form:

        st.write("### Trip Details")

        email = st.text_input(
            "Institutional Email ID",
            placeholder="student@sies.edu.in",
            key="rider_email"
        )

        if st.session_state["pickup_coords"]:

            p_lat, p_lon = st.session_state["pickup_coords"]

            pickup_label = (
                st.session_state["pickup_name"]
                or f"{p_lat:.4f}, {p_lon:.4f}"
            )

            st.write(
                f"**Selected Pickup:** {pickup_label}"
            )

        else:

            st.info(
                "👈 Click the map to select your pickup location."
            )

        destination = st.selectbox(
            "Destination",
            [
                "SIES GST Campus, Nerul",
                "Custom Location"
            ]
        )


        # -------------------------------------------------
        # CUSTOM DESTINATION
        # -------------------------------------------------

        if destination == "Custom Location":

            location_search(
                "drop-off location",
                key="dropoff_search",
                coords_key="dropoff_coords",
                name_key="dropoff_name"
            )

            st.write(
                "**...or click the destination map to select "
                "your drop-off location:**"
            )

            if st.session_state["dropoff_coords"]:
                dest_center = list(st.session_state["dropoff_coords"])
                dest_zoom = 15
            else:
                dest_center = [SIES_GST_LAT, SIES_GST_LON]
                dest_zoom = 14

            destination_map = folium.Map(
                location=dest_center,
                zoom_start=dest_zoom,
                tiles="OpenStreetMap"
            )

            if st.session_state["dropoff_coords"]:

                folium.Marker(
                    st.session_state["dropoff_coords"],
                    popup="Selected Drop-off",
                    icon=folium.Icon(
                        color="red",
                        icon="flag",
                        prefix="fa"
                    )
                ).add_to(destination_map)

            destination_map_out = st_folium(
                destination_map,
                width="100%",
                height=350,
                key="destination_map_canvas"
            )

            if (
                destination_map_out
                and destination_map_out.get("last_clicked")
            ):

                lat = destination_map_out["last_clicked"]["lat"]
                lon = destination_map_out["last_clicked"]["lng"]

                clicked = (lat, lon)

                if clicked != st.session_state["last_destination_click"]:

                    st.session_state["dropoff_coords"] = clicked
                    st.session_state["dropoff_name"] = None
                    st.session_state["last_destination_click"] = clicked

                    st.rerun()

        else:

            st.session_state["dropoff_coords"] = (
                SIES_GST_LAT,
                SIES_GST_LON
            )

        if st.session_state["dropoff_coords"]:

            d_lat, d_lon = st.session_state["dropoff_coords"]

            dropoff_label = (
                st.session_state["dropoff_name"]
                if destination == "Custom Location"
                and st.session_state["dropoff_name"]
                else f"{d_lat:.4f}, {d_lon:.4f}"
            )

            st.write(
                f"**Selected Destination:** {dropoff_label}"
            )


        # -------------------------------------------------
        # RESET PASSENGER LOCATION
        # -------------------------------------------------

        if st.button(
            "🔄 Reset Passenger Locations",
            use_container_width=True
        ):

            st.session_state["pickup_coords"] = None
            st.session_state["dropoff_coords"] = None
            st.session_state["pickup_name"] = None
            st.session_state["dropoff_name"] = None
            st.session_state["last_rider_click"] = None
            st.session_state["last_destination_click"] = None

            st.rerun()


        # -------------------------------------------------
        # SEARCH FOR RIDES
        # -------------------------------------------------

        search_btn = st.button(
            "🔍 Search for Rides",
            type="primary",
            use_container_width=True
        )


        if search_btn:

            if not email:

                st.warning(
                    "Please enter your institutional email ID."
                )

            elif not email.lower().endswith("@sies.edu.in"):

                st.error(
                    "Please use a valid SIES institutional email."
                )

            elif not st.session_state["pickup_coords"]:

                st.warning(
                    "Please select your pickup location."
                )

            else:

                # Find or create passenger
                passenger = get_user_by_email(email)

                if passenger is None:

                    passenger_name = email.split("@")[0]

                    passenger_id = add_user(
                        passenger_name,
                        email
                    )

                else:

                    passenger_id = passenger["user_id"]


                pickup = st.session_state["pickup_coords"]
                passenger_destination = (
                    st.session_state["dropoff_coords"]
                )

                rides = get_available_rides()

                matching_rides = []

                for ride in rides:

                    # Skip rides without coordinates
                    if (
                        ride["source_lat"] is None
                        or ride["source_lng"] is None
                        or ride["destination_lat"] is None
                        or ride["destination_lng"] is None
                    ):
                        continue


                    driver_start = (
                        ride["source_lat"],
                        ride["source_lng"]
                    )

                    driver_destination = (
                        ride["destination_lat"],
                        ride["destination_lng"]
                    )


                    # Check pickup near driver's route
                    pickup_matches = is_pickup_on_route(
                        driver_start,
                        driver_destination,
                        pickup
                    )


                    # Check passenger destination
                    destination_distance = calculate_distance_km(
                        passenger_destination,
                        driver_destination
                    )

                    destination_matches = (
                        destination_distance
                        <= DESTINATION_THRESHOLD_KM
                    )


                    if pickup_matches and destination_matches:

                        matching_rides.append(
                            (
                                ride,
                                destination_distance
                            )
                        )


                # -------------------------------------------------
                # DISPLAY MATCHES
                # -------------------------------------------------

                st.write("## 🚗 Matching Rides")


                if not matching_rides:

                    st.info(
                        "No matching rides found yet. "
                        "Try another pickup location or "
                        "check again after a driver publishes a ride."
                    )

                else:

                    st.success(
                        f"Found {len(matching_rides)} matching ride(s)! 🎉"
                    )


                    for ride, destination_distance in matching_rides:

                        st.markdown("---")

                        st.write(
                            f"### 🚘 Ride #{ride['ride_id']}"
                        )

                        st.write(
                            "**Driver:**",
                            ride["driver_id"]
                        )

                        st.write(
                            "**Route:**",
                            f"{ride['source']} → "
                            f"{ride['destination']}"
                        )

                        st.write(
                            "**Departure:**",
                            ride["ride_time"]
                        )

                        st.write(
                            "**Available Seats:**",
                            ride["available_seats"]
                        )


                        # Calculate route distance
                        route_distance = calculate_distance_km(
                            (
                                ride["source_lat"],
                                ride["source_lng"]
                            ),
                            (
                                ride["destination_lat"],
                                ride["destination_lng"]
                            )
                        )


                        fuel_cost = calculate_fuel_cost(
                            route_distance,
                            ride["mileage"],
                            ride["fuel_price"]
                        )


                        passenger_cost = calculate_cost_per_passenger(
                            route_distance,
                            ride["mileage"],
                            ride["fuel_price"],
                            ride["available_seats"]
                        )


                        st.write(
                            f"**Approx. Route Distance:** "
                            f"{route_distance} km"
                        )

                        st.write(
                            f"**Estimated Fuel Cost:** "
                            f"₹{fuel_cost}"
                        )

                        st.write(
                            f"**Approx. Cost Per Passenger:** "
                            f"₹{passenger_cost}"
                        )

                        st.write(
                            f"**Destination Difference:** "
                            f"{destination_distance} km"
                        )

                        st.info(
                            "This ride matches your pickup route "
                            "and destination."
                        )


# =========================================================
# DRIVER TAB
# =========================================================

with tab_driver:

    st.subheader("Publish a Ride Offer")

    d_col1, d_col2 = st.columns(2)


    # -----------------------------------------------------
    # DRIVER DETAILS
    # -----------------------------------------------------

    with d_col1:

        driver_email = st.text_input(
            "Driver SIES Email ID",
            placeholder="driver@sies.edu.in",
            key="driver_email_input"
        )

        start_location = st.text_input(
            "Start Location "
            "(eg: Thane Station/Panvel)",
            key="driver_start"
        )

        destination_location = st.text_input(
            "Destination Location "
            "(eg: SIES GST Campus, Nerul)",
            key="driver_destination"
        )

        seats = st.number_input(
            "Available Seats",
            min_value=1,
            max_value=6,
            step=1,
            value=3
        )


    # -----------------------------------------------------
    # TRIP DETAILS
    # -----------------------------------------------------

    with d_col2:

        dept_time = st.time_input(
            "Departure Time"
        )

        mileage = st.number_input(
            "Vehicle Mileage (km/l)",
            min_value=5.0,
            max_value=40.0,
            step=0.5,
            value=15.0
        )

        fuel_price = st.number_input(
            "Fuel Price (₹/l)",
            min_value=80.0,
            max_value=150.0,
            value=104.0
        )


    # -----------------------------------------------------
    # DRIVER ROUTE MAP
    # -----------------------------------------------------

    st.write("## Driver Route Map")

    st.write(
        "Search for your start and destination, or click the "
        "map once for the start and once for the destination."
    )

    s_col1, s_col2 = st.columns(2)

    with s_col1:
        location_search(
            "start location",
            key="driver_start_search",
            coords_key="driver_start_coords",
            text_widget_key="driver_start"
        )

    with s_col2:
        location_search(
            "destination",
            key="driver_dest_search",
            coords_key="driver_destination_coords",
            text_widget_key="driver_destination"
        )

    if st.session_state["driver_start_coords"]:
        driver_center = list(st.session_state["driver_start_coords"])
        driver_zoom = 13
    else:
        driver_center = [SIES_GST_LAT, SIES_GST_LON]
        driver_zoom = 13

    driver_map = folium.Map(
        location=driver_center,
        zoom_start=driver_zoom,
        tiles="OpenStreetMap"
    )


    # Campus marker
    folium.Marker(
        [
            SIES_GST_LAT,
            SIES_GST_LON
        ],
        popup="SIES GST, Nerul Campus",
        icon=folium.Icon(
            color="green",
            icon="university",
            prefix="fa"
        )
    ).add_to(driver_map)


    # Driver start marker
    if st.session_state["driver_start_coords"]:

        folium.Marker(
            st.session_state["driver_start_coords"],
            popup="Driver Start",
            icon=folium.Icon(
                color="blue",
                icon="play",
                prefix="fa"
            )
        ).add_to(driver_map)


    # Driver destination marker
    if st.session_state["driver_destination_coords"]:

        folium.Marker(
            st.session_state["driver_destination_coords"],
            popup="Driver Destination",
            icon=folium.Icon(
                color="red",
                icon="flag",
                prefix="fa"
            )
        ).add_to(driver_map)


    driver_map_out = st_folium(
        driver_map,
        width="100%",
        height=450,
        key="driver_route_map"
    )


    # -----------------------------------------------------
    # PROCESS DRIVER MAP CLICK
    # -----------------------------------------------------

    if driver_map_out and driver_map_out.get("last_clicked"):

        lat = driver_map_out["last_clicked"]["lat"]
        lon = driver_map_out["last_clicked"]["lng"]

        clicked = (lat, lon)

        if clicked != st.session_state["last_driver_click"]:

            # First click = starting location
            if st.session_state["driver_start_coords"] is None:

                st.session_state["driver_start_coords"] = clicked

            # Second click = destination
            elif st.session_state["driver_destination_coords"] is None:

                st.session_state["driver_destination_coords"] = clicked

            else:

                st.info(
                    "Both locations are already selected. "
                    "Use the Reset Driver Route button "
                    "to choose new locations."
                )

            st.session_state["last_driver_click"] = clicked

            st.rerun()


    # -----------------------------------------------------
    # DISPLAY DRIVER COORDINATES
    # -----------------------------------------------------

    if st.session_state["driver_start_coords"]:

        st.write(
            f"**Start Coordinates:** "
            f"{st.session_state['driver_start_coords'][0]:.4f}, "
            f"{st.session_state['driver_start_coords'][1]:.4f}"
        )

    else:

        st.info(
            "Click the map to select the driver's "
            "starting location."
        )


    if st.session_state["driver_destination_coords"]:

        st.write(
            f"**Destination Coordinates:** "
            f"{st.session_state['driver_destination_coords'][0]:.4f}, "
            f"{st.session_state['driver_destination_coords'][1]:.4f}"
        )

    else:

        st.info(
            "Click the map again to select the driver's "
            "destination."
        )


    # -----------------------------------------------------
    # RESET DRIVER ROUTE
    # -----------------------------------------------------

    if st.button(
        "🔄 Reset Driver Route",
        use_container_width=True
    ):

        st.session_state["driver_start_coords"] = None
        st.session_state["driver_destination_coords"] = None
        st.session_state["last_driver_click"] = None

        st.rerun()


    # -----------------------------------------------------
    # PUBLISH RIDE
    # -----------------------------------------------------

    publish_btn = st.button(
        "🚘 Publish Ride Offer",
        type="primary",
        use_container_width=True
    )


    if publish_btn:

        if not driver_email:

            st.warning(
                "Please enter your institutional email."
            )

        elif not driver_email.lower().endswith(
            "@sies.edu.in"
        ):

            st.error(
                "Please use your SIES institutional email."
            )

        elif not start_location:

            st.warning(
                "Please enter the driver's start location."
            )

        elif not destination_location:

            st.warning(
                "Please enter the driver's destination."
            )

        elif not st.session_state["driver_start_coords"]:

            st.warning(
                "Please select the driver's starting "
                "location on the map."
            )

        elif not st.session_state["driver_destination_coords"]:

            st.warning(
                "Please select the driver's destination "
                "on the map."
            )

        else:

            # -------------------------------------------------
            # FIND OR CREATE DRIVER
            # -------------------------------------------------

            driver = get_user_by_email(
                driver_email
            )


            if driver is None:

                driver_name = driver_email.split("@")[0]

                driver_id = add_user(
                    driver_name,
                    driver_email
                )

            else:

                driver_id = driver["user_id"]


            # -------------------------------------------------
            # GET COORDINATES
            # -------------------------------------------------

            start_lat, start_lng = (
                st.session_state["driver_start_coords"]
            )

            destination_lat, destination_lng = (
                st.session_state["driver_destination_coords"]
            )


            # -------------------------------------------------
            # SAVE RIDE
            # -------------------------------------------------

            ride_id = add_ride(
                driver_id=driver_id,
                source=start_location,
                source_lat=start_lat,
                source_lng=start_lng,
                destination=destination_location,
                destination_lat=destination_lat,
                destination_lng=destination_lng,
                ride_date=date.today().isoformat(),
                ride_time=dept_time.strftime("%H:%M:%S"),
                available_seats=seats,
                mileage=mileage,
                fuel_price=fuel_price
            )


            # -------------------------------------------------
            # SUCCESS MESSAGE
            # -------------------------------------------------

            st.success(
                f"✅ Ride published successfully! "
                f"Ride ID: {ride_id}"
            )


            st.write("## 🚘 Published Ride Details")

            st.write(
                "**Driver Email:**",
                driver_email
            )

            st.write(
                "**Start:**",
                start_location
            )

            st.write(
                "**Destination:**",
                destination_location
            )

            st.write(
                "**Available Seats:**",
                seats
            )

            st.write(
                "**Departure:**",
                dept_time
            )

            st.write(
                "**Mileage:**",
                mileage,
                "km/l"
            )

            st.write(
                "**Fuel Price:**",
                f"₹{fuel_price}/l"
            )

            st.write(
                "**Start Coordinates:**",
                st.session_state["driver_start_coords"]
            )

            st.write(
                "**Destination Coordinates:**",
                st.session_state["driver_destination_coords"]
            )

