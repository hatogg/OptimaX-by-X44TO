"""
OptimaX 7.10 — «Вікно без рамки»: гра, яку поставили у віконний режим, займає весь екран.

Навіщо. Монопольний повноекранний режим на P106 впирається в 60 FPS монітора (Minecraft: 60 на весь екран, 300+ у
вікні), а вікно — ні. Змінити монопольний режим ззовні не можна, тож «віконний» вибирає сама людина в налаштуваннях гри,
а OptimaX лише прибирає рамку й розтягує вікно на монітор.

Як. Тільки стиль і розмір вікна (те саме, що робить кнопка «Розгорнути»): у процес гри нічого не вбудовуємо, а ігри із
суворим античитом не чіпаємо зовсім. Нічого не зберігається: вікно зникає разом із грою. Вимкнули посеред гри — рамка й
розмір повертаються.
"""
from __future__ import annotations

import ctypes

GWL_STYLE = -16
WS_CAPTION, FRAME = 0x00C00000, 0x00C00000 | 0x00040000 | 0x00080000 | 0x00020000 | 0x00010000
TRIES = 3  # гра вперто повертає рамку — поступаємось
SMALL = 0.15  # менше цієї частки монітора — заставка чи діалог, а не гра


class _Win:
    """Виклики user32 — окремо, щоб логіку можна було перевірити без Windows."""

    def __init__(self):
        from ctypes import wintypes as W
        # свій екземпляр: argtypes у ctypes.windll спільні на всю програму, і наші зламали б виклики оверлея
        u = self.u = ctypes.WinDLL("user32")
        h = ctypes.c_void_p
        u.GetWindowLongW.argtypes, u.GetWindowLongW.restype = [h, ctypes.c_int], W.DWORD
        u.SetWindowLongW.argtypes = [h, ctypes.c_int, W.DWORD]
        u.SetWindowPos.argtypes = [h, h] + [ctypes.c_int] * 4 + [W.UINT]
        u.IsWindow.argtypes = u.IsIconic.argtypes = [h]

    def style(self, hwnd) -> int:
        return self.u.GetWindowLongW(hwnd, GWL_STYLE)

    def iconic(self, hwnd) -> bool:
        return bool(self.u.IsIconic(hwnd))

    def exists(self, hwnd) -> bool:
        return bool(self.u.IsWindow(hwnd))

    def place(self, hwnd, style: int, rect: tuple) -> None:
        left, top, right, bottom = rect
        self.u.SetWindowLongW(hwnd, GWL_STYLE, style)
        # SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED | SWP_NOOWNERZORDER | SWP_ASYNCWINDOWPOS: гра, що зависла,
        # не має зупинити разом із собою й OptimaX
        self.u.SetWindowPos(hwnd, None, left, top, right - left, bottom - top, 0x4 | 0x10 | 0x20 | 0x200 | 0x4000)


class Keeper:
    def __init__(self, win=None):
        self.win = win
        self.done: dict = {}  # hwnd -> [pid, стиль, місце до нас, спроб]

    def tick(self, fg: dict, pids: set) -> bool:
        """fg — overlay.foreground(); pids — процеси ігор, для яких це ввімкнено. True — щойно розтягнули."""
        if not (fg or self.done):
            return False
        w = self.win = self.win or _Win()
        for hwnd, (pid, style, rect, _n) in list(self.done.items()):
            if not w.exists(hwnd):
                self.done.pop(hwnd)
            elif pid not in pids:  # вимкнули посеред гри
                self.done.pop(hwnd)
                w.place(hwnd, style, rect)
        hwnd = fg.get("hwnd")
        if not hwnd or fg.get("pid") not in pids or "launcher" in fg.get("exe", "") or w.iconic(hwnd):
            return False
        style, r, m = w.style(hwnd), fg["rect"], fg["monitor"]
        if style & WS_CAPTION != WS_CAPTION:
            return False  # уже без рамки або справжній повноекранний режим
        if (r[2] - r[0]) * (r[3] - r[1]) < SMALL * (m[2] - m[0]) * (m[3] - m[1]):
            return False
        old = self.done.get(hwnd) or [fg["pid"], style, tuple(r), 0]
        if old[3] >= TRIES:
            return False
        old[3] += 1
        self.done[hwnd] = old
        w.place(hwnd, style & ~FRAME, tuple(m))
        return True


KEEPER = Keeper()
