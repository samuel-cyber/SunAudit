"""Data shapes for SunAudit. Every spec value carries where it came from."""
from typing import Any, Literal, Optional

from pydantic import BaseModel
from pydantic import Field as PydField

Season = Literal["bright", "dim", "december", "august"]
Location = Literal["lagos", "abuja", "sanjuan", "toronto"]
Source = Literal["quote", "vendor_reply", "user", "assumed"]
STATED_SOURCES = ("quote", "vendor_reply", "user")


class Field(BaseModel):
    value: Any = None
    source: Source = "quote"
    snippet: Optional[str] = None


def _f():
    return PydField(default_factory=Field)


SPEC_FIELDS = [
    "inverter_kva", "inverter_watts", "inverter_surge_watts", "system_voltage",
    "pv_max_voc", "mppt_min_v", "mppt_max_v", "mppt_max_input_current_a", "max_pv_power_w",
    "battery_count", "battery_voltage", "battery_ah", "battery_chemistry", "battery_dod_max",
    "battery_model", "battery_kwh", "panel_count", "panel_watts", "panel_voc", "panel_vmp", "panel_isc",
    "panels_in_series", "price_naira", "promise_text", "warranty_text",
]

FIELD_LABELS = {
    "inverter_kva": "Inverter size (kVA)",
    "inverter_watts": "Inverter real power (W)",
    "inverter_surge_watts": "Inverter surge rating (W)",
    "system_voltage": "System (battery bus) voltage (V)",
    "pv_max_voc": "Max PV input voltage (V)",
    "mppt_min_v": "MPPT minimum voltage (V)",
    "mppt_max_v": "MPPT maximum voltage (V)",
    "mppt_max_input_current_a": "MPPT max input current (A)",
    "max_pv_power_w": "Max PV array power (W)",
    "battery_count": "Number of batteries",
    "battery_voltage": "Battery voltage (V)",
    "battery_ah": "Battery capacity (Ah)",
    "battery_chemistry": "Battery chemistry",
    "battery_dod_max": "Battery max depth of discharge",
    "battery_model": "Battery model",
    "battery_kwh": "Battery size (kWh each)",
    "panel_count": "Number of panels",
    "panel_watts": "Panel rating (W)",
    "panel_voc": "Panel Voc (V)",
    "panel_vmp": "Panel Vmp (V)",
    "panel_isc": "Panel Isc (A)",
    "panels_in_series": "Panels per series string",
    "price_naira": "Price (₦)",
    "promise_text": "Vendor promise",
    "warranty_text": "Warranty",
}

CRITICAL_FIELDS = [
    "battery_ah", "battery_chemistry", "battery_model", "pv_max_voc",
    "mppt_min_v", "mppt_max_v", "inverter_surge_watts", "panel_voc",
]


class QuoteSpec(BaseModel):
    inverter_kva: Field = _f()
    inverter_watts: Field = _f()
    inverter_surge_watts: Field = _f()
    system_voltage: Field = _f()
    pv_max_voc: Field = _f()
    mppt_min_v: Field = _f()
    mppt_max_v: Field = _f()
    mppt_max_input_current_a: Field = _f()
    max_pv_power_w: Field = _f()
    battery_count: Field = _f()
    battery_voltage: Field = _f()
    battery_ah: Field = _f()
    battery_chemistry: Field = _f()  # "tubular" | "lifepo4"
    battery_dod_max: Field = _f()
    battery_model: Field = _f()
    battery_kwh: Field = _f()  # one battery; how lithium is usually sold
    panel_count: Field = _f()
    panel_watts: Field = _f()
    panel_voc: Field = _f()
    panel_vmp: Field = _f()
    panel_isc: Field = _f()
    panels_in_series: Field = _f()
    price_naira: Field = _f()
    promise_text: Field = _f()
    warranty_text: Field = _f()

    def v(self, name: str):
        return getattr(self, name).value

    def known(self, name: str) -> bool:
        return getattr(self, name).value not in (None, "")

    def stated(self, name: str) -> bool:
        f = getattr(self, name)
        return f.value not in (None, "") and f.source in STATED_SOURCES

    def missing(self, names) -> list:
        return [n for n in names if not self.known(n)]


