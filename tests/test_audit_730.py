"""7.3: виправлення за незалежним аудитом перед випуском — межа довіри (cmd.exe /d, PATH/PATHEXT, обробники з HKCU,
шляхи з settings.json), балансувальник і ігри, знімок миші, режим гри до зміни, одна копія OptimaX."""
import os
import re
import sys
import tempfile

from _util import ROOT

sys.path.insert(0, ROOT)
if "engine" not in sys.modules:
    sys.argv = ["x", "--dry-run", "--lang=uk"]
    os.environ.setdefault("APPDATA", tempfile.mkdtemp(prefix="oxt_"))

import engine as E  # noqa: E402
import rescue as RS  # noqa: E402
import secfs as SF  # noqa: E402


def _src(name: str) -> str:
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read()


def test_string_commands_skip_cmd_autorun():
    """cmd.exe без /d виконує HKCU\\...\\Command Processor\\AutoRun — з правами адміністратора OptimaX."""
    line = E._cmdline('sc config "WSearch" start= auto')
    assert re.match(r'^"[^"]*cmd(\.exe)?" /d /s /c "sc config "WSearch" start= auto"$', line), line
    assert E._cmdline(["schtasks", "/query"]) == ["schtasks", "/query"], "список — без cmd.exe"
    src = _src("engine.py")
    assert "shell=isinstance" not in src and "Popen(cmd, shell" not in src


def test_path_and_pathext_are_system_only():
    src = _src("secfs.py")
    assert 'env["PATHEXT"] = PATHEXT' in src and SF.PATHEXT == ".COM;.EXE;.BAT;.CMD"
    assert "_system_path()" in src and 'env.get("PATH")' not in src, "PATH користувача не успадковується"
    head = RS.build_script().splitlines()[:5]
    assert any(h.startswith('set "PATH=') and "system32" in h.lower() for h in head), head
    assert 'set "PATHEXT=.COM;.EXE;.BAT;.CMD"' in head, head


def test_no_shellexecute_from_the_admin_process():
    """os.startfile / webbrowser / QDesktopServices беруть обробник і з HKCU\\Software\\Classes."""
    bad = []
    for f in sorted(os.listdir(ROOT)):
        if not f.endswith(".py") or f == "secfs.py":
            continue
        for i, line in enumerate(_src(f).splitlines(), 1):
            code = line.split("#", 1)[0]
            if re.search(r"os\.startfile\(|webbrowser\.open\(|QDesktopServices\.openUrl\(", code):
                bad.append(f"{f}:{i}")
    assert not bad, bad


def test_settings_paths_are_not_launched():
    import pages_hwc2 as P2
    opened = []
    old = (SF.open_external, E.IS_WIN)
    SF.open_external = lambda t: opened.append(t) or True
    try:
        E.IS_WIN = True
        d = tempfile.mkdtemp(prefix="oxa_")
        exe, doc = os.path.join(d, "upd.exe"), os.path.join(d, "report.html")
        for p in (exe, doc):
            open(p, "w").close()
        P2.open_file(exe)                       # exe з історії звітів — не відкриваємо
        P2.open_file(os.path.join(d, "x.html"))  # немає файлу
        P2.open_file(doc)
    finally:
        SF.open_external, E.IS_WIN = old
    assert opened == [doc], opened
    src = _src("optimizer.py")
    assert 'startswith("ms-settings:")' in src and 'startswith("https://")' in src


def test_benchtools_trust_needs_owner():
    src = _src("benchtools.py")
    assert "SF.trusted_owner(path)" in src and "SF.is_reparse(path)" in src


def test_balancer_skips_every_known_game():
    src = _src("optimizer.py")
    assert "self.balancer.tick(self._game_names(games)" in src
    for part in ('self.lib_boost', 'F.CFG["game_exes"]', "GP.library_exes()"):
        assert part in src.split("def _game_names", 1)[1].split("\n    def ", 1)[0], part


def test_one_copy_only():
    src = _src("optimizer.py")
    block = src.split("if not L.acquire_instance(", 1)[1].split("apply_theme(app)", 1)[0]
    assert "sys.exit(0)" in block and "notify_running()" in block and "lc.busy" in block


def test_booster_records_before_changing():
    src = _src("features.py")
    start = src.split("    def start(self, log", 1)[1].split("    def stop(self", 1)[0]
    assert start.index('state["plan"] = old') < start.index('powercfg -setactive {new}')
    assert start.index('state["services"].append(s)') < start.index('net stop {s} /y')
    assert start.index('state["dnd"] = ') < start.index("_set_toasts(0)")


def test_mouse_change_refused_without_snapshot():
    import mice as MC
    m = dict(vid=0x046D, pid=0xC092, index=255, name="G102", key="046d:c092")
    rec = dict(t="hidpp", p="046d:c092", n="mouse", i=255, mode=2, dpi=None, rate=1)
    assert MC._unrestorable(m, rec, 1600, None) == ["dpi"]
    assert MC._unrestorable(m, rec, None, 500) == []
    assert MC._unrestorable(m, dict(rec, mode=MC.ONBOARD), 1600, None) == [], "onboard — повертає сам режим"


def test_state_files_written_atomically_with_retry():
    import hwtests as HT
    d = tempfile.mkdtemp(prefix="oxw_")
    out = os.path.join(d, "s.json")
    HT._write(out, {"state": "done", "x": 1})
    with open(out, encoding="utf-8") as f:
        assert '"done"' in f.read()
    assert "for _ in range(100 if final else 3)" in _src("hwtests.py")
