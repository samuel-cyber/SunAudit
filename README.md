# ☀️ SunAudit

**A solar quote is a promise. SunAudit tests the engineering behind it.**

SunAudit reads a vendor's solar quote, tests the quoted system against electrical constraints, simulates 24 hours of operation, shows its working for every finding, and turns what the vendor didn't disclose into questions to resolve before paying. It never treats an unknown as a fact.

Built for Zura Hack (December 2026).

## What it does

1. **Reads the quote.** Paste the WhatsApp message, or pick one of 3 demo quotes. Google Gemini extracts each spec along with the exact words it came from. A value with no supporting text is dropped, not guessed.
2. **Runs the physics.** A deterministic engine (no AI) checks string voltage, the MPPT window, current, array size, inverter power, surge and battery arrangement. It then simulates the battery from 7:30 PM to 7:30 PM in 15-minute steps.
3. **Shows its working.** Every finding has four parts: what the vendor specified (with the quote snippet), what SunAudit calculated (the formula with the numbers filled in), what the equipment allows (and where that limit came from), and why it matters. Each finding also has a confidence tag.
4. **Turns unknowns into questions.** Missing specs are run as scenario ranges ("Power could run out as early as 23:23, or last the night"). They are ranked by how much they move the result. The top 3 become plain questions you can copy to WhatsApp.
5. **Closes the loop.** Paste the vendor's reply. SunAudit updates the specs they stated (marked "vendor reply"), re-runs everything and shows what changed.
6. **Shows options.** These include adding batteries, adding panels, rewiring the panels into the MPPT window, turning the AC off at night, or replacing the inverter. Each one is re-simulated, with the findings it resolves.
7. **Prints a report** (verdict, quote, specs with sources, findings with working, questions, assumptions) that you can save as a PDF.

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
- `POST /api/extract` `{text}`
- `POST /api/vendor-reply` `{spec, reply_text, appliances, season}` → `{new_spec, changes, audit_before, audit_after}`

## Credits
FastAPI, Pydantic, Chart.js, Tailwind CSS, Alpine.js, Google Gemini (google-genai SDK), and Claude Code.
