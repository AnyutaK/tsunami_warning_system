
import streamlit as st
import pandas as pd
import requests
import plotly.express as px
from datetime import datetime, timezone

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Tsunami Monitoring System",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🌊 Global Tsunami Monitoring System")
st.caption("Global seismic intelligence and ocean monitoring")
st.page_link(
    "pages/5_Official_Warnings.py",
    label="View official tsunami bulletins",
    icon="📡"
)
st.sidebar.header("Monitoring controls")

region = st.sidebar.radio(
    "Monitoring region",
    ["Global", "Indian Ocean"]
)

period = st.sidebar.selectbox(
    "Time range",
    ["hour", "day", "week", "month"],
    index=1,
    format_func=lambda x: {
        "hour": "Past hour",
        "day": "Past 24 hours",
        "week": "Past 7 days",
        "month": "Past 30 days"
    }[x]
)

min_magnitude = st.sidebar.slider(
    "Minimum magnitude",
    min_value=0.0,
    max_value=9.0,
    value=2.5,
    step=0.5
)

@st.cache_data(ttl=60)
def load_earthquakes(period, min_magnitude):
    response = requests.get(
        f"{API_URL}/earthquakes/",
        params={
            "period": period,
            "min_magnitude": min_magnitude
        },
        timeout=30
    )
    response.raise_for_status()

    return (
        pd.DataFrame(response.json()),
        datetime.now(timezone.utc)
    )


if st.sidebar.button("Refresh seismic data"):
    load_earthquakes.clear()

try:
    df, fetched_at = load_earthquakes(
        period,
        min_magnitude
    )
except (requests.RequestException, ValueError):
    st.error(
        "Unable to retrieve seismic data. "
        "Check whether the backend is running."
    )
    st.stop()

st.sidebar.caption(
    f"Data retrieved: "
    f"{fetched_at.strftime('%H:%M:%S UTC')}"
)

st.sidebar.caption("Data source: USGS")

st.info(
    "Experimental monitoring platform. "
    "Not an official tsunami warning service."
)

if df.empty:
    st.warning("No earthquakes match your filters.")
    st.stop()

if region == "Indian Ocean":
    df = df[
        (df["latitude"].between(-65, 30)) &
        (df["longitude"].between(20, 147))
    ].copy()

    st.caption(
        "Indian Ocean monitoring uses an "
        "approximate geographical bounding box."
    )

if df.empty:
    st.warning("No earthquakes found in this region.")
    st.stop()

df["time"] = pd.to_datetime(df["time"], utc=True)

def magnitude_category(magnitude):
    if magnitude >= 7:
        return "Major"
    elif magnitude >= 6:
        return "Strong"
    elif magnitude >= 5:
        return "Moderate"
    elif magnitude >= 4:
        return "Light"
    return "Minor"

df["category"] = df["magnitude"].apply(
    magnitude_category
)

df["marker_size"] = df["magnitude"].clip(
    lower=0.5
) ** 2

# Dashboard statistics

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Recorded earthquakes",
    len(df)
)

col2.metric(
    "Maximum magnitude",
    f"M {df['magnitude'].max():.1f}"
)

col3.metric(
    "Shallow earthquakes",
    int((df["depth_km"] <= 70).sum())
)

col4.metric(
    "USGS tsunami flags",
    int((df["tsunami_flag"] == 1).sum())
)

st.caption(
    "A USGS tsunami flag is not a confirmed "
    "tsunami or an official warning."
)

st.divider()

# Global earthquake map

st.subheader(f"{region} seismic activity")

fig = px.scatter_geo(
    df,
    lat="latitude",
    lon="longitude",
    color="category",
    size="marker_size",
    hover_name="location",
    hover_data={
        "magnitude": True,
        "depth_km": True,
        "time": True,
        "latitude": False,
        "longitude": False,
        "marker_size": False
    },
    color_discrete_map={
        "Minor": "#38BDF8",
        "Light": "#22C55E",
        "Moderate": "#FACC15",
        "Strong": "#F97316",
        "Major": "#EF4444"
    },
    projection="natural earth",
    size_max=25
)

fig.update_geos(
    showland=True,
    landcolor="#203B48",
    showocean=True,
    oceancolor="#071520",
    showcountries=True,
    countrycolor="#45606C",
    showcoastlines=True,
    coastlinecolor="#527483",
    bgcolor="#071520",
    showlakes=True,
    lakecolor="#071520"
)

if region == "Indian Ocean":
    fig.update_geos(
        projection_type="equirectangular",
        lataxis_range=[-65, 30],
        lonaxis_range=[20, 147]
    )

fig.update_layout(
    height=600,
    margin=dict(l=0, r=0, t=10, b=0),
    paper_bgcolor="#071520",
    font_color="#E2E8F0",
    legend_title_text="Magnitude category"
)

st.plotly_chart(
    fig,
    use_container_width=True
)

# Seismic analytics

st.subheader("Seismic analytics")

left, right = st.columns(2)

with left:
    magnitude_chart = px.histogram(
        df,
        x="magnitude",
        nbins=20,
        title="Magnitude distribution",
        color_discrete_sequence=["#38BDF8"],
        template="plotly_dark"
    )

    st.plotly_chart(
        magnitude_chart,
        use_container_width=True
    )

with right:
    depth_chart = px.scatter(
        df,
        x="magnitude",
        y="depth_km",
        color="category",
        hover_name="location",
        title="Magnitude vs. depth",
        template="plotly_dark"
    )

    depth_chart.update_yaxes(
        autorange="reversed"
    )

    st.plotly_chart(
        depth_chart,
        use_container_width=True
    )

# Earthquake event feed

st.subheader("Recent seismic events")

display_df = df[
    [
        "time",
        "location",
        "magnitude",
        "depth_km",
        "category",
        "tsunami_flag"
    ]
].sort_values(
    "time",
    ascending=False
)

st.dataframe(
    display_df,
    use_container_width=True,
    hide_index=True,
    column_config={
        "time": "Event time (UTC)",
        "location": "Location",
        "magnitude": "Magnitude",
        "depth_km": "Depth (km)",
        "category": "Classification",
        "tsunami_flag": "USGS tsunami flag"
    }
)

st.download_button(
    label="Export seismic data (CSV)",
    data=display_df.to_csv(index=False),
    file_name="seismic_events.csv",
    mime="text/csv"
)

st.divider()

st.caption(
    "Source: United States Geological Survey | "
    "Experimental tsunami monitoring system"
)
