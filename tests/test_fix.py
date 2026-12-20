from app.audit import _night_ok, audit, find_fix
from app.demos import DEMO1_SPEC, DEMO2_SPEC, DEMO3_SPEC, demo2_reply_spec
from app.schema import QuoteSpec, default_appliances


def test_demo1_fix_rewires_and_adds_batteries_and_passes_both_seasons():
    r = find_fix(DEMO1_SPEC, default_appliances())
    assert r["possible"] and not r["already_passes"]
    assert r["label"].startswith("Rewire to 2S2P")
    assert "batteries" in r["label"]
    after = QuoteSpec(**r["spec_after"])
    ok, _ = _night_ok(after, default_appliances())
    assert ok
    for season in ("december", "august"):
        assert audit(after, default_appliances(), season)["verdict"] != "FAILS"


def test_demo3_needs_no_fix():
    r = find_fix(DEMO3_SPEC, default_appliances())
    assert r["possible"] and r["already_passes"] and r["label"] == "No change needed"


def test_demo2_cannot_search_without_specs():
    r = find_fix(DEMO2_SPEC, default_appliances())
    assert not r["possible"] and r["missing"]


def test_demo2_after_reply_has_a_fix():
    r = find_fix(demo2_reply_spec(), default_appliances())
    assert r["possible"]


def test_opacity_score():
    assert audit(DEMO3_SPEC)["opacity"]["score"] == 0
    assert audit(DEMO1_SPEC)["opacity"]["score"] == 25  # battery model and surge rating missing
