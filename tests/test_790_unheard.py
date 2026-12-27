"""7.9: саундпад грав плиткою, а Discord нічого не чув і OptimaX мовчала. Тепер вона помічає це й каже чому."""
import json
import subprocess
import sys

import pytest

from _util import ROOT, env_for, has_qt, skip, tail
import soundengine as SE

A, B = ("{%s-1111-1111-1111-111111111111}" % (c * 8) for c in "ab")


@pytest.mark.parametrize("busy,cur,want", [
    ([A], "", ("bypass", "Мій")), ([A], A, ("bypass", "Мій")), ([B], "", ("other", "Інший")), ([A], B, ("other", "Мій")),
    ([A, B], "", ("bypass", "Мій")), ([], "", ("none", ""))])
def test_reason(monkeypatch, busy, cur, want):
    monkeypatch.setattr(SE, "devices", lambda k: [dict(id=A, name="Мій", on=True), dict(id=B, name="Інший", on=False)])
    monkeypatch.setattr(SE, "_busy", lambda k, g: k == "mic" and g in busy)
    assert SE.why_unheard(cur) == want


def test_page_tells_when_nobody_hears_the_sound():
    if not has_qt():
        skip("PyQt6 is not installed")
    code = """
import json, time, optimax_path
from PyQt6.QtWidgets import QApplication
app = QApplication([])
import pages_sound as PS, soundengine as SE
toasts, cnt, why, asked = [], [5], [("bypass", "Mic")], []
SE.meter = lambda: (cnt[0], 0, 0, 1, 0)
SE.why_unheard = lambda cur: asked.append(cur) or why[0]
class Main:
    hw, pages = {}, {}
    def toast(self, t, k="ok"): toasts.append(k)
    def run_quick(self, title, job, on_done=None, **k): on_done(job(print, None))
    def __getattr__(self, n): return lambda *a, **k: None
class Player:
    live = set()
    def play(self, *a, **k): return True
    def stop(self, *a): pass
pg = PS.SoundPage(Main())
pg.st["active"] = pg.s["mic_on"] = True
pg.s["board"] = [dict(id="a" * 12, name="a", gain=1.0, sec=1, key=None)]
pg.player = Player()
out = []
def go(move=False, me=False):
    pg.play("a" * 12, me)
    cnt[0] += move
    end = time.monotonic() + 0.9
    while time.monotonic() < end:
        app.processEvents(); time.sleep(.01)
    out.append([len(toasts), not pg.sb_warn.isHidden()])
go(me=True); go(); go(); why[0] = ("none", ""); go(); go(move=True); go()
print("RESULT " + json.dumps([out, "{" in pg.sb_warn.text()]))
"""
    p = subprocess.run([sys.executable, "-c", code, "--lang=uk", "--dry-run"], cwd=ROOT, env=env_for(LANG="uk"),
                       capture_output=True, timeout=100)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in out.splitlines() if x.startswith("RESULT ")), None)
    assert line, tail(out)
    # лише собі — не питаємо; причина та сама — вдруге не спливає; звук почули — попередження зникає
    assert json.loads(line[7:]) == [[[0, False], [1, True], [1, True], [2, True], [2, False], [3, True]], False]


G = "{11111111-1111-1111-1111-111111111111}"


def _registry(monkeypatch, **fx):
    """Фальшивий реєстр одного мікрофона + журнал. fx: _5="{...}" — модулі виробника."""
    import engine as E
    reg, fxp = {}, SE.MMDEV + "\\Capture\\" + G + "\\FxProperties"
    k = str.lower
    reg[k(fxp), "x"] = (1, "1")
    for i, v in fx.items():
        reg[k(fxp), k(SE.FX + i[1:])] = (1, v)
    kinds = {"multi": 7, "dword": 4}
    monkeypatch.setattr(E, "reg_get", lambda p, n: reg.get((k(p), k(n))))
    monkeypatch.setattr(E, "reg_set", lambda p, n, v, t="sz": reg.__setitem__((k(p), k(n)), (kinds.get(t, 1), v)))
    monkeypatch.setattr(E, "reg_del_value", lambda p, n: reg.pop((k(p), k(n)), None))
    monkeypatch.setattr(E, "reg_subkeys", lambda p: ["FxProperties", "Properties"])
    slot = lambda i: str((reg.get((k(fxp), k(SE.FX + str(i)))) or (0, ""))[1]).lower()  # noqa: E731
    return reg, slot


