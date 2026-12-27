"""7.8: P106-100 — повноекранна гра поза бібліотекою знову впиралася в 60 FPS (вікно-піксель ставилось лише над
відомими іграми), а ігри поза Steam / Epic / GOG / Ubisoft OptimaX не знаходила. Тепер: «Програми та засоби», папки на
дисках, ігри, побачені на весь екран, і вікно-піксель над будь-якою програмою на весь екран, яку малює майнінгова карта
(крім браузерів, плеєрів і лаунчерів)."""
import json
import os
import subprocess
import sys
import tempfile

from _util import ROOT, env_for, tail

CODE = r"""
import json, os, sys
import optimax_path
import features as F, mining as MG, overlay as OV
root = sys.argv[1]
HW = {"mining_gpu": "P106-100"}
FG = dict(exe="mygame.exe", full=True, monitor=(0, 0, 1920, 1080), path=os.path.join(root, "Games", "Unity", "x.exe"))
R = {}
R["auto"] = MG.flip_target(FG, set(), HW, "NVIDIA P106-100", never=OV.NEVER)
R["auto_igpu"] = MG.flip_target(FG, set(), HW, "Intel(R) HD Graphics 4000", never=OV.NEVER)
R["auto_unknown_render"] = MG.flip_target(FG, set(), HW, "", never=OV.NEVER)
R["browser"] = MG.flip_target(dict(FG, exe="chrome.exe"), set(), HW, "NVIDIA P106-100", never=OV.NEVER)
R["no_auto"] = MG.flip_target(FG, set(), HW, "NVIDIA P106-100")
R["windowed"] = MG.flip_target(dict(FG, full=False), set(), HW, "NVIDIA P106-100", never=OV.NEVER)
games = MG.folder_games([root])
R["folder"] = sorted(g["name"] for g in games)
R["looks"] = {n: MG.looks_like_game(os.path.join(root, *n.split("/"))) for n in
              ("Games/Unity", "Games/Unreal", "Games/Paks", "Tools/Obs", "Standoff 2", "Chat")}
R["root"] = MG._game_root(os.path.join(root, "Games", "Unreal", "Game", "Binaries", "Win64"))
exe = os.path.join(root, "Standoff 2", "Standoff2.exe")
R["new"] = MG.remember_seen(exe)
R["again"] = MG.remember_seen(exe)
R["seen"] = [g["exes"] for g in MG.seen_games()]
R["known"] = "standoff2.exe" in OV.known_games()
R["scan_due"] = (F.CFG["mining"] or {}).get("last_scan") == 0
# 7.9 (аудит): «Мої ігри» з exe у підпапці → folder_games/uninstall дають корінь гри, що містить той exe → це дубль
deep = os.path.join(root, "Games", "Unreal", "Game", "Binaries", "Win64", "Game-Win64-Shipping.exe")
os.makedirs(os.path.dirname(deep), exist_ok=True)
open(deep, "wb").close()
F.CFG["games"] = [dict(path=deep)]
R["mygame_dir"] = os.path.relpath(MG.my_games()[0]["dir"], root).replace(os.sep, "/")
R["root_holds_exe"] = MG._holds_exe(os.path.join(root, "Games", "Unreal").lower(), {deep.lower()})
R["sibling_safe"] = MG._holds_exe(os.path.join(root, "Standoff 2").lower(), {deep.lower()})
print("RESULT " + json.dumps(R))
"""


