"""7.9: знахідки рев'ю — кожна з тестом, який падав до виправлення."""
import json
import subprocess
import sys

from _util import ROOT, env_for, tail

PRE = """import json, os, sys, tempfile, optimax_path, engine as E, features as F
log = lambda *_: None
"""


def run_py(code):
    p = subprocess.run([sys.executable, "-c", PRE + code], cwd=ROOT, env=env_for(LANG="uk"), capture_output=True, timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    assert p.returncode == 0, tail(out)
    return json.loads(p.stdout.decode("utf-8").strip().splitlines()[-1])


def test_steam_vac_flag():
    r = run_py(r'''
import struct, mining as MG
root = tempfile.mkdtemp(); os.makedirs(root + "/appcache"); MG.steam_root = lambda: root
def app(i, body): return struct.pack("<II", i, len(body)) + body
def write(ver, a, b, tail=b"", names=b""):
    d = app(111, a) + app(222, b) + struct.pack("<I", 0)
    head = struct.pack("<II", 0x07564400 | ver, 1)
    if ver == 0x29: head += struct.pack("<q", 16 + len(d))
    open(root + "/appcache/appinfo.vdf", "wb").write(head + d + names)
out = {}
hit = b"x" * 60 + b"\2category_8\0\1\0\0\0"
write(0x28, hit, b"x" * 60 + b"\2category_1\0\1\0\0\0")
out["v28"] = sorted(MG.steam_vac({"111", "222"}))
names = [b"appinfo", b"category_1", b"category_8"]
tab = struct.pack("<I", 3) + b"\0".join(names) + b"\0"
write(0x29, b"y" * 60 + b"\2\2\0\0\0\1\0\0\0", b"y" * 60 + b"\2\1\0\0\0\1\0\0\0", names=tab)
out["v29"] = sorted(MG.steam_vac({"111", "222"}))
open(root + "/appcache/appinfo.vdf", "wb").write(b"\x29DV\x07junk")
out["junk"] = sorted(MG.steam_vac({"111", "222"}))
print(json.dumps(out))
''')
    assert r == {"v28": ["111"], "v29": ["111"], "junk": []}


def test_online_game_never_gets_a_library_by_itself():
    r = run_py(r'''
import mining as MG, gamedb as DB
MG.ac_found = lambda g: False
d = tempfile.mkdtemp()
def game(app, vac=False):
    return dict(name="G", store="steam", dir=d, appid=app, risk="", anticheat="", vac=vac,
                exes=[dict(path=d + "/g%s.exe" % app, api="dx9", arch="x86")])
out = {}
for key, g in (("cod", game("10190")), ("flag", game("999001", True)), ("solo", game("999002"))):
    a = [m for m, _w in MG.candidates(g)]
    DB.rate(g, "native", "bad")
    out[key] = [a, MG.pick(g)["mode"], MG.recommend(g)["mode"]]
print(json.dumps(out))
''')
    assert r["cod"] == [["native"], "native", "native"] and r["flag"] == r["cod"]
    assert r["solo"][0][0] == "auto"


def test_game_mode_remembers_what_it_failed_to_restore():
    r = run_py(r'''
import features as F
BAL, ULT = "381b4222-f694-41f0-9685-ff5bb260df2e", "e9a42b02-d5df-448d-aa00-03f14749eb61"
cur, deny = [BAL], [False]
def run(c, *a, **k):
    c = " ".join(c) if isinstance(c, list) else c
    if "-setactive" in c:
        if deny[0]: return 1, "timeout"
        cur[0] = c.split()[-1]
    return 0, ""
E.run = run; E.active_scheme = lambda: cur[0]; E.ensure_ultimate = lambda *a, **k: (ULT, False); E.HIGH_PERF = ULT
def bad(*a): raise RuntimeError("no")
E._undo_powercfg = bad
b, out = F.BOOSTER, {}
st = {"ts": 1, "services": []}
b._take_plan(st, log); F.CFG["booster_state"] = st
out["on"] = cur[0] == ULT
deny[0] = True; out["stop"] = b.stop(log); out["still"] = cur[0] == ULT; out["left"] = bool(F.CFG["booster_left"])
b.retry_left(log); out["tries"] = F.CFG["booster_left"]["tries"]
deny[0] = False; b.retry_left(log); out["back"] = [cur[0] == BAL, F.CFG["booster_left"]]
deny[0] = True; st = {"ts": 1, "services": []}; b._take_plan(st, log)  # Windows відмовила ще на старті
out["refused"] = [st["plan"], F.boost_summary(st)["power"]]
print(json.dumps(out))
''')
    assert r["on"] and r["stop"] == {"ok": False, "partial": 1} and r["still"] and r["left"] and r["tries"] == 1
    assert r["back"] == [True, None] and r["refused"] == [None, False]


def test_voice_and_own_sound_are_never_slowed():
    r = run_py(r'''
import bgrules as BR, monitor as M, procmon as PM
n = ["optimax-sound.exe", "discordptb.exe", "discordcanary.exe", "voicemeeter8.exe", "voicemeeter_x64.exe", "krisp.exe"]
print(json.dumps([[x for x in n if BR.bg_ok(x, set())], "optimax-sound.exe" in M.PROTECTED, BR.bg_ok("updater.exe", set())]))
''')
    assert r == [[], True, True]


def test_shared_string_disappears_in_any_order():
    r = run_py(r'''
E.DRY_RUN = False
P, N = r"HKCU\Software\X", "S"
reg = {}
E.reg_get = lambda p, n="": reg.get((p, n)); E.reg_set = lambda p, n, v, t: reg.__setitem__((p, n), (1, v))
E.reg_del_value = lambda p, n: reg.pop((p, n), None)
import itertools
out = []
for order in itertools.permutations(range(3)):
    reg.clear(); E.JOURNAL.data["applied"].clear()
    for i in range(3):
        cur = reg.get((P, N))
        rec = dict(t="reg", p=P, n=N, kv="K%d" % i, kvold=None, old=[1, cur[1]] if cur else None)
        E.reg_set(P, N, E.kv_set(cur[1] if cur else "", "K%d" % i, "1"), "sz"); E.JOURNAL.put("t%d" % i, [rec])
    for i in order: E.undo_one("t%d" % i, log)
    out.append([list(v) for v in reg.values()])
print(json.dumps(out))
''')
    assert r == [[]] * 6, r


def test_old_report_results_are_dropped():
    r = run_py(r'''
import hwreport as HR
bad = dict(status="warn", findings=[["warn", "da.f.bsods"]])
rep = HR.build({}, None, {"windiag": bad, "repair_sfc": bad, "disk": dict(status="ok", findings=[])})
print(json.dumps([sorted(rep["results"]), rep["status"], rep["recommendations"]]))
''')
    assert r[0] == ["disk"] and r[1] != "warn" and r[2] == []
