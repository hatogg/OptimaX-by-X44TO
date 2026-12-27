"""
OptimaX — життєвий цикл програми: одна копія (друга лише показує вікно першої), службові режими для
інсталятора (--uninstall, --revert-all, --set-autostart), визначення встановленої версії.
"""
from __future__ import annotations

import optimax_path  # корінь репозиторію (запуск із вихідного коду)
import ctypes
import os
import sys
import time

import engine as E
import features as F
from i18n import tr

MUTEX_NAMES = ("OptimaX_X44TO", "Global\\OptimaX_X44TO")  # ці ж імена — AppMutex в інсталяторі
SOCKET_NAME = "OptimaX-X44TO-ui"
WAIT_OBJECT_0, WAIT_ABANDONED = 0x0, 0x80
_handles: list = []


def app_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return optimax_path.ROOT  # 7.5.3: модуль лежить у папці, корінь — вище


def is_installed() -> bool:
    """Встановлено інсталятором (поруч є деінсталятор), а не портативна копія."""
    return os.path.exists(os.path.join(app_dir(), "unins000.exe"))


def acquire_instance(wait_s: float = 0.0) -> bool:
    """True — ми єдина копія. wait_s — скільки чекати, поки попередня копія закриється (після перезапуску)."""
    if not E.IS_WIN:
        return True
    k32 = ctypes.windll.kernel32
    k32.CreateMutexW.restype = ctypes.c_void_p
    k32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    owned = True
    for name in MUTEX_NAMES:
        h = k32.CreateMutexW(None, False, name)
        if not h:
            continue  # Global\ може бути недоступний без прав — тоді достатньо локального
        _handles.append(h)
        rc = k32.WaitForSingleObject(h, int(wait_s * 1000))
        if rc not in (WAIT_OBJECT_0, WAIT_ABANDONED):
            owned = False
    return owned


COMMANDS = {b"profile:eco": "eco", b"profile:perf": "perf"}  # 7.6: ярлики «Еко» / «Продуктивність»


def notify_running(wait_s: float = 4.0, msg: bytes = b"show") -> bool:
    """Просить уже запущену копію показати вікно (або виконати команду з COMMANDS). 7.4: перша копія відкриває
    сервер лише після першого кадру — якщо її запустили щойно, чекаємо до wait_s, а не відкриваємо другу копію."""
    try:
        from PyQt6.QtNetwork import QLocalSocket
    except ImportError:
        return False
    if E.IS_WIN:
        try:
            ctypes.windll.user32.AllowSetForegroundWindow(-1)  # ASFW_ANY: перша копія зможе вийти на передній план
        except Exception:
            pass
    end = time.monotonic() + wait_s
    while True:
        s = QLocalSocket()
        s.connectToServer(SOCKET_NAME)
        if s.waitForConnected(1500):
            break
        if time.monotonic() >= end:
            return False
        time.sleep(0.2)
    s.write(msg if msg in COMMANDS else b"show")
    s.waitForBytesWritten(1000)
    s.disconnectFromServer()
    return True


def start_server(on_show, on_command=None):
    """Слухає запити інших копій. -> об'єкт сервера (тримайте посилання) або None. 7.6: on_command(назва) —
    команда з COMMANDS; будь-що інше (і від будь-якої програми) — лише «показати вікно»."""
    try:
        from PyQt6.QtNetwork import QLocalServer
    except ImportError:
        return None
    srv = QLocalServer()
    QLocalServer.removeServer(SOCKET_NAME)
    if not srv.listen(SOCKET_NAME):
        return None

    def incoming():
        while srv.hasPendingConnections():
            c = srv.nextPendingConnection()
            c.waitForReadyRead(300)
            data = bytes(c.readAll()).strip()
            c.disconnectFromServer()
            cmd = COMMANDS.get(data)
            if cmd and on_command is not None:
                on_command(cmd)
            else:
                on_show()
    srv.newConnection.connect(incoming)
    return srv


# ───────────────────────── службові режими для інсталятора ─────────────────────────
TASKS = ("OptimaX", "OptimaX Trial", "OptimaX Maintenance", "OptimaX DNS", "OptimaX Safety", "OptimaX Smart",
         "OptimaX Eco", "OptimaX Performance",  # 7.6: ярлики «Еко» / «Продуктивність»
         E.USER_TASK)  # остання — одноразова (engine.start_as_user); лишається, лише якщо її не вдалося видалити


