"""7.9 (аудит 2): майнінгова карта — розрядність шарів, античит після оновлення, зниклі бібліотеки, захист від падінь."""
import json
import os
import subprocess
import sys
import tempfile

import pytest

from _util import ROOT, SCRIPTS, tail

sys.path.insert(0, ROOT)
import engine as E  # noqa: E402
import features as F  # noqa: E402
import hardware as H  # noqa: E402
import mining as MG  # noqa: E402

# Виконується всередині fake_windows.py: журнал, реєстр і файли справжні для OptimaX, папки ігор — у тимчасовій теці
CODE = r'''
import hashlib, json, os, sys, tempfile, time, zipfile
sys.path.insert(0, os.path.join(os.environ["FAKE_OX_ROOT"], "tests"))
import engine as E, features as F, hardware as H, mining as MG
import gpuinfo as GI
from _pe import make_pe, write_pe
R, LOG = {}, []
log = LOG.append
hw = H._from_demo("mining")
F.CFG["games"] = []
root = tempfile.mkdtemp()
D9, D11, GL, N = ("d3d9.dll",), ("d3d11.dll", "dxgi.dll"), ("opengl32.dll",), ("kernel32.dll",)


def game(name, exes, files=()):
    d = os.path.join(root, name)
    for rel, dlls, x86 in exes:
        p = os.path.join(d, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        write_pe(p, *dlls, pe32=x86)
    for rel in files:
        put(d, rel, b"original " + rel.encode())
    G[name] = dict(name=name, store="steam", dir=d)
    return G[name]


def put(d, rel, data=b"x"):
    p = os.path.join(d, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(data)


def scan(name):
    g = {k: v for k, v in G[name].items() if k in ("name", "store", "dir")}
    MG._AC_SEEN.clear()
    g.update(exes=MG.scan_exes(g["dir"]), risk="", anticheat=MG.anticheat(g["dir"]))
    G[name] = MG.refine(g)
    return G[name]


def snap(name):
    out = {}
    for dp, _dn, fn in os.walk(G[name]["dir"]):
        for n in fn:
            with open(os.path.join(dp, n), "rb") as f:
                out[os.path.relpath(os.path.join(dp, n), G[name]["dir"]).replace("\\", "/")] = hashlib.sha256(
                    f.read()).hexdigest()[:12]
    return out


def dlls(name):
    return sorted(n for n in snap(name) if n.endswith(".dll"))


G = {}
for kind, ver in (("dxvk", "2.6.2"), ("mesa", "26.2.0")):
    files = {f"{a}/{n}": make_pe((kind + a + n,), pe32=a == "x86") for a in ("x64", "x86")
             for n in MG.LAYERS[kind]["files"]}
    z = os.path.join(root, kind + ".zip")
    with zipfile.ZipFile(z, "w") as f:
        f.writestr(kind + ".json", json.dumps({kind: ver, "files": {n: hashlib.sha256(b).hexdigest()
                                                                    for n, b in files.items()}}))
        for n, b in files.items():
            f.writestr(n, b)
    MG.install_zip(z, log, kind)

# 1. розрядність
game("Dual9", [("game.exe", D9, True), ("game_x64.exe", D9, False)])
game("Source", [("cstrike.exe", N, True), ("cstrike_win64.exe", N, False)], ["bin/shaderapidx9.dll", "bin/engine.dll"])
game("DualGL", [("g32.exe", GL, True), ("g64.exe", GL, False)])
game("Mixed11", [("a32.exe", D11, True), ("b64.exe", ("d3d12.dll", "dxgi.dll"), False)])
game("Launcher", [("GameLauncher.exe", N, False), ("game.exe", N, True)], ["bin/shaderapidx9.dll", "bin/engine.dll"])
game("LauncherDx", [("GameLauncher.exe", D9, False), ("game.exe", D9, True)])
game("Mixed", [("a32.exe", D9, True), ("b64.exe", D11, False)])
game("Two", [("x86/g.exe", D9, True), ("x64/g.exe", D9, False)])
R["arch"] = {}
for n in ("Dual9", "Source", "DualGL", "Mixed11", "Launcher", "LauncherDx", "Mixed", "Two"):
    g = scan(n)
    kind = "mesa" if n == "DualGL" else "dxvk"
    apis = MG.DX_APIS if n == "Mixed11" else None
    before = snap(n)
    pick = MG.autopick(g, log, hw)
    R["arch"][n] = dict(targets=sorted([os.path.relpath(d, g["dir"]).replace("\\", "/"), a]
                                       for d, a in MG.layer_targets(g, kind, apis)),
                        why="arch" in MG.compat(g, kind, apis), pick=[pick["mode"], pick["why"][0]],
                        rec=MG.recommend(g)["mode"], added=sorted(set(dlls(n)) - set(before)))
MG.revert(log)

# 1а. допоміжний exe іншої розрядності: шар стоїть і після наступних пошуків, а не то з'являється, то зникає
game("Tool", [("game.exe", D9, True), ("tool64.exe", N, False)])
game("Tool11", [("game.exe", D11, False), ("config.exe", N, True)], ["d3dx9_43.dll"])
R["tool"] = []
for _ in range(4):
    MG.autopick(scan("Tool"), log, hw)
    R["tool"].append(dlls("Tool"))
R["tool11"] = MG.layer_targets(scan("Tool11"), "dxvk", MG.DX_APIS)[0][1:]
MG.revert(log)
F.CFG["game_fps"] = {"a.exe": [{"avg": 60, "key": "c:\\old"}, {"avg": 61}]}
MG._move_profile("c:\\old", "c:\\new")
R["fps"] = F.CFG["game_fps"]["a.exe"]

# 2. античит з'явився після DXVK
R["ac"] = {}
for n in ("Auto", "User", "Running"):
    game(n, [("game.exe" if n != "Running" else "run.exe", D9, True)])
    g = scan(n)
    (MG.apply_mode if n == "User" else MG.autopick)(*((g, "auto", log, hw) if n == "User" else (g, log, hw)))
    MG.record_check(g, dict(verdict="mining"))
    had = dlls(n)
    put(g["dir"], "EasyAntiCheat/EasyAntiCheat_EOS_Setup.exe")
    g = scan(n)
    LOG.clear()
    pids = GI.pids_of
    GI.pids_of = lambda names: {7} if "run.exe" in names else set()
    r = MG.autopick(g, log, hw)
    GI.pids_of = pids
    R["ac"][n] = dict(had=had, left=dlls(n), mode=MG.current_mode(g), kept=bool(r.get("kept")),
                      running=bool(r.get("running")), warned=any(MG.tr("mg.why.anticheat") in x for x in LOG),
                      logged=any(MG.tr("mg.rec.anticheat") in x for x in LOG), risky=MG.ac_layered(g))
MG.revert(log)

# 4. бібліотеки зникли чи їх замінили
R["stale"] = {}
for how in ("gone", "gone_bak", "replaced", "reinstall", "conf"):
    n = "Stale " + how
    own = () if how in ("gone", "conf") else ("d3d9.dll", "dxvk.conf")
    game(n, [("old.exe", D9, True)], own)
    g = scan(n)
    base = snap(n)
    MG.autopick(g, log, hw)
    laid, d = snap(n), g["dir"]
    if how == "replaced":
        put(d, "d3d9.dll", b"new version from Steam")
    elif how == "reinstall":
        for f in os.listdir(d):
            if f != "old.exe":
                os.remove(os.path.join(d, f))
        put(d, "d3d9.dll", b"original d3d9.dll")
        put(d, "dxvk.conf", b"original dxvk.conf")
    elif how == "conf":
        os.remove(os.path.join(d, "dxvk.conf"))
    else:
        os.remove(os.path.join(d, "d3d9.dll"))
    now = snap(n)
    seen = [MG.layer_on(g, "dxvk"), MG.game_status(g)["dxvk"], MG.mode_name(g) == "DXVK"]
    MG.autopick(g, log, hw)
    silent = snap(n) == now  # фоновий підбір нічого не повертає
    MG.autopick(g, log, hw, repair=True) if how != "conf" else MG.apply_mode(g, "auto", log, hw)
    again = snap(n)
    MG.apply_mode(g, "original", log, hw)
    want = dict(base, **({"d3d9.dll": hashlib.sha256(b"new version from Steam").hexdigest()[:12]}
                         if how == "replaced" else {}))
    R["stale"][how] = dict(seen=seen, silent=silent, back=[again.get(f) == laid.get(f) for f in ("d3d9.dll", "dxvk.conf")],
                           end=snap(n) == want)

# 5. збій без шляху: дві гри з тим самим game.exe
A, B, C = (game(n, [("game.exe", D9, True)]) and scan(n) for n in ("Twin A", "Twin B", "Twin C"))
two = [A, B, C]
F.CFG.merge("mining", {"guard_seen": 10, "guard": True})


def crash(**kw):
    F.CFG.merge("mining", {"guard_seen": 10})
    return [a["game"] for a in MG.guard_scan(log, hw, incidents=kw.get("pc", ()), crashes=kw.get("app", ()),
                                             games=two)["acted"]]


def use(*gs):
    for g in two:
        MG.reset_game(g, log)
    for g in gs:
        MG.apply_mode(g, "auto", log, hw)
        MG.set_profile(g, applied=1)


T = int(time.time())
pc = dict(ts=T, game_exe="game.exe", category="gpu")
use(A, B)
R["guard"] = dict(two=crash(pc=[pc]))
use(B)
R["guard"]["one"] = crash(pc=[pc])
use(A, B)
R["guard"]["path"] = crash(pc=[dict(pc, game_exe=B["exes"][0]["path"])])
use(A, B)
R["guard"]["after_path"] = crash(app=[dict(ts=T - 5, app="game.exe", path=A["exes"][0]["path"])], pc=[pc])
for g in two:
    MG.reset_game(g, log)

# побайтовий відкат: усі ігри, усі режими; між режимами шар ще й псують
for g in G.values():
    put(g["dir"], "d3d9.dll", b"game's own")
bad, base = [], {}
for n in G:
    scan(n)
    base[n] = snap(n)
for mode in MG.MODES:
    for n, g in G.items():
        MG.set_profile(g, checks=[], crashed=[])
        MG.apply_mode(g, mode, log, hw)
        lost = next((f for f in MG.DXVK_FILES + MG.MESA_FILES for k in MG.LAYERS for d in MG.layer_folders_on(g, k)
                     if f != "d3d9.dll" and os.path.exists(os.path.join(d, f))), None)
        if lost:
            for k in MG.LAYERS:
                for d in MG.layer_folders_on(g, k):
                    if os.path.exists(os.path.join(d, lost)):
                        os.remove(os.path.join(d, lost))
        MG.apply_mode(g, mode, log, hw)
MG.apply_mode(G["Mixed"], "dxvk", log, hw)
MG.revert(log)
R["left"] = [n for n in G if snap(n) != base[n]] + [i for i in E.JOURNAL.newest_first() if not i.startswith("gpu:")]
print("RESULT " + json.dumps(R))
'''
_CACHE = {}


