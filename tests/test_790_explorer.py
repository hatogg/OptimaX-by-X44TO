"""7.9: Провідник не перезапускається сам після змін (Defender: Behavior:Win32/DefenseEvasion.A!ml) — лише на прохання."""
import os
import re

import pytest

from _util import ROOT

import engine as E  # noqa: E402
import shellrestart as SR  # noqa: E402


def test_changes_never_restart_explorer(monkeypatch):
    calls, logs = [], []
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(E, "run", lambda *a, **k: (calls.append(a), (0, ""))[1])
    monkeypatch.setattr(E, "restart_explorer", lambda log=None: calls.append("restart"))
    monkeypatch.setattr(SR, "refresh", lambda: calls.append("refresh"))
    monkeypatch.setattr(E.ctypes, "windll", type("W", (), {"user32": None})(), raising=False)
    E.live_refresh("explorer", logs.append)
    assert calls == ["refresh"] and logs, "the shell is only told to re-read settings, and the person is told when"


def test_explorer_is_never_killed():
    for d, _dirs, files in os.walk(os.path.join(ROOT, "src")):
        for f in files:
            if f.endswith(".py") and f != "rescue.py":  # OptimaX-Rescue.cmd людина запускає сама
                text = open(os.path.join(d, f), encoding="utf-8").read()
                assert not re.search(r"taskkill[^\n\"]*explorer\.exe", text), f


def test_changes_that_wait_for_a_restart_say_so():
    for t in E.TWEAKS:
        if ("live", "explorer") in [op[:2] for op in t.ops] and not t.retired:
            assert t.reboot or any(E.tr("b.relogin") == b[0] for b in t.badges()), t.id


@pytest.mark.skipif(not E.IS_WIN, reason="Restart Manager is a Windows feature")
def test_restart_manager_without_processes_is_safe():
    with SR.Paused([]) as p:
        pass
    assert not p.ok and p.err == 0


def test_plans_only_change_settings():
    """Разове очищення (зупинка Windows Update, видалення TEMP) — дія в «Очищенні», а не частина плану."""
    import features as F
    assert "clean_junk" not in E.BY_ID and "junk_full" in E.ACTION_BY_ID
    for dev in ("gaming", "laptop", "handheld", "old", "xeon"):
        plan = F.build_plan({"device": dev, "usage": "games", "goal": "fps", "ms": []}, {})
        assert all(E.BY_ID[i].reversible for i in plan), dev
        assert "disable_services" not in plan, dev
