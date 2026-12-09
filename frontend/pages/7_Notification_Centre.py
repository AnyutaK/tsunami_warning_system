
import streamlit as st
import requests
import pandas as pd

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Notification Centre",
    page_icon="🔔",
    layout="wide"
)

st.title("Notification Centre")

st.caption(
    "Bulletin subscriptions, email delivery "
    "and notification history"
)

st.warning(
    "Unofficial educational bulletin relay. "
    "Not an emergency notification service. "
    "Delivery is not guaranteed."
)


def api_request(method, endpoint, **kwargs):
    response = requests.request(
        method,
        f"{API_URL}/notifications{endpoint}",
        timeout=40,
        **kwargs
    )

    response.raise_for_status()
    return response.json()


try:
    status = api_request("GET", "/status")

except (requests.RequestException, ValueError):
    st.error("Notification backend unavailable.")
    st.stop()


if status["email_enabled"]:
    st.info("SMTP email delivery enabled")
else:
    st.info(
        "Preview mode enabled. "
        "No actual emails will be sent."
    )

c1, c2, c3, c4 = st.columns(4)

c1.metric("Emails sent", status["Sent"])
c2.metric("Preview records", status["Preview"])
c3.metric("Failed deliveries", status["Failed"])
c4.metric("Pending", status["Pending"])

st.divider()

subscribe_tab, manage_tab, history_tab, test_tab = (
    st.tabs([
        "Subscribe",
        "Manage subscriptions",
        "Notification history",
        "Test delivery"
    ])
)

with subscribe_tab:

    st.subheader("Create a subscription")

    with st.form("subscription_form"):

        email = st.text_input("Email address")

        center = st.selectbox(
            "Warning centre preference",
            ["ALL", "NTWC", "PTWC"],
            format_func=lambda value: {
                "ALL": "All supported centres",
                "NTWC": "National Tsunami Warning Center",
                "PTWC": "Pacific Tsunami Warning Center"
            }[value]
        )

        consent = st.checkbox(
            "I own this email address and understand "
            "that this is an experimental bulletin relay."
        )

        submitted = st.form_submit_button(
            "Create subscription"
        )

    if submitted:
        if not consent:
            st.error("Consent is required.")

        elif not email.strip():
            st.error("Enter an email address.")

        else:
            try:
                api_request(
                    "POST",
                    "/subscribe",
                    json={
                        "email": email,
                        "center": center
                    }
                )

                st.success("Subscription activated.")

            except (requests.RequestException, ValueError):
                st.error(
                    "Subscription could not be created. "
                    "Check your email address."
                )


with manage_tab:

    st.subheader("Manage subscriptions")

    try:
        subscriptions = api_request(
            "GET", "/subscriptions"
        )

        if not subscriptions:
            st.info("No subscriptions created.")

        else:
            for item in subscriptions:

                with st.container(border=True):

                    left, right = st.columns([3, 1])

                    left.write(item["email"])

                    left.caption(
                        f"Centre: {item['center']} | "
                        f"Created: {item['created_at']}"
                    )

                    if item["active"]:

                        left.success("Active")

                        if right.button(
                            "Deactivate",
                            key=f"remove_{item['id']}"
                        ):
                            api_request(
                                "DELETE",
                                f"/subscriptions/{item['id']}"
                            )

                            st.rerun()

                    else:
                        left.caption("Inactive")

    except (requests.RequestException, ValueError):
        st.error("Unable to load subscriptions.")


with history_tab:

    st.subheader("Notification delivery history")

    if st.button("Refresh notification history"):
        st.rerun()

    try:
        history = api_request(
            "GET", "/history"
        )

        if not history:
            st.info(
                "No notification records yet. "
                "Only eligible newly issued bulletins "
                "will generate records."
            )

        else:
            df = pd.DataFrame(history)

            st.dataframe(
                df[
                    [
                        "recipient",
                        "subject",
                        "status",
                        "created_at",
                        "sent_at",
                        "error"
                    ]
                ],
                hide_index=True,
                use_container_width=True
            )

            st.download_button(
                "Export notification history",
                df.to_csv(index=False),
                "notification_history.csv",
                "text/csv"
            )

    except (requests.RequestException, ValueError):
        st.error("Notification history unavailable.")


with test_tab:

    st.subheader("Test notification delivery")

    st.caption(
        "Sends a clearly labelled test message "
        "when SMTP delivery is enabled."
    )

    with st.form("test_email_form"):

        test_email = st.text_input(
            "Your test email address"
        )

        submitted = st.form_submit_button(
            "Run notification test"
        )

    if submitted:
        try:
            result = api_request(
                "POST",
                "/test",
                json={
                    "email": test_email,
                    "center": "ALL"
                }
            )

            if result["status"] == "Preview":
                st.success(
                    "Preview test successful. "
                    "No email was sent."
                )

            elif result["status"] == "Sent":
                st.success(
                    "Test email accepted by SMTP server."
                )

        except (requests.RequestException, ValueError):
            st.error(
                "Notification test failed."
            )
