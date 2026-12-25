"""Audit orchestrator: checks, scenario ranges, sensitivity, verdict, options."""
import itertools

from . import physics as p
from .climate import resolve
from .schema import (CRITICAL_FIELDS, FIELD_LABELS, SPEC_FIELDS, Appliance, Field, QuoteSpec,
                     default_appliances)

CHECK_WEIGHT = {"string_voc": 90, "surge": 90, "battery_arrangement": 60}  # minutes-equivalent for ranking
SEVERITY = {"fail": 0, "unverified": 1, "warn": 2, "pass": 3}
MAX_DARK_NIGHTS = 36  # one night in ten. More than that and "it lasts the night" is not a fair description.
BATTERY_FIELDS = ["battery_model", "battery_ah", "battery_chemistry", "battery_voltage", "battery_count", "battery_dod_max"]

QUESTION_GROUPS = [
    ("battery", BATTERY_FIELDS,
     "Please confirm the exact battery model and its usable capacity in Ah, and whether it is tubular or lithium (LiFePO4)."),
    ("pv_limit", ["pv_max_voc"],
     "Please confirm the inverter's maximum PV input voltage (Voc max) from its datasheet."),
    ("mppt", ["mppt_min_v", "mppt_max_v", "mppt_max_input_current_a"],
     "Please confirm the inverter's MPPT voltage range and maximum PV input current from its datasheet."),
    ("surge", ["inverter_surge_watts"],
     "Please confirm the inverter's surge (peak) rating in watts. Can it start the fridge or AC compressor?"),
    ("panels", ["panel_voc", "panel_vmp", "panel_isc", "panel_watts", "panels_in_series", "panel_count"],
     "Please send the panel datasheet (watts, Voc, Vmp, Isc) and say how many panels will be wired in series per string."),
    ("system", ["system_voltage", "inverter_kva"],
     "Please confirm the inverter model, its kVA rating and its battery voltage (12, 24 or 48 V)."),
    ("array", ["max_pv_power_w"],
     "Please confirm the inverter's maximum PV array power in watts."),
]