def fake() -> dict:
    if "r" not in _CACHE:
        with tempfile.TemporaryDirectory(prefix="oxfix2_") as out:
            target = os.path.join(out, "target.py")
            with open(target, "w", encoding="utf-8") as f:
                f.write(CODE)
            env = dict(os.environ, FAKE_HW="gaming", FAKE_TARGET=target, FAKE_OX_ROOT=ROOT, PYTHONIOENCODING="utf-8",
                       PYTHONUTF8="1")
            p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "fake_windows.py"), "--out", out], cwd=ROOT,
                               env=env, capture_output=True, timeout=300)
        text = (p.stdout + p.stderr).decode("utf-8", "replace")
        line = next((x for x in text.splitlines() if x.startswith("RESULT ")), None)
        assert p.returncode == 0 and line, tail(text)
        _CACHE["r"] = json.loads(line[7:])
    return _CACHE["r"]


def test_no_layer_where_both_architectures_share_a_folder():
    r = fake()["arch"]
    for n in ("Dual9", "Source", "DualGL", "Mixed11", "LauncherDx"):
        assert r[n]["targets"] == [] and r[n]["why"] and r[n]["added"] == [], (n, r[n])
    for n in ("Dual9", "Source", "DualGL"):
        assert r[n]["pick"] == ["native", "blocked"] and r[n]["rec"] == "native", (n, r[n])
    for n in ("Launcher", "Mixed"):
        assert r[n]["targets"] == [[".", "x86"]] and r[n]["added"] == ["d3d8.dll", "d3d9.dll"], (n, r[n])
    assert r["Two"]["targets"] == [["x64", "x64"], ["x86", "x86"]] and len(r["Two"]["added"]) == 4


