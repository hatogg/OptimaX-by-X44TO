"""7.9: «Блокувати Win» переживає зняття гачка самою Windows (ARC Raiders, Windows 11)."""
import ctypes
import time

import pytest

import engine as E
import overlay as OV
import winkey as WK


def test_protected_fullscreen_window_counts_as_a_game(monkeypatch):
    monkeypatch.setattr(OV, "known_games", lambda: set())
    for full in (True, False):
        monkeypatch.setattr(OV, "foreground", lambda: dict(pid=5, exe="", path="", full=full))
        assert WK.game_in_front() is full


def test_no_throttle_requests_do_not_cancel_each_other(monkeypatch):
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(E, "_NO_THROTTLE", [0])
    sent = []

    class K:
        class GetCurrentProcess:
            def __new__(cls):
                return 1

        class SetProcessInformation:
            def __new__(cls, _h, _cls, ref, _n):
                sent.append((ref._obj.ControlMask, ref._obj.StateMask))
    monkeypatch.setattr(E.ctypes, "WinDLL", lambda *_a: K, raising=False)
    E.no_throttle(E.THROTTLE_TIMER)
    E.no_throttle(E.THROTTLE_SPEED)
    E.no_throttle(E.THROTTLE_SPEED, False)
    assert sent == [(4, 0), (5, 0), (4, 0)], "блокування Win не скасовує точність таймера"


def _tap(vk=0x5B):
    u = ctypes.windll.user32
    u.keybd_event(vk, 0, 0, 0)
    u.keybd_event(vk, 0, 2, 0)
    time.sleep(0.3)


@pytest.mark.skipif(not E.IS_WIN, reason="гачок клавіатури є лише у Windows")
def test_block_returns_after_windows_drops_the_hook(monkeypatch):
    monkeypatch.setattr(WK, "LLKHF_INJECTED", 0)  # натискання в тесті — програмні
    monkeypatch.setattr(WK, "PROBE_S", 0.1)
    front = [True]
    b = WK.Blocker(probe=lambda: front[0])
    assert b.start()
    try:
        time.sleep(0.8)
        _tap()
        if not b.blocked:
            pytest.skip("у цьому сеансі Windows не передає натискань (немає інтерактивного стола)")
        old = b.hook
        ctypes.windll.user32.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]
        assert ctypes.windll.user32.UnhookWindowsHookEx(old)  # те, що мовчки робить Windows
        time.sleep(1.2)
        assert b.hook == old, "посеред гри гачок не чіпаємо"
        front[0] = False  # Alt+Tab і назад
        time.sleep(1.2)
        front[0] = True
        time.sleep(1.2)
        assert b.hook != old and b.active
        n = b.blocked
        _tap()
        assert b.blocked > n, "блокування повернулося само"
        assert not b.error
    finally:
        b.stop()
    assert not b.active
