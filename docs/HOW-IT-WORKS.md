# How SunAudit works

This document follows one quote (Demo 1, "24/7 light") through the whole pipeline, with the real numbers SunAudit produces. Every figure below can be reproduced with `pytest` or by clicking the demo.

```
 WhatsApp text / screenshot
          │
          ▼
 ┌──────────────────┐   exact snippet for every value;
 │  1. Read (AI)    │   values whose snippet isn't in the text are dropped
 └──────────────────┘
          │  QuoteSpec: value + source + snippet per field
          ▼
 ┌──────────────────┐
 │  2. Check        │   7 electrical checks, pure Python
 └──────────────────┘
          ▼
 ┌──────────────────┐   24 h, 15-min steps, from 19:30
 │  3. Simulate     │   one run per plausible scenario if specs are missing
 └──────────────────┘
          ▼
 ┌──────────────────┐   verdict · run-out time or range ·
 │  4. Judge        │   ranked vendor questions · options · smallest fix
 └──────────────────┘
          ▼
   Page · WhatsApp message · share card · PDF report
```

---

## 1. Reading the quote: every value carries its evidence

Each spec is stored as a **Field**, not a bare number:

```json
"panels_in_series": { "value": 4, "source": "quote", "snippet": "all 4 in series" }
```

`source` is one of:

