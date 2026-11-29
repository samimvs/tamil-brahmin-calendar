"""Thirukanitham panchangam engine (Lahiri ayanamsa) for Tamil Smartha observances.

Computes tithi, nakshatra, sunrise/sunset, sankranti and eclipses with Swiss Ephemeris,
then applies observance rules. Location defaults to Chennai.
"""
import math
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone

import swisseph as swe

IST = timezone(timedelta(hours=5, minutes=30))
swe.set_sid_mode(swe.SIDM_LAHIRI)

TAMIL_MONTHS = ["Chithirai", "Vaikasi", "Aani", "Aadi", "Avani", "Purattasi",
                "Aippasi", "Karthigai", "Margazhi", "Thai", "Masi", "Panguni"]
RASHIS = ["Mesha", "Rishabha", "Mithuna", "Kataka", "Simha", "Kanya",
          "Thula", "Vrischika", "Dhanus", "Makara", "Kumbha", "Meena"]
LUNAR_MONTHS = ["Chaitra", "Vaishakha", "Jyeshtha", "Ashadha", "Shravana", "Bhadrapada",
                "Ashvina", "Kartika", "Margashirsha", "Pausha", "Magha", "Phalguna"]
TITHIS = ["Prathamai", "Dvitiyai", "Tritiyai", "Chaturthi", "Panchami", "Sashti",
          "Saptami", "Ashtami", "Navami", "Dasami", "Ekadasi", "Dvadasi",
          "Trayodasi", "Chaturdasi"]
NAKSHATRAS = ["Ashwini", "Bharani", "Krittikai", "Rohini", "Mirugaseersham", "Thiruvathirai",
              "Punarpoosam", "Poosam", "Ayilyam", "Magam", "Pooram", "Uthiram", "Hastham",
              "Chithirai", "Swathi", "Visakam", "Anusham", "Kettai", "Moolam", "Pooradam",
              "Uthiradam", "Thiruvonam", "Avittam", "Sathayam", "Poorattathi",
              "Uthirattathi", "Revathi"]


def tithi_name(t):
    """t in 1..30"""
    if t == 15:
        return "Pournami"
    if t == 30:
        return "Amavasai"
    return TITHIS[(t - 1) % 15]


def paksha(t):
    return "Shukla" if t <= 15 else "Krishna"


def jd_from_dt(dt):
    dt = dt.astimezone(timezone.utc)
    return swe.julday(dt.year, dt.month, dt.day,
                      dt.hour + dt.minute / 60 + dt.second / 3600)


def dt_from_jd(jd):
    y, m, d, h = swe.revjul(jd)
    base = datetime(y, m, d, tzinfo=timezone.utc) + timedelta(hours=h)
    return base.astimezone(IST)


def fmt(jd):
    d = dt_from_jd(jd)
    return d.strftime("%a %-d %b, %-I:%M %p")


def sun_lon(jd, sid=False):
    fl = swe.FLG_SWIEPH | (swe.FLG_SIDEREAL if sid else 0)
    return swe.calc_ut(jd, swe.SUN, fl)[0][0]


def moon_lon(jd, sid=False):
    fl = swe.FLG_SWIEPH | (swe.FLG_SIDEREAL if sid else 0)
    return swe.calc_ut(jd, swe.MOON, fl)[0][0]


def elong(jd):
    return (moon_lon(jd) - sun_lon(jd)) % 360


