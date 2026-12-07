"""7.4 (аудит перед випуском): «Високий пріоритет усім іграм» разом із «Мої ігри → Високий пріоритет» (той самий
ключ IFEO), відкат користувача не повертається, фільтр не-ігор, теки Steam. Друкує «RESULT {json}»."""
import json
import os
import sys
import tempfile

sys.argv = ["x", "--dry-run", "--lang=en"]
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import optimax_path  # noqa: E402,F401  (7.5.3: папки модулів)

import engine as E  # noqa: E402

E.IS_WIN = False
import features as F  # noqa: E402
import mining as MG  # noqa: E402

REG = {}
E.reg_get = lambda p, n: REG.get((p.lower(), n.lower()))


def reg_set(p, n, v, t):
    REG[(p.lower(), n.lower())] = (4 if t in ("dword", 4) else t, v)


E.reg_set = reg_set
E.reg_del_value = lambda p, n: REG.pop((p.lower(), n.lower()), None)
E.DRY_RUN = False
E.is_admin = lambda: True


def log(*_a):
    pass


out = {}
key = (F.IFEO + "\\foo.exe\\PerfOptions").lower()
val = lambda: (REG.get((key, "cpupriorityclass")) or (None, None))[1]  # noqa: E731
path = "C:\\Games\\Foo\\foo.exe"
mine_id = "game:" + path.lower() + ":prio"
F.CFG["games"] = [{"path": path, "prio": False, "dgpu": False, "fso": False, "boost": True, "cores": False}]
F.CFG["games_prio_all"] = True
names = {"foo.exe", "bar.exe"}

# 1) спершу «усім іграм», потім «Мої ігри» для тієї самої гри — значення переходить під «Мої ігри»
r = F.sync_prio_all(names, log)
out["sync1_added"], out["sync1_val"] = r.get("added"), val()
F.CFG["games"][0]["prio"] = True
F.set_game_option(path, "prio", True, log)
out["handover_gameprio"] = E.JOURNAL.has(F.PRIO_ALL + "foo.exe")
out["handover_mine"], out["handover_val"] = E.JOURNAL.has(mine_id), val()
F.sync_prio_all(names, log)
out["resync_val"], out["resync_mine"] = val(), E.JOURNAL.has(mine_id)
# «Мої ігри» вимкнули — їхній відкат прибирає значення, синхронізація повертає своє, у журналі
F.CFG["games"][0]["prio"] = False
F.set_game_option(path, "prio", False, log)
out["mine_off_val"] = val()
F.sync_prio_all(names, log)
out["back_val"], out["back_journal"] = val(), E.JOURNAL.has(F.PRIO_ALL + "foo.exe")

# 2) користувач відкотив запис сам (резервні копії / Rescue) — синхронізація його не повертає
E.undo_ids([F.PRIO_ALL + "bar.exe"], log)
r = F.sync_prio_all(names, log)
out["user_undo_readded"] = E.JOURNAL.has(F.PRIO_ALL + "bar.exe")
# увімкнули наново (перемикач скидає список) — знову всім
F.CFG["games_prio_done"] = []
F.sync_prio_all(names, log)
out["reenable_readded"] = E.JOURNAL.has(F.PRIO_ALL + "bar.exe")

# 3) вимкнули — усе прибрано, чесний підсумок
F.CFG["games_prio_all"] = False
r = F.sync_prio_all(names, log)
out["off_removed"], out["off_ok"] = r.get("removed"), r.get("ok")
out["off_left"] = sorted(F.prio_all_applied())

# 4) рушії й не-ігри не отримують пріоритет
out["filter"] = {n: F.prio_exe_ok(n) for n in ("java.exe", "javaw.exe", "wallpaper64.exe", "steam.exe",
                                                "msmpeng.exe", "eldenring.exe")}

# 5) теки Steam: абсолютний installdir чи «..» — не гра
lib = tempfile.mkdtemp(prefix="oxs_")
apps = os.path.join(lib, "steamapps")
os.makedirs(os.path.join(apps, "common", "Good"))
evil = tempfile.mkdtemp(prefix="oxe_")
for i, inst in enumerate(("Good", evil, "..\\..\\Windows")):
    with open(os.path.join(apps, f"appmanifest_{100 + i}.acf"), "w", encoding="utf-8") as f:
        f.write('"AppState"\n{\n"appid" "%d"\n"name" "G%d"\n"installdir" "%s"\n}\n'
                % (100 + i, i, inst.replace("\\", "\\\\")))
out["steam"] = sorted(g["name"] for g in MG.steam_games(lib))
print("RESULT " + json.dumps(out))
