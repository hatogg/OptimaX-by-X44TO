"""
OptimaX 7.6 — блокування клавіші Win у грі (перемикач режиму гри).

Як це працює:
• Лише поки увімкнено режим гри і перемикач «Блокувати Win». Нічого не пишеться в реєстр чи журнал: це не налаштування
  Windows, а низькорівневий гачок клавіатури (WH_KEYBOARD_LL) у самій OptimaX. OptimaX закрилася чи впала — гачок
  зникає разом із нею, Win знову працює.
• Блокуються лише ліва й права Win і лише тоді, коли на передньому плані гра (те саме визначення, що в FPS-оверлея:
  вікно на весь монітор, гра з бібліотеки чи «Моїх ігор», віконна гра з папки ігор). У браузері, провіднику, на
  робочому столі Win працює як завжди. Win+L Windows не дає перехопити жодній програмі — блокування екрана лишається.
• Решта клавіш одразу йде далі (CallNextHookEx) — гачок нічого не записує й не зберігає.
"""
from __future__ import annotations

import ctypes
import threading
import time

import engine as E

WH_KEYBOARD_LL = 13
WM_QUIT = 0x0012
LLKHF_INJECTED = 0x10
WIN_KEYS = (0x5B, 0x5C)  # VK_LWIN, VK_RWIN
GAME_CACHE_S = 1.0  # чи на передньому плані гра — перевіряємо не частіше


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
        return bool(fg) and OV.is_game(fg, _KNOWN[1], dict(F.CFG["overlay"] or {}, auto=True))
    except Exception:
        return False


class Blocker:
    def __init__(self, probe=game_in_front):
        self.probe = probe
        self.thread = None
        self.tid = 0
        self.hooked = False
        self.blocked = 0
        self._front = (0.0, False)
        self._lock = threading.Lock()

    @property
    def active(self) -> bool:
        return bool(self.hooked and self.thread and self.thread.is_alive())

    def _game(self) -> bool:
        t, v = self._front
        now = time.monotonic()
        if now - t > GAME_CACHE_S:
            v = self.probe()
            self._front = (now, v)
        return v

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
        hook = None

        def proc(code, wparam, lparam):
            try:
                if code == 0 and lparam:
                    k = KBDLLHOOKSTRUCT.from_address(lparam)
                    if k.vkCode in WIN_KEYS and should_block(k.vkCode, k.flags, self._game()):
                        self.blocked += 1
                        return 1
            except Exception:
                pass
            return u.CallNextHookEx(hook, code, wparam, lparam)

        cb = proto(proc)  # посилання тримаємо до кінця потоку — інакше збирач сміття прибере колбек
        self.tid = k32.GetCurrentThreadId()
        hook = u.SetWindowsHookExW(WH_KEYBOARD_LL, cb, k32.GetModuleHandleW(None), 0)
        self.hooked = bool(hook)
        ready.set()
        if not hook:
            return
        try:
            msg = W.MSG()
            while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                u.TranslateMessage(ctypes.byref(msg))
                u.DispatchMessageW(ctypes.byref(msg))
        finally:
            u.UnhookWindowsHookEx(hook)
            self.hooked = False
            del cb


BLOCKER = Blocker()
