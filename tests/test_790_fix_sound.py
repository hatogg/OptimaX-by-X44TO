"""7.9 (аудит «Звуку»): служба звуку, чесне «Вимкнути», гучність під час збою."""
import os
import struct

import pytest

import engine as E
import features as F
import soundcfg as SC
import soundengine as SE


def test_restarting_is_set_exactly_while_the_service_is_down(monkeypatch):
    seen = []
    monkeypatch.setattr(SE, "demo", lambda: False)
    monkeypatch.setattr(SE, "_quick_restart", lambda: seen.append(SE.RESTARTING.is_set()) or False)
    monkeypatch.setattr(E, "run", lambda *a, **k: seen.append(SE.RESTARTING.is_set()) or (0, ""))
    assert SE.restart_audio(print) and seen == [True] * 3 and not SE.RESTARTING.is_set()
    monkeypatch.setattr(SE, "_quick_restart", lambda: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        SE.restart_audio(print)
    assert not SE.RESTARTING.is_set()


@pytest.mark.parametrize("applied,state,start,starts,said", [
    (True, "STOPPED", 0, 1, "snd.audio_back"), (True, "STOPPED", 1, 4, "snd.audio_fail"),
    (True, "RUNNING", 0, 0, ""), (True, "START_PENDING", 0, 0, ""), (False, "STOPPED", 0, 0, "")])
def test_stopped_audio_service_is_started_again(monkeypatch, applied, state, start, starts, said):
    from i18n import tr
    log, cmds = [], []

    def run(c, *_a, **_k):
        if isinstance(c, str):
            return 0, f"STATE : {state}"
        cmds.append((c, SE.RESTARTING.is_set()))
        return start, ""
    monkeypatch.setattr(SE, "demo", lambda: False)
    monkeypatch.setattr(E, "run", run)
    monkeypatch.setattr(F, "service_running", lambda n: False)
    monkeypatch.setattr(E, "svc_get_start", lambda n: "auto")
    monkeypatch.setattr(SE.time, "sleep", lambda s: None)
    monkeypatch.setitem(E.JOURNAL.data, "applied", {SE.TWEAK: {"undo": []}} if applied else {})
    SE.revive(log.append)
    assert cmds == [(["net", "start", "Audiosrv"], True)] * starts and log == ([tr(said)] if said else [])
    assert not SE.RESTARTING.is_set()
    if starts:  # службу вимкнула людина — її вибір
        monkeypatch.setattr(E, "svc_get_start", lambda n: "disabled")
        SE.revive(log.append)
        assert len(cmds) == starts


def test_prepare_revives_the_service(monkeypatch):
    class Stop(Exception):
        pass
    got = []
    monkeypatch.setattr(SE, "revive", got.append)
    monkeypatch.setattr(SE, "_dirs", lambda log: (_ for _ in ()).throw(Stop()))
    with pytest.raises(Stop):
        SE.prepare(print)
    assert got == [print]


# ───────────────────────── «Вимкнути» ─────────────────────────
def test_engine_stays_registered_while_a_device_still_points_to_it(monkeypatch):
    a, b = (SE.TWEAK_DEV + "out:" + c * 8 + "-1111-1111-1111-111111111111" for c in "ab")
    stuck, order, skipped = {a}, [], []
    monkeypatch.setitem(E.JOURNAL.data, "applied", {i: {"undo": [{"n": "x"}]} for i in (SE.TWEAK, a, b)})

    def undo(i, _log):
        order.append(i)
        if i in stuck:
            return "partial"
        E.JOURNAL.data["applied"].pop(i)
        return True
    monkeypatch.setattr(SE, "demo", lambda: False)
    monkeypatch.setattr(SE, "taken_over", lambda: False)
    monkeypatch.setattr(SE, "_undo_dev", undo)
    monkeypatch.setattr(SE, "_skip", lambda g: skipped.extend(g))
    monkeypatch.setattr(SE, "restart_audio", lambda log: order.append("restart") or True)
    monkeypatch.setattr(SE.shutil, "rmtree", lambda *a, **k: order.append("rmtree"))
    monkeypatch.setattr(E, "reg_del_value", lambda *a: None)
    r = SE.disable(print)
    assert not r["ok"] and r["error"] and order == [a, b, "restart"]
    assert set(E.JOURNAL.data["applied"]) == {SE.TWEAK, a}
    assert all(SC.GUID_RE.match(g) for g in skipped) and len(skipped) == 2, "adopt() не поверне відкочені"
    assert SE.undo_step(SE.TWEAK, print) == "partial" and SE.TWEAK in E.JOURNAL.data["applied"]
    stuck.clear()
    order.clear()
    assert SE.disable(print) == {"ok": True} and order == [a, SE.TWEAK, "restart", "rmtree"]
    assert not E.JOURNAL.data["applied"]


# ───────────────────────── гучність ─────────────────────────
def _gain(p):
    with open(p, "rb") as f:
        return struct.unpack("<f", f.read()[24:28])[0]


@pytest.mark.parametrize("was,new", [("flat", "warzone"), ("warzone", "flat")])
def test_failed_config_never_makes_the_sound_louder(monkeypatch, tmp_path, was, new):
    monkeypatch.setattr(SE, "path", lambda *p: os.path.join(str(tmp_path), *p))
    monkeypatch.setattr(SE, "targets", lambda s: ([], []))
    monkeypatch.setattr(SE, "dll_path", lambda: "")
    for d in ("live", "config"):
        os.makedirs(tmp_path / d)
    a, b = (dict(SC.choose_preset(SC.clean({}), n), on=True) for n in (was, new))
    out = str(tmp_path / "live" / "out.bin")
    SE.apply(a)
    before = _gain(out)
    assert abs(before - SC.makeup(a)) < 0.01 and abs(SC.read_gain(out) - before) < 1e-6
    real = SE._put

    def broken(*_a):
        raise PermissionError
    monkeypatch.setattr(SE, "_put", broken)
    with pytest.raises(PermissionError):
        SE.apply(b)
    assert _gain(out) <= before, "config.txt старий — модуль не має додавати гучності"
    monkeypatch.setattr(SE, "_put", real)
    SE.apply(b)
    assert abs(_gain(out) - SC.makeup(b)) < 0.01
