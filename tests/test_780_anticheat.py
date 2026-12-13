"""7.8: античит гри й обережний режим (anticheat.py): визначення за іменами в папці гри (обхід ушир із межами, без
розкриття посилань), за службами, що запустилися разом із грою, і за списком відомих ігор; суворі античити; профіль
гри й режим гри на фальшивій Windows не чіпають процес гри із суворим античитом."""
import json
import os
import subprocess
import sys
import tempfile

from _util import IS_WIN, ROOT, SCRIPTS, env_for, has_qt, skip, tail

import anticheat as AC  # noqa: E402


def fake_fs(tree: dict):
    """{шлях: [(ім'я, це папка, це посилання)]} -> listdir для AC.scan / AC.detect."""
    low = {k.lower(): v for k, v in tree.items()}
    return lambda p: low.get(p.lower(), [])


def game(folder, exe, sub=""):
    main = folder + ("\\" + sub if sub else "") + "\\" + exe
    return dict(key=folder.lower(), name="G", dir=folder, exes=[exe.lower()], main=main)


# ───────────────────────── (а) імена файлів і папок ─────────────────────────
def test_eac_battleye_ace_by_names():
    root = r"D:\Games\Shooter"
    eac = fake_fs({root: [("EasyAntiCheat", True, False), ("Shooter.exe", False, False)],
                   root + r"\EasyAntiCheat": [("EasyAntiCheat_EOS_Setup.exe", False, False)]})
    r = AC.detect(game(root, "Shooter.exe"), eac)
    assert r["ids"] == ["eac"] and r["how"] == "files" and r["kernel"] is True, r
    be = fake_fs({root: [("bin", True, False)], root + r"\bin": [("BEService_x64.exe", False, False)]})
    assert AC.detect(game(root, "Shooter.exe", "bin"), be)["ids"] == ["battleye"]
    ace = fake_fs({root: [("Win64", True, False)], root + r"\Win64": [("ACE-BASE.sys", False, False)]})
    r = AC.detect(game(root, "Shooter.exe"), ace)
    assert r["ids"] == ["ace"] and AC.describe(r)["strict"] is True, r
    # обидва: суворий — головний
    both = fake_fs({root: [("BattlEye", True, False), ("AntiCheatExpert", True, False)]})
    assert AC.detect(game(root, "Shooter.exe"), both)["ids"] == ["ace", "battleye"]
    # інші правила імен
    names = [("mhyprot3.sys", False), ("HoYoKProtect.sys", False), ("GameGuard", True), ("xhunter1.sys", False),
             ("randgrid.sys", False), ("EAAntiCheat.GameServiceLauncher.exe", False), ("NeacSafe64.sys", False),
             ("PnkBstrA.exe", False), ("Denuvo Anti-Cheat", True)]
    assert AC.from_names(names) == {"hoyo", "gameguard", "xigncode", "ricochet", "javelin", "netease",
                                    "punkbuster", "denuvo"}
    # схожі, але чужі імена — не ознака (файл «battleye» замість папки, ace-без .sys)
    assert AC.from_names([("battleye", False), ("ace-of-spades.txt", False), ("EasyAntiCheat", False)]) == set()


def test_vanguard_by_riot_games_path_without_disk():
    valo = dict(key="t780:valo", name="VALORANT", dir=r"C:\Riot Games\VALORANT\live",
                main=r"C:\Riot Games\VALORANT\live\VALORANT.exe", exes=["valorant.exe"])
    d = AC.info(valo)
    assert d["id"] == "vanguard" and d["strict"] and d["kernel"] is True and d["how"] == "path", d
    lol = dict(key="t780:lol", dir=r"D:\Riot Games\League of Legends", exes=["league of legends.exe"])
    assert AC.info(lol)["id"] == "vanguard"
    client = dict(key="t780:rc", dir=r"C:\Riot Games\Riot Client", exes=["riotclientservices.exe"])
    assert AC.info(client) == {}, "Riot Client itself is not a Vanguard game"
    # відомі ігри: CoD — RICOCHET; Apex — EAC (не суворий); «можливо рівня ядра», де не підтверджено
    cod = AC.info(dict(key="t780:cod", dir=r"E:\Call of Duty", exes=["cod.exe"]))
    assert cod["id"] == "ricochet" and cod["strict"] and cod["how"] == "known"
    apex = AC.info(dict(key="t780:apex", dir=r"E:\SteamLibrary\steamapps\common\Apex Legends", exes=["r5apex.exe"]))
    assert apex["id"] == "eac" and not apex["strict"]
    halo = AC.info(dict(key="t780:halo", dir=r"E:\Halo Infinite", exes=["haloinfinite.exe"]))
    assert halo["kernel"] is None, "not confirmed kernel-level -> «possibly»"
    assert AC.CHECKED and AC.tooltip(halo)


