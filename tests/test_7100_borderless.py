"""7.10: «Вікно без рамки» (borderless.py)."""
import borderless as BL
import gameprof as GP

MON = (0, 0, 1920, 1080)
WINDOWED = 0x14CF0000  # WS_OVERLAPPEDWINDOW | VISIBLE | CLIPSIBLINGS


class Win:
    def __init__(self):
        self.w, self.log, self.stubborn, self.min = {7: [WINDOWED, (100, 100, 1380, 850)]}, [], False, False

    def style(self, h):
        return self.w[h][0]

    def iconic(self, h):
        return self.min

    def exists(self, h):
        return h in self.w

    def place(self, h, style, rect):
        self.log.append((h, style, rect))
        if not self.stubborn:
            self.w[h] = [style, rect]


def fg(win, h=7, pid=5, exe="javaw.exe"):
    return dict(hwnd=h, pid=pid, exe=exe, rect=win.w[h][1], monitor=MON)


def test_window_fills_the_screen_and_comes_back():
    w = Win()
    k = BL.Keeper(w)
    assert k.tick(fg(w), {5}) and w.w[7] == [WINDOWED & ~BL.FRAME, MON]
    assert not k.tick(fg(w), {5}) and len(w.log) == 1, "удруге — нічого"
    assert not k.tick({}, set()) and w.w[7] == [WINDOWED, (100, 100, 1380, 850)], "вимкнули — як було"
    assert k.done == {}
    k.tick(fg(w), {5})
    w.w.clear()
    assert not k.tick({}, {5}) and k.done == {}, "гру закрили"


def test_what_is_left_alone():
    w = Win()
    k = BL.Keeper(w)
    assert not k.tick(fg(w), {6}) and not k.tick(fg(w, exe="launcher.exe"), {5})
    w.min = True
    assert not k.tick(fg(w), {5})
    w.min = False
    w.w[7][1] = (0, 0, 400, 300)
    assert not k.tick(fg(w), {5}), "заставка чи діалог"
    w.w[7] = [0x96000000, MON]
    assert not k.tick(fg(w), {5}) and not w.log, "справжній повноекранний режим"
    w = Win()
    w.stubborn = True
    k = BL.Keeper(w)
    assert [k.tick(fg(w), {5}) for _ in range(5)] == [True] * 3 + [False] * 2, "гра повертає рамку — поступаємось"


def test_profile_and_anticheat():
    p = GP.clean({"frameless": True, "solo": "x"})
    assert p["frameless"] and GP.is_set(p) and not GP.clean({"frameless": 1})["frameless"]
    m = GP.MANAGER
    old = m.active
    try:
        m.active = {"a": dict(frameless=True, pids={1, 2}), "b": dict(frameless=True, ac="vanguard", pids={3}),
                    "c": dict(frameless=False, pids={4}), "d": dict(frameless=True)}
        assert m.frameless_pids() == {1, 2}
    finally:
        m.active = old


def test_every_new_text_is_translated():
    """7.10: нові рядки — усіма шістьма мовами, з тими самими підстановками."""
    import re
    import i18n
    new = (r"snd\.(hp|xf|ab|mu)\.|snd\.(guard|stuck)|stut\.|fps\.click|mouse\.low|v78g\.\w*frameless|legal\.|"
           r"sm\.(ver_|first_|mem_|cpu_|by_cpu|how_cpu|m\.verify|scene_lite|ev_weak|r\.weak)")
    keys = [k for k in i18n.STR if re.match(new, k)]
    assert len(keys) > 50
    for k in keys:
        want = sorted(re.findall(r"\{\w+\}", i18n.STR[k][1]))
        for lang in ("fr", "zh", "hi", "pl"):
            assert sorted(re.findall(r"\{\w+\}", i18n.EXTRA[lang].get(k, "-"))) == want and k in i18n.EXTRA[lang], (lang, k)


def test_real_window():
    """Справжнє вікно Windows: рамка зникає, вікно — на весь монітор; вимкнули — стиль і розмір ті самі."""
    from _util import IS_WIN, skip
    if not IS_WIN:
        skip("Windows only")
    import ctypes
    import os
    from ctypes import wintypes as W
    u = ctypes.WinDLL("user32")  # не windll: його argtypes спільні з рештою тестів
    u.CreateWindowExW.restype = ctypes.c_void_p
    u.CreateWindowExW.argtypes = [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD] + [ctypes.c_int] * 4 + [ctypes.c_void_p] * 4
    u.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(W.RECT)]
    u.DestroyWindow.argtypes = [ctypes.c_void_p]
    hwnd = u.CreateWindowExW(0, "STATIC", "OptimaX test", WINDOWED, 60, 50, 700, 500, None, None, None, None)
    assert hwnd

    def rect():
        r = W.RECT()
        u.GetWindowRect(hwnd, ctypes.byref(r))
        return r.left, r.top, r.right, r.bottom
    try:
        k, before, pid = BL.Keeper(), rect(), os.getpid()
        mon = (0, 0, u.GetSystemMetrics(0), u.GetSystemMetrics(1))
        assert k.tick(dict(hwnd=hwnd, pid=pid, exe="game.exe", rect=before, monitor=mon), {pid})
        assert rect() == mon and not k.win.style(hwnd) & BL.FRAME, (rect(), mon, hex(k.win.style(hwnd)))
        k.tick({}, set())
        assert rect() == before and k.win.style(hwnd) & BL.FRAME == WINDOWED & BL.FRAME, (rect(), before)
    finally:
        u.DestroyWindow(hwnd)
    assert k.done == {}
