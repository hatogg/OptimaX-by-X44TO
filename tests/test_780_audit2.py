"""7.8 (аудит, другий прохід): лічильник зависань відеодрайвера, температура диска в SMART, профілі ігор з
settings.json."""
from _util import ROOT  # noqa: F401  (шляхи модулів)
import crashlog as CL
import storagehealth as SH


def test_one_tdr_is_one_case():
    ev = [dict(id=4101, prov="Display", ts=1000, props=["nvlddmkm"]),
          dict(id=13, prov="nvlddmkm", ts=1001), dict(id=153, prov="nvlddmkm", ts=1002),
          dict(id=4101, prov="Display", ts=5000)]
    r = CL.gpu_resets(ev)
    assert r["n"] == 2 and r["last"] == 5000 and r["driver"] == "nvlddmkm"


def test_hot_disk_is_caution_not_failure():
    a = dict(current=40, threshold=45, raw=60)
    assert SH.attr_level(0xC2, a) == SH.CAUTION
    assert SH.attr_level(0xBE, a) == SH.CAUTION
    assert SH.attr_level(0x05, dict(current=5, threshold=10, raw=0)) == SH.BAD


def test_bad_profile_shape_is_ignored(monkeypatch):
    import gamedb as GD
    import mining as MG
    monkeypatch.setattr(MG, "profiles", lambda: {"x": {"rating": ["bad"]}, "y": "str"})
    monkeypatch.setattr(MG, "game_key", lambda g: g["k"])
    monkeypatch.setattr(GD, "builtin", lambda g: {})
    monkeypatch.setattr(GD, "engine_of", lambda g: "")
    assert MG.profile({"k": "y"}) == {}
    rec = GD.lookup({"k": "x", "path": "x.exe"})
    assert rec.get("bad") == [] and not rec.get("mode")


# ── третій прохід аудиту ──
def test_windows_writable_folders_are_not_trusted(monkeypatch):
    import secfs as SF
    monkeypatch.setattr(SF, "IS_WIN", True)
    monkeypatch.setattr(SF, "windows_dir", lambda: "/win")
    monkeypatch.setattr(SF, "program_files_dirs", lambda: ["/pf"])
    assert SF.trusted_location("/win/System32/cmd.exe")
    assert SF.trusted_location("/pf/OptimaX/OptimaX.exe")
    for bad in ("/win/Temp/x.exe", "/win/Tasks/x.exe", "/win/System32/spool/drivers/color/x.exe",
                "/win/System32/Tasks/x.exe", "/users/a/x.exe"):
        assert not SF.trusted_location(bad), bad


def test_onedrive_is_kept_while_folders_live_in_it(monkeypatch):
    import engine as E
    vals = {"Desktop": (2, r"%USERPROFILE%\OneDrive\Desktop"), "Personal": (2, r"C:\Users\a\Documents")}
    monkeypatch.setattr(E, "reg_get", lambda path, name: vals.get(name))
    assert E.onedrive_folders() == ["Desktop"]
    monkeypatch.setattr(E, "IS_WIN", True)
    ran = []
    monkeypatch.setattr(E, "run", lambda *a, **k: ran.append(a) or (0, ""))
    ctx = E.Ctx(lambda *_: None)
    try:
        E.f_onedrive(ctx)
        raised = False
    except RuntimeError:
        raised = True
    assert raised and not ran and not ctx.undo  # нічого не запущено й не записано


def test_cmd_pre_function_check(monkeypatch):
    import engine as E
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(E, "DRY_RUN", False)
    assert E._cmd_pre(("fn", lambda: True)) == "already"
    assert E._cmd_pre(("fn", lambda: False)) == ""
    assert E._cmd_pre(("fn", lambda: 1 / 0)) == "unknown"  # 7.9 (аудит 2)
    op = next(o for t in E.TWEAKS if t.id == "compact_os" for o in t.ops)
    assert op[0] == "cmd" and op[4][0] == "fn"


def test_display_undo_follows_the_monitor():
    import display as D
    mid = r"MONITOR\GSM5B7F\{4d36e96e-e325-11ce-bfc1-08002be10318}\0003"
    assert D.valid_monitor(mid) and not D.valid_monitor("MONITOR\\x'\\{4d36e96e-e325-11ce-bfc1-08002be10318}\\1")
    ps = D.undo_ps(r"\\.\DISPLAY2", 60, mid)
    assert f"Find('\\\\.\\DISPLAY2', '{mid}')" in ps and "exit 0" in ps
    try:
        D.undo_ps(r"\\.\DISPLAY2", 60, "MONITOR\\'; calc")
        bad = False
    except ValueError:
        bad = True
    assert bad


def test_dns_undo_finds_the_adapter_by_guid():
    import netlab as N
    assert N.GUID_RE.fullmatch("{4d36e972-e325-11ce-bfc1-08002be10318}")
    assert not N.GUID_RE.fullmatch("{x'}; calc")
    src = open(N.__file__, encoding="utf-8").read()
    assert "InterfaceGuid -eq" in src


