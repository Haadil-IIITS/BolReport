"""Regression tests for Ramble red-flag rules.

Run: python -m pytest tests/test_ramble.py -v
  or: python tests/test_ramble.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from main import red_flags


def types(transcript):
    return [f["type"] for f in red_flags(transcript, {})]


def test_bp_slash_and_roman_medication():
    t = "Aaj Sunita ke ghar gayi, BP 150/95 hai, dawai kal se band hai"
    assert types(t) == ["high_bp", "medication_gap"]


def test_bp_by_and_hindi_medication_regression():
    # 2026-12-28 bug: whisper wrote "150 by 95" + Hindi script,
    # red_flags returned [] and high BP was not escalated.
    t = "आज सुनीता के गहर गई, BP 150 by 95 है, दवाई करल से बंद है, फरसों फिर चिक करना है."
    assert types(t) == ["high_bp", "medication_gap"]


def test_hindi_fever():
    assert types("बच्चे को बुखार है") == ["fever"]


def test_telugu_medication_and_bp():
    t = "Ee roju Lakshmi intiki vellanu, BP 150 by 95 undi, mandulu ninna nunchi aapesindi"
    assert types(t) == ["high_bp", "medication_gap"]


def test_normal_bp_no_flags():
    assert types("BP 120 by 80 hai, dawai le rahi hai") == []


if __name__ == "__main__":
    for name, fn in sorted(list(globals().items())):
        if name.startswith("test_"):
            fn()
            print(f"PASS {name}")
    print("ALL TESTS PASSED")
