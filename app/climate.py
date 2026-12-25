"""Real sunlight and temperature for each place. NASA POWER data, no AI.

Every place carries 365 days of measured sunlight (2025) and the lowest air temperature of the last
ten years. The two "typical days" shown in the app are the brightest and dimmest months of that year."""
import json
import math
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

DATA = json.loads((Path(__file__).parent / "data" / "weather.json").read_text())
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]
MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
MONTH_OF_DAY = [m for m, n in enumerate(MONTH_DAYS) for _ in range(n)]
DEFAULT_PLACE = "lagos"
ALBEDO = 0.2
VOC_TEMP_COEFF = 0.003   # fraction of Voc gained per deg C below 25 C (typical silicon datasheet: 0.25-0.32%)
VOC_MIN_MARGIN = 1.05    # never use less than this, even where it is always warm
SEASON_ALIASES = {"december": "bright", "august": "dim"}  # links shared from the first version


def _geometry(lat, doy):
    phi = math.radians(lat)
    decl = math.radians(23.45 * math.sin(math.radians(360 * (284 + doy) / 365)))
    ws = math.acos(max(-1.0, min(1.0, -math.tan(phi) * math.tan(decl))))
    return phi, decl, ws


def tilted_sun_hours(ghi, lat, doy, tilt):
    """Daily sunlight (kWh/m2) on a panel facing the equator, from daily horizontal sunlight.
    Liu-Jordan isotropic sky with the Erbs daily diffuse split (Duffie & Beckman, ch. 2)."""
    phi, decl, ws = _geometry(lat, doy)
    e0 = 1 + 0.033 * math.cos(math.radians(360 * doy / 365))
    h0 = 24 / math.pi * 1.367 * e0 * (math.cos(phi) * math.cos(decl) * math.sin(ws) + ws * math.sin(phi) * math.sin(decl))
    kt = min(0.8, ghi / h0) if h0 > 0 else 0
    if ws <= math.radians(81.4):
        fd = 1 - 0.2727 * kt + 2.4495 * kt**2 - 11.9514 * kt**3 + 9.3879 * kt**4 if kt < 0.715 else 0.143
    else:
        fd = 1 + 0.2832 * kt - 2.5557 * kt**2 + 0.8448 * kt**3 if kt < 0.722 else 0.175
    b = math.radians(tilt)
    p2 = phi - b if lat >= 0 else phi + b
    ws2 = min(ws, math.acos(max(-1.0, min(1.0, -math.tan(p2) * math.tan(decl)))))
    rb = ((math.cos(p2) * math.cos(decl) * math.sin(ws2) + ws2 * math.sin(p2) * math.sin(decl)) /
          (math.cos(phi) * math.cos(decl) * math.sin(ws) + ws * math.sin(phi) * math.sin(decl)))
    return ghi * ((1 - fd) * rb + fd * (1 + math.cos(b)) / 2 + ALBEDO * (1 - math.cos(b)) / 2)


@dataclass(frozen=True)
class Sky:
    """One typical day somewhere: how much sun, and between which hours."""
    key: str            # "bright" | "dim"
    month: str
    sun_hours: float
    start: float        # clock hour of sunrise
    end: float          # clock hour of sunset
    place: "Place" = field(repr=False, compare=False, default=None)

    @property
    def label(self):
        return f"{self.month} in {self.place.name}"


@dataclass(frozen=True)
class Place:
    key: str
    name: str
    country: str
    lat: float
    lon: float
    utc: float
    t_min: float
    dim_name: str
    ghi: tuple = field(repr=False)

    @property
    def tilt(self):
        return round(min(45.0, max(10.0, abs(self.lat))))

    @property
    def solar_noon(self):
        return 12 + (15 * self.utc - self.lon) / 15

    @property
    def voc_factor(self):
        """How far panel voltage rises on the coldest morning compared with the datasheet (25 C)."""
        return max(VOC_MIN_MARGIN, 1 + VOC_TEMP_COEFF * (25 - self.t_min))

    def window(self, doy):
        half = math.degrees(_geometry(self.lat, doy)[2]) / 15
        return self.solar_noon - half, self.solar_noon + half

    @property
    def days(self):
        return _days(self.key)

    def sky(self, season):
        return _skies(self.key)[SEASON_ALIASES.get(season, season)]

    def public(self):
        s = _skies(self.key)
        return {"key": self.key, "name": self.name, "country": self.country, "tilt": self.tilt, "t_min": self.t_min,
                "voc_factor": round(self.voc_factor, 3), "dim_name": self.dim_name,
                "year_sun_hours": round(sum(d[0] for d in self.days) / 365, 2),
                "seasons": {k: {"month": v.month, "sun_hours": round(v.sun_hours, 1)} for k, v in s.items()}}


PLACES = {k: Place(key=k, name=v["name"], country=v["country"], lat=v["lat"], lon=v["lon"], utc=v["utc"],
                   t_min=v["t_min"], dim_name=v["dim_name"], ghi=tuple(g / 100 for g in v["ghi"]))
          for k, v in DATA["places"].items()}


@lru_cache
def _days(key):
    """[(sun hours on the panel, sunrise, sunset)] for each day of the year."""
    p = PLACES[key]
    return tuple((tilted_sun_hours(g, p.lat, d + 1, p.tilt), *p.window(d + 1)) for d, g in enumerate(p.ghi))


@lru_cache
def _skies(key):
    p, days = PLACES[key], _days(key)
    means = []
    for m in range(12):
        idx = [i for i in range(365) if MONTH_OF_DAY[i] == m]
        means.append((sum(days[i][0] for i in idx) / len(idx), m, idx[len(idx) // 2]))
    out = {}
    for name, (h, m, mid) in (("bright", max(means)), ("dim", min(means))):
        out[name] = Sky(key=name, month=MONTHS[m], sun_hours=h, start=days[mid][1], end=days[mid][2], place=p)
    return out


def place(key):
    return PLACES.get(key or DEFAULT_PLACE, PLACES[DEFAULT_PLACE])


def resolve(season, location=None):
    """Turn ('bright'|'dim', place) into a Sky. A Sky passes straight through."""
    return season if isinstance(season, Sky) else place(location).sky(season)