| Source | Meaning |
|---|---|
| `quote` | read from the vendor's quote |
| `vendor_reply` | read from the vendor's answer to our questions |
| `user` | typed in by the buyer |
| `assumed` | a labelled default (never shown as the vendor's) |

For Demo 1, SunAudit reads 18 fields from the text. Two **critical** fields aren't stated: the **battery model** and the **inverter surge rating**. That gives an **opacity score of 25%** (2 of 8 critical specs missing, 12.5 points each).

**The guard against AI guessing** (`app/extract.py`): Gemini is told never to infer. Then SunAudit checks every returned snippet against the original text, ignoring case and spacing. If the words aren't there, the value is thrown away and treated as "not stated". A model that invents "200Ah" for a quote that never said it gets caught here.

The 3 demo quotes come with their fields already read (`app/demos.py`), so the demo works with no API key. The prepared Demo 2 vendor reply also has an offline parse.

---

## 2. The electrical checks (Demo 1 results)

Each check returns the same four-part evidence card: what the vendor specified (with the snippet), what SunAudit calculated, what the equipment allows, and why it matters. Each card also has a confidence tag.

| Check | Working for Demo 1 | Result |
|---|---|---|
| Panel string voltage vs PV limit | 49.5 V × 4 = 198.0 V; × 1.05 on the coldest Lagos morning = 207.9 V vs 145 V | **FAIL** |
| String working voltage vs MPPT window | 41.6 V × 4 = 166.4 V, above the 60–145 V window | **FAIL** |
| Array current vs MPPT input | MPPT current limit not stated | UNVERIFIED |
| Array size vs inverter PV rating | max PV power not stated | UNVERIFIED |
| Inverter power vs peak load | 3.5 kVA × 1000 × 0.8 = 2,800 W vs 350 W peak | pass |
| Surge vs appliance start-up | fridge 120 W × 3 + 230 W others = 590 W needed; surge rating not stated | UNVERIFIED |
| Battery arrangement | 2 × 12 V in series = 24 V system | pass |

Two design choices matter here:

- **A missing rating gives UNVERIFIED, never FAIL.** SunAudit doesn't punish a vendor for a number it doesn't have. It asks for it instead.
- **Solar is switched off when the wiring fails.** If the string is outside the inverter's limits, the charger can't use the panels as wired, so the simulation counts zero solar harvest. That's why Demo 1 never refills, and why "Rewire" shows up as a fix.

---

## 3. The night simulation

Plain Python in `app/physics.py`, no AI. It runs 96 steps of 15 minutes from 19:30 to 19:30, starting with a full battery.

- **Usable energy:**
  - Nameplate = count × volts × Ah.
  - Floor = nameplate × (1 − depth of discharge).
  - DoD is the manufacturer's figure if stated, else 0.5 for tubular and 0.8 for LiFePO4.
- **Solar:** a half-sine from local sunrise to sunset. Its daily total = panels × W × sun hours × 0.70. Sun hours come from NASA POWER daily records for 2025: in Lagos, 5.3 on a typical January day and 3.5 in July.
- **Each step:**
  1. Load = running watts × duty cycle, for each appliance that's on.
  2. Solar serves the load first, through 90% inverter efficiency.
  3. Any surplus charges the battery (80% tubular, 95% LiFePO4).
  4. Any shortfall comes from the battery as load ÷ 0.9.
  5. If the battery is at its floor and the load isn't met, the power is off. The exact minute is interpolated within the step.

### Checking 04:22 by hand

Default loads: fridge 120 W at 40% duty = 48 W, 2 fans 110 W, lights and router 50 W all night, TV 70 W until midnight.

| | Value |
|---|---|
| Battery nameplate | 2 × 12 V × 200 Ah = **4,800 Wh** |
| Floor (tubular, DoD 0.5) | **2,400 Wh**, so 2,400 Wh is usable |
| 19:30 → 00:00 load | 48 + 110 + 50 + 70 = 278 W → 278 ÷ 0.9 = 308.9 W from the battery × 4.5 h = **1,390 Wh** |
| Left at midnight | 2,400 − 1,390 = **1,010 Wh** |
| After midnight load | 208 W → 231.1 W from the battery |
| Time to floor | 1,010 ÷ 231.1 = 4.37 h = **4 h 22 min** |
| **Power runs out** | **04:22** |

`tests/test_physics.py` checks that the simulation's answer lands between 04:05 and 04:30.

---

## 4. When specs are missing: ranges, not guesses

Demo 2 says only "5kva inverter, 2 batteries, 4 panels, 24/7 light, 3.1m". For each missing value the simulation needs, SunAudit runs every plausible combination:

| Scenario | Power runs out |
|---|---|
| 2 × 12 V tubular, 100 Ah | 23:23 |
| 2 × 12 V tubular, 150 Ah | 01:46 |
| 2 × 12 V tubular, 220 Ah | 05:25 |
| 2 × 12 V LiFePO4, 100 Ah | 02:18 |
| 2 × 12 V LiFePO4, 150 Ah | 06:27 |
| 2 × 12 V LiFePO4, 220 Ah | lasts the night |

The headline becomes **"Power could run out as early as 23:23, or last the night"**. The chart draws the worst case, the best case and an amber run-out band.

### Which question to ask first

Each missing spec is scored by how much it matters:

- **Runtime spread:** how far it moves the run-out time across its plausible values.
- **Checks blocked:** how many checks it leaves unverified. String voltage and surge weigh most, because those can damage equipment.

The top 3 become plain questions. For Demo 2, the battery question comes first because it **moves the run-out time by up to 8 h 23 min**. For Demo 1, the battery model still comes first (it moves the time by up to 4 h 09 min through its depth-of-discharge rating), ahead of the surge rating.

### The vendor-reply loop

Paste the vendor's answer and SunAudit reads only what the reply states, marking each value `vendor_reply`. Then it re-runs everything and shows *what changed*. For Demo 2, the prepared reply reveals "all 4 panels in series" and "max PV 145V". The verdict moves from **UNVERIFIED to FAILS** on the same 198 V problem as Demo 1.

---

## 5. The verdict rules

Applied in this order (`app/audit.py`):

1. **FAILS** if any check fails using values the vendor actually stated.
2. **UNVERIFIED** if any of the 8 critical specs is missing, or any check couldn't run.
3. **PASSES STATED REQUIREMENTS** otherwise. It never says "guaranteed".

Warnings, such as panels clipped by the charger's current limit, never change the verdict.

The 8 critical specs are battery Ah, battery chemistry, battery model, max PV input voltage, MPPT minimum and maximum voltage, inverter surge rating and panel Voc.

---

## 6. Find the fix

`find_fix()` searches over every combination of:
- adding batteries in voltage-correct strings (0 to 6 strings),
- adding 0, 2, 4 or 6 panels,
- every series/parallel wiring that keeps the string inside the inverter's limits,
- a larger inverter, but only if the inverter checks failed.

Candidates are sorted by size of change (battery 1, panel 0.5, rewire 0.25, inverter 3). Each is tested with the same physics. The first one that passes a typical day in **both the brightest and dimmest month** wins. Passing means no failed check, no power cut, a full battery by sunset, and no more than 36 dark nights in the replayed year.

For Demo 1 it finds **"Rewire to 2S2P and add 2 batteries"**:

- **2S2P:** 2 × 49.5 V × 1.05 = 104 V, under 145 V, and 2 × 41.6 V = 83.2 V, inside the 60–145 V window.
- **2 more batteries:** 4 × 12 V 200 Ah as 2 strings of 2, still 24 V, which doubles usable energy to 4,800 Wh.

If key specs are missing (Demo 2 before the reply), it refuses to search and says which specs it needs. It won't recommend a change built on guesses.

---

## 7. Where the code lives

| File | What it does |
|---|---|
| `app/schema.py` | `Field`, `QuoteSpec`, `Appliance`, `EvidenceItem`, default loads |
| `app/physics.py` | simulation and the 7 checks; pure functions, no AI |
| `app/audit.py` | scenarios, question ranking, verdict, options table, find the fix |
| `app/extract.py` | Gemini reading of text and screenshots, snippet guard, vendor-reply merge |
| `app/demos.py` | the 3 sample quotes and the prepared vendor reply |
| `app/main.py` | FastAPI routes; also serves the page |
| `static/` | one page: Alpine.js state, hand-written SVG chart, GSAP reveal, canvas share cards |
| `tests/` | physics, verdicts, vendor-reply flip, find the fix, opacity |

### API

| Route | Body | Returns |
|---|---|---|
| `GET /api/demos` | none | sample quotes, specs, default appliances |
| `POST /api/audit` | `{spec, appliances, season}` | verdict, findings, chart series, questions, options, opacity |
| `POST /api/extract` | `{text, image_base64?, image_mime?}` | `{spec}` read by Gemini |
| `POST /api/vendor-reply` | `{spec, reply_text, appliances, season}` | `{new_spec, changes, audit_before, audit_after}` |
| `POST /api/fix` | `{spec, appliances}` | smallest passing change, before/after curves |

### Front-end choices

- **A custom SVG chart instead of a chart library.** The reveal has to draw the curve in sync with the clock, morph between results and support scrubbing. Owning the SVG made all three simple.
- **Share links need no database.** The quote and settings are encoded in the URL after `#`, so opening the link re-runs the same audit, and nothing is stored on a server.
- **Motion is optional.** With `prefers-reduced-motion`, or if GSAP fails to load, the page jumps straight to the final state.

---

## 8. Assumptions and limits

| Assumption | Value | Where it shows |
|---|---|---|
| Depth of discharge (if not stated) | 0.5 tubular, 0.8 LiFePO4 | runtime finding, assumptions list |
| Sun hours | NASA POWER daily data, 2025; Lagos 5.3 (January) to 3.5 (July) | month switch, year replay, assumptions |
| Performance ratio | 0.70 | assumptions |
| Inverter efficiency | 0.90 | assumptions |
| Charge efficiency | 0.80 tubular, 0.95 LiFePO4 | assumptions |
| Power factor (kVA → W) | 0.8 | inverter finding |
| Voc safety margin | × 1.05 in Lagos, × 1.13 in Toronto (0.3% per °C below 25 °C, ten-year low) | string voltage finding |
| Default loads | fridge 120 W (40% duty, 3× start), AC 1100 W (70%, 3×), fans 110 W, TV 70 W, lights 50 W | appliance builder, all editable |

**What it can't see:** the roof, shading, cable sizes, breakers, earthing, whether the equipment is genuine, battery age, or a full year of weather. SunAudit tests the quote as written. A site survey is still needed.

## The year replay

A battery that starts full can carry one night even if the panels never refill it, so one night proves little. SunAudit runs the same battery through all 365 nights of 2025 in 15-minute steps. Each evening starts with whatever charge the day before left behind.

- **Dark night:** the battery reaches its safe floor before 07:00 while something still needs power.
- **Fails** if that happens on more than 36 nights, one in ten, for every plausible battery.
- **Sunlight on the panel** is worked out from NASA's horizontal figure with the Liu-Jordan method and the Erbs diffuse split (`app/climate.py`). `tools/check_against_pvlib.py` compares it with pvlib.

`tests/test_year.py` checks the bundled weather against NASA's separately published monthly averages, and the first replayed night against the single-night simulation.
