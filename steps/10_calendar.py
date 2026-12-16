"""Puts your next event on the lock screen, and two weeks of them in the Agenda app.

Reads private iCal links (Proton, Google, iCloud, Fastmail: anything that gives you one).
Writes /.rockbox/agenda/next.txt (lock screen) and agenda.txt (the Agenda app).
The lock screen reads its file when the iPod starts up.
"""
import configparser, urllib.request
from datetime import datetime, time, timedelta
from pathlib import Path

COLOURS = ("cream", "rust", "sage", "olive", "indigo", "sand")


def local(value):
    """Any iCal date -> the computer's local time, and whether it's an all-day event."""
    if isinstance(value, datetime):
        return (value.astimezone() if value.tzinfo else value).replace(tzinfo=None), False
    return datetime.combine(value, time()), True


def events_in(data, label, colour, now, days):
    import icalendar, recurring_ical_events
    found = recurring_ical_events.of(icalendar.Calendar.from_ical(data)).between(now - timedelta(days=1), now + timedelta(days=days))
    for e in found:
        if str(e.get("STATUS", "")).upper() == "CANCELLED":
            continue
        start, all_day = local(e["DTSTART"].dt)
        end = local(e["DTEND"].dt)[0] if e.get("DTEND") else start + (timedelta(days=1) if all_day else timedelta(hours=1))
        if end > now:
            yield {"start": start, "end": end, "all_day": all_day, "colour": colour, "label": label,
                   "title": " ".join(str(e.get("SUMMARY") or "(no title)").split())}


def card(events, now, days):
    for e in events:
        if e["start"] >= now:
            when = "All day" if e["all_day"] else f"{e['start']:%H:%M}"
            return [f"{e['start']:%a} {e['start'].day} {e['start']:%b} · {when} · {e['label']}", e["title"], e["colour"]]
    return [f"Nothing in the next {days} days", "", "none"]


def run(ctx):
    links = Path(ctx.get("links")).expanduser()
    days = int(ctx.get("days", "14"))
    calendars = configparser.ConfigParser(interpolation=None)
    if not calendars.read(links, encoding="utf-8"):
        return ctx.say(f"no calendar links yet. Copy calendars.example.ini to {links}")
    now = datetime.now().replace(second=0, microsecond=0)
    events, read = [], 0
    for label in calendars.sections():
        colour = calendars[label].get("colour", "rust")
        if colour not in COLOURS:
            ctx.say(f"{label}: no colour called {colour}, using rust")
            colour = "rust"
        try:
            request = urllib.request.Request(calendars[label]["link"], headers={"User-Agent": "ipod-sync"})
            with urllib.request.urlopen(request, timeout=30) as r:
                events += events_in(r.read(), label, colour, now, days)
            read += 1
        except Exception as e:                  # never print the error text: it can contain the link
            ctx.say(f"couldn't read {label} ({type(e).__name__})")
    if not read:
        return ctx.say("no calendar could be read, so the iPod keeps what it has")
    events.sort(key=lambda e: (e["start"], not e["all_day"]))
    ctx.write(".rockbox/agenda/next.txt", "\n".join(card(events, now, days)) + "\n")
    ctx.write(".rockbox/agenda/agenda.txt", "".join("\t".join(
        [f"{e['start']:%Y%m%d%H%M}", f"{e['end']:%Y%m%d%H%M}", str(int(e["all_day"])), e["colour"], e["label"].replace("\t", " "), e["title"]]) + "\n" for e in events))
    ctx.say(f"{len(events)} events from {read} calendar(s)")     # no titles: logs get shared