class Appliance(BaseModel):
    key: str = ""
    name: str
    running_w: float
    start_multiplier: float = 1.0
    duty_cycle: float = 1.0
    hours: list[list[float]] = PydField(default_factory=lambda: [[0, 24]])
    source: Source = "assumed"


# Default household loads. All values are labelled assumptions.
DEFAULT_APPLIANCES = {
    "fridge": Appliance(key="fridge", name="Fridge", running_w=120, start_multiplier=3, duty_cycle=0.4, hours=[[0, 24]]),
    "ac": Appliance(key="ac", name="AC 1.5 HP", running_w=1100, start_multiplier=3, duty_cycle=0.7, hours=[[21, 6]]),
    "fans": Appliance(key="fans", name="2 fans", running_w=110, start_multiplier=1, duty_cycle=1.0, hours=[[19, 7]]),
    "tv": Appliance(key="tv", name="TV + decoder", running_w=70, start_multiplier=1, duty_cycle=1.0, hours=[[18, 24]]),
    "lights": Appliance(key="lights", name="Lights + router", running_w=50, start_multiplier=1, duty_cycle=1.0, hours=[[18, 7]]),
}
DEFAULT_SELECTION = ["fridge", "fans", "tv", "lights"]


def _a(key, name, w, start, duty, hours):
    return Appliance(key=key, name=name, running_w=w, start_multiplier=start, duty_cycle=duty, hours=hours)


# What the power is for. Same rule: every figure is a labelled, editable assumption.
SITES = {
    "home": {"name": "Home", "blurb": "Family house", "when_off": "The fans stop, the fridge starts to warm, and the house is dark until morning.",
             "apps": list(DEFAULT_APPLIANCES.values()), "selected": DEFAULT_SELECTION},
    "shop": {"name": "Shop", "blurb": "Cold drinks, lights, POS", "when_off": "The chillers stop. Stock warms in a locked shop until someone opens up.",
             "apps": [_a("chillers", "Drinks chiller", 350, 3, 0.5, [[0, 24]]), _a("freezer", "Chest freezer", 180, 3, 0.5, [[0, 24]]),
                      _a("shoplights", "Shop lights", 80, 1, 1.0, [[7, 21]]), _a("shopfans", "2 fans", 110, 1, 1.0, [[8, 20]]),
                      _a("pos", "POS, router, camera", 50, 1, 1.0, [[0, 24]])],
             "selected": ["chillers", "freezer", "shoplights", "shopfans", "pos"]},
    "warehouse": {"name": "Warehouse", "blurb": "Security, cameras, loading", "when_off": "The security lights and cameras go off with the stock still inside.",
                  "apps": [_a("security", "Security lights", 200, 1, 1.0, [[18.5, 6.5]]), _a("cctv", "Cameras + router", 60, 1, 1.0, [[0, 24]]),
                           _a("bay", "Loading bay lights", 200, 1, 1.0, [[8, 18]]), _a("bigfans", "2 industrial fans", 300, 2, 1.0, [[9, 17]]),
                           _a("office", "Office laptop + printer", 150, 1, 1.0, [[8, 18]])],
                  "selected": ["security", "cctv", "bay", "bigfans", "office"]},
}


def default_appliances(keys=None) -> list[Appliance]:
    keys = DEFAULT_SELECTION if keys is None else keys
    return [DEFAULT_APPLIANCES[k].model_copy(deep=True) for k in keys if k in DEFAULT_APPLIANCES]


class EvidenceItem(BaseModel):
    id: str
    title: str
    status: Literal["fail", "warn", "unverified", "pass"]
    vendor_specified: dict  # {text, snippet}
    calculation: str
    equipment_allows: dict  # {limit, source}
    why_it_matters: str
    confidence: str
    stated_backed: bool = False  # a fail built only on vendor-stated values
    blocked_by: list[str] = PydField(default_factory=list)


class AuditRequest(BaseModel):
    spec: QuoteSpec
    appliances: Optional[list[Appliance]] = None
    season: Season = "bright"
    location: Location = "lagos"


class ExtractRequest(BaseModel):
    text: str = ""
    image_base64: Optional[str] = None
    image_mime: Optional[str] = None


class VendorReplyRequest(BaseModel):
    spec: QuoteSpec
    reply_text: str
    appliances: Optional[list[Appliance]] = None
    season: Season = "bright"
    location: Location = "lagos"
