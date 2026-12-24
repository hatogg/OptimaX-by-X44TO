"""7.3: виправлення за незалежним аудитом перед випуском — межа довіри (cmd.exe /d, PATH/PATHEXT, обробники з HKCU,
шляхи з settings.json), балансувальник і ігри, знімок миші, режим гри до зміни, одна копія OptimaX."""
import os
import re
import sys
import tempfile

from _util import APP_FILES, ROOT, src_path

sys.path.insert(0, ROOT)
if "engine" not in sys.modules:
    sys.argv = ["x", "--dry-run", "--lang=uk"]
    os.environ.setdefault("APPDATA", tempfile.mkdtemp(prefix="oxt_"))

import engine as E  # noqa: E402
import rescue as RS  # noqa: E402
import secfs as SF  # noqa: E402


def _src(name: str) -> str:
    with open(src_path(name), encoding="utf-8") as f:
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
    for f in sorted(os.path.basename(p) for p in APP_FILES):
        if f == "secfs.py":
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
    # 7.6: notify_running(msg=…) — ярлик «Еко» передає команду запущеній копії, а не відкриває другу
    assert "sys.exit(0)" in block and "notify_running(" in block and "lc.busy" in block


def test_booster_records_before_changing():
    src = _src("features.py")
    start = src.split("    def start(self, log", 1)[1].split("    def stop(self", 1)[0]
    assert start.index('state["plan"] = old') < start.index('powercfg -setactive {new}')
    assert start.index('state["services"].append(s)') < start.index('sc stop {s}')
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


DEFER = r"""
import json, sys, time
sys.argv = ["x", "--dry-run", "--lang=uk"]
import engine as E
E.IS_WIN = False
import features as F, hardware as H
F.CFG["booster"] = dict(F.CFG["booster"], services=True, kill=True, purge=True, timer=True, dnd=False, power=True)
F.service_running = lambda s: s in ("SysMain", "WSearch", "DiagTrack")
stopped = []
orig_run = E.run
E.run = lambda cmd, *a, **k: (stopped.append(cmd), (0, ""))[1]
logs = []
F.BOOSTER.start(logs.append, game=None, auto=True)
R = {"now": list(stopped), "deferred": "deferred" in F.CFG["booster_state"], "due": F.BOOSTER.deferred_due(),
     "timer": F.CFG["booster_state"]["timer"]}
st = F.CFG["booster_state"]
st["deferred"]["at"] = int(time.time()) - 1
F.CFG["booster_state"] = st
R["due2"] = F.BOOSTER.deferred_due()
H.memory_lists = lambda: {"free_mb": 8000}
F.BOOSTER.finish_deferred(logs.append)
R["later"] = [c for c in stopped if "sc stop" in str(c)]
R["left"] = "deferred" in F.CFG["booster_state"]
R["purged"] = any(E.tr("g.purged") in x for x in logs)
F.BOOSTER.stop(logs.append)
stopped.clear()
H.memory_lists = lambda: {"free_mb": 300}
F.BOOSTER.start(logs.append)  # вручну — одразу, і з малою вільною пам'яттю standby очищається
R["manual"] = [c for c in stopped if "sc stop" in str(c)]
R["purged2"] = any(E.tr("g.purged") in x for x in logs)
F.BOOSTER.stop(logs.append)
print("RESULT " + json.dumps(R))
"""


def test_game_mode_waits_for_the_game_to_load():
    """Режим гри, що вмикається сам із запуском гри, не зупиняє служби й не чистить пам'ять, поки гра вантажиться;
    standby — лише коли вільної пам'яті мало."""
    import json
    import subprocess
    from _util import env_for, tail
    p = subprocess.run([sys.executable, "-c", DEFER], cwd=ROOT, env=env_for("gaming"), capture_output=True,
                       timeout=60)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    r = json.loads(line[7:])
    assert not any("sc stop" in str(c) for c in r["now"]) and r["deferred"] and not r["due"]
    assert r["due2"] and len(r["later"]) == 2 and not r["left"]
    assert not any("SysMain" in str(c) for c in r["later"]), "7.9: SysMain режим гри не зупиняє"
    assert not r["purged"], "посеред гри кеш файлів не чіпаємо"
    assert len(r["manual"]) == 2 and r["purged2"]


def test_memory_cleaner_spares_loading_games():
    """Чистильник пам'яті не очищає standby у перші 2 хвилини гри й не частіше ніж раз на 5 хвилин."""
    src = _src("optimizer.py")
    block = src.split("# фоновий чистильник пам'яті", 1)[1].split("if self.pages.built(\"games\")", 1)[0]
    assert "not loading" in block and "PURGE_COOLDOWN_S" in block
    import types
    import time as _t
    import optimizer as O
    fake = types.SimpleNamespace(_game_names=lambda games: {"cs2.exe"}, GAME_LOAD_S=120)
    procs = lambda: [(1, "cs2.exe"), (2, "explorer.exe")]  # noqa: E731
    assert O.Main._games_loading(fake, [], procs), "гра щойно з'явилась — вантажиться"
    fake._game_seen = {"cs2.exe": _t.monotonic() - 300}
    assert not O.Main._games_loading(fake, [], procs), "гра йде 5 хвилин — уже завантажилась"
    assert not O.Main._games_loading(fake, [], lambda: [(2, "explorer.exe")])
    assert "fg_pid=M.foreground_pid()" in src
