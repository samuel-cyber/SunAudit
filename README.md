# ☀️ SunAudit

**A solar quote is a promise. SunAudit tests the engineering behind it.**

My mum needed solar for her shops, her warehouses and our house in Lagos, where the public power supply fails so often that keeping the lights on is your own job. We ran into the problem this app is about: a seller's promise, a page of numbers, and no way for an ordinary person to tell whether they add up.

**SunAudit is the check that should happen before the money leaves.** Paste the quote. It shows the minute the lights go out, how many nights a year that happens, the smallest fix, and what to ask before paying.

![Verdict: power runs out at 04:22](docs/verdict.png)

## In one example
A Lagos-style quote promises "24/7 light" for ₦3.1m (about US$2,200):
- **The panels break the inverter's voltage limit:** 4 × 49.5 V = 198 V against 145 V.
- **The battery dies at 04:22.** Of 4,800 Wh on the label, only 2,400 Wh is safely usable.
- **Replayed through every night of 2025, it goes dark 365 times.** The smallest fix, "Rewire to 2S2P and add 2 batteries", cuts that to 10.

![A real year, night by night](docs/year.png)

## What we found in the market
We audited **9 solar packages advertised online in Nigeria**, using the appliances each advert lists, at our default sizes and hours:
- **6 of 9 go dark almost every night** on solar and battery alone.
- **0 of 9** state the inverter's panel-voltage limit, the number that keeps it from being damaged.
- The result holds if every appliance uses 25% less power (still 6 of 9). At half the power it drops to 1 of 9.

One advert listed no appliances, so it got the default home. Sellers' names are left out because the problem is how quotes are written, not one shop. Reproduce with `python tools/market_test.py` and `python tools/market_sensitivity.py`.

## How we know the sums are right
| Place | Sunlight on the panel vs pvlib | Yearly energy vs pvlib's PVWatts model |
|---|---|---|
| Lagos | -0.1% | -10.4% |
| Abuja | -0.2% | -9.4% |
| San Juan | -0.5% | -9.0% |
| Toronto | -0.6% | -16.1% |

[pvlib](https://pvlib-python.readthedocs.io) is an independent open-source solar model that works hour by hour. Over a year our sunlight matches it within 1% (worst single month: 6.2%, in Toronto). This checks the sunlight input, not the whole battery simulation, which still needs testing against real homes. Our energy figure is cautious on purpose. Reproduce with `pip install pvlib pandas && python tools/check_against_pvlib.py`.

## Features
- **The reveal.** The night plays from 19:30, and the screen goes dark at the minute the battery does.
- **A real year.** 365 nights of measured 2025 sunlight (NASA POWER) for Lagos, Abuja, San Juan and Toronto. Charge carries over between days.
- **Cold-morning voltage.** Panels make more voltage in the cold. A 9-panel string that is safe in Lagos exceeds a 500 V inverter in Toronto.
- **Home, shop or warehouse.** Chillers and POS, or security lights and cameras. Every load is editable.
- **Find the fix.** The smallest change to batteries, panels, wiring or inverter that gets through the year.
- **Shows its working.** Every finding has the seller's exact words, the formula with numbers, the limit and why it matters.
- **Unknowns become questions,** ranked by how much each one changes the answer, ready to send on WhatsApp.
- **Already paid?** Turns the audit into a written complaint, citing section 122 of Nigeria's consumer protection act (FCCPA 2018) where it applies.
- **Reads text or a screenshot,** including batteries sold in kWh. Share cards, share links and an A4 engineering report.

**AI only reads; it never judges.** Gemini turns a messy message into fields. In pasted text, any value whose exact words aren't there is dropped. Values read from a screenshot can't be checked that way, so compare them with the picture. If Gemini is slow or down, a built-in pattern reader handles pasted text instead, under the same exact-words rule. Every verdict comes from plain Python you can read and test.

## The rules
| Check | Formula | Result |
|---|---|---|
| Panel string voltage | Voc × panels in series × cold-morning factor | FAIL above the inverter's limit |
| Working voltage | Vmp × panels in series | FAIL outside the tracking window |
| Array current, array power | Isc × strings; panels × W | WARN above the rating |
| Inverter power | stated W, or kVA × 0.8 | FAIL below the peak running load |
| Start-up surge | largest start-up load + everything else running | FAIL above the rating; UNVERIFIED if not stated |
| Battery wiring | whole strings that make the system voltage | FAIL if impossible |
| Runtime | 24-hour simulation, then 365 nights | FAIL if power ends before 07:00, or on more than 36 nights a year |

Verdicts are **FAILS** (on values the seller stated), **UNVERIFIED** (a key spec is missing) or **PASSES STATED REQUIREMENTS**. Never "guaranteed".

## Assumptions and limits
- Solar and battery only. **No help from the grid.** Many homes get some, and would do better.
- Safe drain: 50% for tubular, 80% for LiFePO4, unless the seller states otherwise.
- Performance ratio 0.70, inverter efficiency 0.90, power factor 0.8. Panels face the equator with no shade.
- Weather is satellite data for a wide area in one year, 2025. Your street and your year will differ.
- Battery ageing isn't modelled. It can't see the roof, the cables or fake equipment. A site survey is still needed.
- The three sample quotes and the "SampleCell" battery are fictional.

More: [guide for judges](docs/JUDGES.md) · [how it works](docs/HOW-IT-WORKS.md)

## Run it
```bash
pip install -r requirements.txt
export GEMINI_API_KEY=...   # only needed for pasted quotes; the samples work without it
uvicorn app.main:app --reload
pytest -q
```
**Render:** create a web service from this repo (`render.yaml` is included) and set `GEMINI_API_KEY`.

## Stack and credits
FastAPI and Pydantic; Alpine.js, GSAP, canvas-confetti and Tailwind CSS, all bundled in `static/` with the Inter and Space Grotesk fonts, so the page calls no outside servers. Google Gemini reads quotes. Weather from NASA POWER. pvlib for validation. Built with Claude Code.

To rebuild the CSS: `npx tailwindcss@3.4.16 -c tailwind.config.js -i tailwind.css -o static/tw.css --minify`
