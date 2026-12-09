
import streamlit as st
import pandas as pd
import numpy as np
import requests
import plotly.graph_objects as go

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Advanced Propagation",
    page_icon="🌊",
    layout="wide"
)

st.title("Advanced Tsunami Propagation")

st.caption(
    "Numerical ocean travel-time modelling "
    "using NOAA bathymetry"
)

st.warning(
    "Educational simulation only. "
    "Not an operational tsunami forecast. "
    "Do not use these results for evacuation "
    "or emergency decisions."
)

REGIONS = {
    "Indian Ocean": (
        "indian_ocean", 3.3, 95.8
    ),
    "Bay of Bengal": (
        "bay_of_bengal", 12.0, 88.0
    ),
    "Arabian Sea": (
        "arabian_sea", 15.0, 65.0
    ),
    "Western Pacific": (
        "western_pacific", 30.0, 145.0
    )
}

region = st.sidebar.selectbox(
    "Simulation region",
    list(REGIONS)
)

region_id, default_lat, default_lon = (
    REGIONS[region]
)


source_mode = st.sidebar.radio(
    "Source selection",
    [
        "Custom coordinates",
        "Historical earthquake",
        "Recent earthquake"
    ]
)

source_key = "custom"

if source_mode == "Historical earthquake":
    try:
        response = requests.get(
            f"{API_URL}/history/presets",
            timeout=20
        )
        response.raise_for_status()

        presets = [
            event for event in response.json()
            if event["region"] == region_id
        ]

        if not presets:
            st.info(
                "No historical presets for this region."
            )
            st.stop()

        selected = st.sidebar.selectbox(
            "Historical event",
            presets,
            format_func=lambda event: event["name"]
        )

        default_lat = selected["latitude"]
        default_lon = selected["longitude"]
        source_key = selected["name"]

        st.sidebar.caption(
            f"{selected['date']} | "
            f"M{selected['magnitude']}"
        )

    except (requests.RequestException, ValueError):
        st.error("Historical presets unavailable.")
        st.stop()

elif source_mode == "Recent earthquake":
    bounds = {
        "indian_ocean": (-40, 30, 20, 120),
        "bay_of_bengal": (0, 25, 75, 100),
        "arabian_sea": (0, 30, 40, 80),
        "western_pacific": (-30, 50, 110, 179)
    }

    south, north, west, east = bounds[region_id]

    try:
        response = requests.get(
            f"{API_URL}/earthquakes/",
            params={
                "period": "week",
                "min_magnitude": 4
            },
            timeout=30
        )

        response.raise_for_status()

        events = [
            event for event in response.json()
            if south <= event["latitude"] <= north
            and west <= event["longitude"] <= east
        ]

        if not events:
            st.info("No matching recent earthquakes.")
            st.stop()

        selected = st.sidebar.selectbox(
            "Recent earthquake",
            events,
            format_func=lambda event: (
                f"M{event['magnitude']} — "
                f"{event['location']}"
            )
        )

        default_lat = selected["latitude"]
        default_lon = selected["longitude"]
        source_key = selected["id"]

        st.sidebar.caption(
            "Hypothetical wave source only. "
            "Selecting an earthquake does not imply "
            "that it generated a tsunami."
        )

    except (requests.RequestException, ValueError):
        st.error("Recent earthquake data unavailable.")
        st.stop()


with st.sidebar.form("simulation_controls"):
    latitude = st.number_input(
        "Source latitude",
        -90.0,
        90.0,
        default_lat,
        key=f"lat_{region}_{source_key}"
    )

    longitude = st.number_input(
        "Source longitude",
        0.0,
        179.0,
        default_lon,
        key=f"lon_{region}_{source_key}"
    )

    stride = st.selectbox(
        "Grid resolution",
        [60, 30, 15],
        index=1,
        format_func=lambda x: (
            f"{x / 60:g} degrees"
        )
    )

    submitted = st.form_submit_button(
        "Run numerical simulation",
        use_container_width=True
    )