def _battery_scenarios(spec: QuoteSpec, dod_shift=None):
    """Return list of (label, params, assumptions) across plausible values for unknown battery fields."""
    chems = [spec.v("battery_chemistry")] if spec.known("battery_chemistry") else ["tubular", "lifepo4"]
    ahs = [spec.v("battery_ah")] if spec.known("battery_ah") else [100, 150, 220]
    volt = spec.v("battery_voltage") if spec.known("battery_voltage") else 12
    if spec.known("battery_count"):
        count = spec.v("battery_count")
    elif spec.known("system_voltage"):
        count = max(1, int(spec.v("system_voltage") // volt))
    else:
        count = 2
    base_assume = []
    if not spec.known("battery_voltage"):
        base_assume.append("battery voltage 12 V (assumed)")
    if not spec.known("battery_count"):
        base_assume.append(f"{count} batteries (assumed)")
    out = []
    for chem, ah in itertools.product(chems, ahs):
        dod = spec.v("battery_dod_max") if spec.known("battery_dod_max") else None
        a = list(base_assume)
        if dod is None:
            a.append(f"DoD {p.DOD_DEFAULT[chem]} ({'tubular' if chem == 'tubular' else 'LiFePO4'} default)")
        if dod_shift is not None and dod is None:
            dod = min(0.95, max(0.3, p.DOD_DEFAULT[chem] + dod_shift))
        bits = []
        if len(chems) > 1:
            bits.append("tubular" if chem == "tubular" else "LiFePO4")
        if len(ahs) > 1:
            bits.append(f"{ah} Ah")
        label = (f"{count} × {volt:g} V " + " ".join(bits)) if bits else "As quoted"
        out.append((label, dict(count=count, voltage=volt, ah=ah, chemistry=chem, dod=dod), a))
    return out


def with_kwh(spec: QuoteSpec) -> QuoteSpec:
    """Lithium is usually sold in kWh ("10kWh lithium"), not Ah. Convert once, keeping the vendor's own words
    as the source. The stored energy is the same whatever voltage is used for the conversion."""
    if not spec.known("battery_kwh") or spec.known("battery_ah"):
        return spec
    s = spec.model_copy(deep=True)
    k = s.battery_kwh
    if not s.known("battery_voltage"):
        s.battery_voltage = Field(value=s.v("system_voltage") or 48, source="assumed")
    if not s.known("battery_count"):
        s.battery_count = Field(value=1, source="assumed")
    s.battery_ah = Field(value=round(k.value * 1000 / s.v("battery_voltage"), 1), source=k.source, snippet=k.snippet)
    return s


def _pv_inputs(spec: QuoteSpec):
    a = []
    count = spec.v("panel_count") if spec.known("panel_count") else 4
    watts = spec.v("panel_watts") if spec.known("panel_watts") else 400
    if not spec.known("panel_count"):
        a.append("4 panels (assumed)")
    if not spec.known("panel_watts"):
        a.append("400 W panels (assumed)")
    return count, watts, a


def _off_minutes(result):
    o = result["first_off_min"]
    return p.SUNRISE_MIN if o is None or o > p.SUNRISE_MIN else o


def run_scenarios(spec, appliances, season, pv_enabled=True, dod_shift=None):
    pc, pw, pv_assume = _pv_inputs(spec)
    sky = resolve(season)
    daily = p.pv_daily_wh(pc, pw, sky) if pv_enabled else 0.0
    scenarios = []
    for label, b, assume in _battery_scenarios(spec, dod_shift):
        nameplate, floor, dod, _ = p.battery_energy(b["count"], b["voltage"], b["ah"], b["chemistry"], b["dod"])
        r = p.simulate(nameplate, floor, p.CHARGE_EFF[b["chemistry"]], daily, appliances, (sky.start, sky.end))
        scenarios.append({"label": label, "result": r, "assumptions": assume,
                          "battery": {**b, "dod": dod, "nameplate_wh": nameplate, "floor_wh": floor}})
    return scenarios, pv_assume


def evaluate(spec: QuoteSpec, appliances: list[Appliance], season):
    sky = season = resolve(season)
    checks = [
        p.check_string_voc(spec, sky.place), p.check_string_vmp(spec), p.check_string_isc(spec), p.check_array_power(spec),
        p.check_inverter_power(spec, appliances), p.check_surge(spec, appliances), p.check_battery_arrangement(spec),
    ]
    by_id = {c.id: c for c in checks}
    pv_enabled = not (by_id["string_voc"].status == "fail" or by_id["string_vmp"].status == "fail")
    scenarios, pv_assume = run_scenarios(spec, appliances, season, pv_enabled)

    assumptions = []
    for s in scenarios:
        for a in s["assumptions"]:
            if a not in assumptions:
                assumptions.append(a)
    assumptions += pv_assume
    if any(a.source == "assumed" for a in appliances):
        assumptions.append("appliance loads and hours (defaults)")
    assumptions.append(f"{sky.sun_hours:.1f} sun hours a day, the {sky.month} 2025 average in {sky.place.name} (NASA POWER), on panels tilted {sky.place.tilt}° with no shade")
    assumptions += ["performance ratio 0.70", "inverter efficiency 0.90"]

    pv_note = "" if pv_enabled else "Solar harvest set to 0: the panel string is outside the inverter's PV limits as wired."
    stated_battery = all(spec.stated(f) for f in ["battery_count", "battery_ah", "battery_chemistry"]) and (
        spec.stated("battery_voltage") or spec.stated("battery_kwh"))
    runtime = p.check_runtime(scenarios, stated_battery, assumptions,
                              p._vendor(spec, ["battery_count", "battery_voltage", "battery_ah", "battery_chemistry", "promise_text"]),
                              pv_note)
    findings = sorted([runtime] + checks, key=lambda c: SEVERITY[c.status])

    ordered = sorted(scenarios, key=lambda s: _off_minutes(s["result"]))
    worst, best = ordered[0], ordered[-1]
    chart = {
        "labels": [pt["time"] for pt in worst["result"]["series"]],
        "worst": worst["result"]["series"], "worst_label": worst["label"],
        "best": best["result"]["series"] if len(scenarios) > 1 else None, "best_label": best["label"] if len(scenarios) > 1 else None,
    }
    return {"findings": findings, "checks": checks, "runtime": runtime, "scenarios": scenarios,
            "assumptions": assumptions, "chart": chart, "pv_enabled": pv_enabled}


def power_off_short(scenarios):
    offs = [s["result"]["first_off_min"] for s in scenarios]
    night = [o for o in offs if o is not None and o < p.SUNRISE_MIN]
    if not night:
        day = [o for o in offs if o is not None]
        return f"Lasts the night (cut {p.minutes_to_clock(min(day))})" if day else "No power cut"
    if len(scenarios) == 1:
        return p.minutes_to_clock(night[0])
    if len(night) == len(scenarios):
        return f"{p.minutes_to_clock(min(night))}–{p.minutes_to_clock(max(night))}"
    return f"As early as {p.minutes_to_clock(min(night))}, or no cut"


def sensitivity(spec, appliances, season, ev):
    """Rank question groups by how far each moves the power-off time or how many checks it blocks."""
    questions = []
    for key, fields, question in QUESTION_GROUPS:
        missing = [f for f in fields if not spec.known(f)]
        if not missing:
            continue
        blocked = [c for c in ev["checks"] if c.status == "unverified" and set(c.blocked_by) & set(fields)]
        spread = 0
        if key == "battery":
            offs = [_off_minutes(s["result"]) for s in ev["scenarios"]]
            spread = max(offs) - min(offs)
            if "battery_dod_max" in missing or "battery_model" in missing:
                lo, _ = run_scenarios(spec, appliances, season, ev["pv_enabled"], dod_shift=-0.1)
                hi, _ = run_scenarios(spec, appliances, season, ev["pv_enabled"], dod_shift=+0.1)
                all_offs = [_off_minutes(s["result"]) for s in lo + hi] + offs
                spread = max(spread, max(all_offs) - min(all_offs))
        critical_missing = [f for f in missing if f in CRITICAL_FIELDS]
        if not blocked and spread == 0 and not critical_missing:
            continue
        impact = []
        if spread:
            impact.append(f"moves the power-off time by up to {int(spread // 60)} h {int(spread % 60):02d} min")
        if blocked:
            impact.append("decides " + ", ".join(f"“{c.title}”" for c in blocked))
        if not impact:
            impact.append("needed to confirm the system matches the quote")
        questions.append({"key": key, "question": question, "fields": [FIELD_LABELS[f] for f in missing],
                          "impact": "; ".join(impact), "score": spread + sum(CHECK_WEIGHT.get(c.id, 30) for c in blocked) + 10 * len(critical_missing)})
    questions.sort(key=lambda q: -q["score"])
    return questions


def _with(spec: QuoteSpec, **values) -> QuoteSpec:
    s = spec.model_copy(deep=True)
    for k, v in values.items():
        setattr(s, k, Field(value=v, source="assumed", snippet=None))
    return s


def year(spec, appliances, season, pv_enabled=True):
    """Dark nights in a real year, for the worst and best plausible battery."""
    where = resolve(season).place
    pc, pw, _ = _pv_inputs(spec)
    runs = []
    for label, b, _ in _battery_scenarios(spec):
        nameplate, floor, dod, _ = p.battery_energy(b["count"], b["voltage"], b["ah"], b["chemistry"], b["dod"])
        runs.append({"label": label, **p.replay_year(nameplate, floor, p.CHARGE_EFF[b["chemistry"]],
                                                     pc * pw if pv_enabled else 0, appliances, where)})
    runs.sort(key=lambda r: -r["dark_nights"])
    return {"worst": runs[0], "best": runs[-1] if len(runs) > 1 else None, "place": where.name, "year": 2025}


def _year_check(ev, dark, dark_best, sky, spec):
    """A full battery can carry one night even if the panels never refill it. The year shows that; a single day can't."""
    rt = ev["runtime"]
    note = f" Replayed through all of 2025 in {sky.place.name}, it goes dark on {dark if dark == dark_best else f'{dark_best} to {dark}'} of 365 nights."
    rt.calculation += note
    if rt.status not in ("pass", "warn") or dark <= MAX_DARK_NIGHTS:
        return
    if dark_best > MAX_DARK_NIGHTS:
        rt.status, rt.title = "fail", f"Survives the first night, then goes dark on {dark_best} nights a year"
        rt.stated_backed = all(spec.stated(f) for f in ("battery_count", "battery_ah", "battery_chemistry", "panel_count", "panel_watts"))
    else:
        rt.status, rt.title = "unverified", f"Could go dark on up to {dark} nights a year"
    rt.why_it_matters = "The battery starts full, but the panels don't put back what each night takes out, so it runs down and stays down."


def options(spec, appliances, season, ev, missing_critical):
    base = {c.id: c for c in ev["findings"]}
    problems = {i: c for i, c in base.items() if c.status in ("fail", "warn")}

    def row(label, s, apps, note=""):
        e = evaluate(s, apps, season)
        st = {c.id: c.status for c in e["findings"]}
        resolved = [problems[i].title if i != "runtime" else "Runs out before sunrise" for i in problems if st.get(i) == "pass"]
        new_fail = [c.title for c in e["findings"] if c.status == "fail" and base[c.id].status != "fail"]
        return {"option": label, "power_off": power_off_short(e["scenarios"]), "resolves": resolved,
                "new_problems": new_fail, "note": note}

    rows = [row("As quoted", spec, appliances)]
    battery_spec = None

    if spec.known("battery_voltage") and spec.known("battery_count"):
        bv, c = spec.v("battery_voltage"), spec.v("battery_count")
        sv = spec.v("system_voltage")
        series = int(sv // bv) if sv and sv % bv == 0 and sv >= bv else 1
        battery_spec = _with(spec, battery_count=c + series)
        rows.append(row(f"Add {series} more {'batteries' if series > 1 else 'battery'} of the same model"
                        + (f" ({series} in series to keep {sv:g} V)" if series > 1 else ""),
                        battery_spec, appliances))

    pc = spec.v("panel_count") if spec.known("panel_count") else None
    if pc:
        n = spec.v("panels_in_series")
        note = "string wiring must change to fit the extra panels" if n and (pc + 2) % n else ""
        rows.append(row("Add 2 panels", _with(spec, panel_count=pc + 2), appliances, note))

    wiring_needed = ["panel_voc", "panel_vmp", "pv_max_voc", "mppt_min_v", "mppt_max_v", "panel_count"]
    if any(base[i].status == "fail" for i in ("string_voc", "string_vmp")) and not spec.missing(wiring_needed):
        voc, vmp, vmax = spec.v("panel_voc"), spec.v("panel_vmp"), spec.v("pv_max_voc")
        lo, hi = spec.v("mppt_min_v"), spec.v("mppt_max_v")
        found = None
        for n in sorted([d for d in range(1, pc + 1) if pc % d == 0], reverse=True):
            if voc * n * season.place.voc_factor <= vmax and lo <= vmp * n <= hi:
                found = n
                break
        if found:
            rewired = _with(spec, panels_in_series=found)
            rows.append(row(f"Rewire panels: {found} in series × {pc // found} parallel strings", rewired, appliances))
            if battery_spec is not None:
                rows.append(row("Rewire panels and add batteries (both changes above)",
                                _with(rewired, battery_count=battery_spec.v("battery_count")), appliances))
        else:
            rows.append({"option": "Rewire panels into the MPPT window", "power_off": "—", "resolves": [],
                         "new_problems": [], "note": "No whole-string wiring of these panels fits this inverter."})

    if any(a.key == "ac" or "ac" in a.name.lower().split() for a in appliances):
        rows.append(row("Turn the AC off at night", spec, [a for a in appliances if a.key != "ac"]))

    if any(base[i].status == "fail" for i in ("inverter_power", "surge")):
        peak, _ = p.peak_running_load(appliances)
        surge, _ = p.peak_surge_load(appliances)
        for kva in (3.5, 5, 7.5, 10, 12, 15):
            w = kva * 1000 * p.POWER_FACTOR
            if w >= peak and 2 * w >= surge:
                rows.append(row(f"Replace inverter with {kva:g} kVA (same battery voltage)",
                                _with(spec, inverter_kva=kva, inverter_watts=None, inverter_surge_watts=2 * w),
                                appliances, "surge assumed 2× rated power; confirm on datasheet"))
                break

    if missing_critical:
        rows.append({"option": "Cannot recommend a safe change without: " + ", ".join(FIELD_LABELS[f] for f in missing_critical),
                     "power_off": "—", "resolves": [], "new_problems": [], "note": ""})
    return rows


def audit(spec: QuoteSpec, appliances: list[Appliance] | None = None, season="bright", location="lagos"):
    season = resolve(season, location)
    spec = with_kwh(spec)
    appliances = default_appliances() if appliances is None else appliances
    missing_critical = spec.missing(CRITICAL_FIELDS)
    ev = evaluate(spec, appliances, season)
    yr = year(spec, appliances, season, ev["pv_enabled"])
    dark, dark_best = yr["worst"]["dark_nights"], (yr["best"] or yr["worst"])["dark_nights"]
    _year_check(ev, dark, dark_best, season, spec)
    findings = sorted(ev["findings"], key=lambda c: SEVERITY[c.status])

    if any(c.status == "fail" and c.stated_backed for c in findings):
        verdict = "FAILS"
        reason = "At least one check fails using values the vendor stated."
    elif missing_critical or any(c.status == "unverified" for c in findings):
        verdict = "UNVERIFIED"
        reason = "Key specs are missing, so SunAudit cannot confirm this system works."
    else:
        verdict = "PASSES STATED REQUIREMENTS"
        reason = "Every check passes on the values stated. Not a guarantee: a site survey is still needed."

    if verdict == "PASSES STATED REQUIREMENTS" and dark:
        reason = (f"Every check passes on a typical {season.month} day. In {season.place.name}'s real 2025 weather it would still go dark "
                  f"on {dark} night{'s' if dark > 1 else ''}. Not a guarantee: a site survey is still needed.")
    questions = sensitivity(spec, appliances, season, ev)
    not_stated = [{"field": f, "label": FIELD_LABELS[f], "critical": f in CRITICAL_FIELDS}
                  for f in SPEC_FIELDS if not spec.known(f)
                  and not (f == "inverter_watts" and spec.known("inverter_kva"))]
    not_stated.sort(key=lambda x: not x["critical"])

    return {
        "verdict": verdict,
        "verdict_reason": reason,
        "headline": ev["runtime"].title,
        "promise": spec.v("promise_text"),
        "season": season.key,
        "location": season.place.public(),
        "year": yr,
        "findings": [c.model_dump() for c in findings],
        "missing_critical": [{"field": f, "label": FIELD_LABELS[f]} for f in missing_critical],
        "opacity": {"score": round(100 * len(missing_critical) / len(CRITICAL_FIELDS)),
                    "missing": [FIELD_LABELS[f] for f in missing_critical], "total": len(CRITICAL_FIELDS)},
        "not_stated": not_stated,
        "questions": questions[:3],
        "all_questions": questions,
        "chart": ev["chart"],
        "scenarios": [{"label": s["label"], "first_off": s["result"]["first_off"],
                       "hours_without_power": s["result"]["hours_without_power"],
                       "full_by_sunset": s["result"]["full_by_sunset"], "battery": s["battery"]} for s in ev["scenarios"]],
        "assumptions": ev["assumptions"],
        "pv_enabled": ev["pv_enabled"],
        "options": options(spec, appliances, season, ev, missing_critical),
        "spec": spec.model_dump(),
        "appliances": [a.model_dump() for a in appliances],
    }


# ---------------- Find the fix ----------------

FIX_NEEDS = ["battery_count", "battery_voltage", "battery_ah", "battery_chemistry", "panel_count", "panel_watts"]
WIRING_FIELDS = ["panel_voc", "panel_vmp", "pv_max_voc", "mppt_min_v", "mppt_max_v"]
KVA_STEPS = (3.5, 5, 7.5, 10, 12, 15)


def _night_ok(spec, appliances, location="lagos"):
    """True if no check fails, no power cut and the battery refills by sunset, in both seasons."""
    results = {}
    for season in ("bright", "dim"):
        ev = evaluate(spec, appliances, resolve(season, location))
        if any(f.status == "fail" for f in ev["findings"]) or ev["runtime"].status != "pass":
            return False, None
        if not all(s["result"]["full_by_sunset"] for s in ev["scenarios"]):
            return False, None
        results[season] = ev
    return True, results


def _wirings(spec, panel_count, voc_factor):
    """Series counts that keep the string inside the inverter's limits; current wiring if limits are unknown."""
    if spec.missing(WIRING_FIELDS):
        n = spec.v("panels_in_series")
        return [n] if n and panel_count % n == 0 else [None]
    voc, vmp, vmax = spec.v("panel_voc"), spec.v("panel_vmp"), spec.v("pv_max_voc")
    lo, hi = spec.v("mppt_min_v"), spec.v("mppt_max_v")
    out = [n for n in range(panel_count, 0, -1)
           if panel_count % n == 0 and voc * n * voc_factor <= vmax and lo <= vmp * n <= hi]
    return out


def _fix_label(rewire, batteries, panels, kva):
    parts = []
    if rewire:
        parts.append(f"rewire to {rewire[0]}S{rewire[1]}P")
    if batteries:
        parts.append(f"add {batteries} {'battery' if batteries == 1 else 'batteries'}")
    if panels:
        parts.append(f"add {panels} panels")
    if kva:
        parts.append(f"use a {kva:g} kVA inverter")
    if not parts:
        return "No change needed"
    text = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
    return text[0].upper() + text[1:]


def _series_summary(ev):
    worst = min(ev["scenarios"], key=lambda s: _off_minutes(s["result"]))
    return {"power_off": power_off_short(ev["scenarios"]), "soc": [pt["soc_percent"] for pt in worst["result"]["series"]],
            "on": [pt["power_on"] for pt in worst["result"]["series"]]}


def find_fix(spec: QuoteSpec, appliances: list[Appliance] | None = None, location="lagos"):
    """Search battery count, panel count/wiring and inverter size for the smallest change that
    passes a typical day in both the brightest and dimmest month, then replay the whole year on it."""
    spec = with_kwh(spec)
    bright, dim = resolve("bright", location), resolve("dim", location)
    appliances = default_appliances() if appliances is None else appliances
    missing = spec.missing(FIX_NEEDS)
    before = {s.key: _series_summary(evaluate(spec, appliances, s)) for s in (bright, dim)}
    if missing:
        return {"possible": False, "before": before, "missing": [FIELD_LABELS[m] for m in missing],
                "reason": "Can't search for a fix until the vendor states: " + ", ".join(FIELD_LABELS[m] for m in missing) + "."}

    bv, count, sv = spec.v("battery_voltage"), spec.v("battery_count"), spec.v("system_voltage")
    unit = int(sv // bv) if sv and sv % bv == 0 and sv >= bv else 1
    pc = spec.v("panel_count")
    base_ev = evaluate(spec, appliances, bright)
    inverter_bad = any(f.status == "fail" for f in base_ev["checks"] if f.id in ("inverter_power", "surge"))
    peak, _ = p.peak_running_load(appliances)
    surge, _ = p.peak_surge_load(appliances)
    kvas = [None] + ([k for k in KVA_STEPS if k * 1000 * p.POWER_FACTOR >= peak and 2 * k * 1000 * p.POWER_FACTOR >= surge][:2] if inverter_bad else [])

    candidates = []
    for add_units in range(0, 7):
        for add_panels in (0, 2, 4, 6):
            P = pc + add_panels
            for n in _wirings(spec, P, bright.place.voc_factor):
                for kva in kvas:
                    rewire = (n, P // n) if n and n != spec.v("panels_in_series") else None
                    cost = add_units * unit * 1.0 + add_panels * 0.5 + (0.25 if rewire else 0) + (3 if kva else 0)
                    candidates.append((cost, add_units * unit, add_panels, n, rewire, kva))
    candidates.sort(key=lambda c: c[0])

    for cost, add_bat, add_panels, n, rewire, kva in candidates:
        values = {}
        if add_bat:
            values["battery_count"] = count + add_bat
        if add_panels:
            values["panel_count"] = pc + add_panels
        if n and n != spec.v("panels_in_series"):
            values["panels_in_series"] = n
        if kva:
            values.update(inverter_kva=kva, inverter_watts=None, inverter_surge_watts=2 * kva * 1000 * p.POWER_FACTOR)
        trial = _with(spec, **values) if values else spec
        ok, evs = _night_ok(trial, appliances, location)
        if not ok:
            continue
        nights_after = year(trial, appliances, bright)["worst"]["dark_nights"]
        if nights_after > MAX_DARK_NIGHTS:
            continue
        changes = []
        if rewire:
            changes.append(f"Wire the {pc + add_panels} panels as {rewire[0]} in series × {rewire[1]} parallel strings, which keeps the string voltage inside the inverter's limits.")
        if add_bat:
            changes.append(f"Add {add_bat} more of the same battery ({count} → {count + add_bat})" + (f", {unit} in series per string to keep {sv:g} V." if unit > 1 else "."))
        if add_panels:
            changes.append(f"Add {add_panels} more of the same panel ({pc} → {pc + add_panels}).")
        if kva:
            changes.append(f"Use a {kva:g} kVA inverter (surge assumed at 2× rated power; confirm on the datasheet).")
        caveats = sorted({f.title for ev in evs.values() for f in ev["findings"] if f.status == "unverified"})
        return {
            "possible": True, "already_passes": not values, "label": _fix_label(rewire, add_bat, add_panels, kva),
            "changes": changes, "caveats": caveats, "spec_after": trial.model_dump(), "before": before,
            "after": {s: _series_summary(evs[s]) for s in evs},
            "nights_before": year(spec, appliances, bright, base_ev["pv_enabled"])["worst"]["dark_nights"],
            "nights_after": nights_after,
            "note": f"Added equipment uses the same specs as quoted. Passing means no failed check, no more than 36 dark nights in the year, no power cut, and a full battery by sunset on a typical day in both {bright.month} and {dim.month}. A run of storm days can still beat it, which is what the year count shows.",
        }
    return {"possible": False, "before": before, "missing": [],
            "reason": "No combination within +6 batteries, +6 panels, rewiring and a larger inverter gets this through the year. It needs a bigger system, or fewer appliances on it."}