def _adopt(monkeypatch, works, mode="efx", busy=False):
    """adopt() для мікрофона, де модуль стоїть по-старому; works — місця, на яких Windows його запускає."""
    import engine as E
    import features as F
    reg, slot = _registry(monkeypatch)
    dev = dict(id=G, name="Мікрофон", on=True, default=True, link="usb")
    for n in ("_WAIT", "_FRESH", "_TRIED"):
        monkeypatch.setattr(SE, n, set())
    applied = {SE._dev_id("mic", G): mode}

    def put(m):
        for i in "1567":
            reg.pop((SE.MMDEV.lower() + "\\capture\\" + G + "\\fxproperties", SE.FX + i), None)
        if m:
            E.reg_set(SE.MMDEV + "\\Capture\\" + G + "\\FxProperties",
                      SE.FX + {"efx": "5", "mid": "6", "end": "7", "lfx": "1"}[m], SE.APO_GUIDS[0])
    put(mode)
    monkeypatch.setattr(SE, "is_on", lambda: True)
    monkeypatch.setattr(SE, "devices", lambda k, away=False: [dev] if k == "mic" else [])
    monkeypatch.setattr(SE, "_busy", lambda k, g: busy)
    monkeypatch.setattr(SE, "restart_audio", lambda log: True)
    monkeypatch.setattr(SE, "missing", lambda: [])
    monkeypatch.setattr(SE, "_forget_driver", lambda *a: None)
    monkeypatch.setattr(SE, "apply", lambda *a, **kw: None)
    monkeypatch.setattr(SE, "_dev_tweak", lambda k, d, m="": m or SE._first_mode(k, d["id"]))
    monkeypatch.setattr(E.JOURNAL, "has", lambda i: i in applied)
    monkeypatch.setattr(E, "undo_one", lambda i, log: (applied.pop(i, None), put(""), True)[2])
    monkeypatch.setattr(E, "apply_tweaks", lambda ts, log, **kw: [(applied.update({SE._dev_id("mic", G): m}), put(m))
                                                                  for m in ts])
    monkeypatch.setattr(SE, "_probe", lambda ds, log, restart=True: (
        True, [x for x in ds if applied[SE._dev_id("mic", G)] not in works]))
    old = F.CFG["sound_mode"]
    F.CFG["sound_mode"] = {}
    try:
        r = SE.adopt(lambda *_: None)
        return r, applied.get(SE._dev_id("mic", G)), slot, SE._to_raw()
    finally:
        F.CFG["sound_mode"] = old


def test_old_place_is_replaced_quietly(monkeypatch):
    r, mode, slot, again = _adopt(monkeypatch, ("mid", "efx"))
    assert mode == "mid" and slot(6) == SE.APO_GUIDS[0] and not slot(5)
    assert not r["new"] and not r["bad"] and again == [], "мікрофон не новий, і вдруге не переставляємо"


def test_old_place_returns_when_the_new_one_does_not_start(monkeypatch):
    r, mode, slot, again = _adopt(monkeypatch, ("efx",))
    assert mode == "efx" and slot(5) == SE.APO_GUIDS[0] and not r["bad"] and again == []


def test_nothing_moves_while_sound_is_in_use(monkeypatch):
    r, mode, slot, again = _adopt(monkeypatch, ("mid",), busy=True)
    assert mode == "efx" and slot(5) == SE.APO_GUIDS[0] and not slot(6), "розмову чи музику не обриваємо"


def test_microphone_stays_processed_when_no_place_answers(monkeypatch):
    r, mode, slot, again = _adopt(monkeypatch, ())
    assert mode == "efx" and slot(5) == SE.APO_GUIDS[0] and again == []


def test_all_microphone_modes_are_named_and_the_makers_are_kept():
    assert SE._modes(6, True, None) == SE.MIC_MODES and SE._modes(7, True, None) == [SE.MODE_DEFAULT]
    assert SE._modes(6, True, (7, [SE.MODE_DEFAULT.lower(), "{x}"])) == [SE.MODE_DEFAULT.lower(), "{x}", *SE.MIC_MODES[1:]]
    assert SE._modes(6, False, (7, ["{x}"])) == ["{x}"] and SE._modes(5, False, None) == [SE.MODE_DEFAULT]