def uninstall_cleanup(revert: bool, log) -> dict:
    """Перед видаленням: (за бажанням) відкотити всі зміни, повернути режим гри, прибрати задачі планувальника."""
    res = {"undone": 0}
    log(f"{E.APP_TITLE} {E.VERSION} — {tr('lc.cleanup')}")
    # 7.9 (аудит): OptimaX упала посеред зміни, і її видаляють, не запускаючи знову: запис «напівзастосованого» — лише
    # в попередньому записі журналу. Без цього «відкотити все» його не бачило, а інсталятор стирав
    E.recover_interrupted(log)
    try:  # 7.9 (аудит): OptimaX вбили посеред гри з профілем (схема, насиченість, екрани) чи пробною частотою
        import gameprof as GP
        if GP.needs_recovery():
            GP.MANAGER.recover(log)
        import display as DSP
        if DSP.pending():
            DSP.revert_pending(log)
    except Exception as e:  # noqa: BLE001
        log(f"recover: {type(e).__name__}: {e}")
    import wuhold as WU
    # 7.8: і зсунутий режимом гри період активності Windows Update (запис у журналі лишився після збою повернення) —
    # «тимчасове на час гри» не має пережити видалення OptimaX, навіть якщо інші зміни лишаються
    if F.CFG["booster_state"] or WU.pending():
        F.BOOSTER.stop(log)
    # 7.9 (аудит): що режим гри не зміг повернути (схема, служби, сповіщення) — остання нагода: фонових спроб більше не
    # буде. Лічильник спроб — спочатку: на десятій retry_left забув би невдачу, а тут її треба порахувати
    left = F.CFG["booster_left"]
    if isinstance(left, dict):
        F.CFG["booster_left"] = dict(left, tries=0)
        F.BOOSTER.retry_left(log)
    try:  # 7.8 (аудит): «Еко» — теж тимчасовий режим: ліміт відеокарти й частота екрана поза журналом не мають
        import ecomode as ECO  # лишитися після видалення OptimaX
        if F.CFG["eco_state"] or ECO.active():
            ECO.disable(F.CFG, log)
    except Exception as e:  # noqa: BLE001
        log(f"eco: {e}")
    try:
        import power as PW
        PW.restore_user_rate(log)
    except Exception as e:  # noqa: BLE001
        log(f"refresh rate: {e}")
    try:  # 7.9: «Звук» без OptimaX керувати нічим, а його файли інсталятор видаляє — прибираємо завжди
        import soundengine as SE
        SE.disable(log)
    except Exception as e:  # noqa: BLE001
        log(f"sound: {e}")
    if revert and E.JOURNAL.count():
        res.update(E.undo_ids(E.JOURNAL.newest_first(), log))
    try:  # блокування реклами: зупинити фільтр і повернути DNS адаптерів
        import adblock as AB
        AB.Backend(F.CFG).uninstall(log)
    except Exception as e:
        log(f"adblock: {e}")
    lim = F.CFG["charge_limit"]
    if isinstance(lim, dict) and lim.get("method"):
        import power as PW
        # 7.1.1: метод із settings.json — лише дані: тільки відомий і тільки якщо його знову знайдено на цьому ПК
        if lim["method"] in PW.METHODS and PW.method_available(lim["method"]):
            PW.set_charge_limit(lim["method"], 100, log)
        F.CFG["charge_limit"] = None
    for name in TASKS:
        E.run(["schtasks", "/Delete", "/TN", name, "/F"], 20, log)
    try:  # 7.6: ярлики «Еко» / «Продуктивність» на робочому столі (задачі вже прибрано вище)
        import ecomode as ECO
        ECO.remove_links(log)
    except Exception as e:  # noqa: BLE001
        log(f"eco: {e}")
    try:  # монітор на телефоні: правило брандмауера
        import phonemon as PH
        PH.cleanup()
    except Exception as e:
        log(f"phone: {e}")
    for key in ("trial",):
        F.CFG[key] = None
    s = F.CFG["schedule"] or {}
    s["enabled"] = False
    F.CFG["schedule"] = s
    # 6.14: зміни, яких не відкотили, — інсталятор тоді не видалить журнал і аварійний відкат (OX-021)
    # 7.5.1: журнал не прочитався — невідомо, що лишилося; інсталятор не має видаляти ні журнал, ні Rescue
    res["left"] = E.JOURNAL.count() or (1 if E.JOURNAL.unreadable or E.JOURNAL.interrupted() else 0)
    left = F.CFG["booster_left"]
    if isinstance(left, dict):
        svc = left.get("services")
        res["left"] += (len(svc) if isinstance(svc, list) else 0) + bool(left.get("plan")) + ("dnd" in left)
    if res["left"]:
        try:  # аварійний відкат має відповідати журналу, бо лишиться єдиним способом повернути зміни
            import rescue as RS
            RS.write_rescue()
        except Exception as e:  # noqa: BLE001
            log(f"rescue: {e}")
    else:
        try:  # 7.9 (аудит 2): журнал було втрачено — ті зміни пам'ятає лише збережений аварійний відкат
            import rescue as RS
            res["left"] = len(RS.kept_copies())
        except Exception as e:  # noqa: BLE001
            log(f"rescue: {e}")
    log(tr("lc.cleanup_done", n=res.get("undone", 0)))
    return res


PENDING_RC = 3  # код виходу --uninstall: у журналі лишилися невідкочені зміни (OptimaX.iss це перевіряє)


def run_cli(argv) -> int:
    """Режими без вікна. -> код виходу або None, якщо треба запускати інтерфейс."""
    lines = []

    def log(s):
        lines.append(str(s))
    code = None
    if "--uninstall" in argv:
        res = uninstall_cleanup("--revert-all" in argv, log)
        code = PENDING_RC if res.get("left") else 0
    elif "--set-autostart" in argv or "--no-autostart" in argv:
        code = 0 if F.set_autostart("--set-autostart" in argv, log) else 1
    if code is not None:
        try:
            # 7.1.1: у захищену папку (admin_dir), а не в %TEMP% користувача: там на місці файлу могло стояти
            # посилання, і інсталятор з правами адміністратора дописував би в чужий файл
            path = os.path.join(E.admin_dir("logs"), "OptimaX-setup.log")
            with open(path, "a", encoding="utf-8") as f:
                f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(argv[1:]) + "\n" + "\n".join(lines) + "\n")
        except (OSError, ValueError):
            pass
    return code
