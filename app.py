import streamlit as st
import folium
from streamlit_folium import st_folium
#page configuration
st.set_page_config(
    page_title="Smart Campus Commute",
    page_icon="🚗",
    layout="wide",
)

#sies gst nerul coordinates
SIES_GST_LAT=19.0368
SIES_GST_LON=73.0158

#initializing streamlit session state for coordinates
if "pickup_coords" not in st.session_state:
    st.session_state["pickup_coords"] = None
if "dropoff_coords" not in st.session_state:
    st.session_state["dropoff_coords"] = None
if "driver_start_coords" not in st.session_state:
    st.session_state["driver_start_coords"] = None
if "driver_destination_coords" not in st.session_state:
    st.session_state["driver_destination_coords"] = None

#title and caption
st.title("🚗 Smart Campus Commute")
st.caption("Institutional Carpooling & Fuel Cost Optimizer")

#tab navigation
tab_rider ,tab_driver = st.tabs(["🔍 Find a Ride (Passenger)", "🚘 Offer a Ride (Driver)"])

#--tab1:passenger search
with tab_rider:
    st.subheader("Passenger Route Matching")
    #layout: 2 columns (left for map, right for interaction)
    col_map,col_form=st.columns([2,1])
    
    with col_map:
        #creating folium map centered at sies gst nerul
        st.write("**Click on the map to select your pickup location:**")
        rider_map=folium.Map(location=[SIES_GST_LAT,SIES_GST_LON],
                    zoom_start=14,
                    tiles = "OpenStreetMap"  )
        #campus landmark marker
        folium.Marker(
        [SIES_GST_LAT,SIES_GST_LON], 
        popup="SIES GST, Nerul Campus",
        icon=folium.Icon(color="green", icon="university", prefix='fa')
        ).add_to(rider_map)
        #display selected pickup marker
        if st.session_state["pickup_coords"]:
            folium.Marker(
            st.session_state["pickup_coords"],
            popup="Selected Pickup Location",
            icon=folium.Icon(color="blue", icon="car", prefix='fa')
        ).add_to(rider_map)

        #render map canvas and capture click events
        map_out = st_folium(
        rider_map,
        width="100%",
        height=450,
        key="rider_map_canvas")
        #process click events from map canvas
        if map_out and map_out.get("last_clicked"):
            lat=map_out["last_clicked"]["lat"]
            lon=map_out["last_clicked"]["lng"]
            st.session_state["pickup_coords"] = (lat, lon)
            st.rerun()
    #passenger form        
    with col_form:
        st.write("###Trip Details")
        email = st.text_input("Institutional Email ID",placeholder="student@sies.edu.in",key="rider_email")

        if st.session_state["pickup_coords"]:
            p_lat,p_lon=st.session_state["pickup_coords"]
            st.write(f"**Selected Pickup Location:** {p_lat:.4f}, {p_lon:.4f}")
        else:
            st.info("👈 Click any point on the map to set your pickup location.")

        destination = st.selectbox("Destination",
                                   ["SIES GST Campus, Nerul",
                                    "Custom Location"])
        #search_btn = st.button("🔍 Search for Rides",type="primary",use_container_width=True)
        #for custom destination, show map for drop-off selection
        if destination=="Custom Location":
            st.write("**Click on the map to select your drop-off location:**\nusing the destination map below.")
            #creating folium map for destination selection
            dest_map=folium.Map(location=[SIES_GST_LAT,SIES_GST_LON],
                        zoom_start=14,
                        tiles = "OpenStreetMap"  )
            #display selected drop-off marker
            if st.session_state["dropoff_coords"]:
                folium.Marker(
                st.session_state["dropoff_coords"],
                popup="Selected Drop-off Location",
                icon=folium.Icon(color="red", icon="map-marker", prefix='fa')
            ).add_to(dest_map)
                
            dest_map_out = st_folium(
                dest_map,
                width="100%",
                height=350,
                key="dest_map_canvas"
                )
            if(dest_map_out and dest_map_out.get("last_clicked")):
                d_lat,d_lon=dest_map_out["last_clicked"]["lat"],dest_map_out["last_clicked"]["lng"]
                st.session_state["dropoff_coords"] = (d_lat,d_lon)
        else:
                #campus is the destination
            st.session_state["dropoff_coords"] = (SIES_GST_LAT,SIES_GST_LON)
        if st.session_state["dropoff_coords"]:
                    d_lat,d_lon=st.session_state["dropoff_coords"]
                    st.write(f"**Selected Drop-off Location:** {d_lat:.4f}, {d_lon:.4f}")

        #search button
        search_btn = st.button("🔍 Search for Rides",type="primary",use_container_width=True)
        if search_btn:
            if not email:
                st.warning("Please enter your institutional email ID.")
            elif not email.lower().endswith("@sies.edu.in"):
                st.error("Please enter a valid institutional email ID .")
            elif not st.session_state["pickup_coords"]:
                st.warning("Please select your pickup location on the map.")
            else:
                st.success("✅ Ride search initiated! Matching rides will be displayed below.")

                st.write(
                    "Pickup:",st.session_state["pickup_coords"],
                )
                st.write("Destination:",st.session_state["dropoff_coords"])