# ───────────────────────── посилання й межі обходу ─────────────────────────
def test_links_and_junctions_are_never_followed():
    root = r"D:\Games\Linked"
    fs = fake_fs({root: [("EasyAntiCheat", True, True), ("data", True, True), ("BEService.exe", False, True)],
                  root + r"\EasyAntiCheat": [("EasyAntiCheat.sys", False, False)],
                  root + r"\data": [("ACE-GAME.sys", False, False)]})
    seen = []

    def spy(p):
        seen.append(p.lower())
        return fs(p)
    r = AC.scan(root, spy)
    assert r["ids"] == set() and seen == [root.lower()], (r, seen)


def test_real_symlink_is_not_followed():
    if IS_WIN:
        skip("symlinks need extra rights on Windows")
    base = tempfile.mkdtemp(prefix="oxac_")
    other = os.path.join(base, "other")
    os.makedirs(os.path.join(other, "EasyAntiCheat"))
    g = os.path.join(base, "games", "MyGame")
    os.makedirs(os.path.join(g, "bin"))
    open(os.path.join(g, "bin", "game.exe"), "w").close()
    os.symlink(other, os.path.join(g, "link"))
    os.symlink(other, os.path.join(base, "games", "Rooted"))
    assert AC.scan(g, AC._listdir)["ids"] == set()
    assert AC.detect(dict(key="k", dir=g, main=os.path.join(g, "bin", "game.exe"), exes=["game.exe"]))["ids"] == []
    assert AC.detect(dict(key="k2", dir=os.path.join(base, "games", "Rooted"), exes=["x.exe"]))["ids"] == [], \
        "a game root that is itself a link is not scanned"
    os.makedirs(os.path.join(g, "EasyAntiCheat"))
    assert AC.scan(g, AC._listdir)["ids"] == {"eac"}


def test_scan_limits_depth_dirs_and_resource_folders():
    root = r"D:\G"
    tree, p = {}, root
    for i in range(7):  # D:\G\d1\d2…\d7; EasyAntiCheat у d5 (рівень 5) і d6 (рівень 6)
        tree[p] = [(f"d{i + 1}", True, False)]
        p += f"\\d{i + 1}"
    tree[root + r"\d1\d2\d3\d4\d5"].append(("BattlEye", True, False))
    tree[root + r"\d1\d2\d3\d4\d5\d6"].append(("EasyAntiCheat", True, False))
    r = AC.scan(root, fake_fs(tree))
    assert r["ids"] == {"battleye"} and r["cut"], r
    wide = {root: [(f"m{i}", True, False) for i in range(300)] + [("Content", True, False)],
            root + r"\Content": [("EasyAntiCheat", True, False)],
            root + r"\m299": [("BattlEye", True, False)]}
    seen = []

    def spy(p):
        seen.append(p.lower())
        return fake_fs(wide)(p)
    r = AC.scan(root, spy)
    assert r["dirs"] == AC.MAX_DIRS and r["cut"] and r["ids"] == set(), r
    assert root.lower() + "\\content" not in seen, "big resource folders are skipped"


def test_game_root_never_goes_above_the_game():
    for bad in (r"C:\Program Files (x86)\Steam\steamapps\common", r"C:\Program Files", "C:\\", r"D:\Games",
                r"C:\Windows\System32"):
        assert AC.game_root(dict(dir=bad, main=bad.rstrip("\\") + r"\x.exe")) == ("", ""), bad
    # «Мої ігри»: відомий лише exe — піднімаємося з Binaries\Win64 до кореня гри, але не до «Games»
    r = AC.game_root(dict(dir=r"D:\Games\Sky\SkyGame\Binaries\Win64",
                          main=r"D:\Games\Sky\SkyGame\Binaries\Win64\Sky-Win64-Shipping.exe"))
    assert r == (r"D:\Games\Sky", r"D:\Games\Sky\SkyGame\Binaries\Win64"), r
    r = AC.game_root(dict(dir=r"D:\Games\bin", main=r"D:\Games\bin\x.exe"))
    assert r[0] == r"D:\Games\bin", "never climbs into a folder of games"
    # бібліотека Steam: корінь — папка установки, навіть якщо exe глибше
    lib = dict(dir=r"E:\SteamLibrary\steamapps\common\Rust", main=r"E:\SteamLibrary\steamapps\common\Rust\RustClient.exe")
    assert AC.game_root(lib)[0] == lib["dir"]