def test_updater_powershell_reads_bytes_as_text():
    import updater as U
    src = open(U.__file__, encoding="utf-8").read()
    assert "[byte[]]" in U.PS_TEXT and src.count("+ PS_TEXT") == 2


def test_fixed_result_claims_no_significance():
    import test_abtest as TA
    r = TA.simulate(bad=("t3",), seed=2)
    assert r["result"] == "fixed" and r["removed"] == ["t3"]
    assert r["significant"] is False and r["solo_ok"] is False


def test_seen_games_keyed_by_path_and_no_browsers(tmp_path, monkeypatch):
    import features as F
    import mining as MG
    store = {"mining": {"auto_exes": {}}}

    class Cfg(dict):
        lock = __import__("threading").RLock()

        def __getitem__(self, k):
            return store.get(k)

        def __setitem__(self, k, v):
            store[k] = v
    monkeypatch.setattr(F, "CFG", Cfg())
    a, b, c = (tmp_path / "GameA", tmp_path / "GameB", tmp_path / "Chat")
    for d in (a, b, c):
        d.mkdir()
    (c / "libcef.dll").write_text("")
    assert MG.remember_seen(str(a / "game.exe")) and MG.remember_seen(str(b / "game.exe"))
    assert not MG.remember_seen(str(a / "game.exe"))
    assert not MG.remember_seen(str(c / "chat.exe"))
    assert len(store["mining"]["auto_exes"]) == 2


def test_quiet_probe_never_starts_a_process(monkeypatch):
    import features as F
    import gpuinfo as GI
    store = {"gpu_probe": None}
    monkeypatch.setattr(F, "CFG", type("C", (), {"__getitem__": lambda s, k: store.get(k),
                                                 "__setitem__": lambda s, k, v: store.__setitem__(k, v)})())
    assert GI.probe(quiet=True) is None
    store["gpu_probe"] = {"dxgi": [{"name": "x"}], "ts": 1}
    monkeypatch.setattr(GI, "boot_time", lambda: 0.0)
    assert GI.probe(quiet=True)["dxgi"]
    monkeypatch.setattr(GI, "boot_time", lambda: 100.0)  # кеш з минулого запуску Windows: LUID уже інші
    assert GI.probe(quiet=True) is None
    store["gpu_probe"] = {"dxgi": [{"name": "x"}], "ts": "200"}
    assert GI.probe(quiet=True) is None


def test_sign_script_keeps_the_password_off_the_command_line():
    import os
    from _util import ROOT
    b = open(os.path.join(ROOT, "packaging", "sign.cmd"), "rb").read()
    b.decode("ascii")
    assert b.count(b"\n") == b.count(b"\r\n")
    bat = open(os.path.join(ROOT, "packaging", "build_installer.bat"), "rb").read().decode("ascii")
    assert "OPTIMAX_PFX_PASS%" not in bat and "sign.cmd" in bat


def test_refresh_rate_revert_waits_when_monitors_cannot_be_read(monkeypatch):
    import display as D
    mid = r"MONITOR\GSM5B7F\{4d36e96e-e325-11ce-bfc1-08002be10318}\0003"
    other = r"MONITOR\DEL4000\{4d36e96e-e325-11ce-bfc1-08002be10318}\0001"

    def setup(devs, ids):
        monkeypatch.setattr(D, "_devices", lambda: [(d, 1) for d in devs])
        monkeypatch.setattr(D, "monitor_id", lambda d: ids.get(d, ""))
    setup([r"\\.\DISPLAY1", r"\\.\DISPLAY2"], {r"\\.\DISPLAY1": other, r"\\.\DISPLAY2": mid})
    assert D.locate(mid, r"\\.\DISPLAY1") == (r"\\.\DISPLAY2", False)  # монітор переїхав на інший вихід
    setup([r"\\.\DISPLAY1"], {r"\\.\DISPLAY1": other})
    assert D.locate(mid, r"\\.\DISPLAY2") == ("", True)  # точно відключили
    setup([], {})
    assert D.locate(mid, r"\\.\DISPLAY1") == ("", False)  # не прочиталось — не вирішуємо
    setup([r"\\.\DISPLAY1"], {})
    assert D.locate(mid, r"\\.\DISPLAY1") == (r"\\.\DISPLAY1", False)
    ps = D.undo_ps(r"\\.\DISPLAY1", 60, mid)
    assert "if ($null -eq $d) { exit 1 }" in ps


