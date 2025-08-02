# ✈️ Real-Time Airline Demand Dashboard

This project is a **Streamlit-based web application** that visualizes **real-time flight departure data** from the [OpenSky Network API](https://opensky-network.org/). It helps track **airline demand trends** across major Australian airports including:

- Sydney (YSSY)
- Melbourne (YMML)
- Brisbane (YBBN)
- Perth (YPPH)
- Adelaide (YPAD)

## 🚀 Features

- **📊 Summary Metrics:**
  - Total flights
  - Top destination
  - Number of unique destinations

- **📈 Visualizations:**
  - Bar chart of top 5 destination airports
  - Line chart of flight frequency over time (grouped by 1, 5, or 15 minutes)
  - Scatter geo map of flight destinations (WIP: limited to AU)
  - Bar chart of total flights in selected time range

- **🗃️ Flight Details Table:**
  - Callsign
  - Departure time
  - Arrival airport
  - ICAO24 code
  - Export as CSV

- **🧰 Filters:**
  - Select departure airport
  - Time range (1 to 24 hours)
  - Time group granularity (1, 5, or 15 mins)

- **📡 Data Source:**
  - Uses OpenSky REST API with caching (5-min TTL)
  - Built-in retry logic (3 attempts)

---

## 🛠️ Prerequisites

- Python 3.8+
- Streamlit
- Pandas
- Plotly
- Requests

Install all dependencies using:

```bash
pip install streamlit pandas plotly requests