@st.cache_data(ttl=86400, max_entries=4)
def run_simulation(
    latitude,
    longitude,
    region,
    stride
):
    response = requests.get(
        f"{API_URL}/propagation/simulate",
        params={
            "latitude": latitude,
            "longitude": longitude,
            "region": region,
            "stride": stride
        },
        timeout=240
    )

    if not response.ok:
        try:
            detail = response.json().get(
                "detail",
                "Simulation failed"
            )
        except ValueError:
            detail = "Simulation failed"

        raise ValueError(detail)

    return response.json()


if submitted:
    st.session_state.pop(
        "propagation_result",
        None
    )

    with st.spinner(
        "Calculating ocean travel-time field..."
    ):
        try:
            st.session_state[
                "propagation_result"
            ] = run_simulation(
                latitude,
                longitude,
                region_id,
                stride
            )

        except (
            requests.RequestException,
            ValueError
        ) as exc:
            st.error(str(exc))
            st.stop()


result = st.session_state.get(
    "propagation_result"
)

if (
    result is None
    or result["region"] != region_id
):
    st.info(
        "Select your parameters and run "
        "a numerical simulation."
    )
    st.stop()

df = pd.DataFrame(result["points"])

df["arrival_hours"] = (
    df["arrival_minutes"] / 60
)

source = result["source"]

st.caption(
    f"Sampled source: "
    f"{source['latitude']:.3f}, "
    f"{source['longitude']:.3f} | "
    f"Resolution: "
    f"{result['resolution_degrees']:g} degrees"
)

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Grid cells",
    f"{result['total_cells']:,}"
)

c2.metric(
    "Reachable ocean cells",
    f"{result['reachable_cells']:,}"
)

c3.metric(
    "Source ocean depth",
    f"{source['ocean_depth_m']:,.0f} m"
)

c4.metric(
    "Processing time",
    f"{result['processing_seconds']} s"
)

st.divider()

elapsed_hours = st.slider(
    "Simulation elapsed time (hours)",
    min_value=0.0,
    max_value=24.0,
    value=3.0,
    step=0.25
)

view = st.radio(
    "Map visualisation",
    [
        "Propagation progress",
        "Travel-time contours",
        "Ocean depth"
    ],
    horizontal=True
)

arrival_grid = df.pivot(
    index="latitude",
    columns="longitude",
    values="arrival_hours"
).sort_index().sort_index(axis=1)

depth_grid = df.pivot(
    index="latitude",
    columns="longitude",
    values="ocean_depth_m"
).sort_index().sort_index(axis=1)

fig = go.Figure()

# Background ocean and land grid

fig.add_trace(
    go.Heatmap(
        x=depth_grid.columns,
        y=depth_grid.index,
        z=np.where(
            depth_grid.values > 0,
            1,
            0
        ),
        colorscale=[
            [0, "#665C4D"],
            [1, "#102B3B"]
        ],
        showscale=False,
        hoverinfo="skip"
    )
)

if view == "Propagation progress":
    reached = arrival_grid.where(
        arrival_grid <= elapsed_hours
    )

    fig.add_trace(
        go.Heatmap(
            x=reached.columns,
            y=reached.index,
            z=reached.values,
            colorscale="Turbo",
            zmin=0,
            zmax=max(elapsed_hours, 0.25),
            colorbar=dict(
                title="Travel time (h)"
            ),
            hovertemplate=(
                "Lat: %{y:.2f}<br>"
                "Lon: %{x:.2f}<br>"
                "Model time: %{z:.2f} h"
                "<extra></extra>"
            )
        )
    )

elif view == "Travel-time contours":
    fig.add_trace(
        go.Contour(
            x=arrival_grid.columns,
            y=arrival_grid.index,
            z=arrival_grid.values,
            colorscale="Turbo",
            connectgaps=False,
            contours=dict(
                start=0,
                end=24,
                size=1,
                showlabels=True
            ),
            colorbar=dict(
                title="Travel time (h)"
            )
        )
    )

