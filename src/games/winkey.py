"""
OptimaX 7.6 — блокування клавіші Win у грі (перемикач режиму гри).

Як це працює:
• Лише поки увімкнено режим гри і перемикач «Блокувати Win». Нічого не пишеться в реєстр чи журнал: це не налаштування
  Windows, а низькорівневий гачок клавіатури (WH_KEYBOARD_LL) у самій OptimaX. OptimaX закрилася чи впала — гачок
  зникає разом із нею, Win знову працює.
• Блокуються лише ліва й права Win і лише тоді, коли на передньому плані гра (те саме визначення, що в FPS-оверлея:
  вікно на весь монітор, гра з бібліотеки чи «Моїх ігор», віконна гра з папки ігор). У браузері, провіднику, на
  робочому столі Win працює як завжди. Win+L Windows не дає перехопити жодній програмі — блокування екрана лишається.
• Гачок, що не встиг відповісти, Windows мовчки знімає й програмі про це не каже (документація LowLevelKeyboardProc).
  Під важкою грою (ARC Raiders на Windows 11) блокування так і зникало, хоча OptimaX вважала його ввімкненим. Тому
  7.9: гачок ставиться наново щоразу, коли гра виходить наперед (вхід у гру, Alt+Tab назад), а не посеред неї; його
  потік — найвищого пріоритету, а Windows 11 не пригальмовує OptimaX у треї, поки він діє.
• Решта клавіш одразу йде далі (CallNextHookEx) — гачок нічого не записує й не зберігає.
"""
from __future__ import annotations

import ctypes
import sys
import threading
import time

import engine as E

WH_KEYBOARD_LL = 13
WM_QUIT, WM_TIMER = 0x0012, 0x0113
LLKHF_INJECTED = 0x10
LLKHF_UP = 0x80  # KBDLLHOOKSTRUCT.flags: клавішу відпущено
WIN_KEYS = (0x5B, 0x5C)  # VK_LWIN, VK_RWIN
PROBE_S = 0.5  # чи на передньому плані гра — перевіряє окремий потік, гачок лише читає готову відповідь
TICK_MS = 500
SWITCH_S = 0.001  # поки гачок стоїть, Python частіше віддає GIL — натискання не чекає інших потоків OptimaX


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("vkCode", ctypes.c_ulong), ("scanCode", ctypes.c_ulong), ("flags", ctypes.c_ulong),
                ("time", ctypes.c_ulong), ("dwExtraInfo", ctypes.c_size_t)]


def should_block(vk: int, flags: int, game_in_front: bool) -> bool:
    """Чи ковтнути натискання: лише Win, лише справжня клавіатура (не програмне натискання), лише в грі."""
    return int(vk) in WIN_KEYS and not (int(flags) & LLKHF_INJECTED) and bool(game_in_front)


_KNOWN = [0.0, set()]


def game_in_front() -> bool:
    try:
        import overlay as OV
        import features as F
        if time.monotonic() - _KNOWN[0] > 60:
            _KNOWN[:] = [time.monotonic(), OV.known_games()]
        fg = OV.foreground()
        if fg and not fg.get("exe"):  # античіт не дав дізнатися назву процесу: вікно на весь монітор — гра
            return bool(fg.get("full"))
        return bool(fg) and OV.is_game(fg, _KNOWN[1], dict(F.CFG["overlay"] or {}, auto=True))
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        return False  # не знаємо, чи це гра — Win не блокуємо


