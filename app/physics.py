"""Deterministic physics for SunAudit. Pure functions, no AI."""
import math

from .climate import MONTH_OF_DAY, MONTHS, VOC_MIN_MARGIN, VOC_TEMP_COEFF, resolve
from .schema import Appliance, EvidenceItem, FIELD_LABELS, QuoteSpec

# Labelled engineering assumptions
PERFORMANCE_RATIO = 0.70
INVERTER_EFF = 0.90
CHARGE_EFF = {"tubular": 0.80, "lifepo4": 0.95}
DOD_DEFAULT = {"tubular": 0.5, "lifepo4": 0.8}
POWER_FACTOR = 0.8

SIM_START = 19.5  # 7:30 PM
STEP_H = 0.25
STEPS = 96
SUNRISE_MIN = int((24 + 7.0 - SIM_START) * 60)  # minutes from 19:30 to 07:00 = 690


def clock(hours_abs: float) -> str:
    total = int(round(hours_abs * 60)) % (24 * 60)
    return f"{total // 60:02d}:{total % 60:02d}"


def minutes_to_clock(minutes_since_start: float) -> str:
    return clock(SIM_START + minutes_since_start / 60)


def is_on(app: Appliance, hour: float) -> bool:
    h = hour % 24
    for start, end in app.hours:
        if start <= end:
            if start <= h < end:
                return True
        elif h >= start or h < end:
            return True
    return False


def battery_energy(count, voltage, ah, chemistry, dod_max=None):
    """Return (nameplate_wh, floor_wh, dod_used, dod_assumed)."""
    nameplate = count * voltage * ah
    dod_assumed = dod_max is None
    dod = DOD_DEFAULT.get(chemistry, 0.5) if dod_assumed else dod_max
    return nameplate, nameplate * (1 - dod), dod, dod_assumed


def inverter_real_watts(watts=None, kva=None):
    """Return (real_watts, power_factor_assumed)."""
    if watts:
        return float(watts), False
    if kva:
        return kva * 1000 * POWER_FACTOR, True
    return None, False


def pv_daily_wh(panel_count, panel_watts, season):
    return panel_count * panel_watts * resolve(season).sun_hours * PERFORMANCE_RATIO


def pv_at(hour, daily_wh, start=7.0, end=18.5):
    h = hour % 24
    if h < start or h > end:
        return 0.0
    length = end - start
    peak = daily_wh * math.pi / (2 * length)
    return peak * math.sin(math.pi * (h - start) / length)


def load_at(appliances, hour):
    return sum(a.running_w * a.duty_cycle for a in appliances if is_on(a, hour))


def simulate(nameplate_wh, floor_wh, charge_eff, daily_pv_wh, appliances, window=(7.0, 18.5)):
    """24 h state-of-charge simulation, 15-min steps, 19:30 to 19:30, battery full at start."""
    batt = nameplate_wh
    series = [{"time": clock(SIM_START), "soc_percent": 100.0, "pv_w": 0, "load_w": round(load_at(appliances, SIM_START)), "power_on": True}]
    first_off = None
    off_hours = 0.0
    soc_at_sunset = None
    for i in range(STEPS):
        t = SIM_START + i * STEP_H
        pv = pv_at(t + STEP_H / 2, daily_pv_wh, *window)
        load = load_at(appliances, t)
        frac = 1.0
        if pv * INVERTER_EFF >= load:
            surplus_dc = pv - load / INVERTER_EFF
            batt = min(nameplate_wh, batt + surplus_dc * charge_eff * STEP_H)
        else:
            need = (load - pv * INVERTER_EFF) / INVERTER_EFF * STEP_H
            avail = batt - floor_wh
            if need <= avail + 1e-9:
                batt -= need
            else:
                frac = max(0.0, avail / need) if need > 0 else 1.0
                batt = floor_wh
        on = frac >= 0.999
        if not on:
            if first_off is None:
                first_off = (i + frac) * STEP_H * 60  # minutes since 19:30
            off_hours += (1 - frac) * STEP_H
        t_end = t + STEP_H
        soc = batt / nameplate_wh * 100 if nameplate_wh else 0
        if window[0] < (t_end % 24) <= window[1] + STEP_H:
            soc_at_sunset = max(soc_at_sunset or 0, soc)  # peak charge reached during daylight
        series.append({"time": clock(t_end), "soc_percent": round(soc, 1), "pv_w": round(pv),
                       "load_w": round(load), "power_on": on})
    return {
        "series": series,
        "first_off_min": first_off,
        "first_off": minutes_to_clock(first_off) if first_off is not None else None,
        "hours_without_power": round(off_hours, 2),
        "full_by_sunset": soc_at_sunset is not None and soc_at_sunset >= 99.5,
        "min_soc": round(min(p["soc_percent"] for p in series), 1),
    }


