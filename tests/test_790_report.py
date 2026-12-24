"""7.9: звіт після гри, «Тихіший фон» за фактом і коротший список служб режиму гри."""
import json
import os
import subprocess
import sys
import tempfile
import time

from _util import IS_WIN, ROOT, env_for, has_qt, skip


def _run(code: str) -> dict:
    env = dict(os.environ, APPDATA=tempfile.mkdtemp(prefix="oxr_"), PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    p = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, out[-3000:]
    return json.loads(line[7:])


# фальшивий Windows: таблиця процесів {pid: [ім'я, пріоритет, батько, сеанс, шлях]}
FAKE = r"""
import json, os, optimax_path
import engine as E, features as F, monitor as M, gameprof as GP, bgrules as BR, secfs as SF, library as LB
E.IS_WIN = True
E.DRY_RUN = False
SF.windows_dir = lambda: "/win"
LB.known_exes = lambda: {"game.exe": "Game", "other.exe": "Other"}
P = {}
def add(pid, name, prio=0x20, parent=1, sess=1, path=None):
    P[pid] = [name, prio, parent, sess, path or f"/apps/{name}/{name}"]
E.processes = lambda: [(p, v[0]) for p, v in P.items()]
E.process_tree = lambda: [(p, v[2], v[0]) for p, v in P.items()]
E.process_path = lambda pid: P[pid][4] if pid in P else None
M._get_priority = lambda pid: P[pid][1] if pid in P else 0
def setp(pid, c):
    P[pid][1] = c
    return True
M._set_priority = setp
M.older = lambda a, b: True
M.session_id = lambda pid: P[pid][3]
M.eco_free = lambda pid: False
GP._topology = lambda: {}
E.run = lambda *a, **k: (0, "")
import winkey
winkey.BLOCKER.start = winkey.BLOCKER.stop = lambda: None
b = dict.fromkeys(F.CFG["booster"], False); b.update(profile="custom", bg_low=True)
F.CFG["booster"] = b
logs = []
def sess(start, *names, game="game.exe"):
    return dict(game=game, manual=False, start=start, seconds=600,
                processes=[dict(name=n, avg_cpu=9.0, spikes=0, suspect=False) for n in names])
def out(**k): print("RESULT " + json.dumps(k))
LOW, NORM = F.BELOW_NORMAL, 0x20
"""


def test_learned_apps_are_quieted_and_everything_returns():
    if IS_WIN:
        skip("fake process list runs only outside Windows")
    r = _run(FAKE + r"""
F.CFG["pm_sessions"] = [sess(1000, "heavy.exe", "once.exe", "discord.exe", "msmpeng.exe", "svc.exe",
                             "helper.exe"),
                        sess(9000, "heavy.exe", "discord.exe", "msmpeng.exe", "svc.exe", "helper.exe")]
add(10, "game.exe", path="/games/g/game.exe"); add(11, "chrome.exe"); add(12, "heavy.exe"); add(13, "once.exe")
add(14, "Discord.exe"); add(15, "MsMpEng.exe", sess=0); add(16, "svc.exe", sess=0)
add(17, "helper.exe", path="/games/g/bin/helper.exe"); add(18, "Telegram.exe", prio=LOW)
F.BOOSTER.start(logs.append, game="/games/g/game.exe")
first = {v[0]: v[1] == LOW for v in P.values()}
# посеред гри: нова програма й дочірній процес, що успадкував пріоритет; пріоритет, повернутий руками, не чіпаємо
P[11][1] = NORM
due_none = F.BOOSTER.bg_due({"game.exe"}, E.processes(), now=1e12)
add(20, "firefox.exe"); add(21, "child.exe", prio=LOW, parent=12)
due = F.BOOSTER.bg_due({"game.exe"}, E.processes(), now=2e12)
soon = F.BOOSTER.bg_due({"game.exe"}, E.processes(), now=2e12 + 5)
F.BOOSTER.bg_watch({"game.exe"}, logs.append)
mid = {v[0]: v[1] == LOW for v in P.values()}
F.BOOSTER.stop(logs.append)
out(first=first, due_none=due_none, due=due, soon=soon, mid=mid, end={v[0]: v[1] == LOW for v in P.values()},
    last=F.BOOSTER.last, state=F.CFG["booster_state"])
""")
    assert [n for n, low in r["first"].items() if low] == ["chrome.exe", "heavy.exe", "Telegram.exe"]
    assert (r["due_none"], r["due"], r["soon"]) == (False, True, False)
    assert r["mid"]["firefox.exe"] and not r["mid"]["chrome.exe"]
    assert [n for n, low in r["end"].items() if low] == ["Telegram.exe"], "Telegram був таким до гри"
    assert r["last"]["bg"] == 3 and r["last"]["end"] and r["state"] is None


def test_game_from_quieted_launcher_keeps_normal_priority():
    if IS_WIN:
        skip("fake process list runs only outside Windows")
    r = _run(FAKE + r"""
add(10, "EpicGamesLauncher.exe"); add(11, "chrome.exe")
F.BOOSTER.start(logs.append, game="/games/g/game.exe")
before = P[10][1] == LOW
add(12, "game.exe", parent=10)
F.BOOSTER.bg_watch({"game.exe"}, logs.append)
during = P[10][1] == LOW
add(13, "other.exe", prio=LOW, parent=10)   # друга гра з уже приглушеного лаунчера
F.BOOSTER.bg_watch({"game.exe", "other.exe"}, logs.append)
out(before=before, during=during, game=P[12][1], other=P[13][1])
""")
    assert r == {"before": False, "during": True, "game": 0x20, "other": 0x20}


def test_rules_and_protected_names():
    r = _run(FAKE + r"""
F.CFG["pm_sessions"] = [sess(1000, "heavy.exe"), sess(1100, "heavy.exe"), dict(game="game.exe", start="x")]
twice = BR.seen(["game.exe"])   # дві сесії накладаються — та сама гра
BR.set_rule(["game.exe"], "Heavy.exe", "low")
low = BR.mode_of(["game.exe"], "heavy.exe"), BR.mode_of(["other.exe"], "heavy.exe")
BR.set_rule(["game.exe"], "chrome.exe", "keep")
keep = "chrome.exe" in BR.wanted({"game.exe"}), "chrome.exe" in BR.wanted({"other.exe"})
bad = ["msmpeng.exe", "lsass.exe", "vgc.exe", "obs64.exe", "discord.exe", "game.exe", "svchost.exe", "x.txt", "", None]
for n in bad[:7]:
    BR.set_rule(["game.exe"], n, "low")
F.CFG["bg_rules"] = dict(F.CFG["bg_rules"], junk=5)
out(twice=twice, low=low, keep=keep, bad=[n for n in bad if BR.bg_ok(n)], learned=sorted(BR.learned({"game.exe"})))
""")
    assert r == {"twice": {"heavy.exe": 1}, "low": ["low", "ask"], "keep": [False, True], "bad": [],
                 "learned": ["heavy.exe"]}


def test_services_are_short_and_old_ones_still_return():
    import features as F
    assert set(F.BOOST_SERVICES) == {"WSearch", "DiagTrack", "BITS", "DoSvc", "wuauserv"}
    assert {"SysMain", "Spooler", "MapsBroker", "WerSvc"} <= set(F.BOOST_SERVICES_BACK)
    assert set(F.WU_SERVICES_WATCH) <= set(F.BOOST_SERVICES)


def test_light_recorder_math():
    import procmon as PM
    s = 10_000_000  # 1 с процесорного часу
    before = {1: ("a.exe", 5, 0, 0, 0), 2: ("b.exe", 5, 100 * s, 0, 0), 3: ("old.exe", 5, 900 * s, 0, 0)}
    after = {1: ("a.exe", 5, 40 * s, 2**20, 0), 2: ("b.exe", 5, 100 * s, 0, 0),
             3: ("new.exe", 9, 20 * s, 0, 0), 4: ("optimax.exe", 9, 50 * s, 0, 0)}
    u = PM.light_usage(before, after, 100, 4)
    assert u["a.exe"][0] == 10.0, "40 с із 400 доступних"
    assert u["new.exe"][0] == 5.0, "той самий номер, інший процес — з нуля, а не різниця з чужим часом"
    assert set(u) == {"a.exe", "new.exe"}


def test_report_collects_only_this_game():
    r = _run(r"""
import json, optimax_path
import features as F, gamereport as GR
F.CFG["game_fps"] = {"game.exe": [dict(ts=t, avg=100, low1=70, stutters_pm=1) for t in (100, 200, 300)] +
                     [dict(ts=5100, avg=140, low1=90, stutters_pm=0.5),
                      dict(ts=5200, avg=160, low1=100, stutters_pm=1.5),
                      dict(ts=9999, avg=5, low1=5)]}
F.CFG["pm_sessions"] = [dict(game="game.exe", manual=False, start=5000, seconds=900, light=True, processes=[
    dict(name="heavy.exe", avg_cpu=12.0, suspect=False), dict(name="ram.exe", avg_cpu=0.5, reason="ram")])]
F.CFG["booster_state"] = dict(ts=5010, services=["WSearch"], bglow=[[1, "a.exe", 32], [2, "a.exe", 32]], plan_set="x")
F.CFG["freeze"] = dict(F.CFG["freeze"], enabled=False)
rep = GR.build("Game", ["Game.exe"], 5000, 6000)
GR.save(rep)
empty = GR.build("Game", ["game.exe"], 7000, 7500)
F.CFG["game_reports"] = F.CFG["game_reports"] + [dict(name="x"), dict(rep, bg=[1]), dict(rep, end="z")]
ss = [dict(exe="launch.exe", name="G", start=0, end=500), dict(exe="g.exe", name="G", start=100, end=500),
      dict(exe="h.exe", name="H", start=0, end=30), dict(exe="k.exe", name="K", start=0, end=900),
      dict(exe="k2.exe", name="K", start=0, end=None)]
fin = [(n, sorted(e), a, b) for n, e, a, b in GR.finished(["launch.exe", "g.exe", "h.exe", "k.exe"], {"k2.exe": 4}, ss)]
print("RESULT " + json.dumps(dict(rep=rep, empty=empty, last=GR.last() == rep, fin=fin)))
""")
    f = r["rep"]["fps"]
    assert (f["avg"], f["low1"], f["n"], f["usual"], f["src"]) == (150, 95, 2, 100, "sample")
    assert r["rep"]["bg"] == [dict(name="heavy.exe", cpu=12.0, suspect=False)] and r["rep"]["light"]
    assert r["rep"]["boost"]["bg"] == 1 and r["rep"]["boost"]["services"] == 1 and r["rep"]["freezes"] is None
    assert r["empty"]["fps"] == {} and r["empty"]["bg"] is None
    assert r["last"], "зіпсовані звіти з файлу налаштувань пропускаємо"
    assert r["fin"] == [["G", ["g.exe", "launch.exe"], 0, 500]], "H — коротша за хвилину, K ще працює"


def test_report_card_buttons():
    if not has_qt():
        skip("PyQt6 not installed")
    code = r"""
import json, time, sys, optimax_path
import features as F, gamereport as GR
now = int(time.time())
F.CFG["game_reports"] = [dict(name="Cyberpunk 2077", exes=["cp.exe"], start=now - 4000, end=now - 100,
    fps=dict(avg=88.4, low1=61.0, stutters_pm=1.2, src="sample", n=4, fg=False, usual=81),
    bg=[dict(name="heavy.exe", cpu=12.3, suspect=True), dict(name="chrome.exe", cpu=6.1, suspect=False),
        dict(name="Discord.exe", cpu=5.0, suspect=False)],
    light=False, freezes={"disk": 2}, boost=dict(ts=now - 4000, power=True, services=3, bg=2, prio=False, dnd=True))]
from PyQt6.QtWidgets import QApplication, QPushButton, QLabel
app = QApplication([])
import pages_tools as PT
toasts = []
class Main:
    def toast(self, t, k="ok"): toasts.append(k)
class Page: main = Main()
c = PT.ReportCard(Page())
def btns(): return [b.text() for b in c.findChildren(QPushButton)]
a = btns()
c.findChildren(QPushButton)[0].click()
for _ in range(20):
    app.processEvents(); time.sleep(0.01)
b = btns()
text = " ".join(x.text() for x in c.findChildren(QLabel))
F.CFG["game_reports"] = []
c.refresh()
print("RESULT " + json.dumps(dict(a=a, b=b[-2:], rules=F.CFG["bg_rules"], text=text,
                                 hidden=c.isHidden(), toasts=toasts)))
"""
    env = env_for(LANG="uk")
    p = subprocess.run([sys.executable, "-c", code, "--lang=uk"], cwd=ROOT, env=env, capture_output=True, timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in out.splitlines() if x.startswith("RESULT ")), None)
    assert line, out[-3000:]
    r = json.loads(line[7:])
    assert r["a"] == ["Приглушувати", "Не чіпати"], "Discord — без кнопки"
    assert r["b"] == ["Не чіпати", "Не чіпати"] and r["rules"] == {"cp.exe": {"heavy.exe": "low"}}
    assert "88" in r["text"] and "накопичувач — 2" in r["text"] and "зупинено служб — 3" in r["text"]
    assert r["hidden"] and r["toasts"] == ["ok"]


