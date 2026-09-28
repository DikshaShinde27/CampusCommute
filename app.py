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
        m=folium.Map(location=[SIES_GST_LAT,SIES_GST_LON],
                    zoom_start=14,
                    tiles = "OpenStreetMap"  )
        #campus landmark marker
        folium.Marker(
        [SIES_GST_LAT,SIES_GST_LON], 
        popup="SIES GST, Nerul Campus",
        icon=folium.Icon(color="green", icon="university", prefix='fa')
        ).add_to(m)
        #display selected pickup marker
        if st.session_state["pickup_coords"]:
            folium.Marker(
            st.session_state["pickup_coords"],
            popup="Selected Pickup Location",
            icon=folium.Icon(color="blue", icon="car", prefix='fa')
        ).add_to(m)

        #render map canvas and capture click events
        map_out = st_folium(
        m,
        width="100%",
        height=450,
        key="rider_map_canvas")
        #process click events from map canvas
        if map_out and map_out.get("last_clicked"):
            lat=map_out["last_clicked"]["lat"]
            lon=map_out["last_clicked"]["lng"]
            st.session_state["pickup_coords"] = (lat, lon)
            
    with col_form:
        st.write("###Trip Details")
        email = st.text_input("Institutional Email ID",placeholder="student@sies.edu.in",key="rider_email")

        if st.session_state["pickup_coords"]:
            p_lat,p_lon=st.session_state["pickup_coords"]
            st.write(f"**Selected Pickup Location:** {p_lat:.4f}, {p_lon:.4f}")
        else:
            st.info("👈 Click any point on the map to set your pickup location.")

        destination = st.selectbox("Destination",["SIES GST Campus, Nerul","Custom Location"])
        search_btn = st.button("🔍 Search for Rides",type="primary",use_container_width=True)

#---tab2:driver offer
with tab_driver:
    st.subheader("Publish a Ride Offer")
    d_col1,d_col2 = st.columns(2)

    with d_col1:
        driver_email = st.text_input("Driver SIES Email ID",placeholder="driver@sies.edu.in",key="driver_email_input")
        start_location = st.text_input("Start Location(eg:Thane Station/Panvel)",key="driver_start")
        seats = st.number_input("Available Seats",min_value=1,max_value=6,step=1,value=3)

    with d_col2:
        dept_time = st.time_input("Departure Time")
        mileage = st.number_input("Vehicle Mileage (km/l)",min_value=5.0,max_value=40.0,step=0.5,value=15.0)
        fuel_price = st.number_input("Fuel price (₹/l)",min_value=80.0,max_value=150.0,value=104.0)

    publish_btn = st.button("🚘 Publish Ride Offer",type="primary",use_container_width=True)
    if publish_btn:
        st.success("✅ Ride offer published successfully! Passengers can now find your ride.")
