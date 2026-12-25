"""How far does the "go dark almost every night" result depend on our assumptions? Re-runs every advert with kinder ones."""
import contextlib
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
with contextlib.redirect_stdout(io.StringIO()):
    from tools.market_test import ADS
from app.audit import audit  # noqa: E402
from app.schema import Field, QuoteSpec  # noqa: E402


def run(scale=1.0, dod=None):
    out = []
    for id_, _, _, loads, v in ADS:
        spec = QuoteSpec(**{k: Field(value=x) for k, x in v.items()})
        if dod and v.get("battery_chemistry") != "lifepo4":
            spec.battery_dod_max = Field(value=dod)
        apps = [a.model_copy(update={"running_w": a.running_w * scale}) for a in loads]
        y = audit(spec, apps)["year"]
        out.append((y["best"] or y["worst"])["dark_nights"])
    return out


print("Dark nights a year (best plausible battery):", " ".join(a[0].rjust(4) for a in ADS))
for label, kw in (("As published", {}), ("Every appliance uses 25% less", {"scale": .75}), ("Every appliance uses half", {"scale": .5}),
                  ("Tubular batteries drained to 80%", {"dod": .8}), ("25% less and drained to 80%", {"scale": .75, "dod": .8})):
    r = run(**kw)
    print(label.ljust(43), " ".join(str(x).rjust(4) for x in r), f"  -> {sum(x >= 30 for x in r)} of 9 dark 30+ nights")