def test_helper_of_other_bitness_does_not_flip_the_layer():
    r = fake()
    assert r["tool"] == [["d3d8.dll", "d3d9.dll"]] * 4, r["tool"]
    assert r["tool11"] == ["x64"]
    assert [x.get("key") for x in r["fps"]] == ["c:\\new", None]


def test_anticheat_that_came_with_an_update():
    r = fake()["ac"]
    assert all(r[n]["had"] == ["d3d8.dll", "d3d9.dll"] for n in r)
    assert r["Auto"]["left"] == [] and r["Auto"]["mode"] == "native" and r["Auto"]["logged"]
    assert r["User"]["kept"] and r["User"]["left"] == r["User"]["had"] and r["User"]["warned"] and r["User"]["risky"]
    assert r["Running"]["running"] and r["Running"]["left"] == r["Running"]["had"] and r["Running"]["warned"]


@pytest.mark.parametrize("how", ["gone", "gone_bak", "replaced", "reinstall", "conf"])
def test_missing_or_replaced_layer_is_seen_and_put_back(how):
    r = fake()["stale"][how]
    assert r["seen"] == [how == "conf"] * 3, r
    assert r["silent"], "the background must not fight an antivirus every 15 minutes"
    assert r["back"] == [True, True] and r["end"], r


