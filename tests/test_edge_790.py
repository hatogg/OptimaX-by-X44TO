"""7.9: видалення Edge і «Вибрати зайве»."""
import json
import os
import subprocess
import sys
import tempfile

import pytest

from _util import IS_WIN, ROOT, skip, tail

import engine as E


class Ctx:
    def __init__(self):
        self.lines, self.bad = [], []
        self.log = self.lines.append
        self.fail = self.bad.append


@pytest.fixture
def edge(tmp_path, monkeypatch):
    app = tmp_path / "pf" / "Microsoft" / "Edge" / "Application"
    for v in ("99.0.1.2", "143.0.3650.80"):
        (app / v / "Installer").mkdir(parents=True)
        (app / v / "Installer" / "setup.exe").write_text("x")
    (app / "msedge.exe").write_text("x")
    (tmp_path / "win" / "SystemApps").mkdir(parents=True)
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(E.SF, "program_files_dirs", lambda: [str(tmp_path / "pf")])
    monkeypatch.setattr(E.SF, "windows_dir", lambda: str(tmp_path / "win"))
    for f in ("trusted_location", "trusted_owner"):
        monkeypatch.setattr(E.SF, f, lambda p: True)
    monkeypatch.setattr(E.time, "sleep", lambda s: None)
    monkeypatch.setattr(E, "other_browsers", lambda: ["Google Chrome"])
    return app, tmp_path / "win"


def _run(app, win, calls, works):
    def run(cmd, *a, **k):
        if isinstance(cmd, list):
            stub = win / E.EDGE_STUB.replace("\\", os.sep)
            calls.append((cmd, stub.exists()))
            if works:
                (app / "msedge.exe").unlink()
        return 0, ""
    return run


def _stub(monkeypatch):
    monkeypatch.setattr(E, "EDGE_STUB", E.EDGE_STUB.replace("\\", os.sep))


def test_edge_is_removed_by_its_newest_installer_and_nothing_is_left(edge, monkeypatch):
    app, win = edge
    _stub(monkeypatch)
    calls, c = [], Ctx()
    monkeypatch.setattr(E, "run", _run(app, win, calls, True))
    E.f_edge(c)
    assert not c.bad and len(calls) == 1 and calls[0][1], "інсталятор бачить файл-заглушку"
    assert "143.0.3650.80" in calls[0][0][0] and "--delete-profile" not in calls[0][0]
    assert list((win / "SystemApps").iterdir()) == [], "заглушку прибрано"


def test_exit_code_zero_is_not_enough(edge, monkeypatch):
    app, win = edge
    _stub(monkeypatch)
    c = Ctx()
    monkeypatch.setattr(E, "run", _run(app, win, [], False))
    E.f_edge(c)
    assert c.bad == ["Edge"]


def test_only_browser_is_never_removed(edge, monkeypatch):
    app, win = edge
    calls, c = [], Ctx()
    monkeypatch.setattr(E, "other_browsers", lambda: [])
    monkeypatch.setattr(E, "run", _run(app, win, calls, True))
    E.f_edge(c)
    assert c.bad == ["Edge"] and not calls
    monkeypatch.setattr(E, "probe", lambda t: False)
    assert "remove_edge" not in E.junk_apps() and "remove_copilot" in E.junk_apps()


def test_junk_skips_what_is_gone_and_what_people_use(monkeypatch):
    monkeypatch.setattr(E, "other_browsers", lambda: ["Firefox"])
    monkeypatch.setattr(E, "probe", lambda t: t.id == "remove_teams")
    got = E.junk_apps()
    assert "remove_edge" in got and "remove_teams" not in got
    assert not {"remove_xbox", "remove_camera", "remove_phone", "remove_groove", "remove_phonelink"} & set(got)


CODE = r"""
import json, sys, os
sys.argv = ["x", "--lang=uk"]
import optimax_path
import engine as E
wv = lambda: any(os.path.isdir(os.path.join(d, "Microsoft", "EdgeWebView", "Application")) for d in
                 E.SF.program_files_dirs())
R = {"log": [], "before": E.edge_installed(), "wv_before": wv(), "browsers": E.other_browsers(), "setups": E.edge_setups()}
class C:
    bad = []
    log = staticmethod(lambda *a: R["log"].append(" ".join(map(str, a))))
    fail = staticmethod(lambda w: C.bad.append(w))
if R["before"]:
    E.f_edge(C)
R.update(bad=C.bad, after=E.edge_installed(), wv_after=wv(),
         stub=os.path.exists(os.path.join(E.SF.windows_dir(), E.EDGE_STUB)))
print("RESULT " + json.dumps(R, default=str))
"""


def test_real_removal_on_windows_ci():
    if not IS_WIN or not os.environ.get("GITHUB_ACTIONS"):
        skip("removes Edge for real — only on a Windows CI runner")
    env = dict(os.environ, APPDATA=tempfile.mkdtemp(prefix="oxedge_"), PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    env.pop("OPTIMAX_DEMO", None)
    p = subprocess.run([sys.executable, "-c", CODE], cwd=ROOT, env=env, capture_output=True, timeout=600)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in out.splitlines() if x.startswith("RESULT ")), None)
    assert line, tail(out)
    r = json.loads(line[7:])
    print(json.dumps(r, ensure_ascii=False, indent=1))
    if not r["before"]:
        pytest.skip("no Edge on this runner")
    assert r["after"] is False and not r["bad"], r
    assert r["wv_after"] == r["wv_before"] and not r["stub"], r
