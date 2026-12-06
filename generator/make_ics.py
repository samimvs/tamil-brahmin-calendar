"""Build ICS calendar files for Tamil Smartha observances."""
import sys
from datetime import date, datetime, timedelta, timezone

from itertools import combinations

from icalendar import Calendar, Event as IEvent, Alarm

from engine import Panchangam
from observances import Builder

_today = date.today()
# Rolling window: from the start of last month to the end of the year after next.
START = (date(_today.year, _today.month, 1) - timedelta(days=1)).replace(day=1)
END = date(_today.year + 2, 12, 31)
FOOTER = ("Computed with the Thirukanitham method (Lahiri ayanamsa) for Chennai, Smartha rules. "
          "For rituals, confirm with your family vadhyar or panchangam.")

CALS = {
    "tharpanam": ("Tamil Brahmin – Tharpanam", "#B8860B",
                  "Amavasai, masa pirappu (sankramanam), Mahalaya Paksham and grahanam tharpanam days."),
    "festival": ("Tamil Brahmin – Festivals", "#C0392B", "Major Tamil Smartha festivals."),
    "vratam": ("Tamil Brahmin – Monthly vratams", "#2E86C1",
               "Ekadasi, Pradosham, Sankatahara Chaturthi, Sashti and Pournami."),
    "daily": ("Tamil calendar – daily star", "#7D6608",
              "Tamil date and nakshatram (star) for every day, with tithi and sunrise/sunset."),
}
NAMES = {"tharpanam": "Tharpanam", "festival": "Festivals", "vratam": "Vratams", "daily": "Daily star"}
ORDER = ["tharpanam", "festival", "vratam", "daily"]


def make_cal(name, color, desc):
    c = Calendar()
    c.add("prodid", "-//Tamil Brahmin Calendar//EN")
    c.add("version", "2.0")
    c.add("calscale", "GREGORIAN")
    c.add("method", "PUBLISH")
    c.add("x-wr-calname", name)
    c.add("x-wr-caldesc", desc)
    c.add("x-wr-timezone", "Asia/Kolkata")
    c.add("x-apple-calendar-color", color)
    c.add("refresh-interval;value=duration", "P1W")
    c.add("x-published-ttl", "P1W")
    return c


def to_ievent(e, stamp):
    ev = IEvent()
    ev.add("uid", f"{e.uid}@tamil-brahmin-calendar")
    ev.add("dtstamp", stamp)
    ev.add("summary", e.title)
    ev.add("dtstart", e.day)
    ev.add("dtend", e.day + timedelta(days=1))
    ev.add("transp", "TRANSPARENT")
    ev.add("categories", [e.category.capitalize()])
    ev.add("description", "\n".join(e.desc + ["", FOOTER]))
    if e.category == "daily":
        return ev  # daily entries never alert
    al = Alarm()
    al.add("action", "DISPLAY")
    al.add("description", f"Tomorrow: {e.title}")
    al.add("trigger", timedelta(hours=-6))  # 6:00 PM the evening before
    ev.add_component(al)
    al2 = Alarm()
    al2.add("action", "DISPLAY")
    al2.add("description", f"Today: {e.title}")
    al2.add("trigger", timedelta(hours=6))  # 6:00 AM on the day
    ev.add_component(al2)
    return ev


BASE_URL = "https://samimvs.github.io/tamil-brahmin-calendar/"


