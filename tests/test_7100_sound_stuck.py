"""7.10: Windows завмирає, відкриваючи пристрій із новим модулем, — увімкнення «Звуку» не чекає вічно."""
import threading
import time

import pytest

import engine as E
import soundengine as SE

A, B = ("out", dict(id="{a}", name="A")), ("mic", dict(id="{b}", name="B"))


@pytest.fixture
def audio(monkeypatch):
    """Служба звуку, де відкриття пристрою з hang разів поспіль не повертається, поки її не перезапустять."""
    st = dict(hang={}, freed=threading.Event(), restarts=0, kills=0, got=set(), ok=True)

    class Pipe:
        name = "x"

        def __enter__(self):
            self.got = st["got"]
            return self

        def __exit__(self, *_a):
            pass

    def opened(_kind, guid, _raw=False):
        if st["hang"].get(guid, 0) > 0:
            st["hang"][guid] -= 1
            st["freed"].wait(30)
            return False
        st["got"].add((guid, "PreMix"))
        return True

    def restart(_log):
        st["restarts"] += 1
        st["freed"].set()
        time.sleep(0.05)
        st["freed"] = threading.Event()
        return st["ok"]
    for k, v in dict(_Pipe=Pipe, _open_stream=opened, restart_audio=restart, devices=lambda *_a: [1], STUCK_SEC=0.4,
                     _raw_safe=lambda _g: False, _needs_post=lambda *_a: False).items():
        monkeypatch.setattr(SE, k, v)
    monkeypatch.setattr(E, "reg_set", lambda *a: None)
    monkeypatch.setattr(E, "reg_del_value", lambda *a: None)
    monkeypatch.setattr(E, "run", lambda *a, **k: st.update(kills=st["kills"] + 1) or (0, ""))
    yield st
    st["freed"].set()


def test_no_hang_no_extra_restart(audio):
    assert SE._probe([A, B], lambda _s: None) == (True, []) and audio["restarts"] == 1 and audio["kills"] == 0


def test_one_hang_is_cured_by_a_restart(audio):
    audio["hang"] = {"{a}": 1}
    log, t = [], time.monotonic()
    assert SE._probe([A, B], log.append) == (True, [])
    assert time.monotonic() - t < 5 and audio["restarts"] == 2 and audio["kills"] == 1 and len(log) == 1


def test_a_device_that_always_hangs_is_returned(audio):
    audio["hang"] = {"{b}": 9}
    assert SE._probe([A, B], lambda _s: None) == (True, [B]) and audio["restarts"] == 3


def test_audio_service_did_not_come_back(audio):
    audio["hang"], audio["ok"] = {"{a}": 9}, False
    assert SE._probe([A], lambda _s: None, restart=False) == (False, [A]) and audio["restarts"] == 1