def test_crash_guard_never_guesses_between_games_with_one_exe_name():
    assert fake()["guard"] == dict(two=[], one=["Twin B"], path=["Twin B"], after_path=["Twin A"])


def test_every_mode_of_every_game_reverts_to_the_same_bytes():
    assert fake()["left"] == []


@pytest.mark.parametrize("name, is_dir, ac", [
    ("GameGuard.des", False, "gameguard"), ("EHSvc.dll", False, "hackshield"), ("HShield", True, "hackshield"),
    ("HSInst.dll", False, "hackshield"), ("BlackCipher", True, "nexon"), ("BlackCipher64.aes", False, "nexon"),
    ("BlackCall.aes", False, "nexon"), ("equ8_conf.json", False, "equ8"), ("EQU8", True, "equ8")])
def test_more_anticheats_by_file_name_in_both_scanners(tmp_path, name, is_dir, ac):
    import anticheat as AC
    assert AC.from_names([(name, is_dir)]) == {ac}
    assert MG._ac_name(name, is_dir)
    (tmp_path / "bin").mkdir()
    p = tmp_path / "bin" / name
    p.mkdir() if is_dir else p.write_bytes(b"x")
    assert MG.anticheat(str(tmp_path))


def test_ordinary_names_are_not_an_anticheat():
    import anticheat as AC
    for n in ("equalizer.dll", "shield.dll", "cipher.dll", "blackcat.exe", "engine.dll"):
        assert not AC.from_names([(n, False), (n, True)]) and not MG._ac_name(n), n


