"""
OptimaX 7.9 — «Звук»: які навушники під'єднано й чому їх не видно.

Універсальні драйвери для навушників уже є в самій Windows: usbaudio (wdma_usb.inf, usbaudio2.inf) — для USB і приймачів
радіонавушників, Bluetooth — для A2DP і гарнітур. Чужих драйверів OptimaX не завантажує й не ставить: коли пристрій
під'єднано, а драйвер на ньому не працює, повертаємо йому саме драйвер Windows. Справні пристрої не чіпаємо.
"""
from __future__ import annotations

import ctypes
import os
import re
import time

import engine as E
import features as F
from i18n import tr

ENUM = "{a45c254e-df1c-4efd-8020-67d146a850e0},24"  # PKEY_Device_EnumeratorName
INST = "{b3f8fa53-0004-438e-9003-51a46e139bfc},2"  # шлях пристрою в дереві Windows
FORM = "{1da5d803-d492-4edd-8c23-e0c0ffee7f0e},0"  # PKEY_AudioEndpoint_FormFactor; 8, 9 — цифровий вихід, монітор
RADIO = re.compile(r"wireless|2[.,]4\s?g|dongle|receiver|lightspeed|hyperspeed|slipstream|radio|бездрот", re.I)
# пристрій під'єднано, а драйвера немає чи він не запустився; решта кодів (перезавантаження, ресурси) — не про драйвер
NO_DRIVER = {1, 3, 10, 18, 19, 28, 31, 32, 37, 39, 40, 41, 43, 48, 52}
MAYBE = {10, 43}  # «не запустився», «зупинено через збій»: часто минає після перезапуску, драйвер ні до чого
SERVICES = ("AudioEndpointBuilder", "Audiosrv", "bthserv")

PROBLEMS = r"""
@(Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { [int]$_.ConfigManagerErrorCode -ne 0 -and (
  $_.Class -in 'MEDIA','AudioEndpoint','Bluetooth' -or $_.InstanceId -like 'BTH*' -or
  ($_.CompatibleID -match '^USB\\Class_01')) } | Select-Object -First 20 | ForEach-Object {
  [pscustomobject]@{ id=$_.InstanceId; name=[string]$_.FriendlyName; code=[int]$_.ConfigManagerErrorCode;
    hw=[string](@($_.HardwareID)[0]); audio=[bool]($_.CompatibleID -match '^USB\\Class_01');
    v2=[bool]($_.CompatibleID -match '^USB\\Class_01.*Prot_20') } }) | ConvertTo-Json -Compress
"""


def link(props: str, name: str) -> str:
    """Як під'єднано: bt — Bluetooth, bt_call — Bluetooth у режимі дзвінка, radio, usb, display, wire, virtual, ""."""
    def val(k):
        v = E.reg_get(props, k)
        return str(v[1]).upper() if v else ""
    where = val(ENUM) + " " + val(INST)
    if "BTHHFENUM" in where or ("BTH" in where and re.search(r"hands-?free", name, re.I)):
        return "bt_call"
    if "BTH" in where:
        return "bt"
    if "USB" in where:
        return "radio" if RADIO.search(name) else "usb"
    if val(FORM) in ("8", "9"):
        return "display"
    if "HDAUDIO" in where or "INTELAUDIO" in where or "PCI" in where:
        return "wire"
    return "virtual" if "ROOT" in where or "SWD" in where else ""


def problems() -> list:
    """Звукові й Bluetooth-пристрої, які під'єднано, але Windows не змогла їх запустити."""
    r = E.ps_json(PROBLEMS, 60)
    r = [r] if isinstance(r, dict) else r if isinstance(r, list) else []
    return [x for x in r if isinstance(x, dict) and isinstance(x.get("id"), str) and isinstance(x.get("code"), int)]


def windows_driver(dev: dict, log) -> bool:
    """Поставити на пристрій власний драйвер Windows для USB-звуку (той, що вже лежить у папці INF)."""
    inf = os.path.join(E.SF.windows_dir(), "INF", "usbaudio2.inf" if dev.get("v2") else "wdma_usb.inf")
    if not dev.get("audio") or not str(dev.get("hw", "")).upper().startswith("USB\\") or not os.path.isfile(inf):
        return False
    nd, again = ctypes.WinDLL("newdev", use_last_error=True), ctypes.c_int()
    fn = nd.UpdateDriverForPlugAndPlayDevicesW
    fn.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_void_p]
    ok = bool(fn(None, dev["hw"], inf, 1, ctypes.byref(again)))  # INSTALLFLAG_FORCE: чужий драйвер, що не працює, — геть
    log(f"  · {os.path.basename(inf)} → {dev['hw']}: {'ok' if ok else ctypes.get_last_error()}")
    return ok


def find(log) -> dict:
    """«Не бачить навушники?»: служби, пошук нових пристроїв, драйвер Windows для тих, що не запустилися."""
    if not E.IS_WIN or E.DRY_RUN:
        log("  [dry-run] pnputil /scan-devices")
        return {"ok": True, "text": tr("snd.fd.fine")}
    said, generic = [], []  # generic — кому поставили драйвер Windows замість драйвера виробника
    for s in SERVICES:
        if E.svc_get_start(s) == "disabled":
            said.append(tr("snd.fd.svc", name=s))
        elif not F.service_running(s):
            E.run(["net", "start", s], 40, log)
    E.run(["pnputil", "/scan-devices"], 60, log)
    time.sleep(2)
    bad = problems()
    for d in bad:
        log(f"  · {d.get('name') or d['id']}: {d['code']}")
        if d["code"] == 22:
            continue  # вимкнено людиною в Диспетчері пристроїв
        if d["code"] in MAYBE:
            E.run(["pnputil", "/restart-device", d["id"]], 60, log)
            time.sleep(3)
            if d["id"] not in {x["id"] for x in problems()}:
                continue
        if d["code"] in NO_DRIVER and windows_driver(d, log):
            generic.append(d.get("name") or tr("snd.fd.noname"))
        else:
            E.run(["pnputil", "/restart-device", d["id"]], 60, log)
    if any(d["code"] != 22 for d in bad):
        time.sleep(3)
    left = {d["id"]: d for d in problems()} if bad else {}
    name = {d["id"]: d.get("name") or tr("snd.fd.noname") for d in bad}
    groups = (("fixed", [i for i in name if i not in left]), ("off", [i for i, d in left.items() if d["code"] == 22]),
              ("left", [i for i, d in left.items() if d["code"] != 22]))
    for k, ids in groups:
        if ids:
            said.append(tr(f"snd.fd.{k}", names=", ".join(dict.fromkeys(name.get(i, i) for i in ids))))
    if generic:
        said.append(tr("snd.fd.generic", names=", ".join(dict.fromkeys(generic))))
    return {"ok": not left, "text": " ".join(said) or tr("snd.fd.fine")}
