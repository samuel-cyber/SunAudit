"""Three demo quotes, written as messy WhatsApp messages, with their extracted specs.
All quotes, vendors and the battery model are fictional samples."""
from .schema import Field, QuoteSpec


def _spec(text: str, values: dict, source: str = "quote") -> QuoteSpec:
    """values: field -> (value, snippet). Snippets must appear verbatim in text."""
    fields = {}
    for name, (value, snippet) in values.items():
        assert snippet is None or snippet in text, f"snippet not in text: {snippet}"
        fields[name] = Field(value=value, source=source, snippet=snippet)
    return QuoteSpec(**fields)


DEMO1_TEXT = """Good evening ma 🙏 as discussed here is ur quote for the 24/7 light package

✅ 3.5kVA 24V inverter, PV 60-145V
✅ 4 x 550W mono panels (Voc 49.5V, Vmp 41.6V, Isc 14A) all 4 in series
✅ 2 x 12V 200Ah tubular battery
✅ installation, cables, breakers, rack

Total: N3.1m
You will enjoy 24/7 light, fridge TV fans everything 💡
1 yr warranty on installation. 50% deposit to hold the price pls"""

DEMO1_SPEC = _spec(DEMO1_TEXT, {
    "inverter_kva": (3.5, "3.5kVA 24V inverter"),
    "system_voltage": (24, "3.5kVA 24V inverter"),
    "pv_max_voc": (145, "PV 60-145V"),
    "mppt_min_v": (60, "PV 60-145V"),
    "mppt_max_v": (145, "PV 60-145V"),
    "panel_count": (4, "4 x 550W mono panels"),
    "panel_watts": (550, "4 x 550W mono panels"),
    "panel_voc": (49.5, "Voc 49.5V"),
    "panel_vmp": (41.6, "Vmp 41.6V"),
    "panel_isc": (14, "Isc 14A"),
    "panels_in_series": (4, "all 4 in series"),
    "battery_count": (2, "2 x 12V 200Ah tubular battery"),
    "battery_voltage": (12, "2 x 12V 200Ah tubular battery"),
    "battery_ah": (200, "2 x 12V 200Ah tubular battery"),
    "battery_chemistry": ("tubular", "2 x 12V 200Ah tubular battery"),
    "price_naira": (3_100_000, "Total: N3.1m"),
    "promise_text": ("24/7 light", "You will enjoy 24/7 light, fridge TV fans everything"),
    "warranty_text": ("1 yr warranty on installation", "1 yr warranty on installation"),
})

DEMO2_TEXT = """Hello sir good afternoon. 5kva inverter, 2 batteries, 4 panels, 24/7 light, 3.1m. Price valid till friday o, materials are going up"""

DEMO2_SPEC = _spec(DEMO2_TEXT, {
    "inverter_kva": (5, "5kva inverter"),
    "battery_count": (2, "2 batteries"),
    "panel_count": (4, "4 panels"),
    "promise_text": ("24/7 light", "24/7 light"),
    "price_naira": (3_100_000, "3.1m"),
})

DEMO2_REPLY = ("Batteries are 2 x 12V 200Ah tubular, all 4 panels in series, 550W mono Voc 49.5V Vmp 41.6V, "
               "inverter 5kVA 24V, max PV 145V, MPPT 60-115V, surge 7000W")


def demo2_reply_spec() -> QuoteSpec:
    """The Demo 2 spec after the prepared vendor reply, merged by hand (used offline and in tests)."""
    spec = DEMO2_SPEC.model_copy(deep=True)
    r = DEMO2_REPLY
    updates = {
        "battery_count": (2, "2 x 12V 200Ah tubular"),
        "battery_voltage": (12, "2 x 12V 200Ah tubular"),
        "battery_ah": (200, "2 x 12V 200Ah tubular"),
        "battery_chemistry": ("tubular", "2 x 12V 200Ah tubular"),
        "panels_in_series": (4, "all 4 panels in series"),
        "panel_watts": (550, "550W mono"),
        "panel_voc": (49.5, "Voc 49.5V"),
        "panel_vmp": (41.6, "Vmp 41.6V"),
        "inverter_kva": (5, "inverter 5kVA 24V"),
        "system_voltage": (24, "inverter 5kVA 24V"),
        "pv_max_voc": (145, "max PV 145V"),
        "mppt_min_v": (60, "MPPT 60-115V"),
        "mppt_max_v": (115, "MPPT 60-115V"),
        "inverter_surge_watts": (7000, "surge 7000W"),
    }
    for name, (value, snip) in updates.items():
        assert snip in r
        setattr(spec, name, Field(value=value, source="vendor_reply", snippet=snip))
    return spec


