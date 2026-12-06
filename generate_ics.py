from datetime import datetime, timedelta
from pathlib import Path
import re
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo
import xml.etree.ElementTree as ET

XML_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.xml"
DOSSIER = Path("docs")
DOSSIER.mkdir(exist_ok=True)
SORTIE = DOSSIER / "ff_rouge_paris.ics"

tz_ff = ZoneInfo("America/New_York")
tz_paris = ZoneInfo("Europe/Paris")


def escape_ics_text(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def parse_ff_datetime(date_str: str, time_str: str) -> datetime | None:
    cleaned_time = re.sub(r"\s+", "", time_str).upper()
    if not date_str or not cleaned_time:
        return None
    if any(token in cleaned_time for token in ("ALLDAY", "TENTATIVE", "TBD")):
        return None

    for fmt in ("%m-%d-%Y %I:%M%p", "%m-%d-%Y %H:%M"):
        try:
            dt_naive = datetime.strptime(f"{date_str} {cleaned_time}", fmt)
            return dt_naive.replace(tzinfo=tz_ff).astimezone(tz_paris)
        except ValueError:
            continue
    return None


req = Request(
    XML_URL,
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    },
)
with urlopen(req, timeout=20) as resp:
    xml_data = resp.read()

root = ET.fromstring(xml_data)

lignes = [
    "BEGIN:VCALENDAR",
    "PRODID:-//FF Rouge Auto//FR",
    "VERSION:2.0",
    "CALSCALE:GREGORIAN",
    "X-WR-CALNAME:Forex Factory Rouge (Paris)",
    "X-WR-TIMEZONE:Europe/Paris",
]

for idx, ev in enumerate(root.findall("event"), start=1):
    impact = (ev.findtext("impact") or "").strip()
    if impact != "High":
        continue

    title = (ev.findtext("title") or "").strip()
    country = (ev.findtext("country") or "").strip()
    date_str = (ev.findtext("date") or "").strip()
    time_str = (ev.findtext("time") or "").strip()
    forecast = (ev.findtext("forecast") or "").strip()
    previous = (ev.findtext("previous") or "").strip()

    dt_paris = parse_ff_datetime(date_str, time_str)
    if dt_paris is None:
        continue

    dt_end_paris = dt_paris + timedelta(minutes=30)

    dt_stamp = datetime.now(ZoneInfo("UTC")).strftime("%Y%m%dT%H%M%SZ")
    dt_start = dt_paris.strftime("%Y%m%dT%H%M%S")
    dt_end = dt_end_paris.strftime("%Y%m%dT%H%M%S")

    summary_raw = f"🔴 {country} - {title}".strip()
    description_raw = (
        f"Impact: High\nForecast: {forecast or '-'}\nPrevious: {previous or '-'}"
    )

    lignes.extend(
        [
            "BEGIN:VEVENT",
            f"UID:ff-high-{idx}-{dt_start}@ffauto",
            f"DTSTAMP:{dt_stamp}",
            f"SUMMARY:{escape_ics_text(summary_raw)}",
            f"DESCRIPTION:{escape_ics_text(description_raw)}",
            f"DTSTART;TZID=Europe/Paris:{dt_start}",
            f"DTEND;TZID=Europe/Paris:{dt_end}",
            "END:VEVENT",
        ]
    )

lignes.append("END:VCALENDAR")
SORTIE.write_text("\r\n".join(lignes) + "\r\n", encoding="utf-8")
