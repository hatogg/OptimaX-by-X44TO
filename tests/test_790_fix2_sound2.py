"""7.9 (аудит 2) «Звук»: «Вимкнути» після обриву, відмови чи часткового оновлення драйвера; межі даних; плитки."""
import json

from _util import has_qt, skip
from test_790_sound import SIM, _run

import soundcfg as SC

HEAD = SIM[:SIM.index("R = {}\n")] + r"""
R = {}
class Kill(BaseException): pass
rs, rd, run0, st = put, E.reg_del_value, E.run, dict(n=0, at=-1, mode="")
def tick():
    st["n"] += 1
    if st["n"] == st["at"]:
        if st["mode"] == "kill": raise Kill()
        return True
    return False
def ws(p, n, v, t="sz"):
    if tick(): raise PermissionError(5, "denied")
    rs(p, n, v, t)
def wd(p, n):
    if not tick(): rd(p, n)
def wr(c, *a, **kw):
    return (5, "denied") if tick() else run0(c, *a, **kw)
E.reg_set, E.reg_del_value, E.run = ws, wd, wr
E.JOURNAL._save = lambda notify=True: True  # тисячі прогонів: журнал — лише в пам'яті
F_ = lambda i: SE.FX + str(i)
M_ = lambda i: SE.FX_MODES + str(i)
MAKERS = [dict(_1="{V1}", _2="{V2}", _5="{V5}", _7="{V7}"), dict(_5="{V5}", _6="{V6}", _7="{V7}"),
          dict(_1="{V1}", _2="{V2}"), {}]
def world(fx, off=None):
    fresh(); st.update(n=0, at=-1); f = dev(G, **fx)
    if off is not None: rs(f, SE.FX_OFF, off, 4)
    SE.F.CFG["sound_skip"] = []
    return f, snap()
def snap():  # порядок значень у розділі нічого не важить
    return json.dumps({a: dict(sorted(b.items())) for a, b in sorted(REG.items()) if b and "child apos" not in a})
def fxs(f): return {n: v[1] for n, v in REG[k(f)].items() if n != "x"}
"""


def _sim(code: str) -> dict:
    return _run(HEAD + code + '\nprint("RESULT " + json.dumps(R))\n', "--real")


def test_disable_interrupted_or_refused_at_any_step_then_disable_again():
    r = _sim("""
for w, fx in enumerate(MAKERS):
    for off, md in ((None, ""), (1, ""), (None, "mfx"), (None, "lfx"), (None, "sfx")):
        SE._mode = lambda kind, g: md
        for mode in ("kill", "once"):
            f, a = world(fx, off); SE.enable(log); st.update(n=0); SE.disable(log); total = st["n"]
            assert snap() == a and total > 8, (w, off, md, total)
            for at in range(1, total + 1):
                f, a = world(fx, off); SE.enable(log); st.update(n=0, at=at, mode=mode)
                first = None
                try: first = SE.disable(log)["ok"]
                except Kill: pass
                st["at"] = -1
                if first and snap() != a: R.setdefault("lied", []).append([w, off, md, mode, at])
                if at % 2: E.recover_interrupted(log)  # OptimaX запустили знову
                again = SE.disable(log)["ok"]
                R["runs"] = R.get("runs", 0) + 1
                if snap() != a or not again or E.JOURNAL.count():
                    R.setdefault("wrong", []).append([w, off, md, mode, at, fxs(f)])
""")
    assert not r.get("wrong") and not r.get("lied") and r["runs"] > 500, (r["runs"], str(r)[:1500])


def test_driver_update_that_wiped_the_slots_is_not_undone_with_old_modules():
    r = _sim("""
SE._mode = lambda kind, g: ""
for name, left in (("wiped", {}), ("kept_one", {5: "{V5}"})):
    f, a = world(MAKERS[0]); SE.enable(log)
    for i in (1, 2, 5, 6, 7): REG[k(f)].pop(F_(i), None); REG[k(f)].pop(M_(i), None)
    for i, v in left.items(): rs(f, F_(i), v)
    R[name] = [SE.disable(log)["ok"], sorted(v for v in fxs(f).values() if isinstance(v, str) and v.startswith("{"))]
""")
    assert r == {"wiped": [True, []], "kept_one": [True, ["{V5}"]]}, r


def test_enable_after_an_interrupted_disable_still_restores_everything():
    r = _sim("""
SE._mode = lambda kind, g: ""
for w, fx in enumerate(MAKERS):
    f, a = world(fx); SE.enable(log); st.update(n=0); SE.disable(log); total = st["n"]
    for at in range(1, total + 1):
        f, a = world(fx); SE.enable(log); st.update(n=0, at=at, mode="kill")
        try: SE.disable(log)
        except Kill: pass
        st["at"] = -1; E.recover_interrupted(log)
        on = SE.enable(log)["ok"] and SE._ours("out", G)
        SE.disable(log); SE.disable(log)
        R["runs"] = R.get("runs", 0) + 1
        if not on or snap() != a or E.JOURNAL.count(): R.setdefault("wrong", []).append([w, at, on, fxs(f)])
""")
    assert not r.get("wrong") and r["runs"] > 30, str(r)[:1500]


