import streamlit as st
import pandas as pd
import plotly.express as px
import requests
import time
from datetime import datetime
import plotly.graph_objects as go

# Page configuration
st.set_page_config(page_title="Airline Demand Dashboard", layout="wide", page_icon="✈️")
st.title("✈️ Real-Time Airline Demand Dashboard (OpenSky API)")

# Cache data with a 5-minute TTL and retry mechanism
@st.cache_data(ttl=300)
def fetch_opensky_departures(airport, begin_offset, end_offset, retries=3):
    for attempt in range(retries):
        try:
            end = int(time.time()) + end_offset
            begin = end + begin_offset
            url = f"https://opensky-network.org/api/flights/departure?airport={airport}&begin={begin}&end={end}"
            headers = {"Accept": "application/json"}
            r = requests.get(url, headers=headers, timeout=10)
            if r.status_code == 404:
                st.warning(f"No data found for {airport}. The airport code or time range may be invalid.")
                return pd.DataFrame()
            r.raise_for_status()
            data = r.json()
            return pd.DataFrame(data) if data else pd.DataFrame()
        except requests.RequestException as e:
            if attempt < retries - 1:
                time.sleep(2)  # Wait before retrying
                continue
            st.error(f"Failed to fetch data after {retries} attempts: {str(e)}. Please try again later.")
            return pd.DataFrame()

# Airport selection
airport_codes = {
    "Sydney (YSSY)": "YSSY",
    "Melbourne (YMML)": "YMML",
    "Brisbane (YBBN)": "YBBN",
    "Perth (YPPH)": "YPPH",
    "Adelaide (YPAD)": "YPAD"
}

# Sidebar controls
st.sidebar.header("Flight Data Filters")
selected_airport = st.sidebar.selectbox("Departure Airport", list(airport_codes.keys()))
time_range = st.sidebar.slider("Time Range (hours)", 1, 24, 6, help="Select the time window for flight data")
icao_code = airport_codes[selected_airport]
st.sidebar.markdown(f"⏱️ Showing departures from the last {time_range} hour(s)")

# Fetch data with loading spinner
with st.spinner(f"Fetching flight data for {selected_airport}..."):
    df = fetch_opensky_departures(icao_code, begin_offset=-time_range * 3600, end_offset=0)

# Data Processing & Visualizations
if df.empty:
    st.error("No flight data available. Try a different airport, time range, or check API availability.")
    total_flights = 0
    top_routes = pd.Series()
    unique_destinations = 0
else:
    # Process data
    df['departure_time'] = pd.to_datetime(df['firstSeen'], unit='s')
    df['arrival_airport'] = df['estArrivalAirport'].fillna("Unknown")
    total_flights = len(df)
    top_routes = df['arrival_airport'].value_counts().head(5)
    unique_destinations = len(df['arrival_airport'].unique())

# Summary metrics
col1, col2, col3 = st.columns(3)
col1.metric("Total Flights", total_flights)
col2.metric("Top Destination", top_routes.index[0] if not top_routes.empty else "N/A")
col3.metric("Unique Destinations", unique_destinations)

# Chart 1: Popular Routes
st.subheader(f"📍 Top Destination Routes from {selected_airport}")
if not top_routes.empty:
    top_routes_df = top_routes.reset_index()
    top_routes_df.columns = ["Destination", "Flights"]
    fig1 = px.bar(
        top_routes_df,
        x="Destination",
        y="Flights",
        title="Top 5 Destination Airports",
        color="Flights",
        color_continuous_scale="Blues",
        text="Flights"
    )
    fig1.update_layout(showlegend=False, xaxis_title="Destination Airport", yaxis_title="Number of Flights")
    st.plotly_chart(fig1, use_container_width=True)
else:
    st.info("No route data available to display.")