DEMO3_TEXT = """SAMPLE QUOTE (fictional vendor) – 5kVA hybrid solar system

Inverter: 5kVA (5000W) 48V hybrid, surge 10kW, PV max 500V, MPPT 120-450V, max input 30A, max PV power 6500W
Battery: 1 x SampleCell LF48-200 (sample model) 48V 200Ah LiFePO4, 90% DoD per datasheet
Panels: 8 x 550W mono, Voc 49.5V, Vmp 41.6V, Isc 14A, wired 4S2P
Price: N6.8m incl. installation
Promise: 24-hour light for fridge, fans, TV and lights
Warranty: inverter 2 yrs, battery 5 yrs, panels 10 yrs"""

DEMO3_SPEC = _spec(DEMO3_TEXT, {
    "inverter_kva": (5, "5kVA (5000W) 48V hybrid"),
    "inverter_watts": (5000, "5kVA (5000W) 48V hybrid"),
    "system_voltage": (48, "5kVA (5000W) 48V hybrid"),
    "inverter_surge_watts": (10000, "surge 10kW"),
    "pv_max_voc": (500, "PV max 500V"),
    "mppt_min_v": (120, "MPPT 120-450V"),
    "mppt_max_v": (450, "MPPT 120-450V"),
    "mppt_max_input_current_a": (30, "max input 30A"),
    "max_pv_power_w": (6500, "max PV power 6500W"),
    "battery_count": (1, "1 x SampleCell LF48-200 (sample model) 48V 200Ah LiFePO4"),
    "battery_voltage": (48, "1 x SampleCell LF48-200 (sample model) 48V 200Ah LiFePO4"),
    "battery_ah": (200, "1 x SampleCell LF48-200 (sample model) 48V 200Ah LiFePO4"),
    "battery_chemistry": ("lifepo4", "1 x SampleCell LF48-200 (sample model) 48V 200Ah LiFePO4"),
    "battery_model": ("SampleCell LF48-200 (sample model)", "SampleCell LF48-200 (sample model)"),
    "battery_dod_max": (0.9, "90% DoD per datasheet"),
    "panel_count": (8, "8 x 550W mono"),
    "panel_watts": (550, "8 x 550W mono"),
    "panel_voc": (49.5, "Voc 49.5V"),
    "panel_vmp": (41.6, "Vmp 41.6V"),
    "panel_isc": (14, "Isc 14A"),
    "panels_in_series": (4, "wired 4S2P"),
    "price_naira": (6_800_000, "Price: N6.8m"),
    "promise_text": ("24-hour light", "24-hour light for fridge, fans, TV and lights"),
    "warranty_text": ("inverter 2 yrs, battery 5 yrs, panels 10 yrs", "inverter 2 yrs, battery 5 yrs, panels 10 yrs"),
})

DEMOS = [
    {"id": "fails", "name": "“24/7 light”", "expected": "FAILS", "text": DEMO1_TEXT, "spec": DEMO1_SPEC, "reply": None},
    {"id": "missing", "name": "Missing specs", "expected": "UNVERIFIED", "text": DEMO2_TEXT, "spec": DEMO2_SPEC, "reply": DEMO2_REPLY},
    {"id": "passes", "name": "Passes", "expected": "PASSES STATED REQUIREMENTS", "text": DEMO3_TEXT, "spec": DEMO3_SPEC, "reply": None},
]


def _norm(s: str) -> str:
    return " ".join(s.lower().split())


def prepared_reply_spec(reply_text: str):
    """Offline fallback: if the text is the prepared Demo 2 reply, return the hand-merged spec."""
    if _norm(reply_text) == _norm(DEMO2_REPLY):
        return demo2_reply_spec()
    return None
