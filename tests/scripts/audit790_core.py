"""Повний аудит 7.9, ядро, на фальшивій Windows (FAKE_TARGET для fake_windows.py): відкат змін, що пишуть те саме
значення; «не вдалося» замість «готово»; схема живлення, яку не вдалося прочитати; відмова bcdedit."""
import json
import os
import sys
import time

import engine as E
import ecomode as ECO
import hardware as H
import rescue as RS

LOG = []
HW = {"build": 26100, "ram_gb": 16, "ssd": True}
R = {}
FAKE = E.run.__globals__  # стан фальшивої Windows: SCHEMES, PW, BCD
run0, ps0 = E.run, E.ps


def log(*a):
    LOG.append(str(a[0]) if a else "")


def apply(*ids, hw=HW):
    return E.apply_tweaks([E.BY_ID[i] if isinstance(i, str) else i for i in ids], log, hw=hw, header=False)


def text(cmd):
    return cmd if isinstance(cmd, str) else " ".join(cmd)


def failing(part, rc, out):
    def run(cmd, *a, **k):
        return (rc, out) if part in text(cmd) else run0(cmd, *a, **k)
    return run


def pol():
    v = E.reg_get(E.LOCK_KEY, "ActivePowerScheme")
    return v and v[1]


# 1. закріплення схеми → Ultimate → відкат закріплення → відкат Ultimate: політики не лишається
apply("lock_power")
apply("ultimate_power")
E.undo_ids(["lock_power"], log)
R["lock_after_first"] = pol()
E.undo_ids(["ultimate_power"], log)
R["lock_end"] = [pol(), E.active_scheme() == E.BALANCED, list(E.JOURNAL.data["applied"])]

# 2. Eco → пауза оновлень → вимкнути Eco → відкотити паузу
wu = lambda: (E.reg_get(E.WUX, "PauseUpdatesExpiryTime") or (0, None))[1]
apply(ECO.tweak())
apply("wu_pause")
held = wu()
E.undo_ids([ECO.ECO_ID], log)
R["wu_kept"] = wu() == held and held is not None
E.undo_ids(["wu_pause"], log)
R["wu_end"] = [wu(), E.JOURNAL.has("wu_pause")]

# 3. MSI Mode двома шляхами
dev = {"id": r"PCI\VEN_10DE&DEV_2786\4&1", "name": "GPU", "cls": "Display"}
pnp0 = E.pnp_devices
E.pnp_devices = lambda *_a, **_k: [dev]
key = E.msi_key(dev["id"])
off = H.msi_tweak(dev, False)
apply("msi_gpu")
apply(off)
E.undo_ids(["msi_gpu"], log)
R["msi_kept"] = E.reg_get(key, "MSISupported")[1]
E.undo_ids([off.id], log)
R["msi_end"] = E.reg_get(key, "MSISupported")
E.pnp_devices = pnp0

# 4. Recall, якого й так немає, відкат не вмикає; запити, що не відповіли, — «не вдалося», а не «готово»
E.ps = lambda code, *a, **k: ((0, "DisabledWithPayloadRemoved") if "Get-WindowsOptionalFeature" in code else
                              (E.TIMEOUT_RC, "[TIMEOUT]") if "Get-PnpDevice" in code else ps0(code, *a, **k))
apply("ai_recall")
R["recall_undo"] = [u["c"] for u in E.JOURNAL.get("ai_recall")["undo"] if u["t"] == "cmd"]
R["msi_timeout"] = apply("msi_gpu")["status"]["msi_gpu"]
E.ps = ps0
E.run = failing("/qh", E.TIMEOUT_RC, "[TIMEOUT]")
R["pw_timeout"] = apply("usb_suspend")["status"]["usb_suspend"]

# 5. активна схема не прочиталася: чужа схема лишається, зміна — «не вдалося»
oem = "11111111-2222-3333-4444-555555555555"
FAKE["SCHEMES"][oem] = "OEM Turbo"
FAKE["PW"]["active"] = oem
E.run = failing("getactivescheme", E.TIMEOUT_RC, "[TIMEOUT]")
res = [apply(i)["status"][i] for i in ("pcie_aspm", "ultimate_power", "lock_power")]
E.run = run0
R["scheme_unread"] = [FAKE["PW"]["active"] == oem, res, pol()]

# 6. bcdedit відмовив — запис лишається
apply("dynamic_tick")
E.run = failing("deletevalue", 1, "Access is denied.")
R["bcd_denied"] = [E.undo_ids(["dynamic_tick"], log)["partial"], E.JOURNAL.has("dynamic_tick")]
E.run = run0
E.undo_ids(["dynamic_tick"], log)
R["bcd_end"] = [FAKE["BCD"].get("disabledynamictick"), E.JOURNAL.has("dynamic_tick")]

# 7. SysMain на ПК із 8 ГБ лишається; обслуговування не чіпає щойно створених файлів
R["sysmain_8"] = [E.dyn_sysmain(E.Ctx(log, hw={"ssd": True, "ram_gb": 7.9})),
                  len(E.dyn_sysmain(E.Ctx(log, hw={"ssd": True, "ram_gb": 16})))]
R["rescue"] = [RS.undo_lines({"t": "reg", "p": r"HKLM\SOFTWARE\X", "n": "B", "old": o})[0][:4]
               for o in ([3, None], [0, {"hex": "01"}], [0, None])]
print("RESULT " + json.dumps(R))
sys.stdout.flush()
os._exit(0)
