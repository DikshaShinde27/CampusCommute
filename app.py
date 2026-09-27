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
st.caption("Pure Python Ride-Pooling System | SIES GST, Nerul")

#layout: 2 columns (left for map, right for interaction)
col_map,col_panel=st.columns([2,1])

with col_map:
    #creating folium map centered at sies gst nerul
    campus_map = folium.Map(
        location=[SIES_GST_LAT,SIES_GST_LON],
        zoom_start=14,
        tiles = "OpenStreetMap"
    )
    #add sies gst campus destination marker to map
    folium.Marker(
        location=[SIES_GST_LAT,SIES_GST_LON], 
        popup="SIES GST, Nerul Campus",
        icon=folium.Icon(color="green", icon="university", prefix='fa')
    ).add_to(campus_map)

    #plot selected pickup marker if set
    if st.session_state["pickup_coords"]:
        folium.Marker(
            location=st.session_state["pickup_coords"],
            popup="Selected Pickup Location",
            icon=folium.Icon(color="blue", icon="car", prefix='fa')
        ).add_to(campus_map)

    #render map canvas and capture click events
    map_data = st_folium(
        campus_map,
        width="100%",
        height=500,
        key="scc_map_canvas")

#process click events from map canvas
if map_data and map_data.get("last_clicked"):
    clicked_lat=map_data["last_clicked"]["lat"]

    clicked_lon=map_data["last_clicked"]["lng"]
    with col_panel:
        st.subheader("📍 Location Selection")
        st.write(f"**Last Clicked:** `{clicked_lat:.5f}, {clicked_lon:.5f}`")

        btn_col1,btn_col2 = st.columns(2)
        if btn_col1.button("Set as Pickup Location"):
            st.session_state["pickup_coords"] = (clicked_lat, clicked_lon)
            st.success("Pickup location set successfully!")
            st.rerun()
        if btn_col2.button("Set as Dropoff Location"):
            st.session_state["dropoff_coords"] = (clicked_lat, clicked_lon)
            st.success("Dropoff location set successfully!")
            st.rerun()

with col_panel:
    st.markdown("---")
    st.subheader("🗺️ Trip Status")

    pickup = st.session_state["pickup_coords"]
    dropoff = st.session_state["dropoff_coords"]

    st.write(f"**Pickup Point:** {f'`{pickup[0]:.5f}, {pickup[1]:.5f}`' if pickup else '❌ Not Set'}")
    st.write(f"**Drop-off Point:** {f'`{dropoff[0]:.5f}, {dropoff[1]:.5f}`' if dropoff else '❌ Not Set'}")

    if st.button("Reset Selection",type = "secondary"):
        st.session_state["pickup_coords"] = None
        st.session_state["dropoff_coords"] = None
        st.success("Pickup and Drop-off locations reset successfully!")
        st.rerun()