def test_refused_writes_are_retried_not_forgotten():
    r = _sim("""
f, a = world(MAKERS[0]); SE.enable(log)
def deny(p, n, v, t="sz"):
    if n in (F_(1), F_(2)): raise PermissionError(5, "denied")
    rs(p, n, v, t)
E.reg_set = deny
R["one"] = [SE.disable(log)["ok"], SE.disable(log)["ok"], SE.lost()]
E.reg_set = ws
R["two"] = [SE.disable(log)["ok"], snap() == a, E.JOURNAL.count()]
""")
    assert r == {"one": [False, False, []], "two": [True, True, 0]}, r


def test_driver_update_keeps_every_module_it_wrote():
    r = _sim("""
SE._mode = lambda kind, g: ""
# переписав 5 і 6, наш модуль лишився в 7
f, a = world(dict(_5="{V5}", _6="{V6}")); SE.enable(log)
rs(f, F_(5), "{N5}"); rs(f, F_(6), "{N6}")
R["ok"] = SE.disable(log)["ok"]; R["part"] = fxs(f); R["left"] = E.JOURNAL.count()
# те саме, але перше «Вимкнути» обірвалося на кожному кроці
def once(at):
    f, a = world(dict(_5="{V5}", _6="{V6}")); SE.enable(log); rs(f, F_(5), "{N5}"); rs(f, F_(6), "{N6}")
    st.update(n=0, at=at, mode="kill")
    try: SE.disable(log)
    except Kill: pass
    st["at"] = -1; SE.disable(log)
    return fxs(f)
R["kill"] = all(once(at) == R["part"] for at in range(1, 30))
# нові модулі — лише там, де ми нічого не міняли (6), а решту драйвер прибрав
f, a = world(dict(_5="{V5}", _6="{V6}", _7="{V7}")); SE.enable(log)
REG[k(f)] = {"x": (1, "1"), F_(6).lower(): (1, "{N6}")}
R["lost"] = len(SE.lost()); SE.disable(log); R["six"] = fxs(f)
# новий модуль зі своїм списком режимів, і людина ввімкнула «Звук» ще раз
f, a = world(dict(_5="{V5}", _7="{V7}")); SE.enable(log)
REG[k(f)] = {"x": (1, "1"), F_(5).lower(): (1, "{N5}"), M_(5).lower(): (7, [SE.MODE_DEFAULT])}
b = fxs(f); R["on"] = SE.enable(log)["ok"] and SE._ours("out", G); SE.disable(log); R["again"] = fxs(f) == b
""")
    f, m = "{d04e05a6-594b-4fb6-a80d-01af5eed7d1d},", "{d3993a3f-99c2-4402-b5ec-a92a0367664b},"
    assert r["ok"] and r["left"] == 0 and r["kill"], r
    assert r["part"] == {f + "5": "{N5}", f + "6": "{N6}", m + "5": ["{C18E2F7E-933D-4965-B7D1-1EEF228D2AF3}"]}, r
    assert r["lost"] == 1 and r["six"] == {f + "6": "{N6}"} and r["on"] and r["again"], r


def test_ids_are_text_of_exactly_twelve_signs():
    g = "{11111111-1111-1111-1111-111111111111}"
    for bad in (123456789012, "0123456789ab\n", "0123456789a", ["a" * 12], None):
        s = SC.clean({"board": [{"id": bad, "name": "x"}], "own": [{"id": bad, "name": "x"}]})
        assert s["board"] == [] and s["own"] == [], repr(bad)
    assert SC.clean({"out_dev": g + "\n", "mic_dev": g})["out_dev"] == "" and SC.clean({"mic_dev": g})["mic_dev"] == g
    assert "Device" not in SC.config_text(SC.clean({"on": True}), [g + "\n"], [], "")
    assert len(SC.clean({"board": [{"id": "0123456789ab", "name": "x"}]})["board"]) == 1


def test_tile_shows_a_new_key_and_name_at_once():
    if not has_qt():
        skip("PyQt6 is not installed")
    r = _run("""
import json, optimax_path
from PyQt6.QtWidgets import QApplication
app = QApplication([])
import pages_sound as PS
class Main:
    hw, pages = {}, {}
    def __getattr__(self, n): return lambda *a, **k: None
pg = PS.SoundPage(Main())
cid = "a" * 12
pg.s["board"] = [dict(id=cid, name="old", gain=1.0, sec=1, key=None)]
pg.rekey = lambda: None
pg.sync(); r = []
for act in (lambda: pg.set_key(cid, [0, 0x70]), lambda: pg._edit(cid, name="new")):
    pg._fill_board(); n, p = [], pg.pads[cid]
    p.update = lambda *a: n.append(1)
    act(); now = pg.pads[cid]
    r.append([bool(n) or now is not p, now.x["key"], now.accessibleName()])
print("RESULT " + json.dumps(r))
""")
    assert r == [[True, [0, 0x70], "old"], [True, [0, 0x70], "new"]], json.dumps(r)