def test_network_and_device_paths_are_never_touched(monkeypatch):
    bad = ["\\\\srv\\share\\g.exe", "//srv/share/g.exe", "/\\srv\\g.exe", "\\\\?\\UNC\\srv\\g.exe", "\\\\.\\pipe\\g.exe",
           "\\??\\UNC\\srv\\g.exe", "\\/srv/g.exe"]
    seen = []
    monkeypatch.setattr(MG.os.path, "isfile", lambda p: seen.append(p) or True)
    monkeypatch.setitem(F.CFG.data, "games", [{"path": p} for p in bad] + [{"path": "C:\\G\\g.exe"}])
    monkeypatch.setitem(F.CFG.data, "mining", {"auto_exes": {p: p for p in bad + ["D:\\G\\h.exe"]}})
    assert [g["exes"] for g in MG.my_games()] == [["C:\\G\\g.exe"]]
    assert [g["exes"] for g in MG.seen_games()] == [["D:\\G\\h.exe"]]
    assert seen == ["C:\\G\\g.exe", "D:\\G\\h.exe"]


@pytest.mark.parametrize("cpu, card", [
    ("AMD Ryzen 5 5600 6-Core Processor", True), ("AMD RYZEN AI MAX+ 395 w/ Radeon 8060S", True),
    ("AMD Ryzen Threadripper 3970X 32-Core Processor", True), ("AMD FX(tm)-8350 Eight-Core Processor", False),
    ("AMD Phenom(tm) II X4 965 Processor", False), ("AMD A10-7850K Radeon R7", False),
    ("AMD Athlon 3000G with Radeon Vega Graphics", False), ("Intel(R) Core(TM) i5-3570K CPU @ 3.40GHz", False)])
def test_ryzen_power_card_is_only_for_ryzen(cpu, card):
    hw = H._from_demo("ryzen")
    hw = H._finish(dict(hw, cpu=cpu))
    assert any(c["id"] == "ryzen" for c in H.build_check(hw)) is card


def test_demo_layers_count_as_present(monkeypatch):
    monkeypatch.setattr(E, "DRY_RUN", True)
    monkeypatch.setitem(E.JOURNAL.data["applied"], MG.layer_id("dxvk", "C:\\g"),
                        {"undo": [{"t": "file", "p": "C:\\g\\d3d9.dll", "sha": "0" * 64, "bak": None}]})
    assert MG.layer_live("dxvk", "C:\\g") and not MG.layer_live("mesa", "C:\\g")


ROW = r'''
import os, sys
sys.path.insert(0, os.path.join(os.environ["FAKE_OX_ROOT"], "tests", "scripts"))
import _boot
sys.argv = _boot.argv("--lang=en")
from PyQt6.QtWidgets import QApplication
app = QApplication([])
import mining as MG, pages_mining as PM
from i18n import tr
from types import SimpleNamespace
g = next(x for x in MG.demo_games() if x["name"].startswith("Grand"))
said = []
for risky in (False, True):
    MG.ac_layered = lambda _g, r=risky: r
    said.append(tr("mg.why.anticheat") in PM.MiningGameRow(g, SimpleNamespace(gpu="P106-100")).status.text())
print("RESULT", said)
'''


def test_the_game_row_warns_about_a_layer_next_to_an_anticheat():
    env = dict(os.environ, FAKE_OX_ROOT=ROOT, QT_QPA_PLATFORM="offscreen", PYTHONIOENCODING="utf-8", PYTHONUTF8="1",
               OPTIMAX_DEMO="mining")
    p = subprocess.run([sys.executable, "-c", ROW], cwd=ROOT, env=env, capture_output=True, timeout=100)
    text = (p.stdout + p.stderr).decode("utf-8", "replace")
    assert "RESULT [False, True]" in text, tail(text)
