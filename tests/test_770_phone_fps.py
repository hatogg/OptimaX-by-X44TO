"""7.7: FPS на телефоні — потоком FPS-оверлея (overlay.Stream з PID гри), а не --process_name з ім'ям у нижньому
регістрі (R.E.P.O. — REPO.exe — давав «—»). Новий потік — коли змінилась гра; без гри — потік зупиняється."""
import json
import subprocess
import sys

from _util import ROOT, env_for, tail

CODE = r"""
import json
import optimax_path
import engine as E, fpstest as FT, overlay as OV, phonemon as PH
made, stopped = [], []

class FakeStream:
    def __init__(self, pm, pid, exe):
        self.pm, self.pid, self.exe, self.alive = pm, pid, exe, True
        made.append([pid, exe])
    def stats(self):
        return {"fps": 101.4, "low1": 77.2}
    def stop(self):
        stopped.append(self.exe)

OV.Stream = FakeStream
FT.find_presentmon = lambda: "PresentMon.exe"
E.IS_WIN = True
s = PH.Stats()
R = [s._fps("repo.exe", 4242), s._fps("repo.exe", 4242), s._fps("cs2.exe", 77), s._fps("", 0)]
print("RESULT " + json.dumps(dict(r=R, made=made, stopped=stopped, left=s.pm is None)))
"""


def test_phone_fps_uses_the_overlay_stream():
    p = subprocess.run([sys.executable, "-c", CODE], cwd=ROOT, env=env_for("gaming"), capture_output=True,
                       timeout=120)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    r = json.loads(line[7:])
    assert r["r"] == [{}, {"fps": 101, "low1": 77}, {}, {}], r
    assert r["made"] == [[4242, "repo.exe"], [77, "cs2.exe"]] and r["stopped"] == ["repo.exe", "cs2.exe"]
    assert r["left"] is True


def test_presentmon_asset_without_github_api():
    """7.7: «403 rate limit exceeded» від GitHub API — версію беремо з адреси сторінки останнього релізу."""
    import fpstest as FT
    a = FT.asset_from_tag_url("https://github.com/GameTechDev/PresentMon/releases/tag/v2.6.0")
    assert a["name"] == "PresentMon-2.6.0-x64.exe" and FT.ASSET_RE.match(a["name"])
    assert a["browser_download_url"] == ("https://github.com/GameTechDev/PresentMon/releases/download/v2.6.0/"
                                         "PresentMon-2.6.0-x64.exe")
    assert FT.asset_from_tag_url("https://github.com/GameTechDev/PresentMon/releases") == {}
    assert FT.asset_from_tag_url("https://github.com/GameTechDev/PresentMon/releases/tag/v2.6.0/../../x") == {}
