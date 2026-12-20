from app import physics as p
from app.demos import DEMO1_SPEC, DEMO3_SPEC
from app.schema import default_appliances


def sim(spec, season="december"):
    s = spec
    nameplate, floor, _, _ = p.battery_energy(s.v("battery_count"), s.v("battery_voltage"), s.v("battery_ah"),
                                               s.v("battery_chemistry"), s.v("battery_dod_max"))
    pv = p.pv_daily_wh(s.v("panel_count"), s.v("panel_watts"), season)
    return p.simulate(nameplate, floor, p.CHARGE_EFF[s.v("battery_chemistry")], pv, default_appliances())


def test_demo1_string_voc_fails():
    item = p.check_string_voc(DEMO1_SPEC)
    assert item.status == "fail"
    assert "198.0 V nominal" in item.calculation
    assert item.stated_backed


def test_demo1_battery_energy():
    nameplate, floor, dod, assumed = p.battery_energy(2, 12, 200, "tubular")
    assert nameplate == 4800
    assert floor == 2400
    assert assumed and dod == 0.5


def test_demo1_power_off_time():
    r = sim(DEMO1_SPEC)
    assert r["first_off"] is not None
    assert "04:05" <= r["first_off"] <= "04:30", r["first_off"]


def test_demo1_inverter_real_power():
    watts, pf_assumed = p.inverter_real_watts(None, 3.5)
    assert watts == 2800 and pf_assumed


def test_demo3_no_power_off():
    r = sim(DEMO3_SPEC)
    assert r["first_off"] is None
    assert r["full_by_sunset"]