def test_driver_check_knows_our_list_of_modes(monkeypatch):
    """Список режимів записали ми — «Вимкнути» має його повернути, а не вважати новим драйвером."""
    import engine as E
    reg, slot = _registry(monkeypatch, _6="{old}")
    fx = SE.MMDEV + "\\Capture\\" + G + "\\FxProperties"
    E.reg_set(fx, SE.FX_MODES + "6", ["{ab}"], "multi")
    undo = [dict(p=fx, n=SE.FX + "6", old=(1, "{old}")), dict(p=fx, n=SE.FX_MODES + "6", old=(7, ["{ab}"]))]
    E.reg_set(fx, SE.FX + "6", SE.APO_GUIDS[0].upper())
    E.reg_set(fx, SE.FX_MODES + "6", SE._modes(6, True, (7, ["{ab}"])), "multi")
    kept = []
    monkeypatch.setattr(E.JOURNAL, "get", lambda i: {"undo": undo})
    monkeypatch.setattr(E.JOURNAL, "replace_undo", lambda *a, **kw: kept.append(a))
    SE._forget_driver("mic", G)
    assert not kept


def _move_env(monkeypatch, probe, mode="efx", on=True):
    """Один мікрофон; журнал, місце модуля й перевірка — свої. -> (місця {id: режим}, виклики)."""
    import engine as E
    import features as F
    at, calls = ({SE._dev_id("mic", G): mode} if on else {}), []
    dev = dict(id=G, name="Мікрофон", on=on, default=True, link="usb")

    def undo(i, log):
        calls.append("undo")
        dev["on"] = False
        return at.pop(i, None) is not None

    def put(ts, log, **kw):
        for m in ts:
            at[SE._dev_id("mic", G)] = m
            dev["on"] = True
    monkeypatch.setattr(F, "CFG", {"sound_mode": {}, "sound_skip": [], "sound": SE.state()})
    monkeypatch.setattr(SE, "_WAIT", set())
    monkeypatch.setattr(SE, "_FRESH", set())
    monkeypatch.setattr(SE, "_TRIED", set())
    monkeypatch.setattr(SE, "is_on", lambda: True)
    monkeypatch.setattr(SE, "devices", lambda k, away=False: [dict(dev)] if k == "mic" else [])
    monkeypatch.setattr(SE, "_busy", lambda k, g: False)
    monkeypatch.setattr(SE, "_raw_safe", lambda g: at.get(SE._dev_id("mic", G)) in ("mid", "end"))
    monkeypatch.setattr(SE, "_first_mode", lambda k, g: "mid")
    monkeypatch.setattr(SE, "missing", lambda: [("mic", dict(dev))] if not dev["on"] else [])
    monkeypatch.setattr(SE, "_forget_driver", lambda *a: calls.append("driver"))
    monkeypatch.setattr(SE, "restart_audio", lambda log: True)
    monkeypatch.setattr(SE, "apply", lambda *a, **kw: calls.append("apply"))
    monkeypatch.setattr(SE, "_dev_tweak", lambda k, d, m="": m or "mid")
    monkeypatch.setattr(SE, "_undo_dev", lambda i, log: (calls.append("driver"), i in at and undo(i, log))[1])
    monkeypatch.setattr(E, "reg_get", lambda p, n: None)
    monkeypatch.setattr(E.JOURNAL, "has", lambda i: i in at)
    monkeypatch.setattr(E, "undo_one", undo)
    monkeypatch.setattr(E, "apply_tweaks", put)
    monkeypatch.setattr(SE, "_probe", lambda ds, log, restart=True: probe(ds, at.get(SE._dev_id("mic", G)), restart))
    return at, calls


def test_audio_service_is_not_restarted_during_a_game(monkeypatch):
    """Гра без звуку саме зараз (завантаження, вимкнений звук) — не привід перезапускати під нею службу звуку."""
    at, calls = _move_env(monkeypatch, lambda ds, m, r: (True, []))
    SE.adopt(lambda *_: None, game=lambda: True)
    assert list(at.values()) == ["efx"] and not calls
    SE.adopt(lambda *_: None)
    assert list(at.values()) == ["mid"]


