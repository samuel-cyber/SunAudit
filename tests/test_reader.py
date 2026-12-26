"""The app must answer even when Gemini is slow or down."""
import time

import pytest

from app import extract
from app.basic_reader import read
from app.demos import DEMOS


def vals(text):
    return {k: f.value for k, f in extract._fields_from(read(text), text, "quote", True).items()}


def test_basic_reader_on_a_kwh_quote():
    v = vals("Good evening ma. For your shop: 5kva 48v inverter, 1 unit 10kWh lithium battery, 8 pieces 550w mono panels, "
             "installation inclusive. Total 4.95m. 24 hours steady light. 60% deposit to start.")
    assert v == {"inverter_kva": 5, "system_voltage": 48, "battery_kwh": 10, "battery_chemistry": "lifepo4", "battery_count": 1,
                 "panel_watts": 550, "panel_count": 8, "price_naira": 4950000, "promise_text": "24 hours steady light"}


@pytest.mark.parametrize("text,want", [
    ("3.5kva inverter, 2x 220ah tubular battery, 6 panels 450w, N2,800,000", dict(inverter_kva=3.5, battery_count=2, battery_ah=220, panel_count=6, panel_watts=450, price_naira=2800000)),
    ("5kva, 2 batteries, 4 panels, 24/7 light, 3.1m", dict(inverter_kva=5, battery_count=2, panel_count=4, price_naira=3100000, promise_text="24/7 light")),
    ("2.5kva 24v, 2 units of 12v 200ah gel batteries, 4 x 300w solar panels", dict(system_voltage=24, battery_count=2, battery_voltage=12, battery_ah=200, panel_count=4, panel_watts=300)),
])
def test_basic_reader_shapes(text, want):
    v = vals(text)
    assert {k: v.get(k) for k in want} == want


def test_basic_reader_never_contradicts_the_samples():
    for d in DEMOS:
        d = d if isinstance(d, dict) else DEMOS[d]
        spec, got = d["spec"], vals(d["text"])
        spec = spec.model_dump() if hasattr(spec, "model_dump") else spec
        for k, v in got.items():
            if k not in ("promise_text", "warranty_text", "battery_model"):
                assert spec[k]["value"] == v, (d["id"], k)


def test_slow_gemini_falls_back_quickly(monkeypatch):
    monkeypatch.setattr(extract, "_client", lambda: object())
    monkeypatch.setattr(extract, "_call", lambda *a: time.sleep(3))
    monkeypatch.setattr(extract, "TEXT_LIMIT_S", 1)
    monkeypatch.setattr(extract, "STAGGER_S", 0.2)
    t = time.monotonic()
    spec, reader = extract.extract_quote("5kva, 2 batteries, 4 panels, 3.1m")
    assert reader == "basic" and spec.panel_count.value == 4 and time.monotonic() - t < 2


def test_second_model_is_used_when_the_first_fails(monkeypatch):
    def call(client, model, parts, limit):
        if model == extract.MODELS[0]:
            raise RuntimeError("404")
        return {"panel_count": {"value": 4, "snippet": "4 panels"}}
    monkeypatch.setattr(extract, "_client", lambda: object())
    monkeypatch.setattr(extract, "_call", call)
    spec, reader = extract.extract_quote("4 panels")
    assert reader == "gemini" and spec.panel_count.value == 4
