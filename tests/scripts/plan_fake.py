"""7.6: відкат «Максимального плану живлення» на фальшивій Windows: попередньої схеми вже немає, схему закріплено
політикою (lock_power) під час відкату й повторного застосування (як у розумній оптимізації), схему Ultimate
видалив сам користувач.

Запуск: FAKE_TARGET=tests/scripts/plan_fake.py python tests/scripts/fake_windows.py --out DIR"""
import json
import os
import sys

import engine as E  # noqa: E402

G = E.run.__globals__
assert "PW" in G, "run me via tests/scripts/fake_windows.py"
SCHEMES, PW, REG = G["SCHEMES"], G["PW"], G["REG"]
HIGH = E.HIGH_PERF
R = {}
LOG = []


def log(*a):
    LOG.append(" ".join(map(str, a)))


def policy():
    v = (REG.get(E.LOCK_KEY.lower()) or {"values": {}})["values"].get("activepowerscheme")
    return v[2] if v else None


def apply(*ids):
    return E.apply_tweaks([E.BY_ID[i] for i in ids], log, header=False)


# 1. попередньої схеми вже немає
PW["active"] = HIGH
apply("ultimate_power")
ult = PW["active"]
name = SCHEMES.pop(HIGH)
r = E.undo_ids(["ultimate_power"], log)
R["gone"] = {"journal": E.JOURNAL.has("ultimate_power"), "active": PW["active"], "ult_left": ult in SCHEMES,
             "fail": r.get("fail") or r.get("partial")}
SCHEMES[HIGH] = name

# 2. закріплена схема: відкат і повторне застосування Ultimate, як у розумній оптимізації
PW["active"] = HIGH
apply("ultimate_power", "lock_power")
R["lock_applied"] = [PW["active"], policy()]
E.undo_ids(["ultimate_power"], log)
R["lock_undo"] = [E.JOURNAL.has("ultimate_power"), PW["active"], policy()]
apply("ultimate_power")
R["lock_re"] = [E.JOURNAL.has("ultimate_power"), PW["active"], policy(), PW["active"] in SCHEMES]
E.undo_ids(["ultimate_power"], log)
R["lock_undo2"] = [E.JOURNAL.has("ultimate_power"), PW["active"], policy()]
apply("ultimate_power")
E.undo_ids(["lock_power", "ultimate_power"], log)
R["lock_end"] = [E.JOURNAL.has("ultimate_power"), E.JOURNAL.has("lock_power"), PW["active"], policy()]

# 3. схему Ultimate видалив сам користувач (і ввімкнув свою)
apply("ultimate_power")
ult = PW["active"]
PW["active"] = HIGH
SCHEMES.pop(ult)
r = E.undo_ids(["ultimate_power"], log)
R["user_deleted"] = {"journal": E.JOURNAL.has("ultimate_power"), "active": PW["active"],
                     "fail": r.get("fail") or r.get("partial")}

# 4. після перезавантаження служба живлення тримає закріплення з реєстру (gpupdate / запуск Windows), а
# follow_lock переписав лише значення — powercfg -setactive: «Group policy override settings exist» (звіт 7.6.0)
PW["active"] = HIGH
apply("ultimate_power", "lock_power")
PW["gp"] = PW["active"]  # «перезавантаження»
r = E.undo_ids(["ultimate_power"], log)
R["gp_refresh"] = [E.JOURNAL.has("ultimate_power"), PW["active"], policy(), PW["gp"], r.get("fail") or r.get("partial")]
E.undo_ids(["lock_power"], log)
PW["gp"] = None

# 5. те саме, але Windows перечитує закріплення лише під час запуску: чесне «після перезавантаження»
PW["active"] = HIGH
apply("ultimate_power", "lock_power")
PW["gp"] = PW["active"]
PW["gp_refresh"] = False
n = len(LOG)
r = E.undo_ids(["ultimate_power"], log)
R["gp_reboot"] = [E.JOURNAL.has("ultimate_power"), policy(), bool(r.get("fail") or r.get("partial")),
                  any("перезавантаження" in x or "restart" in x for x in LOG[n:])]
PW["gp"] = PW["active"] = policy()  # справжнє перезавантаження
r = E.undo_ids(["ultimate_power"], log)
R["gp_reboot_after"] = [E.JOURNAL.has("ultimate_power"), PW["active"], r.get("fail") or r.get("partial")]
E.undo_ids(["lock_power"], log)
PW["gp"], PW["gp_refresh"] = None, True

# 6. схему тримає чужа політика (не значення lock_power) — OptimaX її не чіпає й каже про це
PW["active"] = HIGH
apply("ultimate_power")
PW["gp"], PW["gp_refresh"] = PW["active"], False
n = len(LOG)
r = E.undo_ids(["ultimate_power"], log)
R["gp_foreign"] = [E.JOURNAL.has("ultimate_power"), policy(), bool(r.get("fail") or r.get("partial")),
                   any("не OptimaX" in x or "not OptimaX" in x for x in LOG[n:])]
PW["gp"], PW["gp_refresh"] = None, True
E.undo_ids(["ultimate_power"], log)
R["gp_foreign_end"] = [E.JOURNAL.has("ultimate_power"), PW["active"]]

R["log_tail"] = LOG[-30:]
out_dir = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "."
with open(os.path.join(out_dir, "roundtrip.json"), "w", encoding="utf-8") as f:
    json.dump(R, f, ensure_ascii=False, indent=1, default=str)
print("RESULT ok")
