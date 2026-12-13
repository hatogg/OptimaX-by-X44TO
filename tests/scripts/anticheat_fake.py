"""7.8: обережний режим на фальшивій Windows. Гра із суворим античитом (VALORANT — Vanguard за шляхом Riot Games) і
гра з EasyAntiCheat (звичайний режим): профіль гри й режим гри змінюють пріоритет і потоки лише другій; античит,
визначений уже під час гри (служба запустилась), повертає поставлений пріоритет; «Високий пріоритет усім іграм»
оминає суворі; процеси античитів ніколи не закриваються.

Запуск: FAKE_TARGET=tests/scripts/anticheat_fake.py python tests/scripts/fake_windows.py --out DIR"""
import json
import os
import sys

import engine as E  # noqa: E402
import features as F  # noqa: E402
import gameprof as GP  # noqa: E402
import anticheat as AC  # noqa: E402
import monitor as M  # noqa: E402

assert "PW" in E.run.__globals__, "run me via tests/scripts/fake_windows.py"
assert E.IS_WIN

R = {}
LOG = []
log = LOG.append
PROCS = {}  # pid -> (ім'я, шлях)
PRIO = {}
AFF = {}


def procs():
    return [(pid, n) for pid, (n, _p) in PROCS.items()]


def set_prio(pid, cls):
    if pid not in PROCS:
        return False
    PRIO[pid] = cls
    return True


GP._procs = procs
E.processes = procs
GP._path = lambda pid: (PROCS.get(pid) or (None, None))[1]
GP._get_prio = lambda pid: PRIO.get(pid, 0) if pid in PROCS else 0
GP._set_prio = set_prio
GP._set_affinity = lambda pid, mask: AFF.__setitem__(pid, mask) or True
GP.affinity_mask = lambda mode: 0xFE if mode == "no_cpu0" else None
M._get_priority = GP._get_prio  # режим гри (features.GameBooster) ставить пріоритет через monitor
M._set_priority = set_prio
M.set_affinity = lambda pid, mask: AFF.__setitem__(pid, mask) or True


def lib_game(name, folder, exe, sub="bin"):
    return dict(key=folder.lower(), name=name, store="mine", dir=folder, exes=[exe.lower()],
                main=folder + "\\" + sub + "\\" + exe, appid="", epic="", ubi="", risk="", anticheat="")


VALO = lib_game("VALORANT", r"C:\Riot Games\VALORANT\live", "VALORANT.exe", "ShooterGame")
ALPHA = lib_game("Alpha", r"C:\Games\Alpha", "alpha.exe")
BETA = lib_game("Beta", r"D:\Games\Beta", "beta.exe")
F.CFG["library"] = {"ts": 9e12, "games": [VALO, ALPHA, BETA]}
# Alpha — EasyAntiCheat за файлами в папці (запис кешу, як після library.refresh)
AC.remember(ALPHA, AC.detect(ALPHA, listdir=lambda p: [("EasyAntiCheat", True, False)] if p == ALPHA["dir"] else []))
F.CFG["booster"] = dict(F.CFG["booster"], services=False, kill=False, purge=False, timer=False, dnd=False,
                        power=False, auto=False, prio=True, bg_low=False, profile="custom")
R["info"] = {g["name"]: AC.info(g) for g in (VALO, ALPHA, BETA)}

# ── 1. профілі гри: пріоритет «високий» і потоки «без CPU 0» для всіх трьох ──
for g in (VALO, ALPHA, BETA):
    GP.save(g, {"prio": "high", "threads": "no_cpu0"}, log)
GP.MANAGER.ready = True
PROCS.update({10: ("VALORANT.exe", VALO["main"]), 20: ("alpha.exe", ALPHA["main"]), 30: ("beta.exe", BETA["main"])})
PRIO.update({10: 0x20, 20: 0x20, 30: 0x20})
LOG.clear()
r = GP.MANAGER.sync(log)
R["profile"] = {"prio": {pid: PRIO[pid] for pid in (10, 20, 30)}, "aff": sorted(AFF), "fail": r["fail"],
                "skip_logged": [x for x in LOG if "VALORANT" in x and "🛡" in x],
                "state": GP.load_state()}

# ── 2. античит визначився вже під час гри (служба ACE запустилась із Beta): пріоритет — назад, далі не чіпаємо ──
LOG.clear()
found = AC.on_services({BETA["key"]: {"ace"}}, F.CFG["library"]["games"])
GP.MANAGER.sync(log)
R["late"] = {"found": [(g["name"], d.get("id")) for g, d in found], "prio": PRIO[30],
             "logged": [x for x in LOG if "Beta" in x and "🛡" in x]}
PROCS.update({31: ("beta.exe", BETA["main"])})  # ще один процес гри — його вже не чіпаємо
PRIO[31] = 0x20
GP.MANAGER.sync(log)
R["late_new_proc"] = {"prio": PRIO[31], "aff": 31 in AFF}
PROCS.clear()
GP.MANAGER.sync(log)

# ── 3. режим гри з пріоритетом: суворий — лише запис у журнал; звичайний — high ──
PROCS.update({40: ("VALORANT.exe", VALO["main"]), 50: ("alpha.exe", ALPHA["main"]),
              60: ("EasyAntiCheat.exe", ALPHA["dir"] + "\\EasyAntiCheat\\EasyAntiCheat.exe")})