else:
    ocean_depth = depth_grid.where(
        depth_grid > 0
    )

    fig.add_trace(
        go.Heatmap(
            x=ocean_depth.columns,
            y=ocean_depth.index,
            z=ocean_depth.values,
            colorscale="Blues",
            colorbar=dict(
                title="Depth (m)"
            )
        )
    )

fig.add_trace(
    go.Scatter(
        x=[source["longitude"]],
        y=[source["latitude"]],
        mode="markers",
        marker=dict(
            size=14,
            color="#EF4444",
            symbol="star"
        ),
        name="Hypothetical source"
    )
)

coastal_points = pd.DataFrame(
    result.get("coastal_estimates", [])
)

if not coastal_points.empty:
    fig.add_trace(
        go.Scatter(
            x=coastal_points["longitude"],
            y=coastal_points["latitude"],
            mode="markers",
            text=coastal_points["name"],
            marker=dict(
                size=7,
                color="#F8FAFC",
                symbol="diamond",
                line=dict(
                    color="#071520",
                    width=1
                )
            ),
            hovertemplate=(
                "%{text}<br>"
                "Coastal reference location"
                "<extra></extra>"
            ),
            name="Coastal locations"
        )
    )

fig.update_layout(
    height=650,
    template="plotly_dark",
    paper_bgcolor="#071520",
    plot_bgcolor="#071520",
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

# Propagation statistics

reached_count = int(
    (
        df["arrival_hours"] <= elapsed_hours
    ).sum()
)

reachable_count = result[
    "reachable_cells"
]

percentage = (
    reached_count / reachable_count * 100
    if reachable_count
    else 0
)

st.subheader("Simulation progress")

st.progress(
    min(percentage / 100, 1.0)
)

st.write(
    f"{reached_count:,} of "
    f"{reachable_count:,} reachable grid "
    f"cells reached in the model."
)

st.caption(
    "This percentage measures grid cells, "
    "not geographical area or population."
)

st.divider()

st.subheader("Coastal Reference Locations")

st.warning(
    "These are experimental travel times to "
    "sampled offshore grid cells, not predicted "
    "arrival times at cities. Never use them "
    "for emergency or evacuation decisions."
)

coastal = pd.DataFrame(
    result.get("coastal_estimates", [])
)

if coastal.empty:
    st.info(
        "No coastal reference locations "
        "within this simulation region."
    )

else:
    available = coastal[
        coastal["travel_time_minutes"].notna()
    ].copy()

    if not available.empty:
        available["travel_time_hours"] = (
            available["travel_time_minutes"] / 60
        )

        available["location"] = (
            available["name"]
            + ", "
            + available["country"]
        )

        coastal_chart = go.Figure(
            go.Bar(
                x=available["travel_time_hours"],
                y=available["location"],
                orientation="h",
                marker=dict(
                    color=available["travel_time_hours"],
                    colorscale="Viridis"
                ),
                hovertemplate=(
                    "%{y}<br>"
                    "Model travel time: %{x:.2f} h"
                    "<extra></extra>"
                )
            )
        )

        coastal_chart.update_layout(
            height=max(350, len(available) * 35),
            template="plotly_dark",
            paper_bgcolor="#071520",
            plot_bgcolor="#102636",
            xaxis_title="Modelled travel time (hours)",
            yaxis=dict(autorange="reversed")
        )

        st.plotly_chart(
            coastal_chart,
            use_container_width=True
        )

    st.dataframe(
        coastal[
            [
                "name",
                "country",
                "travel_time_minutes",
                "sample_distance_km",
                "sample_depth_m",
                "status"
            ]
        ],
        hide_index=True,
        use_container_width=True,
        column_config={
            "name": "Reference location",
            "country": "Country",
            "travel_time_minutes": st.column_config.NumberColumn(
                "Offshore model time (min)",
                format="%.1f"
            ),
            "sample_distance_km": "Sample distance (km)",
            "sample_depth_m": "Sample depth (m)",
            "status": "Model status"
        }
    )

    st.download_button(
        "Export coastal model results",
        coastal.to_csv(index=False),
        "coastal_model_results.csv",
        "text/csv"
    )

st.divider()


st.subheader("Numerical model")

st.latex(r"c = \sqrt{gh}")

st.latex(
    r"t_{ij} = "
    r"\frac{d_{ij}}{2}"
    r"\left(\frac{1}{c_i}"
    r"+\frac{1}{c_j}\right)"
)

st.write(
    "Dijkstra's algorithm computes minimum "
    "travel times across connected ocean cells. "
    "Local water depth determines wave speed."
)

st.caption(result["limitations"])

st.download_button(
    "Export numerical simulation",
    df.to_csv(index=False),
    "propagation_simulation.csv",
    "text/csv"
)

st.divider()
st.subheader("Animated Propagation Playback")

if st.button("Generate animated simulation"):
    with st.spinner("Generating animation frames..."):
        animation = go.Figure()

        times = np.arange(0, 24.5, 0.5)

        def make_frame(hours):
            reached = arrival_grid.where(
                arrival_grid <= hours
            )

            return go.Heatmap(
                x=reached.columns,
                y=reached.index,
                z=reached.values,
                colorscale="Turbo",
                zmin=0,
                zmax=24,
                colorbar=dict(
                    title="Travel time (h)"
                )
            )

        animation.add_trace(
            go.Heatmap(
                x=depth_grid.columns,
                y=depth_grid.index,
                z=np.where(
                    depth_grid.values > 0,
                    1,
                    0
                ),
                colorscale=[
                    [0, "#665C4D"],
                    [1, "#102B3B"]
                ],
                showscale=False,
                hoverinfo="skip"
            )
        )

        animation.add_trace(make_frame(0))

        animation.add_trace(
            go.Scatter(
                x=[source["longitude"]],
                y=[source["latitude"]],
                mode="markers",
                marker=dict(
                    size=12,
                    color="#EF4444",
                    symbol="star"
                ),
                name="Source"
            )
        )

        animation.frames = [
            go.Frame(
                data=[make_frame(float(hours))],
                traces=[1],
                name=f"{hours:g}"
            )
            for hours in times
        ]

        animation.update_layout(
            height=600,
            template="plotly_dark",
            paper_bgcolor="#071520",
            xaxis_title="Longitude",
            yaxis_title="Latitude",
            updatemenus=[
                dict(
                    type="buttons",
                    buttons=[
                        dict(
                            label="Play",
                            method="animate",
                            args=[
                                None,
                                {
                                    "frame": {
                                        "duration": 300,
                                        "redraw": True
                                    },
                                    "fromcurrent": True,
                                    "transition": {
                                        "duration": 0
                                    }
                                }
                            ]
                        ),
                        dict(
                            label="Pause",
                            method="animate",
                            args=[
                                [None],
                                {
                                    "mode": "immediate",
                                    "frame": {
                                        "duration": 0,
                                        "redraw": False
                                    }
                                }
                            ]
                        )
                    ]
                )
            ],
            sliders=[
                dict(
                    currentvalue=dict(
                        prefix="Model elapsed hours: "
                    ),
                    steps=[
                        dict(
                            label=f"{hours:g}",
                            method="animate",
                            args=[
                                [f"{hours:g}"],
                                {
                                    "mode": "immediate",
                                    "frame": {
                                        "duration": 0,
                                        "redraw": True
                                    }
                                }
                            ]
                        )
                        for hours in times
                    ]
                )
            ]
        )

        animation.update_yaxes(
            scaleanchor="x",
            scaleratio=1
        )

        st.plotly_chart(
            animation,
            use_container_width=True
        )

        st.caption(
            "Accelerated playback of an experimental "
            "travel-time field, not a live tsunami."
        )
