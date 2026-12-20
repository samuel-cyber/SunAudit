# ☀️ SunAudit

**A solar quote is a promise. SunAudit tests the engineering behind it.**

SunAudit reads a vendor's solar quote, tests the quoted system against electrical constraints, simulates 24 hours of operation, shows its working for every finding, and turns what the vendor didn't disclose into questions to resolve before paying. It never treats an unknown as a fact.

Built for Zura Hack (December 2026).

### In one example
A real-style Lagos quote promises "24/7 light" for ₦3.1m. SunAudit finds two problems:
- **The panels exceed the inverter's PV limit:** 4 × 49.5 V = 198 V against a 145 V limit.
- **The battery runs out at 04:22.** Of 4,800 Wh on the label, only 2,400 Wh is safely usable.

It suggests the smallest fix, **"Rewire to 2S2P and add 2 batteries"**, and writes the WhatsApp message to send the vendor before paying the deposit.

### Documentation
- **[Guide for judges](docs/JUDGES.md):** the problem, what to click and what you'll see, in 3 minutes.
- **[How SunAudit works](docs/HOW-IT-WORKS.md):** the full pipeline on Demo 1 with real numbers, a hand check of 04:22, the verdict rules, the fix search, the code map and the API.
- Quick demo: open `/?demo=1` and it plays itself.

## Screenshots

<!-- Replace with real captures before submitting -->
| The reveal | Find the fix | Share card |
|---|---|---|
| `docs/reveal.png` | `docs/fix.png` | `docs/share.png` |

## Features

- **The audit reveal.** The quote is scanned and each spec lights up as it's read; missing specs show a dashed "vendor didn't say" chip. Then the night plays: a clock counts up from 19:30, the moon crosses the sky, the battery drains and the charge curve draws itself. If the power runs out, the screen flickers and goes dark at that minute, and the verdict stamps in with the vendor's promise struck through. Replay and Skip are always available.
- **Shows its working.** Every finding has four parts: what the vendor specified (with the exact quote snippet), what SunAudit calculated (the formula with the numbers filled in, behind "Show the working"), what the equipment allows (and where that limit came from), and why it matters. Each finding also has a confidence tag.
- **Interactive night.** Drag across the chart (or use the arrow keys) to see the time, battery %, solar in, load out and which appliances are on. An appliance builder covers watts and hours per appliance. The December/August switch changes the sun's strength. Every change re-runs the audit and the curve morphs to the new result.
- **Unknowns become questions.** Missing specs run as scenario ranges (a shaded run-out band on the chart). They are ranked by how far each moves the run-out time. The top 3 become a polished message with **Copy** and **Send on WhatsApp** (`wa.me`, you pick the chat).
- **Opacity score.** A ring gauge of how much the vendor left out: 12.5 points for each of 8 critical specs not stated.
- **Find the fix.** Searches battery count, panel count and series/parallel wiring, and inverter size with the same physics. It returns the smallest change that passes December and August, with no failed check, no power cut and a full battery by sunset. A before/after curve morph explains it in plain words, e.g. "Rewire to 2S2P and add 2 batteries".
- **Vendor replied?** Paste their answer; specs they state are updated (marked "vendor reply"), everything re-runs, and "What changed" shows the old and new verdicts.
- **Options table.** Add batteries, add panels, rewire, AC off at night, replace the inverter. Each is re-simulated, with the findings it resolves.
- **Screenshot upload.** Drag, drop, click or paste a PNG/JPG; Gemini reads it with the same strict schema as text.
- **Generator comparison.** Petrol spend per month, payback in months, and cost per kWh: generator fuel vs solar battery over its rated cycle life. Every input is editable and every default is labelled as an example.
- **Share.** 1200×630 and 1080×1080 share cards ("My solar quote dies at 4:22 AM"), the phone share sheet where available, and a share link that encodes the audit inputs in the URL hash (no database).
- **Engineering report.** "Report" prints a branded A4 audit report, which you can save as PDF.
- **Demo mode.** `/?demo=1` auto-plays Demo 1, then Find the fix, then Send to vendor, for screen recording.
- Respects `prefers-reduced-motion`, works at 375 px, keyboard focus is visible, and the 3 demos work without a Gemini key.