def test_exe_folder_behind_a_link_is_not_opened():
    """Аудит 7.8: обхід починається з папки exe напряму — посилання між коренем гри й нею не розкриваємо."""
    root = r"D:\Games\Sky"
    exe_dir = root + r"\Binaries\Win64"
    tree = {root: [("Binaries", True, True), ("Sky.exe", False, False)],
            root + r"\Binaries": [("Win64", True, False)],
            exe_dir: [("EasyAntiCheat", True, False)]}
    g = dict(key="t780:sky", dir=root, exes=["sky-win64-shipping.exe"], main=exe_dir + r"\Sky-Win64-Shipping.exe")
    seen = []

    def spy(p):
        seen.append(p.lower())
        return fake_fs(tree)(p)
    assert AC.detect(g, spy)["ids"] == [] and exe_dir.lower() not in seen, seen
    tree[root][0] = ("Binaries", True, False)  # звичайна папка — знаходимо, як і раніше
    assert AC.detect(g, fake_fs(tree))["ids"] == ["eac"]


def test_cache_matches_game_folder_with_trailing_slash(monkeypatch):
    """Аудит 7.8: бібліотека зберігає папку як є, профіль гри (gameprof.sane_game) — без кінцевого «\\»."""
    import library as LB
    store = {}
    monkeypatch.setattr(LB, "setting", lambda k, d=None: store.get(k, d))
    monkeypatch.setattr(LB, "set_setting", lambda k, v: store.__setitem__(k, v))
    lib = dict(key="t780:trail", name="T", dir="D:\\Games\\Trail\\", exes=["trail.exe"], main="")
    AC.remember(lib, dict(ids=["ace"], how="files", kernel=True, ts=1, dir="d:\\games\\trail\\"))
    prof = dict(lib, dir="D:\\Games\\Trail")
    assert AC.cautious(lib)["id"] == "ace" and AC.cautious(prof)["id"] == "ace"
    assert not AC.cautious(dict(lib, dir="D:\\Games\\Other")), "reinstalled elsewhere — not about this game"


def test_refresh_all_saves_once_and_stops_when_a_game_starts(monkeypatch):
    """Аудит 7.8: один запис settings.json на весь обхід; гру запустили посеред обходу — далі папок не обходимо."""
    import library as LB
    store, saves = {}, []
    monkeypatch.setattr(LB, "setting", lambda k, d=None: store.get(k, d))
    monkeypatch.setattr(LB, "set_setting", lambda k, v: (saves.append(k), store.__setitem__(k, v)))
    games = [dict(key=f"t780:g{i}", name=f"G{i}", dir=f"D:\\Games\\G{i}", exes=[f"g{i}.exe"], main="")
             for i in range(6)]
    running = {"on": False}
    monkeypatch.setattr(AC, "_game_running", lambda: running["on"])
    walked = []

    def ls(p):
        walked.append(p)
        if p == "D:\\Games\\G2":
            running["on"] = True  # гра запустилася, поки обходили G2
        return [("EasyAntiCheat", True, False)] if p == "D:\\Games\\G0" else []
    assert AC.refresh_all(games, ls, now=1000.0) == 3
    assert saves == [AC.CACHE_KEY] and set(store[AC.CACHE_KEY]) == {"t780:g0", "t780:g1", "t780:g2"}
    assert not [p for p in walked if p.startswith(("D:\\Games\\G3", "D:\\Games\\G4", "D:\\Games\\G5"))]
    assert store[AC.CACHE_KEY]["t780:g0"]["ids"] == ["eac"]
    running["on"] = False
    saves.clear()
    assert AC.refresh_all(games, ls, now=1001.0) == 3 and saves == [AC.CACHE_KEY], "the rest — next time"
    assert AC.refresh_all(games, ls, now=1002.0) == 0 and saves == [AC.CACHE_KEY], "nothing new — no save"


