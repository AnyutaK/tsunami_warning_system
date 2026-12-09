
import requests
import xml.etree.ElementTree as ET

from datetime import datetime, timezone

WARNING_CENTERS = {
    "NTWC": {
        "name": "National Tsunami Warning Center",
        "url": (
            "https://www.tsunami.gov/"
            "events/xml/PAAQCAP.xml"
        )
    },
    "PTWC": {
        "name": "Pacific Tsunami Warning Center",
        "url": (
            "https://www.tsunami.gov/"
            "events/xml/PHEBCAP.xml"
        )
    }
}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def parse_cap(xml_content, center):
    root = ET.fromstring(xml_content)

    # Remove XML namespaces
    for element in root.iter():
        element.tag = element.tag.split("}")[-1]

    if root.tag != "alert":
        raise ValueError("Invalid CAP document")

    identifier = root.findtext("identifier")
    sent = root.findtext("sent")

    if not identifier or not sent:
        raise ValueError("Missing CAP metadata")

    information = []

    for info in root.findall("info"):
        areas = []

        for area in info.findall("area"):
            areas.append({
                "description": area.findtext("areaDesc"),
                "polygons": [
                    item.text
                    for item in area.findall("polygon")
                ],
                "circles": [
                    item.text
                    for item in area.findall("circle")
                ]
            })

        information.append({
            "language": info.findtext("language"),
            "event": info.findtext("event"),
            "headline": info.findtext("headline"),
            "severity": info.findtext("severity"),
            "urgency": info.findtext("urgency"),
            "certainty": info.findtext("certainty"),
            "description": info.findtext("description"),
            "instruction": info.findtext("instruction"),
            "effective": info.findtext("effective"),
            "onset": info.findtext("onset"),
            "expires": info.findtext("expires"),
            "web": info.findtext("web"),
            "areas": areas
        })

    return {
        "identifier": identifier,
        "center": center,
        "center_name": WARNING_CENTERS[center]["name"],
        "sender": root.findtext("sender"),
        "sent": sent,
        "status": root.findtext("status"),
        "message_type": root.findtext("msgType"),
        "scope": root.findtext("scope"),
        "references": root.findtext("references"),
        "information": information,
        "source_url": WARNING_CENTERS[center]["url"],
        "retrieved_at": utc_now()
    }


def fetch_center_bulletin(center):
    if center not in WARNING_CENTERS:
        raise ValueError("Unknown warning center")

    response = requests.get(
        WARNING_CENTERS[center]["url"],
        headers={
            "User-Agent": (
                "EducationalTsunamiMonitor/0.1"
            )
        },
        timeout=20
    )

    response.raise_for_status()

    return parse_cap(
        response.content,
        center
    )


def fetch_all_bulletins():
    bulletins = []
    sources = []

    for center in WARNING_CENTERS:
        try:
            bulletin = fetch_center_bulletin(center)

            bulletins.append(bulletin)

            sources.append({
                "center": center,
                "status": "Retrieved",
                "checked_at": utc_now()
            })

        except (
            requests.RequestException,
            ET.ParseError,
            ValueError
        ):
            sources.append({
                "center": center,
                "status": "Unavailable",
                "checked_at": utc_now()
            })

    return {
        "bulletins": bulletins,
        "sources": sources,
        "checked_at": utc_now(),
        "coverage": "NTWC and PTWC latest CAP documents",
        "limitations": (
            "Retrieved messages may be historical, "
            "expired or superseded. These feeds do "
            "not represent a complete inventory "
            "of active tsunami warnings."
        )
    }


if __name__ == "__main__":
    import json

    print(
        json.dumps(
            fetch_all_bulletins(),
            indent=2
        )
    )
