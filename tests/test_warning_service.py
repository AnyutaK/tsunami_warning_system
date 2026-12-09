
import pytest
import xml.etree.ElementTree as ET

from backend.services.warning_service import (
    parse_cap
)

SAMPLE_CAP = """
<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">
    <identifier>synthetic-test-001</identifier>
    <sender>test@example.invalid</sender>
    <sent>2026-01-01T12:00:00+00:00</sent>
    <status>Test</status>
    <msgType>Alert</msgType>
    <scope>Public</scope>
    <info>
        <language>en-US</language>
        <event>Synthetic tsunami test</event>
        <urgency>Unknown</urgency>
        <severity>Unknown</severity>
        <certainty>Unknown</certainty>
        <headline>TEST MESSAGE ONLY</headline>
        <description>Parser unit test.</description>
        <area>
            <areaDesc>Synthetic test area</areaDesc>
        </area>
    </info>
</alert>
"""


def test_parse_identifier():
    result = parse_cap(SAMPLE_CAP, "NTWC")

    assert result["identifier"] == (
        "synthetic-test-001"
    )


def test_preserve_test_status():
    result = parse_cap(SAMPLE_CAP, "NTWC")

    assert result["status"] == "Test"


def test_parse_information():
    result = parse_cap(SAMPLE_CAP, "PTWC")

    assert result["information"][0]["event"] == (
        "Synthetic tsunami test"
    )


def test_parse_area():
    result = parse_cap(SAMPLE_CAP, "NTWC")

    assert result["information"][0]["areas"][0][
        "description"
    ] == "Synthetic test area"


def test_missing_metadata():
    with pytest.raises(ValueError):
        parse_cap("<alert></alert>", "NTWC")


def test_invalid_xml():
    with pytest.raises(ET.ParseError):
        parse_cap("<invalid", "NTWC")


def test_cancellation_preserved():
    cancellation = SAMPLE_CAP.replace(
        "<msgType>Alert</msgType>",
        "<msgType>Cancel</msgType>"
    )

    result = parse_cap(cancellation, "NTWC")

    assert result["message_type"] == "Cancel"


def test_missing_expiration():
    result = parse_cap(SAMPLE_CAP, "NTWC")

    assert result["information"][0]["expires"] is None