# ───────────────────────── (б) служби ─────────────────────────
def test_service_running_before_the_game_is_not_evidence():
    assert AC.new_services({"easyanticheat", "audiosrv"}, {"easyanticheat", "audiosrv", "beservice"}) == {"battleye"}
    assert AC.new_services(set(), {"vgc", "vgk", "faceit"}) == set(), "always-on services never identify a game"
    assert AC.new_services(set(), {"ACE-BASE", "mhyprot3", "EAAntiCheatService", "xhunter1", "randgrid"}) == \
        {"ace", "hoyo", "javelin", "xigncode", "ricochet"}

    now = [1000.0]
    snaps = [{"audiosrv"}, {"audiosrv", "easyanticheat_eos"}, {"audiosrv", "easyanticheat_eos", "bedaisy"}]
    calls = []

    def snap():
        calls.append(1)
        return snaps[min(len(calls), len(snaps)) - 1]
    w = AC.ServiceWatch(snapshot=snap, clock=lambda: now[0], threads=8)
    w.idle()
    w.idle()
    assert len(calls) == 1, "the 'before' snapshot is not retaken every tick"
    assert w.started(["k"]) == {"k": {"eac"}}
    now[0] += AC.AGAIN_AFTER + 1
    assert w.tick() == {"k": {"eac", "battleye"}}
    assert w.tick() == {}
    # уже працювала інша гра — нову службу нікому не приписуємо
    assert AC.ServiceWatch(snapshot=lambda: {"beservice"}, threads=8).started(["x"], others=True) == {}
    # слабкий ПК (≤ 4 потоки): лише один знімок у момент запуску
    w4 = AC.ServiceWatch(snapshot=lambda: {"beservice"}, clock=lambda: now[0], threads=4)
    w4.before = set()
    assert w4.started(["k"]) == {"k": {"battleye"}} and not w4.pending


def test_merge_services_keeps_strict_first():
    rec = dict(ids=["battleye"], how="files", kernel=True, ts=1, dir="d:\\g")
    m = AC.merge_services(rec, {"ace"})
    assert m["ids"] == ["ace", "battleye"] and m["how"] == "services"
    assert AC.merge_services(m, {"battleye"}) == m


# ───────────────────────── суворість і дані з settings.json ─────────────────────────
def test_is_strict():
    strict = {"vanguard", "ace", "hoyo", "ricochet", "javelin", "netease", "gameguard", "xigncode", "denuvo", "faceit"}
    assert set(AC.STRICT) == strict
    assert all(AC.is_strict(a) for a in strict)
    assert not any(AC.is_strict(a) for a in ("eac", "battleye", "punkbuster", "nope", ""))


def test_cache_from_settings_is_whitelisted():
    junk = [None, 5, "x", {"ids": "vanguard"}, {"ids": ["evil", 5], "how": "files"}, {"ids": ["ace"], "how": "rm -rf"},
            {"ids": ["eac"], "how": "files", "kernel": "yes", "ts": True, "dir": 5}]
    got = [AC.sane(j) for j in junk]
    assert got[:3] == [{}, {}, {}]
    assert got[3]["ids"] == [] and got[4]["ids"] == [] and got[5] == {}
    assert got[6] == dict(ids=["eac"], how="files", kernel=None, ts=0, dir="")


def test_never_kills_anticheat_processes():
    import features as F
    assert not [p for p in F.BOOST_KILL if p.lower() in AC.AC_PROCS]
    assert AC.safe_kill(["OneDrive.exe", "EasyAntiCheat.exe", "SGuard64.exe"]) == ["OneDrive.exe"]
    import monitor as M
    assert AC.AC_PROCS <= M.PROTECTED, "the background balancer never lowers an anti-cheat process"


# ───────────────────────── обережний режим на фальшивій Windows ─────────────────────────
_CACHE = {}


def fake_report() -> dict:
    if IS_WIN:
        skip("fake Windows runs only outside Windows")
    if "f" not in _CACHE:
        out = tempfile.mkdtemp(prefix="oxac_")
        env = dict(os.environ, FAKE_HW="gaming", FAKE_TARGET=os.path.join(SCRIPTS, "anticheat_fake.py"),
                   PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "fake_windows.py"), "--out", out], cwd=ROOT,
                           env=env, capture_output=True, timeout=600)
        text = (p.stdout + p.stderr).decode("utf-8", "replace")
        path = os.path.join(out, "roundtrip.json")
        assert p.returncode == 0 and os.path.exists(path), tail(text)
        with open(path, encoding="utf-8") as f:
            _CACHE["f"] = json.load(f)
    return _CACHE["f"]


def test_cautious_mode_skips_game_priority_and_threads():
    r = fake_report()
    assert r["info"]["VALORANT"]["id"] == "vanguard" and r["info"]["Alpha"]["id"] == "eac" and not r["info"]["Beta"]
    p = r["profile"]
    assert p["prio"] == {"10": 0x20, "20": 0x80, "30": 0x80}, "strict anti-cheat: the game priority is untouched"
    assert p["aff"] == [20, 30] and p["fail"] == 0
    assert len(p["skip_logged"]) == 1, "the game mode log says what was skipped and why"
    assert [x[0] for x in p["state"]["prio"]] == [20, 30]