def test_failed_check_returns_the_working_place(monkeypatch):
    """Перевірка впала — модуль не лишається на місці, якого ніхто не перевірив."""
    def boom(ds, m, r):
        raise OSError("pipe")
    at, calls = _move_env(monkeypatch, boom)
    SE.adopt(lambda *_: None)
    assert list(at.values()) == ["efx"] and SE._to_raw() == [] and "apply" in calls


def test_move_asks_whether_the_driver_was_updated(monkeypatch):
    at, calls = _move_env(monkeypatch, lambda ds, m, r: (True, []))
    SE.adopt(lambda *_: None)
    assert calls.index("driver") < calls.index("undo"), "інакше поверх нового драйвера ляже модуль старого"


@pytest.mark.parametrize("works,end,skipped", [(("mid",), "mid", False), (("efx",), "efx", False), ((), None, True)])
def test_new_microphone_is_not_dropped_before_a_restart(monkeypatch, works, end, skipped):
    """Без перезапуску служби Windows тримає модуль на попередньому місці: невдача там ще нічого не означає."""
    at, calls = _move_env(monkeypatch, lambda ds, m, r: (True, [] if r and m in works else ds), on=False)
    SE.adopt(lambda *_: None)
    assert list(at.values()) == ["efx"] and not SE._skipped(), "лишили до перевірки з перезапуском"
    r = SE.adopt(lambda *_: None)
    assert at.get(SE._dev_id("mic", G)) == end and bool(SE._skipped()) == skipped and bool(r["bad"]) == skipped


def test_remembered_place_is_tried_again(monkeypatch):
    import features as F
    at, calls = _move_env(monkeypatch, lambda ds, m, r: (True, []))
    F.CFG["sound_mode"] = {G: "end"}
    assert [d["id"] for _k, d in SE._to_raw()] == [G]
    F.CFG["sound_mode"] = {G: "efx"}
    assert SE._to_raw() == []


