
import streamlit as st
import pandas as pd
import requests
import plotly.graph_objects as go

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Ocean Explorer",
    page_icon="🌊",
    layout="wide"
)

st.title("Ocean Bathymetry Explorer")

st.caption(
    "Explore real seafloor elevations and "
    "theoretical tsunami propagation speeds."
)

st.info(
    "Source: NOAA ETOPO 2022. "
    "Scientific exploration only."
)

REGIONS = {
    "Indian Ocean": (-40, 30, 20, 120),
    "Bay of Bengal": (0, 25, 75, 100),
    "Arabian Sea": (0, 30, 40, 80),
    "Western Pacific": (-30, 50, 110, 180),
    "Central Pacific": (-40, 40, 180, 240),
    "North Atlantic": (0, 65, 280, 359)
}

st.sidebar.header("Ocean controls")

region = st.sidebar.selectbox(
    "Select ocean region",
    list(REGIONS.keys())
)

resolution = st.sidebar.selectbox(
    "Grid sampling interval",
    [60, 30, 15],
    index=1,
    format_func=lambda x: (
        f"{x / 60:g} degrees"
    )
)

view = st.sidebar.radio(
    "Visualisation",
    [
        "Ocean depth",
        "Surface elevation",
        "Theoretical wave speed"
    ]
)


@st.cache_data(ttl=86400)
def load_grid(bounds, stride):
    south, north, west, east = bounds

    response = requests.get(
        f"{API_URL}/bathymetry/grid",
        params={
            "south": south,
            "north": north,
            "west": west,
            "east": east,
            "stride": stride
        },
        timeout=150
    )

    response.raise_for_status()

    return pd.DataFrame(
        response.json()["points"]
    )


with st.spinner("Loading ocean elevation grid..."):
    try:
        df = load_grid(
            REGIONS[region],
            resolution
        )

    except (requests.RequestException, ValueError):
        st.error(
            "Unable to retrieve NOAA bathymetry data. "
            "Check the backend terminal."
        )
        st.stop()

ocean = df[df["is_ocean"]]

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Sampled grid points",
    f"{len(df):,}"
)

c2.metric(
    "Maximum sampled depth",
    f"{ocean['ocean_depth_m'].max():,.0f} m"
)

c3.metric(
    "Mean sampled ocean depth",
    f"{ocean['ocean_depth_m'].mean():,.0f} m"
)

c4.metric(
    "Maximum theoretical speed",
    f"{ocean['wave_speed_kmph'].max():,.1f} km/h"
)

st.divider()

st.subheader(f"{region} — {view}")

if view == "Ocean depth":
    column = "ocean_depth_m"
    colorscale = "Blues"
    unit = "Depth (m)"

elif view == "Surface elevation":
    column = "elevation_m"
    colorscale = "Earth"
    unit = "Elevation (m)"

else:
    column = "wave_speed_kmph"
    colorscale = "Turbo"
    unit = "Speed (km/h)"

plot_df = df.copy()

if view != "Surface elevation":
    plot_df.loc[
        ~plot_df["is_ocean"],
        column
    ] = float("nan")

grid = plot_df.pivot(
    index="latitude",
    columns="longitude",
    values=column
).sort_index().sort_index(axis=1)

fig = go.Figure(
    go.Heatmap(
        x=grid.columns,
        y=grid.index,
        z=grid.values,
        colorscale=colorscale,
        colorbar=dict(title=unit),
        hovertemplate=(
            "Latitude: %{y:.2f}<br>"
            "Longitude: %{x:.2f}<br>"
            + unit
            + ": %{z:.1f}<extra></extra>"
        )
    )
)

fig.update_layout(
    height=600,
    template="plotly_dark",
    paper_bgcolor="#071520",
    plot_bgcolor="#203B48",
    xaxis_title="Longitude",
    yaxis_title="Latitude"
)

fig.update_yaxes(
    scaleanchor="x",
    scaleratio=1
)

st.plotly_chart(
    fig,
    use_container_width=True
)

st.caption(
    "Grid cells are sampled from NOAA's "
    "elevation model. Small islands and "
    "narrow channels may be unresolved."
)

# Three-dimensional terrain

st.subheader("3D seafloor terrain")

terrain = df.pivot(
    index="latitude",
    columns="longitude",
    values="elevation_m"
).sort_index().sort_index(axis=1)

surface = go.Figure(
    go.Surface(
        x=terrain.columns,
        y=terrain.index,
        z=terrain.values,
        colorscale="Earth",
        colorbar=dict(title="Elevation (m)")
    )
)

surface.update_layout(
    height=650,
    template="plotly_dark",
    paper_bgcolor="#071520",
    scene=dict(
        xaxis_title="Longitude",
        yaxis_title="Latitude",
        zaxis_title="Elevation (m)",
        aspectmode="manual",
        aspectratio=dict(
            x=1.5,
            y=1,
            z=0.4
        )
    )
)

st.plotly_chart(
    surface,
    use_container_width=True
)

st.caption(
    "Vertical scale is exaggerated "
    "for terrain visualisation."
)

# Individual coordinate investigation

st.divider()
st.subheader("Ocean depth lookup")

with st.form("depth_lookup"):
    left, right = st.columns(2)

    latitude = left.number_input(
        "Latitude",
        -90.0,
        90.0,
        0.0
    )

    longitude = right.number_input(
        "Longitude",
        -180.0,
        180.0,
        80.0
    )

    submitted = st.form_submit_button(
        "Retrieve ocean depth"
    )

if submitted:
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

        result = response.json()

        if result["is_ocean"]:
            left, right = st.columns(2)

            left.metric(
                "Ocean depth",
                f"{result['ocean_depth_m']:,.1f} m"
            )

            right.metric(
                "Theoretical wave speed",
                f"{result['wave_speed_kmph']:,.1f} km/h"
            )

        else:
            st.info(
                "Sampled location is classified "
                "as non-ocean."
            )

        st.json(result)

    except (requests.RequestException, ValueError):
        st.error("Depth lookup failed.")

st.download_button(
    "Export bathymetry dataset",
    df.to_csv(index=False),
    f"{region.lower().replace(' ', '_')}_bathymetry.csv",
    "text/csv"
)