def test_quieting_on_real_windows():
    """Справжні процеси: програма отримує нижчий пріоритет, її дочірній процес його успадковує, після гри в обох —
    звичайний. Режим гри тут без служб і схеми живлення."""
    if not IS_WIN:
        skip("real Windows only")
    r = _run(r"""
import json, os, shutil, subprocess, tempfile, time, optimax_path
import engine as E, features as F, monitor as M, bgrules as BR, library as LB, secfs as SF, procmon as PM
d = tempfile.mkdtemp()
cmd = os.path.join(SF.system_dir(), "cmd.exe")
def app(folder, name):
    os.makedirs(os.path.join(d, folder))
    p = shutil.copy(cmd, os.path.join(d, folder, name))
    return subprocess.Popen([p, "/q", "/k"], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                            creationflags=0x08000000 | 0x20)  # без вікна; звичайний пріоритет: CI іде з нижчим
LB.known_exes = lambda: {"oxgame.exe": "Game"}
b = dict.fromkeys(F.CFG["booster"], False); b.update(profile="custom", bg_low=True)
F.CFG["booster"] = b
BR.set_rule(["oxgame.exe"], "oxheavy.exe", "low")
real = M.session_id(os.getpid())
if real == 0:  # агент CI може працювати службою — тоді й наші процеси в сеансі 0
    M.session_id = lambda pid: 1
rec = PM.LightRecorder("oxgame.exe")
game, heavy = app("game", "oxgame.exe"), app("heavy", "oxheavy.exe")
logs = []
kids = []
try:
    time.sleep(1)
    before = M._get_priority(heavy.pid)
    F.BOOSTER.start(logs.append)
    due = F.BOOSTER.bg_due({"oxgame.exe"}, E.processes())
    F.BOOSTER.bg_watch({"oxgame.exe"}, logs.append)
    low = M._get_priority(heavy.pid)
    heavy.stdin.write(b"ping -n 60 127.0.0.1\r\n"); heavy.stdin.flush()
    for _ in range(50):
        kids = [p for p, parent in M.parents().items() if parent == heavy.pid and
                (E.process_path(p) or "").lower().endswith("ping.exe")]
        if kids:
            break
        time.sleep(0.2)
    kid_low = M._get_priority(kids[0]) if kids else None
    game_prio = M._get_priority(game.pid)
    sess = rec.finish()
    res = F.BOOSTER.stop(logs.append)
    out = dict(before=before, due=due, low=low, kid=kid_low, game=game_prio, back=M._get_priority(heavy.pid),
               kid_back=M._get_priority(kids[0]) if kids else None, ok=res.get("ok"), light=sess["light"],
               older=M.older(heavy.pid, kids[0]) if kids else None, logs=[str(x) for x in logs])
finally:
    for p in kids:
        subprocess.run(["taskkill", "/f", "/pid", str(p)], capture_output=True)
    game.kill(); heavy.kill()
print("RESULT " + json.dumps(out))
""")
    normal, low = 0x20, 0x4000
    assert (r["before"], r["due"], r["low"], r["kid"]) == (normal, True, low, low), r
    assert (r["game"], r["back"], r["kid_back"]) == (normal, normal, normal), r
    assert r["ok"] and r["light"] and r["older"], r
