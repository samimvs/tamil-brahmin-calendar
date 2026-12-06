"""Observance rules (Tamil Smartha, Thirukanitham) -> list of events."""
from dataclasses import dataclass, field
from datetime import date, timedelta

from engine import (Panchangam, TAMIL_MONTHS, RASHIS, LUNAR_MONTHS, NAKSHATRAS,
                    tithi_name, paksha, fmt)

SANKRANTI_KIND = {0: "Vishu punyakalam", 6: "Vishu punyakalam",
                  3: "Dakshinayana punyakalam", 9: "Uttarayana punyakalam",
                  1: "Vishnupathi punyakalam", 4: "Vishnupathi punyakalam",
                  7: "Vishnupathi punyakalam", 10: "Vishnupathi punyakalam",
                  2: "Shadasheethi punyakalam", 5: "Shadasheethi punyakalam",
                  8: "Shadasheethi punyakalam", 11: "Shadasheethi punyakalam"}


TAMIL_YEARS = ["Prabhava", "Vibhava", "Sukla", "Pramodhoota", "Prajorpathi", "Aangirasa",
               "Srimukha", "Bhava", "Yuva", "Dhaathu", "Eesvara", "Vehudhanya", "Pramathi",
               "Vikrama", "Vishu", "Chitrabhanu", "Subhanu", "Dharana", "Parthiba", "Viya",
               "Sarvajith", "Sarvadhari", "Virodhi", "Vikruthi", "Kara", "Nandhana", "Vijaya",
               "Jaya", "Manmatha", "Dhunmukhi", "Hevilambi", "Vilambi", "Vikari", "Sarvari",
               "Plava", "Subhakruthu", "Sobhakruthu", "Krodhi", "Visuvasu", "Parabhava",
               "Plavanga", "Keelaka", "Saumya", "Sadharana", "Virodhikruthu", "Paridhabi",
               "Pramadhisa", "Aanandha", "Rakshasa", "Nala", "Pingala", "Kalayukthi",
               "Siddharthi", "Raudhri", "Dhunmathi", "Dhundhubhi", "Rudhrodhgari",
               "Rakthakshi", "Krodhana", "Akshaya"]


def tamil_year_start(P, d):
    """Gregorian year in which the current Tamil year began (Chithirai 1)."""
    m, n = P.tamil_date(d)
    # Jan–Apr dates before Chithirai 1 still belong to the year that began last April.
    return d.year - 1 if d.month <= 4 and m != 0 else d.year


@dataclass
class Event:
    day: date
    title: str
    category: str  # tharpanam | festival | vratam
    desc: list = field(default_factory=list)
    uid: str = ""


