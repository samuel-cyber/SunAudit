"""Backup reader for pasted text, used only when Gemini is slow or unavailable.
Plain patterns, no AI. Same rule as Gemini: a value is kept only with the exact words that show it."""
import re

N = r"(\d+(?:\.\d+)?)"
QTY = r"(?<![\d.-])(\d{1,2})(?![\d.])\s*(?:x|×|\*|nos?\.?|units?|pieces?|pcs?|numbers?)?\s*(?:of\s+)?"
BATT = r"(?:batter(?:y|ies)|tubular|lithium|lifepo4|gel|agm)"


def _find(pattern, text):
    return re.search(pattern, text, re.I)


def _put(out, name, m, value=None):
    if m and name not in out:
        out[name] = {"value": m.group(1) if value is None else value, "snippet": m.group(0).strip()}


def read(text: str) -> dict:
    t, out = text, {}
    _put(out, "inverter_kva", _find(N + r"\s*kva\b", t))
    m = _find(r"kva\W{0,3}(?:\w+\W+){0,2}?(12|24|48)\s*v\b", t) or _find(r"\b(12|24|48)\s*v(?:olts?)?\s+(?:\w+\s+){0,2}?(?:inverter|system)", t)
    _put(out, "system_voltage", m)
    _put(out, "battery_kwh", _find(N + r"\s*kwh\b", t))
    _put(out, "battery_ah", _find(N + r"\s*ah\b", t))
    _put(out, "battery_voltage", _find(r"\b(\d{2}(?:\.\d)?)\s*v(?:olts?)?\W{0,3}" + N.replace("(", "(?:", 1) + r"\s*(?:ah|kwh)\b", t)
         or _find(r"\d\s*ah\W{0,3}(\d{2}(?:\.\d)?)\s*v\b", t))
    m = _find(r"\b(lifepo4|lithium)\b", t)
    _put(out, "battery_chemistry", m, "lifepo4")
    if not m:
        _put(out, "battery_chemistry", _find(r"\b(tubular|gel|agm|lead[- ]acid)\b", t), "tubular")
    _put(out, "battery_count", _find(r"\b" + QTY + r"(?:\d+(?:\.\d+)?\s*(?:v|volts?|ah|kwh)\W{0,3}){0,3}(?:[a-z]+\s+){0,2}?" + BATT, t))
    _put(out, "panel_watts", _find(r"\b(\d{3})\s*(?:w|watts?)\b(?=\W+(?:\w+\W+){0,3}?panels?)", t)
         or _find(r"panels?\W+(?:\w+\W+){0,2}?(\d{3})\s*(?:w|watts?)\b", t))
    _put(out, "panel_count", _find(r"\b" + QTY + r"(?:\d{3}\s*(?:w|watts?)\s*)?(?:[a-z]+\s+){0,2}?panels?\b", t))
    m = _find(r"\ball\s+(\d{1,2})\s+(?:panels\s+)?in\s+series", t) or _find(r"\b(\d{1,2})s\d{1,2}p\b", t) or _find(r"\b(\d{1,2})\s+(?:panels\s+)?in\s+series", t)
    _put(out, "panels_in_series", m)
    _put(out, "panel_voc", _find(r"(?<!max )(?<!max\. )\bvoc\W{0,3}" + N, t))
    _put(out, "panel_vmp", _find(r"\bvmp\W{0,3}" + N, t))
    _put(out, "panel_isc", _find(r"\bisc\W{0,3}" + N, t))
    _put(out, "pv_max_voc", _find(r"max\.?\s*(?:pv|solar)\s*(?:input\s*)?(?:voltage|voc|input)?\W{0,3}" + N + r"\s*v", t))
    m = _find(r"mppt\W+(?:\w+\W+){0,2}?" + N + r"\s*v?\s*(?:-|–|to)\s*" + N + r"\s*v", t)
    if m:
        out["mppt_min_v"] = {"value": m.group(1), "snippet": m.group(0)}
        out["mppt_max_v"] = {"value": m.group(2), "snippet": m.group(0)}
    m = _find(r"surge\W+(?:\w+\W+){0,1}?" + N + r"\s*(kw|kva|w)\b", t)
    if m:
        out["inverter_surge_watts"] = {"value": float(m.group(1)) * (1 if m.group(2).lower() == "w" else 1000), "snippet": m.group(0)}
    m = _find(r"(?:₦|\bngn\s*|\bn(?=\d))?\s*" + N + r"\s*(?:m|million)\b", t)
    if m:
        out["price_naira"] = {"value": round(float(m.group(1)) * 1e6), "snippet": m.group(0).strip()}
    else:
        m = _find(r"(?:₦|\bngn\s*|\bn(?=\d))?\s*(\d{1,3}(?:,\d{3}){2,})", t)
        if m:
            out["price_naira"] = {"value": m.group(1).replace(",", ""), "snippet": m.group(0).strip()}
    m = _find(r"(24\s*/\s*7|24\s*(?:hours?|hrs?))(?:\s+(?:steady|constant|uninterrupted))?(?:\s+(?:light|power|electricity|supply))?", t)
    if m:
        out["promise_text"] = {"value": m.group(0).strip(), "snippet": m.group(0).strip()}
    _put(out, "warranty_text", m := _find(r"\d+\s*(?:years?|yrs?|months?)\s*warranty", t), m.group(0) if m else None)
    return {k: v for k, v in out.items() if v["value"] is not None}
