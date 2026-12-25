"""7.9: перезапуск Провідника штатним способом Windows — Restart Manager, як це роблять інсталятори.

Раніше OptimaX примусово вбивала explorer.exe (taskkill /f) і запускала його через одноразову задачу планувальника. Для
Microsoft Defender це Behavior:Win32/DefenseEvasion.A!ml: наприкінці кожного плану він блокував програму. Restart Manager
просить Провідник закритися сам і повертає його від імені того самого користувача, разом із відкритими папками.
Провідник відмовився — нічого не вбиваємо: зміни покаже наступний вхід у Windows."""
from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes as W


class _UNIQUE(ctypes.Structure):
    _fields_ = [("pid", W.DWORD), ("start", W.FILETIME)]


def _unique(pids) -> list:
    """Процеси з часом запуску (так Restart Manager не сплутає їх з новими під тим самим номером) у нашому сеансі."""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.restype = W.HANDLE
    k.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
    k.GetProcessTimes.argtypes = [W.HANDLE] + [ctypes.POINTER(W.FILETIME)] * 4
    k.CloseHandle.argtypes = [W.HANDLE]
    mine, sid, out = W.DWORD(0), W.DWORD(0), []
    k.ProcessIdToSessionId(k.GetCurrentProcessId(), ctypes.byref(mine))
    for pid in pids:
        if not k.ProcessIdToSessionId(W.DWORD(pid), ctypes.byref(sid)) or sid.value != mine.value:
            continue
        h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            continue
        t = [W.FILETIME() for _ in range(4)]
        if k.GetProcessTimes(h, *(ctypes.byref(x) for x in t)):
            out.append(_UNIQUE(pid, t[0]))
        k.CloseHandle(h)
    return out


class Paused:
    """with Paused(pids) as p: — Провідник закрито (p.ok), після блоку Windows запускає його знову."""

    def __init__(self, pids):
        self.pids, self.ok, self.back, self.err, self._s = list(pids), False, False, 0, None

    def __enter__(self):
        if sys.platform != "win32":
            return self
        procs = _unique(self.pids)
        if not procs:
            return self
        self._rm = ctypes.WinDLL("rstrtmgr")
        s, key = W.DWORD(0), ctypes.create_unicode_buffer(33)
        self.err = self._rm.RmStartSession(ctypes.byref(s), 0, key)
        if self.err:
            return self
        self._s = s
        arr = (_UNIQUE * len(procs))(*procs)
        self.err = self._rm.RmRegisterResources(s, 0, None, len(procs), arr, 0, None) or self._rm.RmShutdown(s, 0, None)
        self.ok = self.err == 0
        return self

    def __exit__(self, *_exc):
        if self._s is not None:
            # і після невдалого закриття: частина вікон Провідника могла встигнути закритися
            e = self._rm.RmRestart(self._s, 0, None)
            self.back = e == 0
            self.err = self.err or e
            self._rm.RmEndSession(self._s)
            self._s = None
        return False


def refresh() -> None:
    """Без перезапуску: Провідник перечитує значки, типи файлів і параметри."""
    if sys.platform != "win32":
        return
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)  # SHCNE_ASSOCCHANGED
    res = ctypes.c_ulong(0)
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "Policy", 2, 3000, ctypes.byref(res))
