
import streamlit as st
import requests
import pandas as pd

from datetime import datetime, timezone

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Official Tsunami Bulletins",
    page_icon="📡",
    layout="wide"
)

st.title("Official Tsunami Bulletin Centre")

st.caption(
    "Authoritative bulletin aggregation "
    "from NOAA tsunami warning centres"
)

st.warning(
    "This is an unofficial research dashboard. "
    "Messages may be delayed, incomplete, expired "
    "or superseded. Always consult the responsible "
    "warning authority and local emergency services."
)

st.link_button(
    "Visit official tsunami.gov website",
    "https://www.tsunami.gov/"
)

st.sidebar.header("Bulletin controls")

selected_center = st.sidebar.radio(
    "Warning centre",
    ["All centres", "NTWC", "PTWC"]
)


@st.cache_data(ttl=60)
def load_bulletins():
    response = requests.get(
        f"{API_URL}/warnings/",
        timeout=60
    )

    response.raise_for_status()

    return response.json()


if st.sidebar.button("Refresh official bulletins"):
    load_bulletins.clear()

try:
    result = load_bulletins()

except (requests.RequestException, ValueError):
    st.error(
        "Bulletin service unavailable. "
        "Current warning status is unknown."
    )
    st.stop()


st.caption(
    f"Last retrieval attempt: "
    f"{result['checked_at']}"
)

sources = result["sources"]
bulletins = result["bulletins"]

available_sources = sum(
    source["status"] == "Retrieved"
    for source in sources
)

c1, c2, c3 = st.columns(3)

c1.metric(
    "Connected sources",
    f"{available_sources}/{len(sources)}"
)

c2.metric(
    "Retrieved bulletins",
    len(bulletins)
)

c3.metric(
    "Active warning status",
    "Not determined"
)

st.divider()

# Source connectivity

st.subheader("Warning centre connectivity")

columns = st.columns(len(sources))

for column, source in zip(columns, sources):
    with column:
        st.markdown(
            f"#### {source['center']}"
        )

        if source["status"] == "Retrieved":
            st.success("Source retrieved")
        else:
            st.error("Source unavailable")

        st.caption(
            f"Checked: {source['checked_at']}"
        )

st.caption(
    "Successful retrieval does not establish "
    "that the bulletin is current or that "
    "there are no other warnings."
)

st.divider()

# Bulletin metadata

def expiration_status(expires):
    if not expires:
        return "Expiration not supplied"

    try:
        expiration = datetime.fromisoformat(
            expires.replace("Z", "+00:00")
        )

        if expiration.tzinfo is None:
            return "Expiration timezone unknown"

        if expiration <= datetime.now(timezone.utc):
            return "Published expiration passed"

        return "Published expiration not passed"

    except ValueError:
        return "Expiration could not be parsed"


st.subheader("Retrieved official messages")

if selected_center != "All centres":
    bulletins = [
        bulletin for bulletin in bulletins
        if bulletin["center"] == selected_center
    ]

if not bulletins:
    st.info(
        "No messages retrieved for this selection. "
        "This does not mean there is no tsunami threat."
    )

for bulletin in bulletins:
    with st.container(border=True):

        st.markdown(
            f"### {bulletin['center_name']}"
        )

        st.caption(
            f"Issued: {bulletin['sent']}"
        )

        left, middle, right = st.columns(3)

        left.metric(
            "CAP status",
            bulletin["status"] or "Unknown"
        )

        middle.metric(
            "Message type",
            bulletin["message_type"] or "Unknown"
        )

        right.metric(
            "Scope",
            bulletin["scope"] or "Unknown"
        )

        if bulletin["status"] != "Actual":
            st.warning(
                "This message is not marked "
                "as Actual by the issuing source."
            )

        if bulletin["message_type"] == "Cancel":
            st.info(
                "Cancellation message. Consult "
                "the referenced original bulletin."
            )

        for info in bulletin["information"]:

            st.markdown(
                "#### Published event"
            )

            st.write(
                info["event"] or "Not supplied"
            )

            if info["headline"]:
                st.text(info["headline"])

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Published severity",
                info["severity"] or "Unknown"
            )

            c2.metric(
                "Published urgency",
                info["urgency"] or "Unknown"
            )

            c3.metric(
                "Published certainty",
                info["certainty"] or "Unknown"
            )

            st.caption(
                expiration_status(
                    info["expires"]
                )
            )

            st.write(
                "Published expiration:",
                info["expires"] or "Not supplied"
            )

            if info["areas"]:
                st.markdown(
                    "**Published geographical areas**"
                )

                for area in info["areas"]:
                    st.write(
                        area["description"]
                        or "Area not specified"
                    )

            with st.expander(
                "Read published bulletin text"
            ):
                st.text(
                    info["description"]
                    or "Description not supplied"
                )

                if info["instruction"]:
                    st.markdown(
                        "**Published instructions**"
                    )

                    st.text(info["instruction"])

        with st.expander("Technical metadata"):
            st.json(bulletin)

        st.link_button(
            "View original CAP document",
            bulletin["source_url"]
        )

st.divider()

# Source information

st.subheader("Coverage and limitations")

st.write(
    "NTWC: North American and associated "
    "tsunami warning responsibilities."
)

st.write(
    "PTWC: Pacific and Caribbean tsunami "
    "warning responsibilities."
)

st.write(
    "Indian Ocean official bulletin "
    "integration is not yet implemented."
)

st.caption(result["limitations"])

st.link_button(
    "Indian Ocean official source — INCOIS",
    "https://incois.gov.in/"
)

st.download_button(
    "Export source connectivity records",
    pd.DataFrame(sources).to_csv(index=False),
    "warning_source_status.csv",
    "text/csv"
)
