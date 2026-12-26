"""7.9 (аудит «Звуку»): клавіші саундпада, пізній мікрофон, служба звуку, чесне «Вимкнути», гучність під час збою."""
import json
import os
import struct
import subprocess
import sys

import pytest
from _util import ROOT, env_for, has_qt, skip, tail

import engine as E
import features as F
import hotkeys as HK
import soundboard as SB
import soundcfg as SC
import soundengine as SE

CTRL, ALT, SHIFT, END, NUM1, UP, NUM8, F4, F10 = 0x11, 0x12, 0x10, 0x23, 0x61, 0x26, 0x68, 0x73, 0x79


def _watch(*vks, mods=0):
    return HK.Watcher(None, {i: (hex(vk), mods, vk, "") for i, vk in enumerate(vks)})


def _play(w, *frames, numlock=True):
    """Кадри опитування: які коди Windows показує натиснутими. -> усі дії."""
    out = []
    for f in frames:
        out += w.step(lambda vk: vk in f, lambda: numlock)
    return out


def test_numpad_with_shift_held_plays_once():
    # біг (Shift) + Num 1: Windows «відпускає» Shift, показує End, а після відпускання повертає Shift
    press = [(SHIFT,), (SHIFT,), (END,), (END,), (END,), (SHIFT,), (SHIFT,)]
    w = _watch(NUM1)
    assert _play(w, (), *press) == ["0x61"] and _play(w, *press) == ["0x61"], "раз на натискання"
    assert _play(_watch(NUM8), (SHIFT,), (UP,), (UP,)) == ["0x68"]
    assert _play(_watch(NUM1, mods=4), (SHIFT,), (END,)) == ["0x61"], "Shift+Num 1 як окреме сполучення"
    # Shift відпустили раніше за Num 1: Windows далі каже вже Num 1 — це те саме натискання
    assert _play(_watch(NUM1), (SHIFT,), (END,), (END, NUM1), (NUM1,), ()) == ["0x61"]


def test_real_navigation_keys_do_not_play_the_numpad_sound():
    assert _play(_watch(NUM1), (), (END,), ()) == [], "End без Shift, Num Lock увімкнено"
    assert _play(_watch(NUM1), (SHIFT,), (SHIFT, END), (SHIFT,)) == [], "Shift+End: справжній Shift лишається"
    assert _play(_watch(NUM1), (SHIFT,), (), (), (), (END,)) == [], "Shift відпустили давно"
    assert _play(_watch(NUM1, END), (SHIFT,), (END,)) == [hex(END)], "End має свій звук"


def test_numpad_without_num_lock():
    assert _play(_watch(NUM1), (), (END,), (END,), numlock=False) == ["0x61"]
    assert _play(_watch(NUM8), (), (UP,), numlock=False) == [], "стрілками ходять — звук не для них"


def test_overlay_keys_and_alt_f4_are_not_sounds():
    old = F.CFG.data.get("overlay")
    try:
        w, s = _watch(F10), SC.clean({})
        F.CFG.data["overlay"] = {"enabled": True, "hotkey": 0}
        assert _play(w, (), (CTRL, SHIFT, F10)) == [] and _play(w, (), (F10,)) == [hex(F10)]
        assert SB.taken(s, [6, F10]) and not SB.taken(s, [1, F10])
        F.CFG.data["overlay"] = {"enabled": True, "hotkey": 1}
        assert SB.taken(s, [1, F10]) and _play(w, (), (ALT, F10)) == []
        F.CFG.data["overlay"] = {"enabled": False, "hotkey": 1}
        assert not SB.taken(s, [1, F10]) and _play(w, (), (ALT, F10)) == [hex(F10)], "оверлей вимкнено"
        for bad in ({"enabled": True, "hotkey": "x"}, {"enabled": True, "hotkey": []}, [1], 5):
            F.CFG.data["overlay"] = bad
            assert _play(w, (), (F10,)) == [hex(F10)], bad
    finally:
        F.CFG.data["overlay"] = old
    assert _play(_watch(F4), (), (ALT, F4)) == [] and _play(_watch(F4), (), (F4,)) == [hex(F4)]
    assert _play(_watch(F4, mods=3), (), (CTRL, ALT, F4)) == [hex(F4)]


def test_numpad_and_editing_keys_count_as_typing():
    for vk in (*range(0x60, 0x6C), 0x6D, 0x6E, 0x6F, 0x21, 0x22, 0x23, 0x24, 0x2E):
        assert SC.is_typing([0, vk]) and SC.is_typing([4, vk]) and not SC.is_typing([2, vk]), hex(vk)
    for vk in (0x70, 0x87, 0x2D, 0x13, 0x91):  # F1, F24, Insert, Pause, Scroll Lock
        assert not SC.is_typing([0, vk]), hex(vk)


def test_microphone_connected_later_is_heard_from_the_tray():
    if not has_qt():
        skip("PyQt6 is not installed")
    code = """
import json, optimax_path
import engine as E
from PyQt6.QtWidgets import QApplication
app = QApplication([])
import pages_sound as PS, soundengine as SE
toasts, calls, now, real = [], [], [], SE.devices
SE.devices = lambda k, away=False: real(k) if k == "out" else [dict(d) for d in now]
class Main:
    hw, pages = {}, {}
    def toast(self, *a): toasts.append(a)
    def __getattr__(self, n): return lambda *a, **k: None
class Player:
    live = set()
    def play(self, cid, gain, mic, own): calls.append(mic); return True
    def stop(self, *a): pass
pg = PS.SoundPage(Main())
pg.st["active"] = pg.s["mic_on"] = True
pg.s["board"] = [dict(id="a" * 12, name="a", gain=1.0, sec=1, key=[0, 0x70])]
pg.player = Player()
pg._on_key("a" * 12)
now.append(dict(id="{33333333-3333-3333-3333-333333333333}", name="M", on=True, default=True, link="radio"))
pg._on_key("a" * 12)
pg.s["mic_dev"] = "{44444444-4444-4444-4444-444444444444}"
pg._on_key("a" * 12)
print("RESULT " + json.dumps([calls, len(toasts)]))
"""
    p = subprocess.run([sys.executable, "-c", code, "--lang=uk", "--dry-run"], cwd=ROOT, env=env_for(LANG="uk"),
                       capture_output=True, timeout=100)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in out.splitlines() if x.startswith("RESULT ")), None)
    assert line, tail(out)
    assert json.loads(line[7:]) == [[False, True, False], 2]


def test_attached_reads_only_the_registry(monkeypatch):
    g, off, gone = ("{%s-1111-1111-1111-111111111111}" % (c * 8) for c in "ABC")
    st = {g: 1, off: 1, gone: 4}
    monkeypatch.setattr(SE, "demo", lambda: False)
    monkeypatch.setattr(SE, "default_device", lambda k: pytest.fail("COM"))
    monkeypatch.setattr(E, "reg_subkeys", lambda p: [*st, "junk"])
    monkeypatch.setattr(E, "reg_get", lambda p, n: (4, st.get(p.rsplit("\\", 1)[-1])) if n == "DeviceState" else None)
    monkeypatch.setattr(SE, "_ours", lambda k, x: x != off)
    assert SE.attached("mic") == [g.lower()]


# ───────────────────────── служба звуку ─────────────────────────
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
