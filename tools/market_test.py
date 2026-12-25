"""Audit solar packages that Nigerian sellers advertise online, using only what each advert says.

Seller names are left out on purpose: the point is how the market writes quotes, not one shop. Adverts read on
23-25 December 2026. Loads are ONLY the appliances the advert itself says the package runs, at SunAudit's default
sizes and hours. Writes app/data/market.json."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.audit import audit  # noqa: E402
from app.schema import DEFAULT_APPLIANCES, SITES, Appliance, Field, QuoteSpec  # noqa: E402

D = DEFAULT_APPLIANCES
SHOP = {a.key: a for a in SITES["shop"]["apps"]}
LAPTOP = Appliance(key="laptop", name="2 laptops", running_w=100, hours=[[18, 23]])
CCTV = Appliance(key="cctv", name="Cameras", running_w=20, hours=[[0, 24]])
base = [D["fans"], D["tv"], D["lights"]]
li, tub = "lifepo4", "tubular"

ADS = [
    ("A", "2.5 kVA, 2 × 220 Ah tubular, 4 × 300 W", "“24/7” for fridge, TV, fans, laptops, CCTV and bulbs", base + [D["fridge"], LAPTOP, CCTV],
     dict(inverter_kva=2.5, battery_count=2, battery_ah=220, battery_chemistry=tub, panel_count=4, panel_watts=300, price_naira=1450000)),
    ("B", "2.5 kVA 24 V, 2 × 220 Ah tubular, 4 × 300 W", "“all your” appliances: TV, laptop, fans, fridge", base + [D["fridge"], LAPTOP],
     dict(inverter_kva=2.5, system_voltage=24, battery_count=2, battery_ah=220, battery_chemistry=tub, panel_count=4, panel_watts=300, price_naira=2021300)),
    ("C", "2.5 kVA, 2 × 200 Ah, 6 × 180 W", "TVs, 2-3 fans, freezer, pumping machine", base + [SHOP["freezer"]],
     dict(inverter_kva=2.5, battery_count=2, battery_ah=200, panel_count=6, panel_watts=180, price_naira=1620000)),
    ("D", "3.5 kVA, 4 × 220 Ah tubular, 12 × 250 W", "No appliance list given (tested on the default home)", base + [D["fridge"]],
     dict(inverter_kva=3.5, battery_count=4, battery_ah=220, battery_chemistry=tub, panel_count=12, panel_watts=250, price_naira=2530000)),
    ("E", "3.5 kVA, 5 kWh lithium, 4 × 550 W", "Lights, fans, TV, fridge", base + [D["fridge"]],
     dict(inverter_kva=3.5, battery_kwh=5, battery_chemistry=li, panel_count=4, panel_watts=550, price_naira=2950000)),
    ("F", "4 kW 24 V, 2 × 2.4 kWh lithium, 4 × 620 W", "Lights, TV, fans, laptops", base + [LAPTOP],
     dict(inverter_kva=4, inverter_watts=4000, system_voltage=24, battery_voltage=24, battery_count=2, battery_kwh=2.4, battery_chemistry=li, panel_count=4, panel_watts=620, price_naira=3738295)),
    ("G", "5 kW, 10 kWh lithium, 8 × 620 W", "Fridge, freezer, TV, some AC", base + [D["fridge"], SHOP["freezer"], D["ac"]],
     dict(inverter_kva=5, inverter_watts=5000, battery_voltage=51.2, battery_count=1, battery_kwh=10, battery_chemistry=li, panel_count=8, panel_watts=620, price_naira=4705534)),
    ("H", "5 kVA, 10 kWh lithium, 8 × 550 W", "Lights, fans, TV, fridge and one AC", base + [D["fridge"], D["ac"]],
     dict(inverter_kva=5, battery_kwh=10, battery_chemistry=li, panel_count=8, panel_watts=550, price_naira=4950000)),
    ("I", "10 kVA, 15 kWh lithium, 14 × 550 W", "Full house and multiple ACs (tested with two)", base + [D["fridge"], SHOP["freezer"], D["ac"], D["ac"].model_copy(update={"key": "ac2", "name": "Second AC"})],
     dict(inverter_kva=10, battery_kwh=15, battery_chemistry=li, panel_count=14, panel_watts=550, price_naira=10950000)),
]
SAFETY = ["panel_voc", "pv_max_voc", "mppt_max_v", "inverter_surge_watts"]
rows = []
for id_, kit, claim, loads, v in ADS:
    spec = QuoteSpec(**{k: Field(value=x, source="quote") for k, x in v.items()})
    r = audit(spec, loads, "bright", "lagos")
    y = r["year"]
    lo, hi = (y["best"] or y["worst"])["dark_nights"], y["worst"]["dark_nights"]
    offs = sorted({s["first_off"] for s in r["scenarios"] if s["first_off"]})
    rows.append({"id": id_, "kit": kit, "claim": claim, "price": v["price_naira"], "verdict": r["verdict"], "headline": r["headline"],
                 "dark_min": lo, "dark_max": hi, "missing": len(r["missing_critical"]), "safety_stated": sum(k in v for k in SAFETY)})
    print(id_, r["verdict"], "|", r["headline"], "|", lo, hi, "| missing", len(r["missing_critical"]), offs)
out = {"read_on": "25 December 2026", "place": "Lagos", "n": len(rows),
       "voltage_limit_stated": sum("pv_max_voc" in a[4] for a in ADS), "surge_stated": sum("inverter_surge_watts" in a[4] for a in ADS),
       "surely_dark": sum(r["dark_min"] >= 30 for r in rows), "rows": rows}
(ROOT / "app" / "data" / "market.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print({k: v for k, v in out.items() if k != "rows"})
