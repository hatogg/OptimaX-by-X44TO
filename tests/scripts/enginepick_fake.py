"""Автоматичний підбір режиму для ігор на майнінговій карті (7.9) на фальшивій Windows: рушій і API за файлами гри,
справжнє застосування через журнал відкату, перехід до наступного режиму після перевірки чи падіння, вибір користувача.

Запуск: FAKE_TARGET=tests/scripts/enginepick_fake.py python tests/scripts/fake_windows.py --out DIR"""
import hashlib
import json
import os
import struct
import sys
import tempfile
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import engine as E  # noqa: E402
import features as F  # noqa: E402
import gamedb as DB  # noqa: E402
import hardware as H  # noqa: E402
import mining as MG  # noqa: E402
from _pe import write_pe  # noqa: E402

R, LOG = {}, []
log = LOG.append
hw = H._from_demo("mining")
F.CFG["games"], F.CFG["gpu_probe"] = [], None
root = tempfile.mkdtemp(prefix="games_")


def game(name, exe, *imps, arch="x64", files=None):
    d = os.path.join(root, name)
    p = os.path.join(d, *exe.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    write_pe(p, "kernel32.dll", *imps, pe32=arch == "x86")
    for rel, data in (files or {}).items():
        f = os.path.join(d, *rel.split("/"))
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, "wb") as fh:
            fh.write(data)
    F.add_game(p)
    return name


unity = b"\0" * 20 + b"2021.3.16f1\0"
game("NewUnity", "NewUnity.exe", files={"UnityPlayer.dll": b"MZ", "NewUnity_Data/globalgamemanagers": unity})
# старий Unity: exe імпортує opengl32.dll, а малює на DirectX 11 — Mesa йому не потрібна
game("OldUnity", "OldUnity.exe", "opengl32.dll", files={"OldUnity_Data/globalgamemanagers": b"\0" * 20 + b"5.6.1f1\0"})
game("Godot4", "Godot4.exe", "opengl32.dll", files={"Godot4.pck": b"GDPC" + struct.pack("<IIII", 2, 4, 2, 1)})
game("Xna", "Xna.exe", "mscoree.dll", arch="x86", files={})
with open(os.path.join(root, "Xna", "Xna.exe"), "ab") as fh:
    fh.write(b"\0Microsoft.Xna.Framework\0")
game("Hidden", "Hidden.exe", files={})  # сам вантажить d3d9.dll
with open(os.path.join(root, "Hidden", "Hidden.exe"), "ab") as fh:
    fh.write(b"\0Direct3DCreate9\0")
game("Guarded", "Guarded.exe", "d3d9.dll", files={"EasyAntiCheat/x.txt": b""})
game("Mine", "Mine.exe", "d3d11.dll")

pack = tempfile.mkdtemp(prefix="pack_")


def layer(kind, names):
    fs = {f"{a}/{n}": f"{kind} {a} {n}".encode() for a in ("x64", "x86") for n in names}
    z = os.path.join(pack, kind + ".zip")
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr(kind + ".json", json.dumps({kind: "2.6.2", "files": {n: hashlib.sha256(b).hexdigest()
                                                                         for n, b in fs.items()}}))
        for n, b in fs.items():
            zf.writestr(n, b)
    MG.install_zip(z, log, kind)


def state(gs):
    return {g["name"]: dict(engine=MG.engine_text(g), api=g["exes"][0]["api"], mode=MG.current_mode(g),
                            by=MG.profile(g).get("by"), why=MG.profile(g).get("why"),
                            dlls=sorted(n for n in os.listdir(g["dir"]) if n in MG.DXVK_FILES + ["opengl32.dll"]))
            for g in gs}


MG.DXVK_FILES = list(MG.DXVK_FILES)
gs = MG.discover()
by = {g["name"]: g for g in gs}
MG.apply_mode(by["Mine"], "original", log, hw)
R["no_layer"] = MG.autopick_all(log, hw, gs)
R["no_layer_state"] = state(gs)
layer("dxvk", MG.DXVK_FILES)
layer("mesa", ("opengl32.dll", "libgallium_wgl.dll"))
R["all"] = MG.autopick_all(log, hw, gs)
R["state"] = state(gs)
R["again"] = MG.autopick_all(log, hw, gs)["changed"]


def played(name, verdict, crash=False):
    g = by[name]
    if verdict:
        MG.record_check(g, {"verdict": verdict, "path": dict(apis=["dx11"], layer="", drivers={}, known=True),
                            "path_text": "DirectX 11 · Intel"})
    F.CFG.merge("mining", {"guard_seen": 1})
    ts = int(time.time()) + 5
    crashes = [dict(ts=ts, app=name + ".exe", path=g["exes"][0]["path"])] if crash else []
    real, MG.app_crashes = MG.app_crashes, lambda _s: crashes
    try:
        r = MG.after_game(log, hw, gs, {name + ".exe"})
    finally:
        MG.app_crashes = real
    return dict(state([g])[name], acted=[[a["step"], a["why"], a.get("mode")] for a in r["acted"]],
                text=[MG.guard_text(a) for a in r["acted"]])


R["mining_stays"] = played("OldUnity", "mining")
R["igpu_next"] = played("NewUnity", "igpu")
R["igpu_path"] = DB.verified(by["NewUnity"])["path"]
R["crash_uncap"] = played("NewUnity", "", crash=True)
MG.set_profile(by["NewUnity"], applied=0, guard=None)
R["crash_back"] = played("NewUnity", "", crash=True)
R["user_kept"] = played("Mine", "igpu")
R["godot_next"] = played("Godot4", "igpu")
R["force"] = dict(MG.autopick(by["Mine"], log, hw, force=True), by=MG.profile(by["Mine"]).get("by"))
MG.revert(log)
R["left"], R["reverted"] = MG.our_ids(), state(gs)
R["auto_off"] = (F.CFG["mining"] or {}).get("auto")
print("RESULT " + json.dumps(R, ensure_ascii=False, default=str), flush=True)