#---tab2:driver offer
with tab_driver:
    st.subheader("Publish a Ride Offer")
    d_col1,d_col2 = st.columns(2)

    #basic driver details 
    with d_col1:
        driver_email = st.text_input(
            "Driver SIES Email ID",
            placeholder="driver@sies.edu.in",
            key="driver_email_input"
        )
        start_location = st.text_input(
            "Start Location(eg:Thane Station/Panvel)",
            key="driver_start"
        )
        destination_location = st.text_input(
            "Destination Location(eg:SIES GST Campus, Nerul)",
            key="driver_destination"
        )
        seats = st.number_input(
            "Available Seats",
            min_value=1,
            max_value=6,
            step=1,
            value=3
        )

    #driver trip details
    with d_col2:
        dept_time = st.time_input(
            "Departure Time")
        mileage = st.number_input(
            "Vehicle Mileage (km/l)",
            min_value=5.0,
            max_value=40.0,
            step=0.5,
            value=15.0
        )
        fuel_price = st.number_input(
            "Fuel price (₹/l)",
            min_value=80.0,
            max_value=150.0,
            value=104.0
        )
        #driver route map
    st.write("## Driver Route Map")
    st.write("Click the map once for the starting location and once for the destination")

    driver_map = folium.Map(
        location=[SIES_GST_LAT,SIES_GST_LON],
        zoom_start=13,
        tiles = "OpenStreetMap"  )

    #campus marker
    folium.Marker(
        [SIES_GST_LAT,SIES_GST_LON], 
        popup="SIES GST, Nerul Campus",
        icon=folium.Icon(color="green", icon="university", prefix='fa')
    ).add_to(driver_map)

    #existing start maker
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
    
        # Existing destination marker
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
        # PROCESS DRIVER MAP CLICKS
        # -----------------------------------------------------
    
    if driver_map_out and driver_map_out.get("last_clicked"):
    
            lat = driver_map_out["last_clicked"]["lat"]
            lon = driver_map_out["last_clicked"]["lng"]
    
            if st.session_state["driver_start_coords"] is None:
    
                st.session_state["driver_start_coords"] = (
                    lat,
                    lon
                )
    
            elif st.session_state["driver_destination_coords"] is None:
    
                st.session_state["driver_destination_coords"] = (
                    lat,
                    lon
                )
    
            else:
    
                st.info(
                    "Both locations are already selected. "
                    "Refresh/reset the form if you want to "
                    "choose different locations."
                )
    
            st.rerun()
    
    
        # -----------------------------------------------------
        # DISPLAY SELECTED DRIVER LOCATIONS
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
    
            elif not st.session_state[
                "driver_destination_coords"
            ]:
    
                st.warning(
                    "Please select the driver's destination "
                    "on the map."
                )
    
            else:
    
                st.success(
                    "✅ Ride offer details are ready "
                    "for database integration!"
                )
    
                st.write("### Ride Details")
    
                st.write("Driver:", driver_email)
                st.write("Start:", start_location)
                st.write("Destination:", destination_location)
                st.write("Seats:", seats)
                st.write("Departure:", dept_time)
                st.write("Mileage:", mileage, "km/l")
                st.write("Fuel Price: ₹", fuel_price)
    
                st.write(
                    "Start Coordinates:",
                    st.session_state["driver_start_coords"]
                )
    
                st.write(
                    "Destination Coordinates:",
                    st.session_state[
                        "driver_destination_coords"
                    ]
                )