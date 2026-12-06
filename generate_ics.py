from datetime import datetime
from pathlib import Path
from urllib.request import urlopen
from zoneinfo import ZoneInfo
import xml.etree.ElementTree as ET

XML_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.xml"
DOSSIER = Path("docs")
DOSSIER.mkdir(exist_ok=True)
SORTIE = DOSSIER / "ff_rouge_paris.ics"

tz_ff = ZoneInfo("America/New_York")
tz_paris = ZoneInfo("Europe/Paris")

xml_data = urlopen(XML_URL, timeout=20).read()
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

    if not date_str or not time_str or "All Day" in time_str or "Tentative" in time_str:
        continue

    dt_naive = datetime.strptime(f"{date_str} {time_str}", "%m-%d-%Y %I:%M%p")
    dt_paris = dt_naive.replace(tzinfo=tz_ff).astimezone(tz_paris)

    dt_stamp = datetime.now(ZoneInfo("UTC")).strftime("%Y%m%dT%H%M%SZ")
    dt_start = dt_paris.strftime("%Y%m%dT%H%M%S")

    summary = f"🔴 {country} - {title}".strip()
    description = f"Impact: High\\nForecast: {forecast or '-'}\\nPrevious: {previous or '-'}"

    lignes.extend([
        "BEGIN:VEVENT",
        f"UID:ff-high-{idx}-{dt_start}@ffauto",
        f"DTSTAMP:{dt_stamp}",
        f"SUMMARY:{summary}",
        f"DESCRIPTION:{description}",
        f"DTSTART;TZID=Europe/Paris:{dt_start}",
        f"DTEND;TZID=Europe/Paris:{dt_start}",
        "END:VEVENT",
    ])

lignes.append("END:VCALENDAR")
SORTIE.write_text("\r\n".join(lignes) + "\r\n", encoding="utf-8")
