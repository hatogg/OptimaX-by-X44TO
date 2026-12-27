"""7.9: саундпад грав плиткою, а Discord нічого не чув і OptimaX мовчала. Тепер вона помічає це й каже чому."""
import json
import subprocess
import sys

import pytest

from _util import ROOT, env_for, has_qt, skip, tail
import soundengine as SE

A, B = ("{%s-1111-1111-1111-111111111111}" % (c * 8) for c in "ab")


@pytest.mark.parametrize("busy,cur,want", [
    ([A], "", ("bypass", "Мій")), ([A], A, ("bypass", "Мій")), ([B], "", ("other", "Інший")), ([A], B, ("other", "Мій")),
    ([A, B], "", ("bypass", "Мій")), ([], "", ("none", ""))])
def test_reason(monkeypatch, busy, cur, want):
    monkeypatch.setattr(SE, "devices", lambda k: [dict(id=A, name="Мій", on=True), dict(id=B, name="Інший", on=False)])
    monkeypatch.setattr(SE, "_busy", lambda k, g: k == "mic" and g in busy)
    assert SE.why_unheard(cur) == want


def test_page_tells_when_nobody_hears_the_sound():
    if not has_qt():
        skip("PyQt6 is not installed")
    code = """
import json, time, optimax_path
from PyQt6.QtWidgets import QApplication
app = QApplication([])
import pages_sound as PS, soundengine as SE
toasts, cnt, why, asked = [], [5], [("bypass", "Mic")], []
SE.meter = lambda: (cnt[0], 0, 0, 1, 0)
SE.why_unheard = lambda cur: asked.append(cur) or why[0]
class Main:
    hw, pages = {}, {}
    def toast(self, t, k="ok"): toasts.append(k)
    def run_quick(self, title, job, on_done=None, **k): on_done(job(print, None))
    def __getattr__(self, n): return lambda *a, **k: None
class Player:
    live = set()
    def play(self, *a, **k): return True
    def stop(self, *a): pass
pg = PS.SoundPage(Main())
pg.st["active"] = pg.s["mic_on"] = True
pg.s["board"] = [dict(id="a" * 12, name="a", gain=1.0, sec=1, key=None)]
pg.player = Player()
out = []
def go(move=False, me=False):
    pg.play("a" * 12, me)
    cnt[0] += move
    end = time.monotonic() + 0.9
    while time.monotonic() < end:
        app.processEvents(); time.sleep(.01)
    out.append([len(toasts), not pg.sb_warn.isHidden()])
go(me=True); go(); go(); why[0] = ("none", ""); go(); go(move=True); go()
print("RESULT " + json.dumps([out, "{" in pg.sb_warn.text()]))
"""
    p = subprocess.run([sys.executable, "-c", code, "--lang=uk", "--dry-run"], cwd=ROOT, env=env_for(LANG="uk"),
                       capture_output=True, timeout=100)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in out.splitlines() if x.startswith("RESULT ")), None)
    assert line, tail(out)
    # лише собі — не питаємо; причина та сама — вдруге не спливає; звук почули — попередження зникає
    assert json.loads(line[7:]) == [[[0, False], [1, True], [1, True], [2, True], [2, False], [3, True]], False]