SIM_MIC = r"""
def cap(g, **fx):
    b = SE.MMDEV + "\\Capture\\" + g
    put(b, "DeviceState", 1, 4); put(b + "\\FxProperties", "x", "1")
    for i, v in fx.items(): put(b + "\\FxProperties", SE.FX + i[1:], v)
def slots(g):
    f = SE.MMDEV + "\\Capture\\" + g + "\\FxProperties"
    v = {str(i): E.reg_get(f, SE.FX + str(i)) for i in (1, 2, 5, 6, 7)}
    return {i: "ours" if x[1].lower() in SE.APO_GUIDS else x[1] for i, x in v.items() if x}
F, playing, works, held, hook = SE.F, set(), {}, {}, [None]
SE._busy = lambda k, g: g in playing
def restart(log=None):
    cmds.append("RESTART"); held.update({g: {i for i, v in slots(g).items() if v == "ours"} for g in (G, H)})
    if hook[0]: hook[0]()
    return True
def probe(devs, log, restart=True):  # Windows бере нове місце модуля лише після перезапуску служби
    if restart: SE.restart_audio(log)
    return True, [(k, d) for k, d in devs if not {i for i, v in slots(d["id"]).items() if v == "ours"}
                  & held.get(d["id"], set()) & works.get(d["id"], {"1", "5", "6", "7"})]
SE.restart_audio, SE._probe, mode = restart, probe, F.CFG
def start(**kw):
    fresh(); hook[0] = None; E._SHUTDOWN.clear()
    for x in (playing, works, held, SE._WAIT, SE._FRESH, SE._TRIED, SE._OWED): x.clear()
    F.CFG["sound_skip"], F.CFG["sound_mode"] = [], {}
    put(SE.REG, "ConfigPath", SE.path("config")); E.JOURNAL.data["applied"][SE.TWEAK] = {"undo": []}
    for g in kw.get("mics", [G]):
        cap(g, _5="{V5}")
        E.apply_tweaks([SE._dev_tweak("mic", dict(id=g, name="M"), "efx")], log, header=False)
    restart(); cmds.clear()
def off(): SE.disable(log); return slots(G)
R = {}; X = SE.MMDEV + "\\Capture\\" + G + "\\FxProperties"
start(); SE.adopt(log); R["move"] = [slots(G), len(cmds)]; SE.adopt(log); R["move"] += [len(cmds), off()]
start(); put(X, SE.FX_OFF, 1, 4); SE.enable(log)
R["twice"] = [slots(G), off()]
start(); O = SE.MMDEV + "\\Render\\" + G; put(O, "DeviceState", 1, 4)
for i in "12": put(O + "\\FxProperties", SE.FX + i, "{V" + i + "}")
F.CFG["sound_mode"] = {G: "efx"}; SE.enable(log); put(O + "\\FxProperties", SE.FX_OFF, 1, 4); SE.enable(log)
R["nested"] = [E.reg_get(SE.REG + "\\Child APOs\\" + G, x)[1] for x in ("PreMixChild", "PostMixChild")]
start(); SE._skip([G]); SE.adopt(log); R["skip"] = [slots(G), len(cmds)]
start(); hook[0] = E._SHUTDOWN.set; works[G] = {"5"}; r = SE.adopt(log); E._SHUTDOWN.clear()
R["cancel"] = [slots(G), r["bad"], F.CFG["sound_mode"], F.CFG["sound_skip"]]; hook[0] = None; R["cancel"] += [off()]
start(); E._SHUTDOWN.set(); SE.adopt(log); E._SHUTDOWN.clear(); R["closing"] = [slots(G), len(cmds)]
start(mics=[G, H]); works[H] = {"5"}; hook[0] = lambda: playing.add(G); SE.adopt(log)
R["music"] = [slots(G), slots(H), len(cmds), F.CFG["sound_mode"]]
SE.adopt(log); R["music"] += [len(cmds)]; hook[0] = None; playing.clear(); SE.adopt(log); SE.adopt(log)
R["music"] += [len(cmds), sorted(held[H])]
start(); game = []; works[G] = {"5"}; hook[0] = lambda: game.append(1); SE.adopt(log, lambda: bool(game))
R["game"] = [slots(G), len(cmds), F.CFG["sound_mode"]]
start(); works[G] = {"5"}; SE.adopt(log); R["none"] = [slots(G), F.CFG["sound_mode"]]; n = len(cmds); SE.adopt(log); R["none"] += [len(cmds) - n]
works.clear(); SE.disable(log); SE.enable(log); R["button"] = slots(G)
start(); SE._UNSURE.clear(); works[G] = {"5"}; hook[0] = lambda: SE._UNSURE.add(G); SE.adopt(log)
n = len(cmds); SE.adopt(log); R["vague"] = [slots(G), F.CFG["sound_mode"], len(cmds) - n]
print("RESULT " + json.dumps(R))
"""


def test_moves_with_the_real_journal():
    from test_790_sound import SIM, _run
    r = _run(SIM[:SIM.index("R = {}")] + SIM_MIC, "--real")
    was, new, old = {"5": "{V5}"}, {"5": "{V5}", "6": "ours"}, {"5": "ours"}
    assert r["move"] == [new, 1, 1, was], "один перезапуск, вдруге — жодного, «Вимкнути» повертає все"
    assert r["nested"] == ["{V1}", "{V2}"], "повторне ввімкнення не губить модулів виробника"
    assert r["twice"] == [new, was], "модуль на двох місцях обробляв би голос двічі"
    assert r["skip"] == [old, 0], "вимкнене людиною саме не вмикається"
    assert r["cancel"] == [old, [], {}, [], was] and r["closing"] == [old, 0], "закрили OptimaX посеред переїзду"
    h = r["music"][1]
    assert r["music"][:5] == [new, h, 1, {}, 1] and h == old, "заграла музика — більше не перезапускаємо"
    assert r["music"][5:] == [2, ["5"]], "стихло — один перезапуск, щоб Windows узяла модуль зі старого місця"
    assert r["game"] == [old, 1, {}]
    assert r["none"] == [old, {"{11111111-1111-1111-1111-111111111111}": "efx"}, 0], "місце не підійшло — не мучимо"
    assert r["button"] == new, "«Вимкнути» й «Увімкнути» шукають краще місце знову"
    assert r["vague"] == [old, {}, 0]