class Builder:
    def __init__(self, P: Panchangam, start: date, end: date):
        self.P, self.start, self.end = P, start, end
        self.events = []

    def add(self, d, title, cat, desc, key):
        if d is None or not (self.start <= d <= self.end):
            return
        P = self.P
        lines = [f"Tamil date: {P.tamil_str(d)}"] + desc
        self.events.append(Event(d, title, cat, lines, f"{key}-{d.isoformat()}"))

    def tdesc(self, iv, label=None):
        return f"{label or tithi_name(iv.num)} tithi: {fmt(iv.start)} to {fmt(iv.end)} IST"

    def ndesc(self, iv):
        return f"{NAKSHATRAS[iv.num]} nakshatram: {fmt(iv.start)} to {fmt(iv.end)} IST"

    def in_range_ivs(self, ivs):
        lo = self.P.jd_of(self.start) - 3
        hi = self.P.jd_of(self.end) + 3
        return [i for i in ivs if i.end > lo and i.start < hi]

    def solar_month_of(self, d):
        return self.P.tamil_date(d)[0]

    # ---------------- tharpanam ----------------
    def amavasai(self):
        P = self.P
        self.amavasai_days = {}
        for iv in self.in_range_ivs(P.tithis_of(30)):
            d = P.tithi_day(iv, "aparahna")
            m = self.solar_month_of(d)
            lm, adh = P.lunar_of_tithi(iv)
            self.amavasai_days[d] = (iv, m, lm)
            special = ""
            name = f"{TAMIL_MONTHS[m]} Amavasai"
            if m == 9:
                special = "Thai Amavasai – one of the three most important Amavasais for pitru tharpanam."
            elif m == 3:
                special = "Aadi Amavasai – one of the three most important Amavasais for pitru tharpanam."
            if lm == 5 and not adh:
                name = "Mahalaya Amavasai"
                special = "Mahalaya Amavasai – last day of Mahalaya Paksham; tharpanam for all ancestors."
            # closeness check: how much of aparahna on the neighbouring day
            note = []
            alt = [x for x in P.days_touching(iv) if x != d]
            w = P.window(d, "aparahna")
            cov = P.overlap((iv.start, iv.end), w) / (w[1] - w[0])
            for a in alt:
                wa = P.window(a, "aparahna")
                ca = P.overlap((iv.start, iv.end), wa) / (wa[1] - wa[0])
                if ca > 0 and cov - ca < 0.2:
                    note.append(f"Close call: Amavasai also covers the afternoon of {a.strftime('%a %-d %b')}. "
                                "Some panchangams list that day – check with your vadhyar.")
            desc = [self.tdesc(iv), "Tharpanam: do it in the afternoon (aparahna) while Amavasai tithi lasts."]
            if special:
                desc.insert(0, special)
            desc += note
            self.add(d, f"🪔 {name} – Tharpanam", "tharpanam", desc, "amavasai")
            if lm == 8 and not adh:  # Margashirsha amavasai -> Hanumath Jayanthi (Tamil)
                self.add(P.tithi_day(iv, "sunrise"), "Hanumath Jayanthi", "festival",
                         ["Tamil Hanumath Jayanthi: Margashirsha Amavasai (Moolam star).", self.tdesc(iv)], "hanumat")

    def sankramanam(self):
        P = self.P
        for jd, r in P.sankrantis:
            d, kind = P.sankranti_tharpanam_date(jd, r)
            day1 = [s for s, rr in P.tamil_starts if rr == r and abs((s - d).days) <= 2]
            m = TAMIL_MONTHS[r]
            desc = [f"Sun enters {RASHIS[r]} rasi at {fmt(jd)} IST ({SANKRANTI_KIND[r]}).",
                    "Masa pirappu tharpanam during the punyakalam around the transit."]
            if kind == "night":
                desc.append("The transit is at night, so the punyakalam (and tharpanam) falls on this day "
                            "per the Dharmasindhu rule.")
            if day1 and day1[0] != d:
                desc.append(f"{m} 1 (Tamil month start) is {day1[0].strftime('%a %-d %b')}.")
            self.add(d, f"🪔 {m} masa pirappu – Sankramana tharpanam", "tharpanam", desc, f"sank{r}")

    def mahalaya(self):
        """Krishna paksha of amanta Bhadrapada: Prathamai .. Amavasai, then Shukla Prathamai (end)."""
        P = self.P
        groups = {}
        for iv in self.in_range_ivs([t for t in P.tithis if t.num >= 16]):
            lm, adh = P.lunar_of_tithi(iv)
            if lm != 5 or adh:
                continue
            d = P.tithi_day(iv, "aparahna")
            key = round(P.lunar_month_start((iv.start + iv.end) / 2), 2)
            groups.setdefault(key, {}).setdefault(d, []).append(iv)
        for days in groups.values():
            self._mahalaya_group(days)

    def _mahalaya_group(self, days):
        P = self.P
        ordered = sorted(days)
        # fill any civil day gap (tithi kshaya can merge days; vriddhi gives repeated tithi)
        all_days = []
        d = ordered[0]
        while d <= ordered[-1]:
            all_days.append(d)
            d += timedelta(days=1)
        extras = {1: "Mahabharani if Bharani star", 8: "Madhyashtami", 13: "Gajachaya (if Magam star)",
                  14: "Sastrahata Mahalayam (for those who died by weapons/accidents)"}
        for i, d in enumerate(all_days, 1):
            ivs = days.get(d)
            if not ivs:
                # tithi vriddhi: same tithi continues; take tithi at aparahna
                w = P.window(d, "aparahna")
                ivs = [P.tithi_interval_at((w[0] + w[1]) / 2)]
            names = " + ".join(tithi_name(x.num) for x in ivs)
            star = P.nak_interval_at(P.window(d, "aparahna")[0])
            desc = [f"Mahalaya Paksham day {i}: {names} (Krishna paksha).",
                    *[self.tdesc(x) for x in ivs],
                    f"Star in the afternoon: {NAKSHATRAS[star.num]}."]
            tag = ""
            if star.num == 1:
                tag = " (Mahabharani)"
            if any(x.num == 23 for x in ivs):
                tag = " (Madhyashtami)"
            if any(x.num == 28 for x in ivs):
                tag = " (Gajachaya)" if star.num == 9 else tag
            if any(x.num == 29 for x in ivs):
                tag = " (Sastrahata Mahalayam)"
            if d in self.amavasai_days:
                continue  # Mahalaya Amavasai already added
            self.add(d, f"🪔 Mahalaya Paksham – {names}{tag}", "tharpanam", desc, "mahalaya")
        # end: day after amavasai (shukla prathamai)
        endd = all_days[-1] + timedelta(days=1)
        self.add(endd, "🪔 Mahalaya Paksham ends – Shukla Prathamai", "tharpanam",
                 ["Some families do the last Mahalaya tharpanam today (16-day tradition)."], "mahalaya-end")

    def grahanam(self):
        P = self.P
        for kind, b, e, mx, mag in P.eclipses_cached():
            d = P.date_of(mx)
            nm = "Surya grahanam (solar eclipse)" if kind == "solar" else "Chandra grahanam (lunar eclipse)"
            desc = [f"Visible in {P.name}: {fmt(b)} to {fmt(e)} IST (max {fmt(mx)}).",
                    "Grahana tharpanam is done during the eclipse. Bathe at the start and after it ends.",
                    "Eclipse times are for Chennai; check local visibility if you're elsewhere."]
            self.add(d, f"🌑 {nm} – Grahana tharpanam", "tharpanam", desc, f"grahanam-{kind}")

    # ---------------- vratams ----------------
    def smartha_ekadasi_day(self, iv):
        """Smartha (grihastha) Ekadasi, following the sunrise-tithi pattern rules used by
        the jyotisha project (matches Drik Panchang Smarta dates)."""
        P = self.P
        d = P.date_of(iv.start) - timedelta(days=1)
        for _ in range(4):
            seq = [P.sunrise_tithi(d + timedelta(days=k)) % 15 for k in range(3)]
            if seq[0] in (10, 11):
                if seq in ([11, 11, 12], [10, 12, 12]):
                    return d + timedelta(days=1)
                if seq in ([10, 12, 13], [11, 12, 13], [11, 12, 12], [11, 12, 14],
                           [10, 11, 13], [11, 11, 13]):
                    return d
            d += timedelta(days=1)
        return P.tithi_day(iv, "sunrise")

    def ekadasi(self):
        P = self.P
        for num in (11, 26):
            for iv in self.in_range_ivs(P.tithis_of(num)):
                d = self.smartha_ekadasi_day(iv)
                m = self.solar_month_of(d)
                title = f"Ekadasi ({paksha(num)} paksha)"
                if num == 11 and m == 8:
                    self.add(d, "Vaikunta Ekadasi", "festival",
                             ["Shukla Ekadasi in Margazhi (Smartha date).", self.tdesc(iv)], "vaikunta")
                self.add(d, title, "vratam", [self.tdesc(iv), "Smartha (grihastha) date."], f"ekadasi{num}")

    def pradosham(self):
        P = self.P
        for num in (13, 28):
            for iv in self.in_range_ivs(P.tithis_of(num)):
                d = P.tithi_day(iv, "pradosha")
                wd = d.weekday()
                pre = {0: "Soma ", 5: "Sani "}.get(wd, "")
                self.add(d, f"{pre}Pradosham", "vratam",
                         [self.tdesc(iv), "Pradosha kalam: about 2½ hours from sunset."], f"pradosham{num}")

    def sankatahara(self):
        P = self.P
        for iv in self.in_range_ivs(P.tithis_of(19)):
            d = P.tithi_day(iv, "moonrise", fallback="end")
            lm, _ = P.lunar_of_tithi(iv)
            maha = lm == 4  # Shravana krishna chaturthi -> Maha Sankatahara
            t = "Maha Sankatahara Chaturthi" if maha else "Sankatahara Chaturthi"
            mr = P.days[d]["moonrise"]
            desc = [self.tdesc(iv)] + ([f"Moonrise: {fmt(mr)} IST"] if mr else [])
            self.add(d, t, "vratam", desc, "sankatahara")

    def sashti(self):
        P = self.P
        for iv in self.in_range_ivs(P.tithis_of(6)):
            # Panchami-Sashti yoga: if Sashti starts between sunrise and sunset, that day.
            d0 = P.date_of(iv.start)
            x = P.days[d0]
            if x["sunrise"] <= iv.start <= x["sunset"]:
                d = d0
            else:
                d = P.tithi_day(iv, "sunrise")
            lm, adh = P.lunar_of_tithi(iv)
            if lm == 7 and not adh:
                self.add(d, "Soora Samharam (Skanda Sashti)", "festival",
                         ["Kanda Sashti festival concludes.", self.tdesc(iv)], "skanda")
                continue
            if lm == 8 and not adh:
                self.add(d, "Subrahmanya Sashti", "festival", [self.tdesc(iv)], "subsashti")
            self.add(d, "Sashti viratham", "vratam", [self.tdesc(iv)], "sashti")

    def pournami(self):
        P = self.P
        for iv in self.in_range_ivs(P.tithis_of(15)):
            d = P.tithi_day(iv, "sunset")
            m = self.solar_month_of(d)
            self.pournami_days = getattr(self, "pournami_days", {})
            self.pournami_days[d] = iv
            self.add(d, f"{TAMIL_MONTHS[m]} Pournami", "vratam", [self.tdesc(iv)], "pournami")
            if m == 0:
                self.add(d, "Chitra Pournami", "festival", [self.tdesc(iv)], "chitrapournami")

    # ---------------- festivals ----------------
    def lunar_tithi_fest(self, month, num, part, title, key, note=None, tie="first"):
        P = self.P
        for iv in self.in_range_ivs(P.tithis_of(num)):
            lm, adh = P.lunar_of_tithi(iv)
            if lm == month and not adh:
                d = P.tithi_day(iv, part, tie)
                self.add(d, title, "festival", ([note] if note else []) + [self.tdesc(iv)], key)
                yield d, iv

    def star_in_solar(self, star, smonth, title, key, part="day", note=None):
        P = self.P
        for iv in self.in_range_ivs([n for n in P.naks if n.num == star]):
            d = P.pick_day(iv, part) or P.date_of(iv.start)
            if self.solar_month_of(d) == smonth:
                self.add(d, title, "festival", ([note] if note else []) + [self.ndesc(iv)], key)

    def solar_day(self, smonth, n, title, key, note=None):
        for s, r in self.P.tamil_starts:
            if r == smonth:
                self.add(s + timedelta(days=n - 1), title, "festival", [note] if note else [], key)

    def festivals(self):
        P = self.P
        # Solar
        self.solar_day(9, 0, "Bhogi Pandigai", "bhogi")
        self.solar_day(9, 1, "Thai Pongal", "pongal")
        self.solar_day(9, 2, "Mattu Pongal", "mattupongal")
        self.solar_day(0, 1, "Tamil Puthandu (Tamil New Year)", "puthandu")
        self.solar_day(3, 18, "Aadi Perukku", "aadiperukku")
        for jd, r in P.sankrantis:
            if r == 11:
                d = P.date_of(jd)
                self.add(d, "Karadaiyan Nombu", "festival",
                         [f"Masi ends and Panguni begins at {fmt(jd)} IST; tie the nombu saradu at that time."],
                         "karadaiyan")
        # Star-based
        self.star_in_solar(7, 9, "Thai Poosam", "thaipoosam")
        # Masi Magam: Magam star day; prefer the day when both Magam and Pournami touch daytime
        for iv in self.in_range_ivs([n for n in P.naks if n.num == 9]):
            d = P.pick_day(iv, "day") or P.date_of(iv.start)
            if self.solar_month_of(d) != 10:
                continue
            for cand in P.days_touching(iv):
                w = P.window(cand, "day")
                pv = [t for t in P.tithis_of(15) if P.overlap((t.start, t.end), w) > 0]
                if P.overlap((iv.start, iv.end), w) > 0 and pv:
                    d = cand
                    break
            self.add(d, "Masi Magam", "festival", [self.ndesc(iv)], "masimagam")
        self.star_in_solar(11, 11, "Panguni Uthiram", "panguniuthiram")
        self.star_in_solar(15, 1, "Vaikasi Visakam", "vaikasivisakam")
        self.star_in_solar(2, 7, "Karthigai Deepam", "deepam", part="pradosha",
                           note="Light lamps in the evening.")
        self.star_in_solar(5, 8, "Arudra Darisanam (Thiruvathirai)", "arudra")
        # Lunar
        list(self.lunar_tithi_fest(10, 7, "sunrise", "Ratha Saptami", "rathasaptami"))
        list(self.lunar_tithi_fest(10, 29, "nishita", "Maha Shivaratri", "shivaratri",
                                   note="Night-long worship; Chaturdasi at midnight."))
        list(self.lunar_tithi_fest(0, 9, "madhyahna", "Sri Rama Navami", "ramanavami"))
        list(self.lunar_tithi_fest(1, 3, "purvahna", "Akshaya Thiruthiyai", "akshaya"))
        list(self.lunar_tithi_fest(1, 5, "madhyahna", "Adi Sankara Jayanthi", "sankarajayanthi"))
        list(self.lunar_tithi_fest(5, 4, "madhyahna", "Vinayagar Chathurthi", "vinayagar"))
        for d, iv in self.lunar_tithi_fest(6, 1, "sunrise", "Navaratri begins", "navaratri"):
            pass
        list(self.lunar_tithi_fest(6, 9, "sunrise", "Saraswati Puja / Ayudha Puja", "saraswati"))
        list(self.lunar_tithi_fest(6, 10, "aparahna", "Vijayadasami", "vijayadasami"))
        list(self.lunar_tithi_fest(6, 29, "arunodaya", "Deepavali", "deepavali",
                                   note="Naraka Chaturdasi; oil bath before sunrise."))
        list(self.lunar_tithi_fest(4, 23, "sunrise", "Gokulashtami (Krishna Jayanthi)", "gokulashtami"))
        # Avani Avittam (Yajur Upakarma) = Shravana Pournami; Gayatri Japam next day
        for iv in self.in_range_ivs(P.tithis_of(15)):
            lm, adh = P.lunar_of_tithi(iv)
            if lm != 4 or adh:
                continue
            d = P.tithi_day(iv, "sunrise")
            dosha = [r for jd, r in P.sankrantis if P.date_of(jd) == d]
            dosha += [k for k, b, e, mx, mag in P.eclipses_cached() if P.date_of(mx) == d]
            note = ["Yajur Veda upakarma – change of poonal. Upakarma dates follow special rules; "
                    "confirm with your vadhyar."]
            upa = d
            if dosha:
                # move to Hasta nakshatra day in Shravana shukla paksha
                for n in P.naks:
                    if n.num == 12 and iv.start - 14 < n.start < iv.start:
                        upa = P.pick_day(n, "day") or P.date_of(n.start)
                note.append("Shravana Pournami has a sankramanam/grahanam on it this year, "
                            "so upakarma moves to Hastham star day.")
            self.add(upa, "Avani Avittam (Yajur Upakarma)", "festival", note + [self.tdesc(iv)], "upakarma")
            self.add(upa + timedelta(days=1), "Gayatri Japam", "festival",
                     ["Day after Yajur Upakarma: Gayatri japam (1008)."], "gayatri")
            # Varalakshmi Vratam: Friday before Shravana Pournami
            f = d - timedelta(days=1)
            while f.weekday() != 4:
                f -= timedelta(days=1)
            self.add(f, "Varalakshmi Vratam", "festival", ["Friday before Shravana Pournami."], "varalakshmi")

    # ---------------- daily Tamil calendar ----------------
    def daily(self):
        """One entry per day: Tamil date and the star at sunrise (the panchangam convention),
        with tithi and timings in the notes. No alerts."""
        P = self.P
        d = self.start
        while d <= self.end:
            x = P.days[d]
            sr, ss, nsr = x["sunrise"], x["sunset"], x["next_sunrise"]
            m, n = P.tamil_date(d)
            year = TAMIL_YEARS[(tamil_year_start(P, d) - 1987) % 60]
            star = P.nak_interval_at(sr)
            nxt = P.nak_interval_at(star.end + 1e-4)
            tithi = P.tithi_interval_at(sr)
            tnext = P.tithi_interval_at(tithi.end + 1e-4)
            sname = NAKSHATRAS[star.num]
            title = f"⭐ {sname}"
            if star.end < ss:  # the star changes during daylight: show both
                title += f" → {NAKSHATRAS[nxt.num]}"
            title += f" · {TAMIL_MONTHS[m]} {n}"
            desc = [f"{year} varusham, {TAMIL_MONTHS[m]} {n}"]
            if star.end < nsr:
                desc.append(f"Star: {sname} till {fmt(star.end)}, then {NAKSHATRAS[nxt.num]}")
            else:
                desc.append(f"Star: {sname} all day (till {fmt(star.end)})")
            tn = f"{paksha(tithi.num)} {tithi_name(tithi.num)}"
            if tithi.end < nsr:
                desc.append(f"Tithi: {tn} till {fmt(tithi.end)}, then {tithi_name(tnext.num)}")
            else:
                desc.append(f"Tithi: {tn} all day (till {fmt(tithi.end)})")
            desc.append(f"Sunrise {fmt(sr).split(', ')[1]} · Sunset {fmt(ss).split(', ')[1]} (Chennai)")
            self.events.append(Event(d, title, "daily", desc, f"daily-{d.isoformat()}"))
            d += timedelta(days=1)

    def build(self):
        self.daily()
        self.amavasai()
        self.sankramanam()
        self.mahalaya()
        self.grahanam()
        self.ekadasi()
        self.pradosham()
        self.sankatahara()
        self.sashti()
        self.pournami()
        self.festivals()
        # de-dup by uid
        seen, out = set(), []
        for e in sorted(self.events, key=lambda e: (e.day, e.category, e.title)):
            if e.uid in seen:
                continue
            seen.add(e.uid)
            out.append(e)
        self.events = out
        return out