def test_sign_script_passes_password_and_path_intact(tmp_path):
    """На Windows: sign.cmd так, як його запускає Inno Setup (cmd /s /c), з паролем зі спецсимволами й шляхом із
    пробілом; фейковий signtool записує свої аргументи."""
    import os
    import subprocess
    import sys
    from _util import ROOT, skip
    if sys.platform != "win32":
        skip("cmd.exe")
    fake = tmp_path / "fake signtool.cmd"
    out = tmp_path / "args.txt"
    fake.write_text('@echo off\r\n>"%s" echo %%*\r\nexit /b 0\r\n' % out, encoding="ascii")
    target = tmp_path / "Optima X.exe"
    target.write_bytes(b"MZ")
    sign = os.path.join(ROOT, "packaging", "sign.cmd")
    env = dict(os.environ, OPTIMAX_SIGNTOOL=str(fake), OPTIMAX_PFX=str(tmp_path / "c.pfx"),
               OPTIMAX_PFX_PASS="p&ss!w0rd^x")
    env.pop("OPTIMAX_CERT_SHA1", None)
    cmdline = f'cmd.exe /s /c ""{sign}" "{target}""'  # як /Sstd=cmd.exe /s /c $q$q…sign.cmd$q $f$q
    rc = subprocess.run(cmdline, env=env, shell=False).returncode
    args = out.read_text(encoding="ascii", errors="replace")
    assert rc == 0, args
    assert '/p "p&ss!w0rd^x"' in args and f'"{target}"' in args and "/f " in args
    env["OPTIMAX_CERT_SHA1"] = "ABCDEF0123"
    assert subprocess.run(cmdline, env=env, shell=False).returncode == 0
    args = out.read_text(encoding="ascii", errors="replace")
    assert '/sha1 "ABCDEF0123"' in args and "/p " not in args
    # аудит 7.8: помилка signtool доходить до збирача, а не губиться
    fake.write_text('@echo off\r\nexit /b 7\r\n', encoding="ascii")
    assert subprocess.run(cmdline, env=env, shell=False).returncode == 7
    # пароль з лапкою: відмова до виклику signtool, і нічого з пароля не виконується як команда
    del env["OPTIMAX_CERT_SHA1"]
    marker = tmp_path / "pwned.txt"
    fake.write_text('@echo off\r\n>"%s" echo called\r\nexit /b 0\r\n' % out, encoding="ascii")
    out.unlink()
    env["OPTIMAX_PFX_PASS"] = 'ab"cd&echo x>"%s"' % marker
    assert subprocess.run(cmdline, env=env, shell=False).returncode == 4
    assert not out.exists() and not marker.exists()


def test_amd_stock_voltage_comes_from_protected_copy_not_settings(tmp_path, monkeypatch):
    """Аудит 7.8: «заводська» напруга з settings.json (її може переписати будь-яка програма) не піднімає межу
    андервольту й не відновлюється: межа й відновлення — із захищеної копії, без неї AMD — скидання драйвера."""
    import gputune as GT
    from test_gputune import Cfg, _Env
    with _Env():
        cfg, t = Cfg(), GT.DemoTuner("amd")
        t.caps["voltage"] = dict(t.caps["voltage"], max=1300)  # верх діапазону драйвера — перенапруга
        GT.remember_original(cfg, t)
        assert GT.trusted_stock(t)["voltage"] == 1150
        st = GT.state(cfg)
        st["orig"][t.key]["voltage"] = 1300  # підмінили у settings.json
        GT.save_state(cfg, st)
        GT.apply_profile(cfg, t, dict(voltage=1290))
        assert t.state["voltage"] == 1150
        t.state["voltage"] = 1000
        assert GT.restore_original(cfg, t) and t.state["voltage"] == 1150
        assert GT.trusted_stock(t) is None
        # захищеної копії немає (оновлення з 7.7): межа — поточна напруга, відновлення — скидання драйвера
        t.state["voltage"] = 1100
        GT.save_state(cfg, dict(GT.state(cfg), orig={t.key: dict(voltage=1300)}))
        GT.apply_profile(cfg, t, dict(voltage=1290))
        assert t.state["voltage"] == 1100
        assert GT.restore_snapshot(t, {"voltage": 1300}) is None


def test_state_query_failure_is_not_absent(monkeypatch):
    """Аудит 7.8: «функції немає» — лише коли скрипт перевірки сам це сказав; збій запиту чи порожній вивід —
    невідомо (7.9, аудит 2: команда не виконується, крок — невдалий), а не «готово» без дії."""
    import engine as E
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(E, "DRY_RUN", False)
    pre = ("ps", E.pre_state("Get-WindowsReservedStorageState", "ReservedStorageState"), "Disabled", "absent")
    for out, want in (("", "unknown"), ("error\n", "unknown"), ("absent\n", "absent"), ("Disabled\n", "already"), ("Enabled", "")):
        monkeypatch.setattr(E, "ps", lambda *a, o=out, **k: (0, o))
        assert E._cmd_pre(pre) == want, out
    assert "-ErrorAction SilentlyContinue -ErrorVariable e" in pre[1] and "$r.ReservedStorageState" in pre[1]


def test_undo_keeps_interrupted_batch_marker(tmp_path, monkeypatch):
    """Аудит 7.8: фоновий відкат під час запуску не затирає позначку перерваного пакета (її читає recover_on_start)."""
    import engine as E
    j = E.Journal(str(tmp_path / "back.json"))
    monkeypatch.setattr(E, "JOURNAL", j)
    j.begin_op("apply", ["a"], "")
    j.put("a", [{"t": "ps", "c": "# demo"}], title="a")
    E.undo_ids(["nothing-here"], lambda *_: None)  # фоновий відкат чогось іншого
    assert (j.op() or {}).get("kind") == "apply"
    E.undo_ids(["a"], lambda *_: None)  # відкат самого перерваного пакета — позначку знято
    assert j.op() is None
