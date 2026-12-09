
import streamlit as st
import requests
import pandas as pd
import plotly.express as px

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Monitoring Archive",
    page_icon="🗄️",
    layout="wide"
)

st.title("Monitoring and Bulletin Archive")

st.caption(
    "Background monitoring, source connectivity "
    "and persistent official bulletin records"
)

st.info(
    "Archived bulletins may be expired or "
    "superseded. This archive does not determine "
    "current tsunami warning conditions."
)


def fetch_endpoint(endpoint, params=None):
    response = requests.get(
        f"{API_URL}{endpoint}",
        params=params,
        timeout=30
    )

    response.raise_for_status()

    return response.json()


@st.fragment(run_every="15s")
def monitoring_dashboard():

    try:
        status = fetch_endpoint(
            "/monitoring/status"
        )

        history = fetch_endpoint(
            "/monitoring/polling-history",
            {"limit": 200}
        )

    except (requests.RequestException, ValueError):
        st.error(
            "Monitoring backend unavailable."
        )
        return

    if status["running"]:
        st.success(
            "Background scheduler running"
        )
    else:
        st.error(
            "Background scheduler stopped"
        )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Archived bulletins",
        status["stored_bulletins"]
    )

    c2.metric(
        "Source retrieval attempts",
        status["polling_attempts"]
    )

    c3.metric(
        "Successful retrievals",
        status["successful_retrievals"]
    )

    c4.metric(
        "Failed retrievals",
        status["failed_retrievals"]
    )

    st.caption(
        f"Polling interval: "
        f"{status['poll_interval_seconds']} seconds"
    )

    st.write(
        "Last recorded poll:",
        status["last_poll"] or "Pending"
    )

    st.write(
        "Next scheduled poll:",
        status["next_poll"] or "Not scheduled"
    )

    st.caption(
        "Scheduler status does not establish "
        "that warning sources are available "
        "or that no warnings exist."
    )

    st.divider()

    st.subheader("Source retrieval history")

    if not history:
        st.info(
            "Waiting for the first polling cycle."
        )
        return

    df = pd.DataFrame(history)

    df["checked_at"] = pd.to_datetime(
        df["checked_at"],
        utc=True
    )

    summary = df.groupby(
        ["center", "status"]
    ).size().reset_index(name="count")

    fig = px.bar(
        summary,
        x="center",
        y="count",
        color="status",
        barmode="group",
        color_discrete_map={
            "Retrieved": "#22C55E",
            "Unavailable": "#EF4444"
        },
        template="plotly_dark"
    )

    fig.update_layout(
        height=350,
        paper_bgcolor="#071520",
        xaxis_title="Warning centre",
        yaxis_title="Retrieval attempts"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.caption(
        "Chart shows the most recent "
        "200 source retrieval records."
    )

    st.dataframe(
        df,
        hide_index=True,
        use_container_width=True
    )


monitoring_dashboard()

st.divider()

# Persistent bulletin archive

st.subheader("Historical Bulletin Archive")

center = st.selectbox(
    "Warning centre",
    ["All centres", "NTWC", "PTWC"]
)

limit = st.selectbox(
    "Maximum records",
    [25, 50, 100, 250, 500],
    index=2
)

if st.button("Refresh bulletin archive"):
    st.rerun()

params = {"limit": limit}

if center != "All centres":
    params["center"] = center

try:
    records = fetch_endpoint(
        "/monitoring/bulletins",
        params
    )

except (requests.RequestException, ValueError):
    st.error("Bulletin archive unavailable.")
    st.stop()

if not records:
    st.info(
        "No bulletins archived yet. "
        "This is not a statement about "
        "current warning conditions."
    )

else:
    archive = pd.DataFrame(records)

    st.dataframe(
        archive[
            [
                "center",
                "sent",
                "status",
                "message_type",
                "headline",
                "first_seen",
                "last_seen"
            ]
        ],
        hide_index=True,
        use_container_width=True
    )

    selected = st.selectbox(
        "Inspect archived bulletin",
        records,
        format_func=lambda item: (
            f"{item['center']} | "
            f"{item['sent']} | "
            f"{item['identifier']}"
        )
    )

    bulletin = selected["payload"]

    with st.container(border=True):

        st.write(
            "Warning centre:",
            bulletin["center_name"]
        )

        st.write(
            "Original issue time:",
            bulletin["sent"]
        )

        st.write(
            "CAP status:",
            bulletin["status"]
        )

        st.write(
            "Message type:",
            bulletin["message_type"]
        )

        for info in bulletin["information"]:

            if info["headline"]:
                st.text(info["headline"])

            if info["description"]:
                st.text(info["description"])

            if info["instruction"]:
                st.caption(
                    "Archived published instructions"
                )
                st.text(info["instruction"])

        with st.expander("Complete archived metadata"):
            st.json(bulletin)

    st.download_button(
        "Export bulletin archive",
        archive.drop(
            columns=["payload"]
        ).to_csv(index=False),
        "bulletin_archive.csv",
        "text/csv"
    )
