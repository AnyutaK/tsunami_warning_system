
import streamlit as st
import pandas as pd
import plotly.express as px
import requests

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Tsunami Assessment",
    page_icon="🌊",
    layout="wide"
)

st.title("Tsunami Assessment Centre")

st.caption(
    "Experimental seismic screening and event prioritisation"
)

st.warning(
    "Screening priorities are not official warnings "
    "or predictions of tsunami occurrence."
)

st.sidebar.header("Assessment controls")

period = st.sidebar.selectbox(
    "Monitoring period",
    ["hour", "day", "week", "month"],
    index=2
)

min_magnitude = st.sidebar.slider(
    "Minimum magnitude",
    0.0, 9.0, 4.0, 0.5
)

region = st.sidebar.radio(
    "Region",
    ["Global", "Indian Ocean"]
)


@st.cache_data(ttl=60)
def load_assessments(period, min_magnitude):
    response = requests.get(
        f"{API_URL}/assessments/",
        params={
            "period": period,
            "min_magnitude": min_magnitude
        },
        timeout=60
    )

    response.raise_for_status()

    return pd.DataFrame(response.json())


if st.sidebar.button("Refresh assessments"):
    load_assessments.clear()

try:
    df = load_assessments(
        period,
        min_magnitude
    )

except (requests.RequestException, ValueError):
    st.error("Unable to retrieve assessment data.")
    st.stop()

if df.empty:
    st.info("No matching events.")
    st.stop()

if region == "Indian Ocean":
    df = df[
        df["latitude"].between(-65, 30) &
        df["longitude"].between(20, 147)
    ].copy()

if df.empty:
    st.info("No matching regional events.")
    st.stop()

colors = {
    "High": "#EF4444",
    "Elevated": "#F97316",
    "Review": "#EAB308",
    "Routine": "#38BDF8"
}

# Assessment summary

columns = st.columns(4)

for column, priority in zip(columns, colors):
    count = int(
        (df["screening_priority"] == priority).sum()
    )

    column.metric(
        f"{priority} priority",
        count
    )

st.divider()

selected_priorities = st.multiselect(
    "Display screening priorities",
    list(colors.keys()),
    default=list(colors.keys())
)

df = df[
    df["screening_priority"].isin(
        selected_priorities
    )
].copy()

if df.empty:
    st.info("No events match selected priorities.")
    st.stop()

# Interactive assessment map

st.subheader("Global screening map")

df["marker_size"] = (
    df["magnitude"].clip(lower=0.5) ** 2
)

fig = px.scatter_geo(
    df,
    lat="latitude",
    lon="longitude",
    color="screening_priority",
    size="marker_size",
    hover_name="location",
    hover_data=[
        "magnitude",
        "depth_km",
        "offshore"
    ],
    color_discrete_map=colors,
    projection="natural earth",
    size_max=28
)

fig.update_geos(
    showland=True,
    landcolor="#203B48",
    showocean=True,
    oceancolor="#071520",
    showcountries=True,
    countrycolor="#45606C",
    coastlinecolor="#527483",
    bgcolor="#071520"
)

if region == "Indian Ocean":
    fig.update_geos(
        projection_type="equirectangular",
        lataxis_range=[-65, 30],
        lonaxis_range=[20, 147]
    )

fig.update_layout(
    height=550,
    paper_bgcolor="#071520",
    font_color="#E2E8F0",
    margin=dict(l=0, r=0, t=0, b=0)
)

st.plotly_chart(
    fig,
    use_container_width=True
)

# Individual event investigation

st.subheader("Event investigation")

events = df.set_index("id")

selected_id = st.selectbox(
    "Select an earthquake",
    options=events.index.tolist(),
    format_func=lambda event_id: (
        f"M{events.loc[event_id, 'magnitude']} — "
        f"{events.loc[event_id, 'location']}"
    )
)

event = events.loc[selected_id]

c1, c2, c3, c4 = st.columns(4)

c1.metric("Magnitude", event["magnitude"])

c2.metric(
    "Depth",
    f"{event['depth_km']:.1f} km"
)

c3.metric(
    "Epicentre",
    "Offshore" if event["offshore"] else "Onshore"
)

c4.metric(
    "Screening priority",
    event["screening_priority"]
)

st.markdown("#### Assessment factors")

for factor in event["factors"]:
    st.write(f"• {factor}")

st.write(
    "Official warning status:",
    event["official_warning_status"]
)

st.caption(event["limitations"])

if isinstance(event["url"], str):
    st.link_button(
        "View original USGS event",
        event["url"]
    )

st.divider()

# Assessment records

st.subheader("Assessment records")

display_df = df[
    [
        "location",
        "magnitude",
        "depth_km",
        "offshore",
        "screening_priority",
        "official_warning_status"
    ]
]

st.dataframe(
    display_df,
    hide_index=True,
    use_container_width=True
)

st.download_button(
    "Export assessment records",
    display_df.to_csv(index=False),
    "tsunami_assessments.csv",
    "text/csv"
)