def mobileconfig(combo):
    import plistlib, uuid
    ns = uuid.UUID("6f1c2a4e-9d3b-4b8e-a1f0-7c5d2e9b3a10")
    payloads = []
    for k in combo:
        payloads.append({
            "PayloadType": "com.apple.subscribedcalendar.account",
            "PayloadVersion": 1,
            "PayloadIdentifier": f"io.github.samimvs.tamilbrahmin.{k}",
            "PayloadUUID": str(uuid.uuid5(ns, k)).upper(),
            "PayloadDisplayName": CALS[k][0],
            "SubCalAccountDescription": CALS[k][0],
            "SubCalAccountHostName": f"{BASE_URL}tamil-brahmin-{k}.ics",
            "SubCalAccountUseSSL": True,
        })
    key = "-".join(combo)
    profile = {
        "PayloadType": "Configuration",
        "PayloadVersion": 1,
        "PayloadIdentifier": f"io.github.samimvs.tamilbrahmin.profile.{key}",
        "PayloadUUID": str(uuid.uuid5(ns, "profile-" + key)).upper(),
        "PayloadDisplayName": "Tamil Brahmin Calendar",
        "PayloadDescription": "Adds these Tamil Brahmin calendars as separate subscribed calendars: "
                              + ", ".join(NAMES[k] for k in combo)
                              + ". Show or hide each one in the Calendar app.",
        "PayloadOrganization": "samimvs.github.io/tamil-brahmin-calendar",
        "PayloadRemovalDisallowed": False,
        "PayloadContent": payloads,
    }
    return plistlib.dumps(profile)


def main(outdir="."):
    P = Panchangam(START, END)
    events = Builder(P, START, END).build()
    stamp = datetime.now(timezone.utc).replace(microsecond=0)
    # One feed per non-empty mix of categories, so the page's picker can offer any combination.
    # The three original categories together keep the name "all" for existing subscribers.
    files = {}
    for r in range(1, len(ORDER) + 1):
        for combo in combinations(ORDER, r):
            if combo == ("tharpanam", "festival", "vratam"):
                fn, name = "tamil-brahmin-all.ics", "Tamil Brahmin Calendar"
                desc = "Tharpanam days, festivals and monthly vratams (Tamil Smartha, Thirukanitham, Chennai)."
            elif len(combo) == 1:
                fn, (name, _, desc) = f"tamil-brahmin-{combo[0]}.ics", CALS[combo[0]]
            else:
                fn = "tamil-brahmin-" + "-".join(combo) + ".ics"
                name = "Tamil Brahmin – " + " + ".join(NAMES[k] for k in combo)
                desc = " ".join(CALS[k][2] for k in combo)
            c = make_cal(name, CALS[combo[0]][1], desc)
            for e in events:
                if e.category in combo:
                    c.add_component(to_ievent(e, stamp))
            files[fn] = c
    for fn, c in files.items():
        with open(f"{outdir}/{fn}", "wb") as f:
            f.write(c.to_ical())
    # Apple setup profiles: one tap installs each chosen category as its own subscribed
    # calendar, so people can show/hide each one later in the Calendar app.
    for r in range(1, len(ORDER) + 1):
        for combo in combinations(ORDER, r):
            with open(f"{outdir}/tamil-brahmin-{'-'.join(combo)}.mobileconfig", "wb") as f:
                f.write(mobileconfig(combo))
    # JSON for the page's upcoming-dates list
    import json
    with open(f"{outdir}/events.json", "w") as f:
        json.dump([{"date": e.day.isoformat(), "title": e.title, "cat": e.category,
                    "note": e.desc[1] if len(e.desc) > 1 else ""} for e in events
                   if e.category != "daily"],
                  f, ensure_ascii=False, separators=(",", ":"))
    with open(f"{outdir}/daily.json", "w") as f:
        json.dump({e.day.isoformat(): [e.title] + e.desc for e in events if e.category == "daily"},
                  f, ensure_ascii=False, separators=(",", ":"))
    # review listing
    with open(f"{outdir}/tamil-brahmin-event-list.txt", "w") as f:
        for e in events:
            if e.category == "daily":
                continue
            f.write(f"{e.day.isoformat()} {e.day.strftime('%a')}  [{e.category}]  {e.title}\n")
    return events


if __name__ == "__main__":
    ev = main(sys.argv[1] if len(sys.argv) > 1 else ".")
    print(len(ev), "events")
