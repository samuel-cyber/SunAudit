"""Compare SunAudit's solar harvest with an independent model.

SunAudit uses one daily formula and a flat 0.70 performance ratio. This script rebuilds the same days
hour by hour with pvlib (Erbs split, Hay-Davies sky, SAPM cell temperature, PVWatts DC model, 14% losses),
starting from the same NASA daily totals. Needs: pip install pvlib pandas"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pvlib

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.climate import MONTH_OF_DAY, PLACES  # noqa: E402
from app.physics import PERFORMANCE_RATIO  # noqa: E402

AIR_TEMP = {"lagos": 27.0, "abuja": 26.0, "sanjuan": 27.0, "toronto": 9.0}  # rough annual means; wind 2 m/s


def pvlib_year(p):
    tz = f"Etc/GMT{-int(p.utc):+d}"
    t = pd.date_range("2025-01-01 00:30", periods=8760, freq="h", tz=tz)
    sp = pvlib.solarposition.get_solarposition(t, p.lat, p.lon)
    shape = pvlib.clearsky.haurwitz(sp["apparent_zenith"])["ghi"].to_numpy().reshape(365, 24)
    ghi = pd.Series((shape / shape.sum(1, keepdims=True) * (np.array(p.ghi)[:, None] * 1000)).ravel(), index=t)
    split = pvlib.irradiance.erbs(ghi, sp["zenith"], t)
    poa = pvlib.irradiance.get_total_irradiance(p.tilt, 180 if p.lat >= 0 else 0, sp["apparent_zenith"], sp["azimuth"],
                                                split["dni"], ghi, split["dhi"], dni_extra=pvlib.irradiance.get_extra_radiation(t),
                                                model="haydavies", albedo=0.2)["poa_global"].fillna(0)
    m = pvlib.temperature.TEMPERATURE_MODEL_PARAMETERS["sapm"]["close_mount_glass_glass"]
    cell = pvlib.temperature.sapm_cell(poa, AIR_TEMP[p.key], 2, **m)
    dc = pvlib.pvsystem.pvwatts_dc(poa, cell, 1000, -0.0035) * (1 - pvlib.pvsystem.pvwatts_losses() / 100)
    return poa.to_numpy().reshape(365, 24).sum(1) / 1000, dc.to_numpy().reshape(365, 24).sum(1) / 1000


print("| Place | Sunlight on the panel, SunAudit | pvlib | Difference | kWh per kW of panel a year, SunAudit | pvlib (PVWatts) | Difference |")
print("|---|---|---|---|---|---|---|")
for p in PLACES.values():
    poa, dc = pvlib_year(p)
    ours = np.array([d[0] for d in p.days])
    a, b = ours.sum(), poa.sum()
    h, k = a * PERFORMANCE_RATIO, dc.sum()
    print(f"| {p.name} | {a / 365:.2f} h/day | {b / 365:.2f} h/day | {100 * (a / b - 1):+.1f}% | {h:,.0f} | {k:,.0f} | {100 * (h / k - 1):+.1f}% |")
    mm = [100 * (sum(ours[i] for i in range(365) if MONTH_OF_DAY[i] == m) / sum(poa[i] for i in range(365) if MONTH_OF_DAY[i] == m) - 1) for m in range(12)]
    print(f"<!-- {p.name}: worst month difference in sunlight {max(mm, key=abs):+.1f}% -->")
