import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
import main  # noqa: E402


def test_red_flag_high_bp():
    flags = main.red_flags("BP 150/95 hai, dawai kal se band hai", {})
    types = {f["type"] for f in flags}
    assert "high_bp" in types
    assert "medication_gap" in types


def test_no_flag_normal():
    assert main.red_flags("sab theek hai, BP 120/80", {}) == []


def test_generate_report_flags_missing(monkeypatch):
    monkeypatch.setattr(main, "call_ollama", lambda *a, **k: json.dumps(
        {"person": "Sunita", "finding": "BP high"}))
    rep = main.generate_report("Sunita BP 150/95", {}, "Meena")
    assert rep["person"] == "Sunita"
    assert rep["location"] == "not stated"
    assert "location" in rep["missing_fields"]
    assert rep["red_flags"][0]["type"] == "high_bp"
    assert "flowchart" in rep["diagram"]