def test_anticheat_found_mid_game_gives_priority_back():
    r = fake_report()
    assert r["late"]["found"] == [["Beta", "ace"]]
    assert r["late"]["prio"] == 0x20 and r["late"]["logged"]
    assert r["late_new_proc"] == {"prio": 0x20, "aff": False}


def test_game_mode_and_other_paths_respect_cautious_mode():
    r = fake_report()
    assert r["boost_strict"]["prio"] == 0x20 and r["boost_strict"]["state_prio"] == []
    assert r["boost_strict"]["logged"]
    assert r["boost_eac"]["prio"] == 0x80 and r["boost_eac"]["ac_proc"] == 0x20, "EAC: normal mode"
    assert r["boost_back"] == 0x20
    assert r["kill_list_ac"] == [] and len(r["protected"]) == 4
    assert r["prio_all"]["add"] == ["alpha.exe"], "high priority for all games skips strict anti-cheat games"
    assert r["cores"] == {"n": 1, "aff": [50]}


def test_balancer_and_my_games_priority_respect_cautious_mode():
    """Аудит 7.8: балансувальник фону не приглушує гру із суворим античитом, якої немає серед відомих ігор (VALORANT
    ставить Riot Client, не Steam / Epic), а «Високий пріоритет» у «Моїх іграх» (IFEO) для неї не пишеться."""
    r = fake_report()
    assert r["balancer"]["lowered"] == ["chrome.exe"] and r["balancer"]["prio"] == {"70": 0x20, "71": 0x4000}
    assert r["my_prio"]["valo"] == {"ok": 0, "fail": 1} and not r["my_prio"]["valo_journal"]
    assert r["my_prio"]["valo_logged"] and r["my_prio"]["alpha_journal"]


# ───────────────────────── інтерфейс ─────────────────────────
UI_CODE = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
import engine as E
E.IS_WIN = False
E.DRY_RUN = True
from PyQt6.QtWidgets import QApplication, QLabel
app = QApplication(sys.argv)
import features as F, gameprof as GP, library as LB, pages_gameprof as PG, pages_library as PL
valo = dict(key="c:\\riot games\\valorant\\live", name="VALORANT", store="mine", dir="C:\\Riot Games\\VALORANT\\live",
            exes=["valorant.exe"], main="C:\\Riot Games\\VALORANT\\live\\VALORANT.exe", appid="", epic="", ubi="",
            risk="", anticheat="")
alpha = dict(valo, key="c:\\games\\alpha", name="Alpha", dir="C:\\Games\\Alpha", exes=["alpha.exe"],
             main="C:\\Games\\Alpha\\alpha.exe")
F.CFG["library"] = {"ts": 9e12, "games": [valo, alpha]}
R = {}
for g in (valo, alpha):
    d = PG.ProfileDialog(None, g, {})
    R[g["name"]] = {"prio": d.segs["prio"][0].isEnabled(), "threads": d.segs["threads"][0].isEnabled(),
                    "notes": [n.text() for n in d.ac_notes]}
lb = QLabel()
PL.sync_ac_badge(lb, valo)
R["badge"] = [lb.text(), lb.toolTip(), not lb.isHidden()]
PL.sync_ac_badge(lb, alpha)
R["badge_none"] = lb.isHidden()
print("RESULT " + json.dumps(R, ensure_ascii=False))
"""


def test_ui_library_badge_and_profile_priority_disabled():
    if not has_qt():
        skip("PyQt6 not installed")
    p = subprocess.run([sys.executable, "-c", UI_CODE], cwd=ROOT, env=env_for(), capture_output=True, timeout=300)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    r = json.loads(line[7:])
    assert r["VALORANT"]["prio"] is False and r["VALORANT"]["threads"] is False
    assert len(r["VALORANT"]["notes"]) == 2 and "Riot Vanguard" in r["VALORANT"]["notes"][0]
    assert r["Alpha"] == {"prio": True, "threads": True, "notes": []}
    text, tip, shown = r["badge"]
    assert shown and text == "Античит: Riot Vanguard (рівня ядра) — обережний режим", text
    assert "пріоритет" in tip and "EcoQoS" in tip
    assert r["badge_none"] is True


def test_game_mode_priority_given_back_when_anticheat_found_mid_game():
    """Аудит 7.8: служба суворого античиту запустилась разом із грою — високий пріоритет, поставлений режимом гри,
    повертається одразу (а пріоритет інших ігор лишається до кінця режиму гри)."""
    r = fake_report()["release"]
    assert r["before"] == 0x80 and r["after"] == 0x20 and r["n"] == 1
    assert r["left"] == [[81, "alpha.exe", 0x20]] and r["other"] == 0x80 and r["other_back"] == 0x20
