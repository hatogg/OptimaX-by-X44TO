"""7.7 на фальшивій Windows: dxvk.conf без ліміту кадрів поруч із DXVK (і в корені гри), чужий dxvk.conf не
чіпаємо; записи тестової збірки «VSync вимкнено в драйвері NVIDIA» assign відкочує; захист від падінь — спершу
прибирає «без ліміту», вдруге повертає гру до оригіналу; вибір режиму вручну все повертає.

Запуск: FAKE_TARGET=tests/scripts/dxvkconf_fake.py python tests/scripts/fake_windows.py --out DIR"""
import hashlib
import json
import os
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import engine as E  # noqa: E402
import features as F  # noqa: E402
import hardware as H  # noqa: E402
import mining as MG  # noqa: E402
from _pe import write_pe  # noqa: E402

R = {}
LOG = []
log = LOG.append
hw = H._from_demo("mining")
F.CFG["games"] = []
F.CFG["gpu_probe"] = None
root = tempfile.mkdtemp(prefix="games_")


def game(name, rel):
    p = os.path.join(root, name, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    write_pe(p, "kernel32.dll", "d3d9.dll", pe32=True)
    F.add_game(p)
    return os.path.join(root, name), p


def read(p):
    return open(p, "rb").read().decode() if os.path.exists(p) else None


classic_dir, classic_exe = game("Classic", "classic.exe")
old_dir, old_exe = game("Old", "bin/old.exe")
mine_dir, mine_exe = game("Mine", "mine.exe")
with open(os.path.join(mine_dir, "dxvk.conf"), "w", encoding="utf-8") as f:
    f.write("d3d9.samplerAnisotropy = 16\n")

pack = tempfile.mkdtemp(prefix="pack_")
dfiles = {f"{a}/{n}": f"dxvk {a} {n}".encode() for a in ("x64", "x86") for n in MG.DXVK_FILES}
dz = os.path.join(pack, "dxvk.zip")
with zipfile.ZipFile(dz, "w") as z:
    z.writestr("dxvk.json", json.dumps({"dxvk": "2.6.2",
                                        "files": {n: hashlib.sha256(b).hexdigest() for n, b in dfiles.items()}}))
    for n, b in dfiles.items():
        z.writestr(n, b)
MG.install_zip(dz, log, "dxvk")

R["text4"] = MG.conf_text(4)
R["text8"] = MG.conf_text(8)

games = MG.discover()
classic, old, mine = [next(g for g in games if g["exes"][0]["path"].lower() == x.lower())
                      for x in (classic_exe, old_exe, mine_exe)]
R["dirs"] = [g["dir"] for g in (classic, old, mine)]

# ── запис тестової збірки (VSync-off у драйвері) — assign його відкочує ──
t = E.Tweak(MG.NV_PREFIX + "classic.exe", "game", [E.R(r"HKCU\Software\OptimaXTest", "Vsync", 0)])
t._title = "test build"
E.apply_tweaks([t], log, header=False, by="mining")
R["nv_before"] = E.JOURNAL.has(MG.NV_PREFIX + "classic.exe")
MG.assign(log, hw, games)
R["nv_after"] = E.JOURNAL.has(MG.NV_PREFIX + "classic.exe")
R["nv_reg"] = E.reg_get(r"HKCU\Software\OptimaXTest", "Vsync")

# ── dxvk.conf разом із DXVK ──
for g in (classic, old, mine):
    MG.apply_mode(g, "auto", log, hw)
R["classic_conf"] = read(os.path.join(classic_dir, "dxvk.conf"))
R["old_conf"] = [read(os.path.join(old_dir, "bin", "dxvk.conf")) is not None,
                 read(os.path.join(old_dir, "dxvk.conf")) is not None]
# гра з магазину: dir — корінь гри, exe глибше (game\\bin\\…) — dxvk.conf і туди, і туди
st = MG.conf_tweak(dict(old, dir=old_dir), [os.path.join(old_dir, "bin")], log)
R["store_dests"] = [os.path.relpath(op[2], old_dir) for op in st.ops]
R["mine_conf"] = read(os.path.join(mine_dir, "dxvk.conf"))
R["mine_kept_log"] = any("dxvk.conf" in x and mine_dir.lower() in x.lower() for x in LOG)
R["ids"] = sorted(i.split(":")[1] for i in MG.our_ids() if i.startswith(MG.CONF_PREFIX))
R["valid"] = all(E.valid_undo(u) for i in MG.our_ids() for u in E.JOURNAL.get(i)["undo"])

# ── захист від падінь ──
R["first"] = MG.guard_scan(log, hw, (), crashes=[], games=games)
seen = int(F.CFG["mining"]["guard_seen"])
R["seen_set"] = seen > 0
ts = seen + 10
R["button"] = MG.guard_scan(log, hw, [dict(ts=ts, game_exe="classic.exe", category="button")], crashes=[],
                            games=games)
R["pc"] = MG.guard_scan(log, hw, [dict(ts=ts + 1, game_exe="classic.exe", category="power")], crashes=[],
                        games=games)
R["after_pc"] = {"conf": read(os.path.join(classic_dir, "dxvk.conf")),
                 "d3d9": read(os.path.join(classic_dir, "d3d9.dll")),
                 "uncap": MG.profile(classic).get("uncap"), "mode": MG.current_mode(classic)}
MG.assign(log, hw, games)
R["assign_keeps_off"] = read(os.path.join(classic_dir, "dxvk.conf"))
R["crash"] = MG.guard_scan(log, hw, (), crashes=[dict(ts=ts + 2, app="classic.exe")], games=games)
R["after_crash"] = {"d3d9": read(os.path.join(classic_dir, "d3d9.dll")), "mode": MG.current_mode(classic),
                    "guard": MG.profile(classic).get("guard", {}).get("step")}
R["old_crash"] = MG.guard_scan(log, hw, (), crashes=[dict(ts=ts - 100, app="old.exe")], games=games)
R["stranger"] = MG.guard_scan(log, hw, (), crashes=[dict(ts=ts + 3, app="notepad.exe")], games=games)
# аудит 7.7: відключення світла (power) без dxvk.conf — гру до оригіналу не повертаємо
MG.apply_mode(old, "native", log, hw)
R["power_no_conf"] = MG.guard_scan(log, hw, [dict(ts=ts + 4, game_exe="old.exe", category="power")], crashes=[],
                                   games=games)
# аудит 7.7: збій, старший за щойно вибраний режим, — не через нього
MG.set_profile(old, applied=ts + 100)
R["older_than_mode"] = MG.guard_scan(log, hw, (), crashes=[dict(ts=ts + 50, app="old.exe")], games=games)
R["old_mode"] = MG.current_mode(old)

# ── вибір режиму вручну: «без ліміту» знову ──
MG.apply_mode(classic, "auto", log, hw)
R["back"] = {"conf": read(os.path.join(classic_dir, "dxvk.conf")) is not None,
             "uncap": MG.profile(classic).get("uncap"), "mode": MG.current_mode(classic)}

# ── аудит 7.7: dxvk.conf відкотили вручну — фонове призначення не повертає його ──
E.undo_ids([MG.conf_id(classic)], log)
MG.assign(log, hw, games)
R["user_undo"] = {"conf": read(os.path.join(classic_dir, "dxvk.conf")), "uncap": MG.profile(classic).get("uncap")}

# ── «Повернути все» ──
MG.revert(log)
R["left"] = MG.our_ids()
R["final"] = [read(os.path.join(classic_dir, "dxvk.conf")), read(os.path.join(old_dir, "bin", "dxvk.conf")),
              read(os.path.join(old_dir, "dxvk.conf")), read(os.path.join(mine_dir, "dxvk.conf"))]

out_dir = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "."
with open(os.path.join(out_dir, "dxvkconf.json"), "w", encoding="utf-8") as f:
    json.dump(R, f, ensure_ascii=False, indent=1, default=str)
print("RESULT " + json.dumps(R, ensure_ascii=False, default=str), flush=True)