def _touch(*parts):
    p = os.path.join(*parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").close()


def _tree(root):
    _touch(root, "Games", "Unity", "x.exe")
    _touch(root, "Games", "Unity", "UnityPlayer.dll")
    _touch(root, "Games", "Unreal", "Game.exe")
    os.makedirs(os.path.join(root, "Games", "Unreal", "Engine"))
    os.makedirs(os.path.join(root, "Games", "Unreal", "Game", "Binaries", "Win64"))
    _touch(root, "Games", "Paks", "run.exe")
    _touch(root, "Games", "Paks", "data", "pak0.pak")
    _touch(root, "Tools", "Obs", "obs64.exe")
    _touch(root, "Tools", "Obs", "d3dcompiler_47.dll")
    _touch(root, "Standoff 2", "Standoff2.exe")
    _touch(root, "Standoff 2", "GameAssembly.dll")
    _touch(root, "Windows", "System32", "steam_api.dll")  # системні папки на корені не скануємо
    # 7.8 (аудит): Chromium / Electron — resources.pak не робить їх грою
    _touch(root, "Chat", "chat.exe")
    _touch(root, "Chat", "resources.pak")
    _touch(root, "Chat", "chrome_100_percent.pak")
    _touch(root, "Chat", "resources", "app.asar")


def test_auto_detected_games_and_60fps_unlock():
    root = tempfile.mkdtemp(prefix="oxg_")
    _tree(root)
    p = subprocess.run([sys.executable, "-c", CODE, root], cwd=ROOT, env=env_for("mining"), capture_output=True,
                       timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    r = json.loads(line[7:])
    full = [0, 0, 1920, 1080]
    # невідома гра на весь монітор, яку малює P106, — вікно-піксель; вбудована, невідома карта, браузер, без
    # автовиявлення (як у 7.7) і у вікні — ні
    assert r["auto"] == full
    assert r["auto_igpu"] is None and r["auto_unknown_render"] is None and r["browser"] is None
    assert r["no_auto"] is None and r["windowed"] is None
    # папки: ігри в «Games» і на корені за ознаками рушія; OBS (лише d3dcompiler) і «Windows» — не ігри
    assert r["folder"] == ["Paks", "Standoff 2", "Unity", "Unreal"], r["folder"]
    assert r["looks"] == {"Games/Unity": True, "Games/Unreal": True, "Games/Paks": True, "Tools/Obs": False,
                          "Standoff 2": True, "Chat": False}
    # exe з глибини Unreal — античит і ризик з кореня гри
    assert r["root"] == os.path.join(root, "Games", "Unreal")
    # побачена гра запам'ятовується один раз, потрапляє в джерело пошуку, у відомі ігри й запускає пошук ігор
    assert r["new"] is True and r["again"] is False and r["known"] and r["scan_due"]
    assert r["seen"] == [[os.path.join(root, "Standoff 2", "Standoff2.exe")]]
    # «Моя гра» лишає сиру теку exe; корінь гри (що дасть folder_games) містить той exe → discover() відсіє дубль,
    # а сусідня гра (не містить exe) лишається — без хибного злиття
    assert r["mygame_dir"] == "Games/Unreal/Game/Binaries/Win64", r["mygame_dir"]
    assert r["root_holds_exe"] is True and r["sibling_safe"] is False


def test_discover_uses_new_sources_and_flip_tick_learns():
    src = open(os.path.join(ROOT, "src", "gpu", "mining.py"), encoding="utf-8").read()
    assert "uninstall_games, folder_games, my_games,\n                seen_games):" in src
    opt = open(os.path.join(ROOT, "optimizer.py"), encoding="utf-8").read()
    # аудит 7.8: невідома програма — лише після того, як _flip_learn визнав її грою за папкою (тоді вона в
    # _known_games); never=OV.NEVER у flip_target більше не передається
    assert "never=OV.NEVER" not in opt and "self._flip_learn(fg, exe" in opt and "self._flip_note(fg" in opt
    assert "AC.for_exe(" in opt and '"_tries"' in opt


CODE_LEARN = r"""
import json, os, sys, types
sys.argv = ["x", "--lang=uk", "--dry-run"]
import optimax_path
import optimizer as O
import features as F
root = sys.argv[-1] if False else os.environ["FAKE_OXG_ROOT"]
ran = []
def run_quick(title, job, silent=False, on_done=None):  # як у вікні, але одразу: робота — у «фоні», підсумок — потім
    ran.append(title)
    on_done(job(print, None))
stub = types.SimpleNamespace(_known_games=set(), run_quick=run_quick)
exe = os.path.join(root, "Standoff 2", "Standoff2.exe")
O.Main._flip_learn(stub, dict(path=exe), "standoff2.exe", "Intel(R) HD Graphics 4000")
O.Main._flip_learn(stub, dict(path=os.path.join(root, "Tools", "Obs", "obs64.exe")), "obs64.exe", "NVIDIA")
O.Main._flip_learn(stub, dict(path=exe.replace("Standoff2", "Other")), "other.exe", "")
# 7.8 (огляд): чи йде гра — пошук ігор тоді чекає
procs = lambda: [(1, "explorer.exe"), (2, "Standoff2.exe")]
idle = lambda: [(1, "explorer.exe")]
gn = types.SimpleNamespace(_known_games=set(stub._known_games), _known_ts=1e18, _flipper=None)
busy, free = O.Main._game_now(gn, procs), O.Main._game_now(gn, idle)
print("RESULT " + json.dumps(dict(known=sorted(stub._known_games),
                                  auto=sorted(os.path.basename(v).lower()
                                              for v in ((F.CFG["mining"] or {}).get("auto_exes") or {}).values()),
                                  bg=len(ran), busy=busy, free=free)))
"""


def test_flip_learn_remembers_only_game_folders():
    """Вбудована графіка малює гру з папки гри — запам'ятати (тоді її призначать на майнінгову карту); OBS — ні;
    невідома карта — ні."""
    root = tempfile.mkdtemp(prefix="oxg_")
    _tree(root)
    p = subprocess.run([sys.executable, "-c", CODE_LEARN], cwd=ROOT, env=env_for("mining", FAKE_OXG_ROOT=root),
                       capture_output=True, timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    # папка читається у фоні (run_quick), лише для програм, які малює відеокарта
    assert json.loads(line[7:]) == {"known": ["standoff2.exe"], "auto": ["standoff2.exe"], "bg": 2, "busy": True,
                                    "free": False}


CODE_NEW = r"""
import json
import optimax_path
import features as F, mining as MG
g = lambda d: dict(name=d, dir="C:\\Games\\" + d, exes=[])
F.CFG["mining"] = dict(F.CFG["mining"] or {}, seen=["c:\\games\\old"])   # пошук 7.7: seen є, seen_v немає
r1 = MG.new_games([g("Old"), g("FromDrive1"), g("FromDrive2")])  # перший пошук з новими джерелами — тихо
r2 = MG.new_games([g("Old"), g("FromDrive1"), g("FromDrive2"), g("Fresh")])
print("RESULT " + json.dumps([[x["name"] for x in r1], [x["name"] for x in r2]]))
"""


def test_first_scan_with_new_sources_is_silent():
    """7.8 (огляд): після оновлення ігри, знайдені новими джерелами, не приходять одним довгим сповіщенням."""
    p = subprocess.run([sys.executable, "-c", CODE_NEW], cwd=ROOT, env=env_for("mining"), capture_output=True,
                       timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    assert json.loads(line[7:]) == [[], ["Fresh"]]


def test_scans_wait_for_the_game():
    opt = open(os.path.join(ROOT, "optimizer.py"), encoding="utf-8").read()
    assert opt.count("and not self._game_now(procs)") == 2
    assert 'self.run_quick("games", job, silent=True, on_done=done)' in opt