def replay_year(nameplate_wh, floor_wh, charge_eff, array_w, appliances, where):
    """Run the same battery through 365 real nights in a row. Charge carries over, so three grey
    days hurt more than one. Starts full at 19:30 on 1 January; night n is followed by day n+1."""
    loads = [load_at(appliances, SIM_START + i * STEP_H) for i in range(STEPS)]
    mids = [(SIM_START + (i + 0.5) * STEP_H) % 24 for i in range(STEPS)]
    batt, nights = nameplate_wh, []
    for d in range(365):
        # evening light belongs to today, everything after midnight to tomorrow
        today, tomorrow = where.days[d], where.days[(d + 1) % 365]
        sun = [(h * array_w * PERFORMANCE_RATIO, a, b) for h, a, b in (today, tomorrow)]
        first_off, night_off, day_off = None, 0.0, 0.0
        for i in range(STEPS):
            wh, a, b = sun[0] if SIM_START + i * STEP_H < 24 else sun[1]
            pv = pv_at(mids[i], wh, a, b) if wh else 0.0
            load, frac = loads[i], 1.0
            if pv * INVERTER_EFF >= load:
                batt = min(nameplate_wh, batt + (pv - load / INVERTER_EFF) * charge_eff * STEP_H)
            else:
                need = (load - pv * INVERTER_EFF) / INVERTER_EFF * STEP_H
                avail = batt - floor_wh
                if need <= avail + 1e-9:
                    batt -= need
                else:
                    frac, batt = max(0.0, avail / need), floor_wh
            if frac < 0.999:
                m = (i + frac) * STEP_H * 60
                if m < SUNRISE_MIN:
                    first_off = m if first_off is None else first_off
                    night_off += (1 - frac) * STEP_H
                else:
                    day_off += (1 - frac) * STEP_H
        nights.append((first_off, night_off, day_off))
    dark = [n[0] is not None for n in nights]
    streak = best = 0
    for x in dark:
        streak = streak + 1 if x else 0
        best = max(best, streak)
    by_month = [0] * 12
    for d, x in enumerate(dark):
        by_month[MONTH_OF_DAY[d]] += x
    worst = max(range(12), key=lambda m: by_month[m])
    return {
        "dark_nights": sum(dark), "hours_off": round(sum(n[1] + n[2] for n in nights)),
        "longest_streak": best, "by_month": by_month,
        "worst_month": MONTHS[worst] if by_month[worst] else None, "worst_month_nights": by_month[worst],
        "nights": [round(n[1], 1) if n[0] is not None else 0 for n in nights],
    }


# ---------------- Checks ----------------

def _fmt(x, unit=""):
    if x is None:
        return "not stated"
    if isinstance(x, float) and x.is_integer():
        x = int(x)
    if isinstance(x, float):
        x = round(x, 1)
    return f"{x:,}{unit}" if isinstance(x, (int, float)) else f"{x}{unit}"


def _vendor(spec: QuoteSpec, names):
    parts, snippets = [], []
    for n in names:
        f = getattr(spec, n)
        tag = "" if f.source in ("quote",) else f" ({f.source.replace('_', ' ')})"
        parts.append(f"{FIELD_LABELS[n]}: {_fmt(f.value)}{tag if f.value is not None else ''}")
        if f.snippet and f.snippet not in snippets:
            snippets.append(f.snippet)
    return {"text": "; ".join(parts), "snippet": " … ".join(snippets) if snippets else None}


def _src(spec, name):
    f = getattr(spec, name)
    if f.value is None:
        return "not stated"
    return {"quote": "vendor quote", "vendor_reply": "vendor reply", "user": "entered by user", "assumed": "assumed default"}[f.source]


def _confidence(spec, names, extra_assumptions=()):
    assumed = [FIELD_LABELS[n] for n in names if spec.known(n) and not spec.stated(n)]
    assumed += list(extra_assumptions)
    return "stated" if not assumed else "depends on assumptions: " + ", ".join(assumed)


