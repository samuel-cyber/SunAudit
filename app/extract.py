"""Gemini-powered reading of quotes and vendor replies. Values are never inferred:
anything without an exact supporting snippet in the text is dropped."""
import base64
import json
import os

from .schema import FIELD_LABELS, SPEC_FIELDS, Field, QuoteSpec

NUMERIC = set(SPEC_FIELDS) - {"battery_chemistry", "battery_model", "promise_text", "warranty_text"}

FIELD_HELP = {
    "inverter_kva": "inverter rating in kVA (number)",
    "inverter_watts": "inverter continuous real power in watts, only if stated in W",
    "inverter_surge_watts": "inverter surge/peak power in watts (10kW -> 10000)",
    "system_voltage": "inverter battery/system voltage, e.g. 12, 24, 48",
    "pv_max_voc": "absolute maximum PV input voltage of the inverter/charge controller",
    "mppt_min_v": "MPPT operating range lower bound in volts",
    "mppt_max_v": "MPPT operating range upper bound in volts",
    "mppt_max_input_current_a": "max PV input current in amps",
    "max_pv_power_w": "max PV array power the inverter accepts, watts",
    "battery_count": "number of batteries",
    "battery_voltage": "voltage of ONE battery",
    "battery_ah": "capacity of ONE battery in Ah",
    "battery_chemistry": "'tubular' (lead-acid/tubular/gel/AGM) or 'lifepo4' (lithium/LiFePO4)",
    "battery_dod_max": "manufacturer max depth of discharge as a fraction (90% -> 0.9)",
    "battery_model": "battery make/model name",
    "battery_kwh": "energy of ONE battery in kWh, only if stated in kWh ('10kWh lithium' -> 10)",
    "panel_count": "number of solar panels",
    "panel_watts": "rating of ONE panel in watts",
    "panel_voc": "open-circuit voltage of ONE panel",
    "panel_vmp": "max-power voltage of ONE panel",
    "panel_isc": "short-circuit current of ONE panel",
    "panels_in_series": "panels per series string (e.g. 'all 4 in series' -> 4, '4S2P' -> 4)",
    "price_naira": "total price in naira as a plain number (3.1m -> 3100000)",
    "promise_text": "what the vendor promises, e.g. '24/7 light'",
    "warranty_text": "warranty terms",
}

PROMPT = """You read solar installation quotes, mostly from Nigeria (often messy WhatsApp text).
Return JSON: {"fields": {<field>: {"value": <number|string|null>, "snippet": <exact words copied from the text, or null>}}}
Fields:
%s

Rules:
- NEVER infer, estimate or assume. If a value is not explicitly written, value and snippet must be null.
- snippet must be copied character-for-character from the text (the shortest phrase that shows the value).
- Do not compute derived values (e.g. do not convert kVA to watts, do not guess panels in series).
- Numbers must be plain JSON numbers.
"""


class ExtractionError(Exception):
    pass


def _client():
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise ExtractionError("The AI quote reader isn't configured (GEMINI_API_KEY missing). The 3 demo quotes still work.")
    try:
        from google import genai
    except ImportError:
        raise ExtractionError("The AI quote reader isn't installed on this server. The 3 demo quotes still work.")
    return genai.Client(api_key=key)


def _ask(text: str, extra: str = "", image_b64=None, image_mime=None) -> dict:
    client = _client()
    from google.genai import types
    model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    fields = "\n".join(f"- {k}: {FIELD_HELP[k]}" for k in SPEC_FIELDS)
    parts = [PROMPT % fields + extra + "\n\nTEXT:\n" + text]
    if image_b64:
        parts.append(types.Part.from_bytes(data=base64.b64decode(image_b64), mime_type=image_mime or "image/png"))
    try:
        resp = client.models.generate_content(
            model=model, contents=parts,
            config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0))
        data = json.loads(resp.text)
    except Exception as e:  # network, quota, bad JSON
        raise ExtractionError(f"The AI quote reader couldn't process this right now ({type(e).__name__}). Try again, or use a demo quote.")
    return data.get("fields", data) if isinstance(data, dict) else {}


def _norm(s: str) -> str:
    return " ".join(str(s).lower().split())


def _clean(name, value):
    if value is None or value == "":
        return None
    if name in NUMERIC:
        try:
            value = float(str(value).replace(",", ""))
        except ValueError:
            return None
        return int(value) if value.is_integer() else value
    if name == "battery_chemistry":
        v = str(value).lower()
        return "lifepo4" if ("lifepo" in v or "lithium" in v) else ("tubular" if v else None)
    return str(value)


def _fields_from(raw: dict, text: str, source: str, require_snippet_in_text: bool) -> dict:
    out = {}
    t = _norm(text)
    for name in SPEC_FIELDS:
        item = raw.get(name) or {}
        if not isinstance(item, dict):
            continue
        value, snippet = _clean(name, item.get("value")), item.get("snippet")
        if value is None:
            continue
        if require_snippet_in_text and (not snippet or _norm(snippet) not in t):
            continue  # unsupported by the text: treat as not stated
        out[name] = Field(value=value, source=source, snippet=snippet)
    return out


def extract_quote(text: str, image_b64=None, image_mime=None) -> QuoteSpec:
    raw = _ask(text, image_b64=image_b64, image_mime=image_mime)
    # With an image, snippets come from the image, so they can't be checked against the pasted text.
    return QuoteSpec(**_fields_from(raw, text, "quote", require_snippet_in_text=not image_b64))


def diff_specs(old: QuoteSpec, new: QuoteSpec) -> list:
    changes = []
    for name in SPEC_FIELDS:
        a, b = getattr(old, name), getattr(new, name)
        if a.value != b.value:
            changes.append({"field": name, "label": FIELD_LABELS[name], "old": a.value, "new": b.value, "snippet": b.snippet})
    return changes


def merge_vendor_reply(spec: QuoteSpec, reply_text: str):
    context = "\nContext: this is the vendor's REPLY to questions about an earlier quote. Only return values stated in the reply."
    raw = _ask(reply_text, extra=context)
    updates = _fields_from(raw, reply_text, "vendor_reply", require_snippet_in_text=True)
    new = spec.model_copy(deep=True)
    for name, f in updates.items():
        setattr(new, name, f)
    return new, diff_specs(spec, new)