def tithi_at(jd):
    return int(elong(jd) // 12) + 1


def nak_at(jd):
    return int(moon_lon(jd, True) // (360 / 27))


def find_crossing(f, target, jd0, jd1, period=360.0):
    """Bisection: find jd in [jd0,jd1] where angle f crosses target (mod period)."""
    def g(j):
        return ((f(j) - target + period / 2) % period) - period / 2
    a, b = jd0, jd1
    ga = g(a)
    for _ in range(50):
        m = (a + b) / 2
        gm = g(m)
        if (ga < 0) == (gm < 0):
            a, ga = m, gm
        else:
            b = m
    return (a + b) / 2


@dataclass
class Interval:
    num: int  # tithi 1..30 or nakshatra 0..26
    start: float
    end: float


def angle_intervals(f, step_deg, n, jd_start, jd_end, sample=1 / 24):
    """Generic: segments where floor(f/step) is constant."""
    out = []
    j = jd_start
    cur = int(f(j) // step_deg)
    seg_start = None
    while j < jd_end:
        j2 = j + sample
        nxt = int(f(j2) // step_deg)
        if nxt != cur:
            target = (nxt * step_deg) % 360
            t = find_crossing(f, target, j, j2)
            if seg_start is not None:
                out.append(Interval(cur % n, seg_start, t))
            seg_start = t
            cur = nxt
        j = j2
    return out


class Panchangam:
    def __init__(self, start: date, end: date, lat=13.0827, lon=80.2707, name="Chennai"):
        self.lat, self.lon, self.name = lat, lon, name
        self.geo = (lon, lat, 0)
        self.start, self.end = start, end
        pad = 40
        j0 = jd_from_dt(datetime(start.year, start.month, start.day, tzinfo=IST)) - pad
        j1 = jd_from_dt(datetime(end.year, end.month, end.day, tzinfo=IST)) + pad
        self.j0, self.j1 = j0, j1
        self.tithis = [Interval(i.num + 1, i.start, i.end)
                       for i in angle_intervals(elong, 12, 30, j0, j1)]
        self.naks = angle_intervals(lambda j: moon_lon(j, True), 360 / 27, 27, j0, j1)
        self._compute_days()
        self._compute_sankrantis()
        self._compute_tamil_dates()
        self._compute_lunar_months()

    # ---------- days ----------
    def _rise(self, jd, body=swe.SUN, rsmi=swe.CALC_RISE):
        res, t = swe.rise_trans(jd, body, rsmi, self.geo)
        return t[0]

    def _compute_days(self):
        self.days = {}
        d = self.start - timedelta(days=35)
        last = self.end + timedelta(days=35)
        while d <= last:
            mid = jd_from_dt(datetime(d.year, d.month, d.day, tzinfo=IST))  # local midnight
            sr = self._rise(mid)
            ss = self._rise(sr, rsmi=swe.CALC_SET)
            nsr = self._rise(ss)
            mr = self._rise(mid, swe.MOON)
            if mr > mid + 1:
                mr = None
            self.days[d] = dict(midnight=mid, sunrise=sr, sunset=ss, next_sunrise=nsr, moonrise=mr)
            d += timedelta(days=1)

    def date_of(self, jd):
        return dt_from_jd(jd).date()

    def tithi_interval_at(self, jd):
        for t in self.tithis:
            if t.start <= jd < t.end:
                return t
        raise ValueError("out of range")

    def nak_interval_at(self, jd):
        for n in self.naks:
            if n.start <= jd < n.end:
                return n
        raise ValueError("out of range")

    def window(self, d, part):
        x = self.days[d]
        sr, ss = x["sunrise"], x["sunset"]
        dl = ss - sr
        if part == "sunrise":
            return (sr, sr + 1e-6)
        if part == "sunset":
            return (ss, ss + 1e-6)
        if part == "day":
            return (sr, ss)
        if part == "purvahna":  # first half of day (Drik convention for purvahna-type)
            return (sr, sr + dl / 2)
        if part == "madhyahna":  # 3rd of 5 parts
            return (sr + 2 * dl / 5, sr + 3 * dl / 5)
        if part == "aparahna":  # 4th of 5 parts
            return (sr + 3 * dl / 5, sr + 4 * dl / 5)
        if part == "pradosha":  # 6 ghatis (2h24m) after sunset
            return (ss, ss + 0.1)
        if part == "nishita":  # 8th muhurta of night (of 15), around local midnight
            nl = x["next_sunrise"] - ss
            return (ss + 7 * nl / 15, ss + 8 * nl / 15)
        if part == "arunodaya":  # 4 ghatis (96 min) before sunrise up to sunrise
            return (sr - 0.0667, sr)
        if part == "moonrise":
            mr = x["moonrise"] or sr
            return (mr, mr + 1e-6)
        raise ValueError(part)

    @staticmethod
    def overlap(a, b):
        return max(0.0, min(a[1], b[1]) - max(a[0], b[0]))

    def days_touching(self, iv):
        d0 = self.date_of(iv.start) - timedelta(days=1)
        d1 = self.date_of(iv.end) + timedelta(days=1)
        out = []
        d = d0
        while d <= d1:
            if d in self.days:
                out.append(d)
            d += timedelta(days=1)
        return out

    def pick_day(self, iv, part, tie="first"):
        """Day where interval covers the given window most. Returns (date, exact_flag)."""
        best, bestv = None, 0.0
        cands = []
        for d in self.days_touching(iv):
            w = self.window(d, part)
            if w[1] - w[0] < 1e-5:  # instant
                v = 1.0 if iv.start <= w[0] < iv.end else 0.0
            else:
                v = self.overlap((iv.start, iv.end), w) / (w[1] - w[0])
            cands.append((d, v))
        cands = [c for c in cands if c[1] > 0]
        if not cands:
            return None
        mx = max(v for _, v in cands)
        tops = [d for d, v in cands if abs(v - mx) < 1e-9]
        return tops[0] if tie == "first" else tops[-1]

    def tithi_day(self, iv, part, tie="first", fallback="start"):
        d = self.pick_day(iv, part, tie)
        if d is None:
            # interval touches no window (kshaya relative to that window)
            ref = iv.start if fallback == "start" else iv.end
            d = self.date_of(ref)
            # before sunrise belongs to the previous Hindu day
            x = self.days.get(d)
            if x and ref < x["sunrise"]:
                d = d - timedelta(days=1)
        return d

    # ---------- solar ----------
    def _compute_sankrantis(self):
        self.sankrantis = []  # (jd, rashi_index)
        f = lambda j: sun_lon(j, True)
        for iv in angle_intervals(f, 30, 12, self.j0, self.j1, sample=0.5):
            self.sankrantis.append((iv.start, iv.num))
        # The first interval's start is a real crossing; also add final end
        ivs = angle_intervals(f, 30, 12, self.j0, self.j1, sample=0.5)
        if ivs:
            self.sankrantis.append((ivs[-1].end, (ivs[-1].num + 1) % 12))

    def sankranti_tharpanam_date(self, jd, rashi):
        """Punyakala date (Dharmasindhu-style): day transit -> that day; first half of
        night -> same evening's day (preceding afternoon); second half -> next morning.
        Makara at night -> next day; Kataka at night -> preceding day."""
        d = self.date_of(jd)
        x = self.days[d]
        if x["sunrise"] <= jd <= x["sunset"]:
            return d, "day"
        # determine the night it falls in
        if jd > x["sunset"]:
            night_day = d
        else:  # before today's sunrise -> belongs to previous night
            night_day = d - timedelta(days=1)
        y = self.days[night_day]
        mid = (y["sunset"] + y["next_sunrise"]) / 2
        if rashi == 9:  # Makara
            return night_day + timedelta(days=1), "night"
        if rashi == 3:  # Kataka
            return night_day, "night"
        if jd < mid:
            return night_day, "night"
        return night_day + timedelta(days=1), "night"

    def _compute_tamil_dates(self):
        """Tamil month day 1 = sankranti date if before sunset, else next day."""
        self.tamil_starts = []  # (date, month_index)
        for jd, r in self.sankrantis:
            d = self.date_of(jd)
            if d not in self.days:
                continue
            if jd > self.days[d]["sunset"]:
                d = d + timedelta(days=1)
            self.tamil_starts.append((d, r))
        self.tamil_starts.sort()

    def tamil_date(self, d):
        prev = None
        for s, r in self.tamil_starts:
            if s <= d:
                prev = (s, r)
            else:
                break
        if prev is None:
            return None, None
        return prev[1], (d - prev[0]).days + 1

    def tamil_str(self, d):
        m, n = self.tamil_date(d)
        return f"{TAMIL_MONTHS[m]} {n}" if m is not None else ""

    # ---------- lunar months (amanta) ----------
    def _compute_lunar_months(self):
        self.new_moons = [t.end for t in self.tithis if t.num == 30]
        self.lunar = []  # (start_jd, end_jd, month_index, adhika)
        for a, b in zip(self.new_moons, self.new_moons[1:]):
            ra = int(sun_lon(a, True) // 30)
            rb = int(sun_lon(b, True) // 30)
            adhika = ra == rb
            self.lunar.append((a, b, (ra + 1) % 12, adhika))

    def lunar_month_at(self, jd):
        for a, b, m, adh in self.lunar:
            if a <= jd < b:
                return m, adh
        return None, None

    def sunrise_tithi(self, d):
        return tithi_at(self.days[d]["sunrise"])

    def lunar_month_start(self, jd):
        for a, b, m, adh in self.lunar:
            if a <= jd < b:
                return a
        return 0

    def eclipses_cached(self):
        if not hasattr(self, "_ecl"):
            self._ecl = self.eclipses()
        return self._ecl

    def tithis_of(self, num):
        return [t for t in self.tithis if t.num == num]

    def lunar_of_tithi(self, iv):
        return self.lunar_month_at((iv.start + iv.end) / 2)

    # ---------- eclipses ----------
    def eclipses(self):
        out = []
        j = self.jd_of(self.start)
        jend = self.jd_of(self.end) + 1
        while True:
            ret, tret, attr = swe.sol_eclipse_when_loc(j, self.geo)
            if tret[0] > jend:
                break
            if ret & swe.ECL_VISIBLE and tret[1] and tret[4]:
                out.append(("solar", tret[1], tret[4], tret[0], attr[0]))
            j = tret[0] + 20
        j = self.jd_of(self.start)
        while True:
            ret, tret, attr = swe.lun_eclipse_when_loc(j, self.geo)
            if tret[0] > jend:
                break
            umbral = ret & (swe.ECL_TOTAL | swe.ECL_PARTIAL)
            if umbral and ret & swe.ECL_VISIBLE:
                # partial phase begin/end (tret[2], tret[3]); visible-only clipping by moon rise/set
                b, e = tret[2], tret[3]
                if tret[8]:  # moonrise during eclipse
                    b = max(b, tret[8])
                if tret[9]:
                    e = min(e, tret[9])
                if e > b:
                    out.append(("lunar", b, e, tret[0], attr[0]))
            j = tret[0] + 20
        return sorted(out, key=lambda x: x[1])

    def jd_of(self, d):
        return jd_from_dt(datetime(d.year, d.month, d.day, tzinfo=IST))