def parallel_strings(spec: QuoteSpec):
    n = spec.v("panels_in_series")
    count = spec.v("panel_count")
    if not n:
        return None
    if not count:
        return 1
    return max(1, int(count // n))


def _unverified(id_, title, spec, names, why, needed, calc):
    missing = spec.missing(needed)
    return EvidenceItem(
        id=id_, title=title, status="unverified", vendor_specified=_vendor(spec, names),
        calculation=calc + " Cannot run: " + ", ".join(FIELD_LABELS[m] for m in missing) + " not stated.",
        equipment_allows={"limit": "unknown", "source": "not stated by vendor"},
        why_it_matters=why, confidence="cannot be checked until the vendor states the missing values",
        blocked_by=missing,
    )


def check_string_voc(spec: QuoteSpec, where=None) -> EvidenceItem:
    where = where or resolve("bright").place
    factor = where.voc_factor
    names = ["panel_voc", "panels_in_series", "pv_max_voc"]
    why = "If the string voltage exceeds the inverter's PV input limit, the solar charger can be permanently damaged and warranty voided."
    title = "Panel string voltage vs inverter PV limit"
    if spec.missing(names):
        return _unverified("string_voc", title, spec, names, why, names, f"String Voc = panel Voc × panels in series × {factor:.2f} (cold-morning factor for {where.name}).")
    voc, n, limit = spec.v("panel_voc"), spec.v("panels_in_series"), spec.v("pv_max_voc")
    nominal = voc * n
    margin = nominal * factor
    status = "fail" if margin > limit else "pass"
    if factor > VOC_MIN_MARGIN:
        reason = (f"Panels make more voltage in the cold. The coldest air in {where.name} in ten years was {where.t_min:.0f} °C, "
                  f"which adds {VOC_TEMP_COEFF * 100:.1f}% per degree below 25 °C.")
    else:
        reason = f"{where.name} never gets cold enough to need more than the standard 5% margin (ten-year low {where.t_min:.0f} °C)."
    calc = (f"{_fmt(voc)} V × {_fmt(n)} in series = {nominal:.1f} V nominal; × {factor:.2f} on the coldest morning = {margin:.1f} V "
            f"vs {_fmt(limit)} V limit. {reason}")
    if status == "fail" and nominal > limit:
        calc += f" Even at 25 °C, {nominal:.1f} V is over the limit."
    return EvidenceItem(
        id="string_voc", title=title, status=status, vendor_specified=_vendor(spec, names), calculation=calc,
        equipment_allows={"limit": f"Max PV input {_fmt(limit)} V", "source": _src(spec, "pv_max_voc")},
        why_it_matters=why, confidence=_confidence(spec, names, [f"{factor:.2f} cold-morning voltage factor"] if not nominal > limit else []),
        stated_backed=status == "fail" and all(spec.stated(x) for x in names))


def check_string_vmp(spec: QuoteSpec) -> EvidenceItem:
    names = ["panel_vmp", "panels_in_series", "mppt_min_v", "mppt_max_v"]
    why = "Outside the MPPT window the charger cannot track the panels, so most of the solar energy you paid for is never harvested."
    title = "Panel string working voltage vs MPPT window"
    if spec.missing(names):
        return _unverified("string_vmp", title, spec, names, why, names, "String Vmp = panel Vmp × panels in series.")
    vmp, n = spec.v("panel_vmp"), spec.v("panels_in_series")
    lo, hi = spec.v("mppt_min_v"), spec.v("mppt_max_v")
    s = vmp * n
    status = "fail" if (s < lo or s > hi) else "pass"
    where = "above" if s > hi else ("below" if s < lo else "inside")
    return EvidenceItem(
        id="string_vmp", title=title, status=status, vendor_specified=_vendor(spec, names),
        calculation=f"{_fmt(vmp)} V × {_fmt(n)} in series = {s:.1f} V, {where} the {_fmt(lo)}–{_fmt(hi)} V tracking window.",
        equipment_allows={"limit": f"MPPT {_fmt(lo)}–{_fmt(hi)} V", "source": _src(spec, "mppt_max_v")},
        why_it_matters=why, confidence=_confidence(spec, names),
        stated_backed=status == "fail" and all(spec.stated(x) for x in names))


def check_string_isc(spec: QuoteSpec) -> EvidenceItem:
    names = ["panel_isc", "panels_in_series", "panel_count", "mppt_max_input_current_a"]
    why = "Current above the charger's input limit is clipped, so some panel output is wasted; check the datasheet for safe limits."
    title = "Array current vs MPPT input current"
    needed = ["panel_isc", "panels_in_series", "mppt_max_input_current_a"]
    if spec.missing(needed):
        return _unverified("string_isc", title, spec, names, why, needed, "Array Isc = panel Isc × parallel strings.")
    isc, p, limit = spec.v("panel_isc"), parallel_strings(spec), spec.v("mppt_max_input_current_a")
    total = isc * p
    status = "warn" if total > limit else "pass"
    return EvidenceItem(
        id="string_isc", title=title, status=status, vendor_specified=_vendor(spec, names),
        calculation=f"{_fmt(isc)} A × {p} parallel string(s) = {total:.1f} A vs {_fmt(limit)} A limit.",
        equipment_allows={"limit": f"MPPT input {_fmt(limit)} A", "source": _src(spec, "mppt_max_input_current_a")},
        why_it_matters=why, confidence=_confidence(spec, names))


def check_array_power(spec: QuoteSpec) -> EvidenceItem:
    names = ["panel_count", "panel_watts", "max_pv_power_w"]
    why = "Panels beyond the inverter's PV power rating are clipped at midday, so you pay for capacity that is not used."
    title = "Array size vs inverter PV power rating"
    if spec.missing(names):
        return _unverified("array_power", title, spec, names, why, names, "Array W = panel count × panel W.")
    total = spec.v("panel_count") * spec.v("panel_watts")
    limit = spec.v("max_pv_power_w")
    status = "warn" if total > limit else "pass"
    return EvidenceItem(
        id="array_power", title=title, status=status, vendor_specified=_vendor(spec, names),
        calculation=f"{_fmt(spec.v('panel_count'))} × {_fmt(spec.v('panel_watts'))} W = {total:,.0f} W vs {_fmt(limit)} W rating.",
        equipment_allows={"limit": f"Max PV power {_fmt(limit)} W", "source": _src(spec, "max_pv_power_w")},
        why_it_matters=why, confidence=_confidence(spec, names))


def peak_running_load(appliances):
    hours = [SIM_START + i * STEP_H for i in range(STEPS)]
    best, at = 0.0, SIM_START
    for h in hours:
        s = sum(a.running_w for a in appliances if is_on(a, h))
        if s > best:
            best, at = s, h
    return best, at


def peak_surge_load(appliances):
    best, detail = 0.0, None
    for i in range(STEPS):
        h = SIM_START + i * STEP_H
        on = [a for a in appliances if is_on(a, h)]
        if not on:
            continue
        big = max(on, key=lambda a: a.running_w * (a.start_multiplier - 1))
        others = sum(a.running_w for a in on if a is not big)
        total = big.running_w * big.start_multiplier + others
        if total > best:
            best, detail = total, (big, others)
    return best, detail


def check_inverter_power(spec: QuoteSpec, appliances) -> EvidenceItem:
    names = ["inverter_watts", "inverter_kva"]
    why = "If everything you switch on together needs more than the inverter can deliver, it trips off."
    title = "Inverter real power vs peak running load"
    real, pf_assumed = inverter_real_watts(spec.v("inverter_watts"), spec.v("inverter_kva"))
    peak, at = peak_running_load(appliances)
    if real is None:
        return _unverified("inverter_power", title, spec, names, why, ["inverter_kva"], f"Peak running load = {peak:,.0f} W at {clock(at)}.")
    used = ["inverter_watts"] if spec.known("inverter_watts") else ["inverter_kva"]
    if pf_assumed:
        calc = f"{_fmt(spec.v('inverter_kva'))} kVA × 1000 × 0.8 power factor = {real:,.0f} W; "
    else:
        calc = f"Stated {real:,.0f} W; "
    calc += f"peak simultaneous running load = {peak:,.0f} W at {clock(at)} (" + ", ".join(
        f"{a.name} {a.running_w:.0f} W" for a in appliances if is_on(a, at)) + ")."
    status = "fail" if peak > real else "pass"
    return EvidenceItem(
        id="inverter_power", title=title, status=status, vendor_specified=_vendor(spec, used), calculation=calc,
        equipment_allows={"limit": f"{real:,.0f} W continuous", "source": _src(spec, used[0]) + (" (power factor 0.8 assumed)" if pf_assumed else "")},
        why_it_matters=why, confidence=_confidence(spec, used, ["power factor 0.8"] if pf_assumed else []),
        stated_backed=status == "fail" and spec.stated(used[0]))


def check_surge(spec: QuoteSpec, appliances) -> EvidenceItem:
    names = ["inverter_surge_watts"]
    why = "Compressors (fridge, AC) draw several times their running power for a second at start; an inverter without enough surge trips."
    title = "Inverter surge vs appliance start-up"
    need, detail = peak_surge_load(appliances)
    if detail:
        big, others = detail
        calc = f"{big.name} start {big.running_w:.0f} W × {big.start_multiplier:g} = {big.running_w * big.start_multiplier:,.0f} W + other running loads {others:,.0f} W = {need:,.0f} W needed."
    else:
        calc = "No appliances selected."
    if not spec.known("inverter_surge_watts"):
        return EvidenceItem(
            id="surge", title=title, status="unverified", vendor_specified=_vendor(spec, names),
            calculation=calc + " Surge rating not stated, so this cannot be confirmed.",
            equipment_allows={"limit": "unknown", "source": "not stated by vendor"}, why_it_matters=why,
            confidence="cannot be checked until the vendor states the surge rating", blocked_by=["inverter_surge_watts"])
    limit = spec.v("inverter_surge_watts")
    status = "fail" if need > limit else "pass"
    return EvidenceItem(
        id="surge", title=title, status=status, vendor_specified=_vendor(spec, names),
        calculation=calc + f" Inverter surge {_fmt(limit)} W.",
        equipment_allows={"limit": f"Surge {_fmt(limit)} W", "source": _src(spec, "inverter_surge_watts")},
        why_it_matters=why, confidence=_confidence(spec, names, ["appliance start multipliers"]),
        stated_backed=status == "fail" and spec.stated("inverter_surge_watts"))


def check_battery_arrangement(spec: QuoteSpec) -> EvidenceItem:
    names = ["battery_count", "battery_voltage", "system_voltage"]
    why = "Batteries must add up to the inverter's battery voltage exactly; a mismatch means the system cannot be wired as quoted."
    title = "Battery arrangement vs system voltage"
    if spec.missing(names):
        return _unverified("battery_arrangement", title, spec, names, why, names, "Need count × voltage arrangement that equals the system voltage.")
    c, bv, sv = spec.v("battery_count"), spec.v("battery_voltage"), spec.v("system_voltage")
    ok = sv % bv == 0 and c % (sv // bv) == 0 if bv and sv >= bv else False
    if ok:
        s = int(sv // bv)
        calc = f"{_fmt(c)} × {_fmt(bv)} V: {s} in series = {_fmt(sv)} V, {int(c // s)} parallel string(s)."
    else:
        calc = f"{_fmt(c)} × {_fmt(bv)} V batteries cannot be arranged in whole series strings to make {_fmt(sv)} V."
    status = "pass" if ok else "fail"
    return EvidenceItem(
        id="battery_arrangement", title=title, status=status, vendor_specified=_vendor(spec, names), calculation=calc,
        equipment_allows={"limit": f"{_fmt(sv)} V battery bus", "source": _src(spec, "system_voltage")},
        why_it_matters=why, confidence=_confidence(spec, names),
        stated_backed=status == "fail" and all(spec.stated(x) for x in names))


def check_runtime(scenarios: list, stated_backed: bool, assumptions: list, vendor: dict, pv_note: str = "") -> EvidenceItem:
    """scenarios: list of {label, result}. Fails if power runs out before 07:00."""
    why = "The vendor promised light through the night; this is when the battery actually reaches its safe floor."
    offs = [s["result"]["first_off_min"] for s in scenarios]
    night_offs = [o for o in offs if o is not None and o < SUNRISE_MIN]
    conf = "depends on assumptions: " + ", ".join(assumptions) if assumptions else "stated"
    lines = []
    for s in scenarios:
        r = s["result"]
        lines.append(f"{s['label']}: " + (f"power off at {r['first_off']}, {r['hours_without_power']} h without power" if r["first_off"] else f"no power cut (lowest {r['min_soc']}%)") + ("; back to 100% by sunset" if r["full_by_sunset"] else "; NOT back to 100% by sunset"))
    calc = "; ".join(lines) + "." + (f" {pv_note}" if pv_note else "")
    if len(scenarios) == 1 or len(night_offs) == len(scenarios):
        if night_offs:
            if len(scenarios) == 1:
                title = f"Power runs out at {minutes_to_clock(night_offs[0])}"
            else:
                title = f"Power runs out between {minutes_to_clock(min(night_offs))} and {minutes_to_clock(max(night_offs))}"
            status = "fail"
        else:
            day_offs = [o for o in offs if o is not None]
            if day_offs:
                title, status = f"Battery lasts the night but power cuts at {minutes_to_clock(min(day_offs))}", "warn"
            else:
                title, status = "Battery lasts the full 24 hours", "pass"
    elif night_offs:
        title = f"Power could run out as early as {minutes_to_clock(min(night_offs))}, or last the night"
        status, stated_backed = "unverified", False
    else:
        title, status = "Battery lasts the night in every plausible scenario", "pass"
    return EvidenceItem(
        id="runtime", title=title, status=status, vendor_specified=vendor, calculation=calc,
        equipment_allows={"limit": "Usable energy between full and the depth-of-discharge floor", "source": "battery specs"},
        why_it_matters=why, confidence=conf, stated_backed=status == "fail" and stated_backed)