# Chart 2: Flight Frequency Over Time
st.subheader("🕒 Flight Frequency Over Time")
if not df.empty:
    time_interval = st.selectbox("Group by", ["1 Minute", "5 Minutes", "15 Minutes"], index=1)
    interval_map = {"1 Minute": "%H:%M", "5 Minutes": "%H:%M", "15 Minutes": "%H:%M"}
    df_grouped = df.groupby(df['departure_time'].dt.strftime(interval_map[time_interval])).size()
    fig2 = px.line(
        x=df_grouped.index,
        y=df_grouped.values,
        labels={'x': 'Time', 'y': 'Number of Flights'},
        title=f"Flight Departures (Grouped by {time_interval})"
    )
    fig2.update_traces(line_color="#1f77b4", mode="lines+markers")
    fig2.update_layout(xaxis_tickangle=45)
    st.plotly_chart(fig2, use_container_width=True)
else:
    st.info("No time-series data available to display.")

# Chart 3: Destination Map
st.subheader("🌍 Destination Map")
if not df.empty:
    airport_coords = {
        "YSSY": (-33.9461, 151.1772), "YMML": (-37.6733, 144.8433), "YBBN": (-27.3842, 153.1175),
        "YPPH": (-31.9403, 115.9669), "YPAD": (-34.9450, 138.5306), "Unknown": (0, 0)
    }
    df['lat'] = df['arrival_airport'].apply(lambda x: airport_coords.get(x, (0, 0))[0])
    df['lon'] = df['arrival_airport'].apply(lambda x: airport_coords.get(x, (0, 0))[1])
    flight_counts = df.groupby('arrival_airport').size().reset_index(name='flights')
    flight_counts['lat'] = flight_counts['arrival_airport'].apply(lambda x: airport_coords.get(x, (0, 0))[0])
    flight_counts['lon'] = flight_counts['arrival_airport'].apply(lambda x: airport_coords.get(x, (0, 0))[1])
    fig3 = px.scatter_geo(
        flight_counts,
        lat="lat",
        lon="lon",
        size="flights",
        hover_name="arrival_airport",
        projection="natural earth",
        title=f"Flight Destinations from {selected_airport}"
    )
    fig3.update_geos(showcountries=True, countrycolor="Gray")
    st.plotly_chart(fig3, use_container_width=True)
else:
    st.info("No destination data available for mapping.")

# Flight Details Table
st.subheader("📋 Flight Details")
if not df.empty:
    display_cols = ['callsign', 'departure_time', 'arrival_airport', 'icao24']
    df_display = df[display_cols].sort_values(by='departure_time', ascending=False)
    df_display['departure_time'] = df_display['departure_time'].dt.strftime('%Y-%m-%d %H:%M:%S')
    st.dataframe(df_display, use_container_width=True)
    # Export Data
    csv = df_display.to_csv(index=False)
    st.download_button(
        label="Download Flight Data as CSV",
        data=csv,
        file_name=f"{icao_code}_flights_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv"
    )
else:
    st.info("No flight details available to display.")

# Total Flights Overview
st.subheader("📊 Total Flights Overview")
st.markdown(f"Chart showing total flights from {selected_airport} in the last {time_range} hour(s)")
if total_flights > 0:
    fig4 = px.bar(
        x=["Total Flights"],
        y=[total_flights],
        labels={'x': 'Metric', 'y': 'Number of Flights'},
        title="Total Flights in Selected Time Range",
        text=[total_flights]
    )
    fig4.update_traces(marker_color="#1f77b4", textposition='auto')
    fig4.update_layout(
        showlegend=False,
        xaxis_title="Metric",
        yaxis_title="Number of Flights",
        yaxis=dict(beginAtZero=True)
    )
else:
    fig4 = go.Figure()
    fig4.add_annotation(
        text="No flights recorded in the selected time range.",
        xref="paper",
        yref="paper",
        showarrow=False,
        font=dict(size=20),
        x=0.5,
        y=0.5
    )
    fig4.update_layout(
        title="Total Flights in Selected Time Range",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        showlegend=False
    )
st.plotly_chart(fig4, use_container_width=True)

# Footer
st.sidebar.markdown("---")
st.sidebar.markdown("Powered by [OpenSky Network API](https://opensky-network.org/)")
st.sidebar.markdown(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")