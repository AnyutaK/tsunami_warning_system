
import streamlit as st
import requests
import plotly.graph_objects as go

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Tsunami Wave Simulator",
    page_icon="🌊",
    layout="wide"
)

st.title("Tsunami Wave Simulator")

st.caption(
    "Scientific modelling and hypothetical "
    "wave propagation experiments"
)

st.warning(
    "Educational simulation only. The model "
    "assumes uniform ocean depth and ignores "
    "land barriers. Do not use for emergency "
    "planning or evacuation decisions."
)

st.sidebar.header("Simulation parameters")

latitude = st.sidebar.number_input(
    "Epicentre latitude",
    min_value=-90.0,
    max_value=90.0,
    value=3.3
)

longitude = st.sidebar.number_input(
    "Epicentre longitude",
    min_value=-180.0,
    max_value=180.0,
    value=95.8
)

ocean_depth = st.sidebar.slider(
    "Assumed ocean depth (m)",
    min_value=10,
    max_value=8000,
    value=4000,
    step=10
)

elapsed_minutes = st.sidebar.slider(
    "Elapsed time (minutes)",
    min_value=0,
    max_value=360,
    value=60,
    step=5
)


@st.cache_data(ttl=300)
def get_simulation(
    latitude,
    longitude,
    ocean_depth,
    elapsed_minutes
):
    response = requests.get(
        f"{API_URL}/simulations/wavefront",
        params={
            "latitude": latitude,
            "longitude": longitude,
            "ocean_depth_m": ocean_depth,
            "elapsed_minutes": elapsed_minutes
        },
        timeout=20
    )

    response.raise_for_status()
    return response.json()


try:
    result = get_simulation(
        latitude,
        longitude,
        ocean_depth,
        elapsed_minutes
    )

except (requests.RequestException, ValueError):
    st.error("Simulation backend unavailable.")
    st.stop()


# Simulation metrics

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Theoretical wave speed",
    f"{result['wave_speed']['speed_kmph']:.1f} km/h"
)

col2.metric(
    "Propagation radius",
    f"{result['wavefront']['radius_km']:.1f} km"
)

col3.metric(
    "Source ocean depth",
    f"{ocean_depth:,} m"
)

col4.metric(
    "Elapsed time",
    f"{elapsed_minutes} min"
)

st.divider()

# Wave propagation map

st.subheader("Theoretical wavefront")

fig = go.Figure()

ring_times = sorted(set([
    elapsed_minutes / 4,
    elapsed_minutes / 2,
    elapsed_minutes * 3 / 4,
    elapsed_minutes
]))

ring_colors = [
    "#164E63",
    "#0891B2",
    "#22D3EE",
    "#67E8F9"
]

try:
    for index, time in enumerate(ring_times):
        ring = get_simulation(
            latitude,
            longitude,
            ocean_depth,
            time
        )

        points = ring["wavefront"]["points"]

        fig.add_trace(
            go.Scattergeo(
                lat=[
                    p["latitude"] for p in points
                ],
                lon=[
                    p["longitude"] for p in points
                ],
                mode="lines",
                line=dict(
                    width=2,
                    color=ring_colors[index]
                ),
                name=f"{time:g} minutes"
            )
        )

except (requests.RequestException, ValueError):
    st.error("Unable to calculate wavefront.")
    st.stop()

fig.add_trace(
    go.Scattergeo(
        lat=[latitude],
        lon=[longitude],
        mode="markers",
        marker=dict(
            size=12,
            color="#EF4444",
            symbol="star"
        ),
        name="Hypothetical epicentre"
    )
)

fig.update_geos(
    projection_type="azimuthal equidistant",
    projection_rotation=dict(
        lat=latitude,
        lon=longitude
    ),
    showland=True,
    landcolor="#203B48",
    showocean=True,
    oceancolor="#071520",
    showcountries=True,
    countrycolor="#45606C",
    showcoastlines=True,
    coastlinecolor="#527483",
    bgcolor="#071520"
)

fig.update_layout(
    height=650,
    paper_bgcolor="#071520",
    font_color="#E2E8F0",
    margin=dict(l=0, r=0, t=0, b=0)
)

st.plotly_chart(
    fig,
    use_container_width=True
)

st.caption(result["limitations"])

st.divider()

# Scientific explanation

st.subheader("Scientific model")

st.latex(r"c = \sqrt{gh}")

st.write(
    "The theoretical propagation speed depends "
    "on water depth and gravitational acceleration."
)

st.latex(r"d = ct")

st.write(
    "The propagation distance is calculated "
    "from theoretical speed and elapsed time."
)

st.info(
    "This model does not calculate wave height "
    "or determine whether an earthquake "
    "actually generates a tsunami."
)
use_real_depth = st.sidebar.checkbox(
    "Use NOAA ocean depth",
    value=False
)

if use_real_depth:
    try:
        response = requests.get(
            f"{API_URL}/bathymetry/point",
            params={
                "latitude": latitude,
                "longitude": longitude
            },
            timeout=40
        )

        response.raise_for_status()
        depth_data = response.json()

        if not depth_data["is_ocean"]:
            st.error(
                "Selected source is not in the ocean."
            )
            st.stop()

        ocean_depth = depth_data["ocean_depth_m"]

        st.sidebar.success(
            f"NOAA depth: {ocean_depth:,.1f} m"
        )

    except (requests.RequestException, ValueError):
        st.error("Real ocean depth unavailable.")
        st.stop()