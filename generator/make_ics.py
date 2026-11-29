"""Build ICS calendar files for Tamil Smartha observances."""
import sys
from datetime import date, datetime, timedelta, timezone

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
}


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


def main(outdir="."):
    P = Panchangam(START, END)
    events = Builder(P, START, END).build()
    stamp = datetime.now(timezone.utc).replace(microsecond=0)
    allc = make_cal("Tamil Brahmin Calendar", "#B8860B",
                    "Tharpanam days, festivals and monthly vratams (Tamil Smartha, Thirukanitham, Chennai).")
    per = {k: make_cal(*v) for k, v in CALS.items()}
    for e in events:
        per[e.category].add_component(to_ievent(e, stamp))
        allc.add_component(to_ievent(e, stamp))
    files = {"tamil-brahmin-all.ics": allc}
    files.update({f"tamil-brahmin-{k}.ics": c for k, c in per.items()})
    # Two-category combinations, so the page's filter can offer any mix as one feed.
    names = {"tharpanam": "Tharpanam", "festival": "Festivals", "vratam": "Vratams"}
    keys = list(CALS)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = keys[i], keys[j]
            c = make_cal(f"Tamil Brahmin – {names[a]} + {names[b]}", CALS[a][1],
                         f"{CALS[a][2]} {CALS[b][2]}")
            for e in events:
                if e.category in (a, b):
                    c.add_component(to_ievent(e, stamp))
            files[f"tamil-brahmin-{a}-{b}.ics"] = c
    for fn, c in files.items():
        with open(f"{outdir}/{fn}", "wb") as f:
            f.write(c.to_ical())
    # JSON for the page's upcoming-dates list
    import json
    with open(f"{outdir}/events.json", "w") as f:
        json.dump([{"date": e.day.isoformat(), "title": e.title, "cat": e.category,
                    "note": e.desc[1] if len(e.desc) > 1 else ""} for e in events],
                  f, ensure_ascii=False, separators=(",", ":"))
    # review listing
    with open(f"{outdir}/tamil-brahmin-event-list.txt", "w") as f:
        for e in events:
            f.write(f"{e.day.isoformat()} {e.day.strftime('%a')}  [{e.category}]  {e.title}\n")
    return events


if __name__ == "__main__":
    ev = main(sys.argv[1] if len(sys.argv) > 1 else ".")
    print(len(ev), "events")
