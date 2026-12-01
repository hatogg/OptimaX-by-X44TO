"""7.4: балансувальник фону (як ProBalance) — і поза режимом гри: лише під навантаженням, активне вікно не чіпає,
повертає пріоритет лише тому самому процесу, після аварійного завершення OptimaX повертає пріоритети."""
import json
import subprocess
import sys

from _util import ROOT, env_for, tail

SCRIPT = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
import engine as E
import monitor as M
E.IS_WIN, E.DRY_RUN = True, False
PRIO = {}            # pid -> клас пріоритету
CT = {}              # pid -> час створення
ECO = {}
SET = []
M._get_priority = lambda pid: PRIO.get(pid, 0)
def setp(pid, cls):
    SET.append((pid, cls))
    PRIO[pid] = cls
    return True
M._set_priority = setp
M._proc_times = lambda pid: (CT[pid], 0) if pid in CT else None
def eco(pid, on):
    ECO[pid] = on
    return True
M._set_eco = eco
SHARES = {}
class S:
    def sample(self):
        return dict(SHARES)
log, saved = [], []
b = M.Balancer(store=lambda v: saved.append(v))
b.sampler = S()
R = {}
for pid, name in ((10, "chrome.exe"), (11, "game.exe"), (12, "svchost.exe"), (13, "blender.exe"), (14, "fg.exe")):
    PRIO[pid], CT[pid] = 0x20, 1000 + pid
# 1) «завжди», процесор вільний (сума 40 %) — нічого не чіпаємо
SHARES.update({10: ("chrome.exe", 0.30), 11: ("game.exe", 0.05), 12: ("svchost.exe", 0.05)})
b.tick({"game.exe"}, log.append, fg_pid=14, busy_only=True)
R["idle"] = dict(b.lowered)
# 2) процесор зайнятий (сума ≥ 60 %): chrome приглушено, svchost (захищений) і активне вікно — ні
SHARES.update({10: ("chrome.exe", 0.30), 12: ("svchost.exe", 0.20), 14: ("fg.exe", 0.25)})
b.tick({"game.exe"}, log.append, fg_pid=14, busy_only=True)
R["busy"] = sorted(b.lowered)
R["eco"] = dict(ECO)
R["saved"] = saved[-1]
# 3) користувач перейшов у chrome — пріоритет повертається одразу
SHARES[14] = ("fg.exe", 0.01)
b.tick({"game.exe"}, log.append, fg_pid=10, busy_only=True)
R["fg_back"] = [sorted(b.lowered), PRIO[10], ECO.get(10)]
# 4) blender під навантаженням, потім 3 тихі такти — повертається
SHARES.update({10: ("chrome.exe", 0.01), 13: ("blender.exe", 0.40)})
b.tick(set(), log.append, fg_pid=14, busy_only=True)
R["blender"] = sorted(b.lowered)
SHARES[13] = ("blender.exe", 0.01)
for _ in range(3):
    b.tick(set(), log.append, fg_pid=14, busy_only=True)
R["quiet"] = [sorted(b.lowered), PRIO[13]]
# 5) номер процесу дістався іншому процесу — чужий пріоритет не чіпаємо
SHARES[13] = ("blender.exe", 0.40)
b.tick(set(), log.append, fg_pid=14, busy_only=True)
CT[13] = 999999
n_set = len(SET)
b.restore_all(log.append)
R["reuse"] = [len(SET) - n_set, b.lowered == {}]
# 6) режим гри (busy_only=False): і без загального навантаження
SHARES.clear()
SHARES.update({10: ("chrome.exe", 0.20)})
PRIO[10] = 0x20
b.tick({"game.exe"}, log.append, fg_pid=11, busy_only=False)
R["game"] = sorted(b.lowered)
# 7) відновлення після аварійного завершення: лише той самий процес і лише якщо досі BELOW_NORMAL
PRIO.update({20: 0x4000, 21: 0x4000, 22: 0x20})
CT.update({20: 5, 21: 6, 22: 7})
n = M.Balancer.recover([[20, "a.exe", 0x20, 5, True], [21, "b.exe", 0x20, 999, False], [22, "c.exe", 0x20, 7, False],
                        [23, "gone.exe", 0x20, 1, False], ["bad"], [24, "rt.exe", 0x100, 1, False]], log.append)
R["recover"] = [n, PRIO[20], ECO.get(20), PRIO[21], PRIO[22]]
# 8) інші процеси активної програми (вкладки браузера) і HIGH / REALTIME — не чіпаємо
b2 = M.Balancer()
b2.sampler = S()
PRIO.update({30: 0x20, 31: 0x20, 32: 0x80, 33: 0x8000})
CT.update({30: 30, 31: 31, 32: 32, 33: 33})
SHARES.clear()
SHARES.update({30: ("msedge.exe", 0.02), 31: ("msedge.exe", 0.30), 32: ("render.exe", 0.30),
               33: ("bg.exe", 0.30)})
b2.tick(set(), log.append, fg_pid=30, busy_only=True)
R["family"] = sorted(b2.lowered)
R["count"] = b.count
print("RESULT " + json.dumps(R))
"""


def test_balancer():
    p = subprocess.run([sys.executable, "-c", SCRIPT], cwd=ROOT, env=env_for("gaming"), capture_output=True,
                       timeout=60)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    r = json.loads(line[7:])
    assert r["idle"] == {}, "процесор вільний — нікого не приглушуємо"
    assert r["busy"] == [10], "лише chrome: svchost захищений, fg.exe — активне вікно"
    assert r["eco"] == {"10": True}
    assert r["saved"] == [[10, "chrome.exe", 0x20, 1010, True]]
    assert r["fg_back"] == [[], 0x20, False], "перейшов у вікно — пріоритет і режим ефективності повернуто"
    assert r["blender"] == [13] and r["quiet"] == [[], 0x20]
    assert r["reuse"] == [0, True], "номер процесу в іншого процесу — нічого не міняємо"
    assert r["game"] == [10]
    assert r["recover"] == [1, 0x20, False, 0x4000, 0x20]
    assert r["count"] == 4
    assert r["family"] == [33], "вкладка активного браузера й HIGH-процес — без змін; ABOVE_NORMAL фон — так"
