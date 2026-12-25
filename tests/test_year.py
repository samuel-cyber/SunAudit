"""Weather, cold-morning voltage, kWh batteries, and the year replay."""
import pytest

from app import physics as p
from app.audit import MAX_DARK_NIGHTS, audit, find_fix
from app.climate import MONTH_OF_DAY, PLACES, resolve
from app.demos import DEMO1_SPEC, DEMO3_SPEC
from app.schema import SITES, Field, QuoteSpec, default_appliances

# Monthly means published separately by NASA POWER's monthly API (2025), used to check the bundled daily data.
NASA_MONTHLY = {
    "lagos": [4.9927, 4.6478, 5.0688, 5.0489, 4.841, 4.0512, 3.6372, 3.9317, 4.0495, 4.4815, 5.0016, 4.6843],
    "abuja": [5.8226, 5.783, 6.155, 5.9366, 5.4293, 5.047, 3.835, 3.5158, 4.7666, 5.538, 6.0178, 5.3076],
    "sanjuan": [4.5113, 5.2714, 5.9974, 6.2004, 5.9945, 6.0494, 6.3106, 6.0173, 5.6114, 4.7628, 4.6764, 4.5185],
    "toronto": [1.6342, 2.2166, 3.4714, 4.6476, 5.0045, 6.0226, 6.4474, 5.3052, 4.5406, 2.9266, 1.4592, 1.1767],
}


@pytest.mark.parametrize("key", list(PLACES))
def test_daily_sunlight_matches_nasa_monthly(key):
    g = PLACES[key].ghi
    assert len(g) == 365
    for m in range(12):
        days = [g[i] for i in range(365) if MONTH_OF_DAY[i] == m]
        assert sum(days) / len(days) == pytest.approx(NASA_MONTHLY[key][m], abs=0.005)


def test_cold_raises_panel_voltage_only_where_it_gets_cold():
    assert PLACES["lagos"].voc_factor == 1.05
    assert PLACES["toronto"].voc_factor == pytest.approx(1 + 0.003 * 43.51)


def test_same_string_passes_in_lagos_and_fails_in_toronto():
    spec = QuoteSpec(panel_voc=Field(value=49.5), panels_in_series=Field(value=9), pv_max_voc=Field(value=500))
    assert p.check_string_voc(spec, PLACES["lagos"]).status == "pass"    # 467.8 V
    assert p.check_string_voc(spec, PLACES["toronto"]).status == "fail"  # 503.7 V


def test_kwh_battery_is_read_as_the_same_energy():
    r = audit(QuoteSpec(battery_kwh=Field(value=5), battery_chemistry=Field(value="lifepo4"),
                        panel_count=Field(value=4), panel_watts=Field(value=550)))
    assert r["scenarios"][0]["battery"]["nameplate_wh"] == pytest.approx(5000, rel=0.001)


def test_demo1_is_dark_every_night_and_the_fix_cuts_it():
    assert audit(DEMO1_SPEC)["year"]["worst"]["dark_nights"] == 365
    f = find_fix(DEMO1_SPEC)
    assert f["nights_before"] == 365 and f["nights_after"] <= MAX_DARK_NIGHTS


def test_no_sun_means_every_night_after_the_battery_drains_is_dark():
    r = p.replay_year(10_000, 2_000, 0.95, 0, default_appliances(), PLACES["lagos"])
    assert r["dark_nights"] >= 362


def test_first_replayed_night_agrees_with_the_single_night():
    sky, apps = resolve("bright", "lagos"), default_appliances()
    one = p.simulate(4800, 2400, 0.8, 0, apps, (sky.start, sky.end))
    r = p.replay_year(4800, 2400, 0.8, 0, apps, sky.place)
    assert r["nights"][0] == pytest.approx((p.SUNRISE_MIN - one["first_off_min"]) / 60, abs=0.06)


def test_panels_that_never_refill_the_battery_fail_even_if_night_one_is_fine():
    shop = [a for a in SITES["shop"]["apps"]]
    r = audit(QuoteSpec(**find_fix(DEMO1_SPEC)["spec_after"]), shop)
    rt = next(f for f in r["findings"] if f["id"] == "runtime")
    assert r["year"]["worst"]["dark_nights"] > MAX_DARK_NIGHTS and rt["status"] == "fail"
    assert "Survives the first night" in r["headline"]


def test_good_system_stays_on_in_lagos():
    assert audit(DEMO3_SPEC)["year"]["worst"]["dark_nights"] == 0


def test_old_share_links_still_work():
    assert audit(DEMO1_SPEC, None, "december")["season"] == "bright"
