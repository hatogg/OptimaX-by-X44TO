"""Нічний аудит 7.9.0: баги на стиках областей (головне вікно, відеокарта, монітор на телефоні, режим гри)."""
import json
import subprocess
import sys

import pytest

from _util import ROOT, env_for, has_qt, tail

import features as F
import gpubench as GB
import hardware as H
import vramtest as VT


# ───────── режим гри: кеш файлів ─────────
@pytest.mark.parametrize("free, standby, purged", [(300, 20000, False), (300, 200, True)])
def test_game_mode_keeps_file_cache_when_memory_is_available(monkeypatch, free, standby, purged):
    calls = []
    monkeypatch.setattr(H, "memory_lists", lambda: dict(free_mb=free, standby_mb=standby))
    monkeypatch.setattr(F.E, "purge_standby", lambda: calls.append(1) or True)
    F.BOOSTER._heavy({"services": []}, {"purge": True}, lambda *_a: None)
    assert bool(calls) is purged, "порожніх сторінок мало завжди; кеш чистимо, лише коли мало й разом із ним"


# ───────── тести відеокарти: «done» перед самим виходом ─────────
class _Exits:
    """Процес дописує «done» і виходить одразу після того, як програма прочитала файл або спитала про нього."""

    def __init__(self, path):
        self.path, self.asked, self.pid = path, 0, 0

    def poll(self):
        self.asked += 1
        if self.asked == 1:
            json.dump({"state": "done"}, open(self.path, "w"))
            return None if json.load(open(self.path)) else 0
        return 0


@pytest.mark.parametrize("cls", [VT.Run, GB.Run])
def test_finished_gpu_test_is_not_a_crash(tmp_path, monkeypatch, cls):
    out = tmp_path / "r.json"
    out.write_text('{"state": "running"}')
    r = cls.__new__(cls)
    r.__dict__.update(out=str(out), proc=_Exits(str(out)), stopped=False, kill_at=0.0, hung=False, adapter={},
                      power="ac", preset="", mode="stress")
    monkeypatch.setattr(r, "_sample", lambda d: None, raising=False)
    monkeypatch.setattr(r, "_check_hang", lambda d: None, raising=False)
    real = json.load

    def load(f):  # старий порядок: файл прочитано як «running», а процес уже вийшов
        d = real(f)
        if r.proc.asked == 0:
            r.proc.asked = 1
        return d
    monkeypatch.setattr(json, "load", load)
    assert r.poll()["state"] != "crash"


# ───────── інтерфейс ─────────
CODE = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
import optimax_path
import engine as E
E.IS_WIN, E.DRY_RUN = False, True
import features as F, gputune as GT, optimizer as O, pages_gputune as PG, pages_life as PL, phonemon as PH, ui_kit as UK
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QApplication, QPushButton, QWidget
app = QApplication([])
UK.apply_app_theme(app)
R = {}

class W(QObject):
    log, result, finished = pyqtSignal(str), pyqtSignal(object), pyqtSignal()
    cancelled, all = False, []
    def __init__(self, job): super().__init__(); W.all.append(self)
    def start(self): pass
    def wait(self): pass

class M:
    _workers = set()
    hw, pages, checks = {}, {}, []
    toasts = []
    def toast(self, text, kind="ok"): self.toasts.append(kind)
    def __getattr__(self, n):
        if n.startswith("__"): raise AttributeError(n)
        return lambda *a, **k: None

O.Worker = W
b = QPushButton("Перевірити")
for _ in range(2):
    O.Main.run_quick(M(), "x", None, busy=b, silent=True)
W.all[1].result.emit({})
R["mid"] = [b.text() == "Перевірити", b.isEnabled()]
W.all[0].result.emit({})
R["end"] = [b.text(), b.isEnabled()]

# Wi-Fi піднявся, поки сторінка була схована
PH.MONITOR.__class__.running = property(lambda s: True)
url = ["http://127.0.0.1:1/a"]
PH.MONITOR.url = lambda: url[0]
page = PL.PhonePage(M())
url[0] = "http://192.168.1.5:1/a"
page.show()
R["phone"] = page.card.url.text()

# перевірка стабільності не запустилась
class T:
    key, caps, vendor, name = "k", {}, "amd", "RX"
st = GT.state(F.CFG)
st.update(active=True, profile=dict(gpu="k"))
GT.save_state(F.CFG, st)
GT.profile_live = lambda t, p: True
PG._tuner = lambda: T()
PG.Ask.ask = staticmethod(lambda *a, **k: True)
def boom(sec): raise OSError("exe")
PG._run_fn = lambda page, t: boom
class P(QWidget): pass
p = P(); p.main, p.gt = M(), dict(run=None)
try:
    PG.start_verify(p)
except OSError:
    pass
st = GT.state(F.CFG)
R["marks"] = [k for k in ("pending", "tuning") if st.get(k)]
print("RESULT " + json.dumps(R))
"""


@pytest.mark.skipif(not has_qt(), reason="PyQt6 не встановлено")
def test_window_phone_and_gpu_check(tmp_path):
    r = subprocess.run([sys.executable, "-c", CODE], cwd=ROOT, env=env_for(tmp_path), capture_output=True, text=True,
                       encoding="utf-8", timeout=120)
    line = next((x for x in r.stdout.splitlines() if x.startswith("RESULT ")), None)
    assert line, tail(r)
    res = json.loads(line[7:])
    assert res["mid"] == [False, False], "одна дія ще йде"
    assert res["end"] == ["Перевірити", True], "підпис кнопки повертається"
    assert res["phone"] == "http://192.168.1.5:1/a"
    assert res["marks"] == [], "тест не запустився — наступний запуск не має казати «був збій»"


# ───────── «Здоров'я ПК»: диск, що відмовляє ─────────
def test_silent_storage_service_does_not_hide_a_failing_disk(monkeypatch):
    import healthcheck as HC
    monkeypatch.setattr(H.E, "IS_WIN", True)
    monkeypatch.setattr(H.HN, "disks", lambda: [dict(id="0", name="SSD", media="SSD", health="")])
    hw = {"disks": [dict(id="0", name="SSD", media="SSD", health="Unhealthy", wear=95, smart_fail=["05"])]}
    monkeypatch.setattr(H.E, "ps_json", lambda *_a: {"disks": [], "parts": [], "smart": []})
    assert HC.fresh_disks(hw) == hw, "служба не відповіла — лишається те, що знали"
    one = {"id": "0", "name": "SSD", "health": "Healthy"}
    monkeypatch.setattr(H.E, "ps_json", lambda *_a: {"disks": [one], "parts": [], "smart": []})
    d = HC.fresh_disks(hw)["disks"][0]
    assert d["smart_fail"] == ["05"] and d["wear"] == 95, "SMART цього разу мовчав — збій не зник"
