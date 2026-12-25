# SunAudit in 3 minutes: a guide for judges

## The problem, in one WhatsApp message

This is Demo 1, written the way Lagos solar quotes usually arrive:

> ✅ 3.5kVA 24V inverter, PV 60-145V
> ✅ 4 x 550W mono panels (Voc 49.5V, Vmp 41.6V, Isc 14A) all 4 in series
> ✅ 2 x 12V 200Ah tubular battery
> Total: N3.1m. You will enjoy 24/7 light, fridge TV fans everything 💡
> 50% deposit to hold the price pls

To most buyers this looks complete. It has brand-style numbers, a price and a promise. The quote has two problems:

1. **The panels can't legally connect to that inverter.** Four panels in series make 4 × 49.5 V = **198 V**. The inverter's PV input is rated to **145 V**. Wired as quoted, the solar charger is over its limit, which can damage the charger and void the warranty. Even ignoring the damage risk, the working voltage (166.4 V) is outside the 60–145 V range where the charger can harvest anything.
2. **The battery doesn't last the night.** Two 12 V 200 Ah tubular batteries hold 4,800 Wh on the label. Tubular batteries should only be drained halfway, so 2,400 Wh is usable. A fridge, two fans, a TV until midnight and lights run that down by **04:22**.

The buyer would only find this out after paying ₦3.1m. SunAudit finds it before the deposit.

## What to click (about 2 minutes)

| Step | Click | What you should see | Why it matters |
|---|---|---|---|
| 1 | **"Promises 24/7 light"** | The quote is scanned and each value lights up in the text. The night plays out from 19:30. At **04:22** the screen goes dark, then **"Fails. Power runs out at 04:22"** stamps in, with "24/7 light" struck through. | The headline is one clock time a non-engineer understands. |
| 2 | Open the **"Panel string voltage"** finding, then **Show the working** | `49.5 V × 4 in series = 198.0 V nominal; × 1.05 on the coldest morning = 207.9 V vs 145 V limit`, next to the exact quote text it came from. | Every claim shows its maths and its source. Nothing is a black box. |
| 2b | Scroll to **The same system, through a real year** | A calendar of 365 nights, every one red. Then switch to **Shop**. | One night can be luck. A year can't. |
| 3 | **Find the fix** | "**Rewire to 2S2P and add 2 batteries**". The curve morphs from the failing night to a passing one, and dark nights a year fall from 365 to 10. | The buyer leaves with something to ask for, not just a "no". |
| 4 | **Send on WhatsApp** | A polite, ready-to-send message with the 3 questions that matter most. | The output works where Nigerian buyers already talk to vendors. |
| 5 | **"Leaves out the specs"** | The quote says only "5kva inverter, 2 batteries, 4 panels". SunAudit doesn't guess. It shows a **range** ("could run out as early as 23:23, or last the night") as an amber band on the chart. | Unknowns stay unknown. That honesty is the point of the product. |
| 6 | On that demo: **Use the sample vendor reply → Update the audit** | UNVERIFIED → **FAILS**. The vendor's own answer reveals the same 198 V wiring problem. | Asking the right question turns a vague quote into a testable one. |
| 7 | **"Does it right"** | The night runs to dawn, the sky warms, the battery refills: **PASSES STATED REQUIREMENTS**. | SunAudit isn't biased towards failing quotes. Good engineering passes. |

Shortcut for a hands-off view: open **`/?demo=1`** and it plays steps 1, 3 and 4 by itself.

## Why you can trust the answer

- **The AI only reads; it never judges.** Gemini turns messy text or a screenshot into fields. Every field must come with the exact words it was read from, and SunAudit throws away any value whose words aren't actually in the quote. All verdicts come from plain Python physics (`app/physics.py`) that you can read and test.
- **Unknown is never treated as fact.** A missing battery capacity isn't filled with a guess. It becomes 6 scenarios (tubular or LiFePO4 × 100, 150 or 220 Ah) and a run-out *range*.
- **Assumptions are labelled everywhere.** Sun hours, efficiencies, default appliance loads and depth of discharge are shown next to every result that depends on them.
- **The verdict wording is careful.** FAILS only when a check fails using values the vendor actually stated. The best result is "PASSES STATED REQUIREMENTS", never "guaranteed". The footer reminds you that a site survey is still needed.
- **It's tested.** `pytest` checks the published Demo 1 numbers (198 V, 4,800 / 2,400 Wh, 2,800 W, run-out between 04:05 and 04:30). It also checks all three verdicts, the vendor-reply flip, and that the fix passes both seasons.

## What makes it different

Existing tools ask you to pick components from dropdowns and tell you whether the **price** is fair. SunAudit reads the quote **as the vendor sent it** and tests whether it **physically delivers**, one 15-minute step at a time. Then it turns the gaps into questions the buyer can send back before paying.

## Honest limits

It checks the quote as written. It can't see the roof, shading, cable sizes or whether the equipment is genuine. It assumes no grid power, and uses 2025 satellite weather. These limits are shown in the app, not hidden.

More detail: [How SunAudit works](HOW-IT-WORKS.md).