class Blocker:
    def __init__(self, probe=game_in_front):
        self.probe = probe
        self.thread = None
        self.tid = 0
        self.hooked = False
        self.blocked = 0
        self.hook = None
        self.error = ""
        self.front = False
        self._switch = None
        self._lock = threading.Lock()

    @property
    def active(self) -> bool:
        return bool(self.hooked and self.thread and self.thread.is_alive())

    def _watch(self) -> None:
        """7.6 (аудит): визначення гри (вікно, шлях процесу, бібліотека) — тут, а не в гачку: гачок, що думає довше
        ~1 с, Windows мовчки знімає, а кожна клавіша чекала б на ці перевірки."""
        while self.hooked:
            try:
                self.front = bool(self.probe())
            except Exception as e:  # noqa: BLE001 — не знаємо, чи це гра: Win не блокуємо
                self.front = False
                self.error = self.error or f"{type(e).__name__}: {e}"
            time.sleep(PROBE_S)

    def start(self) -> bool:
        with self._lock:
            if not E.IS_WIN or self.active:
                return self.active
            ready = threading.Event()
            self.thread = threading.Thread(target=self._run, args=(ready,), name="OptimaX Win key", daemon=True)
            self.thread.start()
            ready.wait(2)
            return self.active

    def stop(self) -> None:
        with self._lock:
            if self.active and self.tid:
                ctypes.windll.user32.PostThreadMessageW(self.tid, WM_QUIT, 0, 0)
                self.thread.join(2)
            self.thread, self.tid, self.hooked = None, 0, False

    def _run(self, ready: threading.Event) -> None:
        import ctypes.wintypes as W
        u = ctypes.windll.user32
        k32 = ctypes.windll.kernel32
        proto = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, ctypes.c_size_t, ctypes.c_ssize_t)
        u.SetWindowsHookExW.restype = ctypes.c_void_p
        u.SetWindowsHookExW.argtypes = [ctypes.c_int, proto, ctypes.c_void_p, ctypes.c_ulong]
        u.CallNextHookEx.restype = ctypes.c_ssize_t
        u.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_size_t, ctypes.c_ssize_t]
        u.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]
        k32.GetModuleHandleW.restype = ctypes.c_void_p
        u.SetTimer.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint, ctypes.c_void_p]
        u.SetTimer.restype = ctypes.c_size_t
        u.KillTimer.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
        k32.GetCurrentThread.restype = ctypes.c_void_p
        k32.SetThreadPriority.argtypes = [ctypes.c_void_p, ctypes.c_int]

        swallowed = set()  # 7.8 (аудит): Win, чиє натискання ми ковтнули, — лише їхнє відпускання ковтаємо теж

        def proc(code, wparam, lparam):
            try:
                if code == 0 and lparam:
                    k = KBDLLHOOKSTRUCT.from_address(lparam)
                    if k.vkCode in WIN_KEYS:
                        if k.flags & LLKHF_UP:
                            # відпускання, натискання якого пройшло (гра вийшла наперед, поки Win тримали), не
                            # ковтаємо: інакше Windows вважала б Win затиснутою, і W/A/S/D у грі ставали Win+W/A/S/D
                            if k.vkCode in swallowed:
                                swallowed.discard(k.vkCode)
                                return 1
                        elif should_block(k.vkCode, k.flags, self.front):
                            swallowed.add(k.vkCode)
                            self.blocked += 1
                            return 1
                        else:
                            # аудит 7.8: це натискання (чи автоповтор) пройшло у Windows — її відпускання теж має
                            # пройти, навіть якщо попереднє натискання ми ковтнули (гра втратила фокус посеред)
                            swallowed.discard(k.vkCode)
            # виняток у колбеку Windows не має ламати клавіатуру: записуємо й пропускаємо клавішу далі
            except Exception as e:  # noqa: BLE001
                self.error = self.error or f"{type(e).__name__}: {e}"
            return u.CallNextHookEx(None, code, wparam, lparam)

        cb = proto(proc)  # посилання тримаємо до кінця потоку — інакше збирач сміття прибере колбек
        self.tid = k32.GetCurrentThreadId()
        mod = k32.GetModuleHandleW(None)
        k32.SetThreadPriority(k32.GetCurrentThread(), 15)  # THREAD_PRIORITY_TIME_CRITICAL: потік майже весь час спить

        def rehook() -> None:
            """Новий гачок — до зняття старого, тож проміжку без блокування немає."""
            new = u.SetWindowsHookExW(WH_KEYBOARD_LL, cb, mod, 0)
            if new:
                if self.hook:
                    u.UnhookWindowsHookEx(self.hook)
                self.hook = new

        self.hook = None
        rehook()
        self.hooked = hooked = bool(self.hook)
        if hooked:
            E.no_throttle(E.THROTTLE_SPEED)
            self._switch = sys.getswitchinterval()
            sys.setswitchinterval(SWITCH_S)
            threading.Thread(target=self._watch, name="OptimaX Win key game", daemon=True).start()
        ready.set()
        if not hooked:
            return
        timer = u.SetTimer(None, 0, TICK_MS, None)
        was = False
        try:
            msg = W.MSG()
            while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == WM_TIMER:
                    front = self.front
                    if front and not was:  # чи Windows не зняла гачок, дізнатися не можна — ставимо наново
                        rehook()
                    was = front
                    continue
                u.TranslateMessage(ctypes.byref(msg))
                u.DispatchMessageW(ctypes.byref(msg))
        finally:
            u.KillTimer(None, timer)
            u.UnhookWindowsHookEx(self.hook)
            E.no_throttle(E.THROTTLE_SPEED, False)
            self.hooked = False
            self.front = False
            if self._switch:
                sys.setswitchinterval(self._switch)
            del cb


BLOCKER = Blocker()