PRIO.update({40: 0x20, 50: 0x20, 60: 0x20})
LOG.clear()
F.BOOSTER.start(log, game=VALO["main"])
R["boost_strict"] = {"prio": PRIO[40], "state_prio": F.CFG["booster_state"]["prio"],
                     "logged": [x for x in LOG if "🛡" in x]}
F.BOOSTER.stop(log)
F.BOOSTER.start(log, game=ALPHA["main"])
R["boost_eac"] = {"prio": PRIO[50], "state_prio": F.CFG["booster_state"]["prio"], "ac_proc": PRIO[60]}
F.BOOSTER.stop(log)
R["boost_back"] = PRIO[50]

# ── 4. балансувальник і закриття фону: процеси античитів захищені ──
R["protected"] = sorted(x for x in ("easyanticheat.exe", "sguard64.exe", "vgc.exe", "beservice_x64.exe")
                        if x in M.PROTECTED)
R["kill_list_ac"] = [p for p in F.BOOST_KILL if p.lower() in AC.AC_PROCS]

# ── 5. «Високий пріоритет усім іграм» оминає гру із суворим античитом ──
F.CFG["games_prio_all"] = True
add, drop = F.prio_all_state(["valorant.exe", "alpha.exe"])
R["prio_all"] = {"add": add, "drop": drop}

# ── 6. «Ядра для ігор» («Мої ігри»): суворий — не чіпаємо ──
AFF.clear()
hw = {"cores_mode": "pcores", "p_mask": 0xF0}
n = M.GameCores().tick([{"path": VALO["main"], "cores": True}, {"path": ALPHA["main"], "cores": True}], hw, log)
R["cores"] = {"n": n, "aff": sorted(AFF)}

# ── 7. аудит 7.8: балансувальник фону — гра із суворим античитом поза відомими іграми не приглушується ──
PROCS.clear()
PROCS.update({70: ("VALORANT-Win64-Shipping.exe", r"C:\Riot Games\VALORANT\live\ShooterGame\x.exe"),
              71: ("chrome.exe", r"C:\Program Files\Google\Chrome\chrome.exe")})
PRIO.update({70: 0x20, 71: 0x20})
bal = M.Balancer()
bal.sampler.sample = lambda: {70: ("VALORANT-Win64-Shipping.exe", 0.4), 71: ("chrome.exe", 0.3)}
M._proc_times = lambda pid: (1, 0) if pid in PROCS else None
M._set_eco = lambda pid, on: False
bal.tick(set(), log, fg_pid=0)
R["balancer"] = {"lowered": sorted(v[0] for v in bal.lowered.values()), "prio": {pid: PRIO[pid] for pid in (70, 71)}}

# ── 8. аудит 7.8: «Мої ігри» → «Високий пріоритет» (IFEO) для гри із суворим античитом не пишеться ──
LOG.clear()
valo_exe = r"C:\Riot Games\VALORANT\live\VALORANT.exe"
res = F.set_game_option(valo_exe, "prio", True, log)
R["my_prio"] = {"valo": res, "valo_journal": E.JOURNAL.has(F.game_tweak(valo_exe, "prio").id),
                "valo_logged": [x for x in LOG if "🛡" in x]}
F.set_game_option(ALPHA["main"], "prio", True, log)
R["my_prio"]["alpha_journal"] = E.JOURNAL.has(F.game_tweak(ALPHA["main"], "prio").id)
F.set_game_option(ALPHA["main"], "prio", False, log)

# ── 9. аудит 7.8: суворий античит визначився посеред гри — пріоритет, поставлений режимом гри, повертається ──
GAMMA = lib_game("Gamma", r"D:\Games\Gamma", "gamma.exe")
F.CFG["library"] = {"ts": 9e12, "games": [VALO, ALPHA, BETA, GAMMA]}
PROCS.clear()
PROCS.update({80: ("gamma.exe", GAMMA["main"]), 81: ("alpha.exe", ALPHA["main"])})
PRIO.update({80: 0x20, 81: 0x20})
F.BOOSTER.start(log, game=GAMMA["main"])
before = PRIO[80]
AC.on_services({GAMMA["key"]: {"ace"}}, F.CFG["library"]["games"])
F.CFG["booster_state"] = dict(F.CFG["booster_state"], prio=F.CFG["booster_state"]["prio"] + [[81, "alpha.exe", 0x20]])
PRIO[81] = 0x80
n = F.BOOSTER.release_prio(GAMMA["exes"], log)
R["release"] = {"before": before, "after": PRIO[80], "n": n, "left": F.CFG["booster_state"]["prio"],
                "other": PRIO[81]}
F.BOOSTER.stop(log)
R["release"]["other_back"] = PRIO[81]

out_dir = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "."
with open(os.path.join(out_dir, "roundtrip.json"), "w", encoding="utf-8") as f:
    json.dump(R, f, ensure_ascii=False, indent=1, default=str)
print("RESULT " + json.dumps(R, ensure_ascii=False, default=str), flush=True)
