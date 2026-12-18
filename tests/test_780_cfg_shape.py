"""7.8 (аудит): значення з типовим None у settings.json, які читачі вживають як словник, — лише словником; число
часу — числом. Підкинутий список чи рядок валив фоновий такт, головну сторінку, банер оновлення."""
import json
import os
import tempfile

from _util import ROOT  # noqa: F401  (шляхи модулів)
import features as F


def test_bad_shapes_fall_back_to_defaults():
    d = tempfile.mkdtemp(prefix="oxcfg_")
    p = os.path.join(d, "settings.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"game_exes": [1], "snapshot": {"boot_ms": "x", "processes": 5, "ts": 1},
                   "guard_state": {"ts": "x"}, "updates": {"snooze": [1]},
                   "tweak_evidence": {"a": {"harm": "x", "none": 2}, "b": [1]}, "smart": "str", "eco_state": 3}, f)
    c = F.Config(p)
    assert c["game_exes"] is None and c["guard_state"] is None and c["smart"] is None and c["eco_state"] is None
    assert c["snapshot"] == {"processes": 5, "ts": 1}
    assert c["updates"]["snooze"] == {}
    assert c["tweak_evidence"] == {"a": {"none": 2}}
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"game_exes": {"names": ["a.exe", 3, None], "ts": 5}}, f)
    assert F.Config(p)["game_exes"] == {"names": ["a.exe"], "ts": 5}