### Verdicts
- **FAILS**: at least one check fails using values the vendor stated.
- **UNVERIFIED**: a critical spec is missing or a check cannot run.
- **PASSES STATED REQUIREMENTS**: every check passes on stated values. This is never "guaranteed"; a site survey is still needed.

Warnings never change the verdict.

## Formulas

| Check | Formula | Result |
|---|---|---|
| String Voc | panel Voc × panels in series × 1.05 | FAIL if > inverter max PV voltage |
| String Vmp | panel Vmp × panels in series | FAIL if outside the MPPT window |
| Array current | panel Isc × parallel strings | WARN if > MPPT max input current |
| Array power | panel count × panel W | WARN if > inverter max PV power |
| Inverter power | stated W, else kVA × 1000 × 0.8 | FAIL if peak simultaneous running load is higher |
| Surge | largest (running W × start multiplier) + other running loads | FAIL if > surge rating; UNVERIFIED if the rating isn't stated |
| Battery arrangement | count × battery V in whole series strings | FAIL if it can't make the system voltage |
| Runtime | 24 h simulation | FAIL if power runs out before 07:00 |

**Simulation:** usable energy runs from nameplate (count × V × Ah) down to a floor of nameplate × (1 − DoD). Solar is a half-sine from 07:00 to 18:30 whose daily area is panels × W × sun hours × 0.70. Each 15-minute step:
- Solar serves the load first (× 0.90 inverter efficiency).
- Any surplus charges the battery (× 0.80 tubular, × 0.95 LiFePO4).
- Any shortfall is drawn from the battery as load ÷ 0.90.
- When the battery is at its floor and load is unmet, the power is off.

If the panel string is outside the inverter's PV limits, solar harvest is set to 0.

## Assumptions (all labelled in the app)
- DoD: the manufacturer's value if stated, else 0.5 tubular / 0.8 LiFePO4.
- Sun hours: 5.0 in December, 3.2 in August (approximate; site data needed).
- Performance ratio 0.70, inverter efficiency 0.90, power factor 0.8, Voc margin 1.05.
- Default loads: fridge 120 W (40% duty, 3× start), AC 1.5 HP 1100 W (70% duty, 3× start), 2 fans 110 W, TV + decoder 70 W, lights + router 50 W.
- Unknown battery specs are run as scenarios: tubular vs LiFePO4, 100 / 150 / 220 Ah, and 12 V if the voltage isn't stated.

## Limits
- This checks the quote as written. It does not inspect equipment, wiring, shading or the roof.
- It uses one day of typical sun, not a weather year.
- Battery ageing and temperature derating are not modelled.
- The demo quotes, vendors and the "SampleCell" battery model are fictional samples.

## Run locally

```bash
pip install -r requirements.txt
export GEMINI_API_KEY=...        # optional: needed only for pasted quotes and live vendor replies
export GEMINI_MODEL=gemini-2.5-flash
uvicorn app.main:app --reload
pytest -q
```

Open http://localhost:8000. The 3 demo quotes, and the Demo 2 sample vendor reply, work without a Gemini key.

## Deploy on Render
Create a Python web service from this repo (or use `render.yaml`).
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Environment: set `GEMINI_API_KEY` and `GEMINI_MODEL`.

## API
- `GET /api/demos`
- `POST /api/audit` `{spec, appliances, season}`
- `POST /api/extract` `{text, image_base64?, image_mime?}`
- `POST /api/fix` `{spec, appliances}` → smallest change passing December and August
- `POST /api/vendor-reply` `{spec, reply_text, appliances, season}` → `{new_spec, changes, audit_before, audit_after}`

## Stack
One FastAPI app (Python 3.11, Pydantic v2) serving one static page. No database, no build step. Front-end libraries load from pinned CDNs: Tailwind CSS 3.4.16, Alpine.js 3.14.1 (+ Collapse), GSAP 3.12.5, canvas-confetti 1.9.3, Space Grotesk and Inter from Google Fonts. The chart is hand-written SVG; the share cards are drawn on a canvas.

## Credits
FastAPI, Pydantic, Tailwind CSS, Alpine.js, GSAP, canvas-confetti, Google Fonts (Space Grotesk, Inter), Google Gemini (google-genai SDK), and Claude Code.
