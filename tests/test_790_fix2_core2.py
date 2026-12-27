"""7.9 (аудит 2): відкат спільних значень і схеми живлення, порядок без годинника, невідомий стан до команди, чесне
«нема чого міняти», довгі рядки OptimaX-Rescue.cmd, утрачений журнал, два облікові записи Windows, середовище."""
import json
import os
import subprocess
import sys
import types

import pytest

from _util import ROOT, SCRIPTS, env_for, tail

import ecomode as ECO
import engine as E
import lifecycle as L
import rescue as RS
import secfs as SF

BAL, ECO_G = E.BALANCED, ECO.ECO_GUID
ULT = "deadbeef-0000-4000-8000-000000000002"
A, B = "S-1-5-21-1-2-3-1001", "S-1-5-21-1-2-3-1002"
quiet = lambda *_a: None  # noqa: E731
KEY = r"HKLM\SOFTWARE\T"


def reg(p, n, old, **kw):
    return dict({"t": "reg", "p": p, "n": n, "old": None if old is None else [4, old]}, **kw)


def cmd(c):
    return {"t": "cmd", "c": c}


@pytest.fixture
def journal(tmp_path, monkeypatch):
    j = E.Journal(str(tmp_path / "back.json"))
    monkeypatch.setattr(E, "JOURNAL", j)
    monkeypatch.setattr(RS, "rescue_dir", lambda: str(tmp_path))
    return j


@pytest.fixture
def win(monkeypatch):
    """Фальшивий реєстр і powercfg під «справжнім» відкатом."""
    st = types.SimpleNamespace(reg={}, active=BAL, plans={BAL, ULT}, calls=[], sid="")

    def run(c, *_a, **_k):
        a = c if isinstance(c, list) else c.split()
        st.calls.append(" ".join(a))
        if a[0] != "powercfg":
            return 0, ""
        if a[1] == "/list":
            return 0, "\n".join(st.plans)
        if a[1] == "/getactivescheme":
            return 0, st.active
        if a[1] == "-setactive":
            st.active = a[2] if a[2] in st.plans else st.active
            return int(a[2] not in st.plans), ""
        if a[1] == "-delete":
            if a[2] == st.active:
                return 1, "active"
            st.plans.discard(a[2])
        return 0, ""
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(E, "run", run)
    monkeypatch.setattr(E, "ps", lambda c, *a, **k: run("ps " + c))
    monkeypatch.setattr(E, "is_admin", lambda: True)
    monkeypatch.setattr(E, "invalidate_live", quiet)
    monkeypatch.setattr(E, "reg_get", lambda p, n: st.reg.get((p, n)))
    monkeypatch.setattr(E, "reg_set", lambda p, n, v, t: st.reg.__setitem__((p, n), (4, v)))
    monkeypatch.setattr(E, "reg_del_value", lambda p, n: st.reg.pop((p, n), None))
    monkeypatch.setattr(SF, "user_sid", lambda: st.sid, raising=False)
    monkeypatch.setattr(E, "_account_exists", lambda sid: True)
    return st


# ───────── 1. sync: початкове значення переходить до новішої зміни ─────────
def test_sync_hands_the_original_to_the_newer_change(journal, win, tmp_path):
    journal.put("old", [reg(KEY, "V", 111)])
    journal.put("new", [reg(KEY, "V", 1), reg(KEY, "Q", 5)])
    win.reg[(KEY, "V")] = (4, 111)  # Rescue повернув «old», а «new» — не весь
    (tmp_path / "done.txt").write_text("old\n")
    assert RS.sync() == ["old"]
    E.undo_ids(["new"], quiet)
    assert win.reg[(KEY, "V")] == (4, 111) and not journal.count()


# ───────── 2–3. схема живлення ─────────
LEGACY = [{"t": "ps", "c": f"powercfg -delete {ECO_G} 2>$null; exit 0"},
          {"t": "ps", "c": f"powercfg -setactive {ULT} 2>$null; if($LASTEXITCODE -ne 0){{powercfg -setactive {BAL}}};"
                           "exit $LASTEXITCODE"}]


@pytest.mark.parametrize("legacy", [True, False])
def test_eco_plan_is_undone_by_the_checked_path(journal, win, legacy):
    recs = LEGACY if legacy else [cmd(f"powercfg -delete {ECO_G}"), cmd(f"powercfg -setactive {ULT}")]
    assert [E.plan_step(r) for r in recs] == [("delete", ECO_G), ("setactive", ULT)]
    assert [str(x) for r in recs for x in RS.undo_lines(r)] == [
        f"powercfg -delete {ECO_G}", f"powercfg -setactive {ULT} >nul 2>&1 || powercfg -setactive {BAL}"]
    journal.put(ECO.ECO_ID, [dict(r) for r in recs])
    win.plans.add(ECO_G)
    win.active = ECO_G
    assert E.undo_one(ECO.ECO_ID, quiet) is True
    assert win.active == ULT and ECO_G not in win.plans


def test_active_plan_that_stays_is_not_deleted(journal, win, monkeypatch):
    win.plans.add(ECO_G)
    win.active = ECO_G
    monkeypatch.setattr(E, "set_scheme", lambda g, log=None: (1, "Group policy override"))
    journal.put(ECO.ECO_ID, [cmd(f"powercfg -delete {ECO_G}")])
    assert E.undo_one(ECO.ECO_ID, quiet) == "partial" and journal.has(ECO.ECO_ID)


@pytest.mark.parametrize("legacy", [True, False])
def test_older_plan_change_undone_while_a_newer_one_holds_the_plan(journal, win, legacy):
    journal.put("ultimate_power", [cmd(f"powercfg -delete {ULT}"), cmd(f"powercfg -setactive {BAL}")])
    journal.put(ECO.ECO_ID, LEGACY if legacy else [cmd(f"powercfg -delete {ECO_G}"), cmd(f"powercfg -setactive {ULT}")])
    win.plans.add(ECO_G)
    win.active = ECO_G
    assert E.undo_one("ultimate_power", quiet) is True
    assert win.active == ECO_G and ULT not in win.plans  # «Еко» діє далі, а його «повернути» — уже ваша схема
    assert E.undo_one(ECO.ECO_ID, quiet) is True
    assert win.active == BAL and win.plans == {BAL} and not journal.count()


def test_created_plan_survives_while_the_newer_change_uses_it(journal, win):
    journal.put("gprof:power", [cmd(f"powercfg -delete {ULT}"), cmd(f"powercfg -setactive {BAL}")])
    journal.put("ultimate_power", [cmd(f"powercfg -setactive {ULT}")])
    win.active = ULT
    assert E.undo_one("gprof:power", quiet) is True and win.active == ULT
    assert E.undo_one("ultimate_power", quiet) is True and win.active == BAL and win.plans == {BAL}


# ───────── 4. порядок ─────────
def test_clock_set_back_keeps_the_undo_order(journal, win, monkeypatch):
    now = [2_000_000_000]
    monkeypatch.setattr(E.time, "time", lambda: now[0])
    journal.put("first", [reg(KEY, "V", 111)])
    now[0] -= 400 * 86400
    journal.put("second", [reg(KEY, "V", 1)])
    now[0] += 5
    journal.put("third", [reg(KEY, "Z", 1)])
    assert journal.newest_first() == ["third", "second", "first"]
    assert E.Journal(journal.path).newest_first() == ["third", "second", "first"]
    assert RS.batches(journal) == [["third", "second"], ["first"]]


# ───────── 5. стан до команди невідомий ─────────
@pytest.mark.parametrize("rc,out,want", [
    (1, "Access is denied", "unknown"), (0, "disabledynamictick      Ja", "unknown"), (0, "nx   OptIn", ""),
    (0, "disabledynamictick      Yes", "already"), (0, "disabledynamictick      No", ""),
    (0, "disabledynamictick      Nein", "")])
def test_bcd_state(win, monkeypatch, rc, out, want):
    op = E.BY_ID["dynamic_tick"].ops[0]
    monkeypatch.setattr(E, "run", lambda *a, **k: (rc, out))
    assert E._cmd_pre(op[4]) == want


def test_unknown_state_neither_runs_nor_records(journal, win, monkeypatch):
    ran = []
    monkeypatch.setattr(E, "_cmd_pre", lambda pre: "unknown")
    monkeypatch.setattr(E, "run", lambda c, *a, **k: ran.append(c) or (0, ""))
    ctx = E.Ctx(quiet, journal=journal)
    op = E.C("x /off", "x /on", pre=("rc0", "q"))
    E.exec_op(op, ctx)
    assert not ran and not ctx.undo and ctx.failed
    journal.put("t", [cmd("x /on")])  # початковий стан уже в журналі — повторне застосування працює, як раніше
    E.exec_op(op, ctx)
    assert ran == ["x /off"]


# ───────── 6. запис відкату — до створення схеми ─────────
@pytest.mark.parametrize("accepts", [True, False])
def test_ultimate_copy_is_journalled_before_it_exists(win, monkeypatch, accepts):
    ctx, seen, base = E.Ctx(quiet), [], E.run

    def run(c, *a, **k):
        w = c if isinstance(c, list) else c.split()
        if w[1] != "-duplicatescheme":
            return base(c, *a, **k)
        seen.append([r["c"] for r in ctx.undo])
        if len(w) > 3 and not accepts:
            return 1, "Invalid Parameters"
        win.plans.add(w[3] if len(w) > 3 else ULT)
        return 0, f"GUID: {w[3] if len(w) > 3 else ULT}"
    win.plans = {BAL}
    monkeypatch.setattr(E, "run", run)
    E.f_ultimate(ctx)
    new = win.active
    assert new != BAL and len(seen[0]) == 1 and seen[0][0].startswith("powercfg -delete ")
    assert [r["c"] for r in ctx.undo] == [f"powercfg -delete {new}", f"powercfg -setactive {BAL}"]
    assert (seen[0][0].endswith(new)) is accepts


# ───────── 7. «нема чого міняти» — не «готово» ─────────
def _apply(ops, **kw):
    return E.apply_tweaks([E.Tweak("t", "perf", ops, custom=True, **kw)], quiet, header=False)


def test_nothing_to_change_is_skipped_not_done(journal, win, monkeypatch):
    monkeypatch.setattr(E, "svc_get_start", lambda n: None)
    monkeypatch.setattr(E, "ps", lambda c, *a, **k: (0, "False" if "AutomaticManagedPagefile" in c else "[]"))
    for op in (E.S("Gone"), E.P("NOPE", 1), E.F(E.f_wifi_gaming), E.F(E.f_pagefile), E.D(E.dyn_msi_gpu)):
        r = _apply([op])
        assert (r["ok"], r["fail"], r["partial"], r["skipped"]) == (0, 0, 0, 1), op
        assert r["status"] == {"t": "already"} and not journal.count()  # розумна оптимізація: не збій
    assert _apply([E.S("Gone"), E.R(KEY, "V", 1)])["ok"] == 1  # решта змінилася — «готово»
    assert _apply([E.S("Gone"), E.C("x")])["ok"] == 1  # виконано команду без відкату


def test_failed_gpu_query_is_a_failure(journal, win, monkeypatch):
    monkeypatch.setattr(E, "ps", lambda *a, **k: (1, "Get-PnpDevice : ..."))
    assert _apply([E.D(E.dyn_msi_gpu)])["fail"] == 1


# ───────── 8. рядок .cmd ─────────
@pytest.mark.parametrize("old", [[1, "A" * 8000 + " & echo X & rem "], [3, "hex:" + "ab" * 4200], [1, "ї" * 9000]])
def test_too_long_line_is_a_failed_step(journal, old):
    rec = {"t": "reg", "p": KEY, "n": "V", "old": old if old[0] == 1 else [3, E._enc(b"\xab" * 4200)]}
    journal.put("t", [rec, reg(KEY, "W", 1)])
    s = RS.build_script(journal)
    assert max(map(len, s.split("\r\n"))) <= RS.LINE_MAX and "echo X" not in s
    assert f'set /a FAIL+=1 & >>"%~dp0failed.txt" echo t: {RS.TOO_LONG}' in s and "/v \"W\"" in s


# ───────── 9. журнал зайнятий чи втрачений ─────────
def _interrupted_reapply(journal):
    journal.put("t", [reg(KEY, "a", None)])
    journal.begin("t")
    journal.note([reg(KEY, "a", 1), reg(KEY, "b", None)])


def test_pending_record_waits_for_an_unreadable_journal(journal, win, monkeypatch):
    _interrupted_reapply(journal)
    win.reg.update({(KEY, "a"): (4, 1), (KEY, "b"): (4, 1)})
    with monkeypatch.context() as m:
        m.setattr(E.time, "sleep", quiet)
        m.setattr(E.Journal, "_read", staticmethod(lambda p: (_ for _ in ()).throw(PermissionError(13, "x"))))
        m.setattr(E, "JOURNAL", E.Journal(journal.path))
        E.recover_interrupted()
        assert os.path.exists(journal.wal)
    monkeypatch.setattr(E, "JOURNAL", E.Journal(journal.path))
    E.recover_interrupted()
    E.undo_ids(["t"], quiet)
    assert not win.reg and not os.path.exists(journal.wal)


def test_lost_journal_uses_pending_record_and_keeps_the_old_rescue(journal, win, monkeypatch):
    _interrupted_reapply(journal)
    win.reg.update({(KEY, "a"): (4, 1), (KEY, "b"): (4, 1)})
    RS.write_rescue(journal)
    for ext in ("", ".bak"):
        with open(journal.path + ext, "w") as f:
            f.write("{")
    assert E.Journal(journal.path).problem == "lost"
    j = E.Journal(journal.path)  # наступний запуск: основний файл уже відкладено, копія зіпсована
    assert j.problem == "lost"
    monkeypatch.setattr(E, "JOURNAL", j)
    E.recover_interrupted()
    assert (KEY, "b") not in win.reg
    j.put("new", [reg(KEY, "c", None)])
    RS.write_rescue(j)
    RS.write_rescue(j)
    kept = RS.kept_copies()
    assert len(kept) == 1
    with open(os.path.join(RS.rescue_dir(), kept[0]), encoding="utf-8") as f:
        assert '/v "a"' in f.read()
    with open(RS.rescue_path(), encoding="utf-8") as f:
        assert '/v "c"' in f.read()


# ───────── 10. два облікові записи Windows ─────────
HK = r"HKCU\Software\T"


def test_undo_from_another_account_leaves_its_records(journal, win):
    log = []
    win.sid = A
    journal.put("t", [reg(HK, "u", 7), reg(KEY, "m", 7)])
    recs = journal.get("t")["undo"]
    assert [r.get("sid") for r in recs] == [A, None] and all(map(E.valid_undo, recs))
    win.sid = B
    r = E.undo_ids(["t"], log.append)
    assert r["partial"] == 1 and win.reg == {(KEY, "m"): (4, 7)}
    assert [x["n"] for x in journal.get("t")["undo"]] == ["u"] and sum("Windows" in x for x in log) == 1
    journal.put("t", [reg(HK, "u", 9)])  # B застосовує те саме в себе — своє початкове значення
    assert E.undo_one("t", quiet) == "partial" and win.reg[(HK, "u")] == (4, 9)
    win.sid = A
    assert E.undo_one("t", quiet) is True and win.reg[(HK, "u")] == (4, 7) and not journal.count()


def test_records_without_owner_work_as_before(journal, win):
    journal.data["applied"]["t"] = {"ts": 1, "undo": [reg(HK, "u", 7)]}
    win.sid = B
    assert E.undo_one("t", quiet) is True and win.reg[(HK, "u")] == (4, 7)
    assert not E.valid_undo(reg(HK, "u", 7, sid="x & calc"))


def test_foreign_change_is_not_shown_as_applied(journal, win, monkeypatch):
    t = E.Tweak("t", "perf", [E.C("x")], custom=True)
    journal.data["applied"]["t"] = {"ts": 1, "undo": [cmd("reg delete HKCU\\X /f")]}
    journal.data["applied"]["t"]["undo"][0]["sid"] = A
    monkeypatch.setattr(E, "LIVE", None)
    win.sid = B
    assert E.probe(t) is False
    win.sid = A
    assert E.probe(t) is True


def test_rescue_skips_steps_of_another_account(journal, win):
    win.sid = A
    journal.put("t", [reg(HK, "u", 7), reg(KEY, "m", 7)])
    s = RS.build_script(journal).split("\r\n")
    who = [x for x in s if x.startswith("whoami /user >nul 2>&1 && (whoami /user")]
    assert len(who) == 1 and A in who[0] and who[0].endswith("|| set OX0=1)")
    assert any(x.startswith("if defined OX0 (set /a FAIL+=1") for x in s)
    assert any(x.startswith('if not defined OX0 (reg add "HKCU') for x in s)
    assert any(x.startswith('reg add "HKLM') for x in s)


# ───────── 11. середовище ─────────
def test_environment_is_an_allow_list(monkeypatch, tmp_path):
    env = {"_PYI_APPLICATION_HOME_DIR": "x", "_MEIPASS2": "x", "APPDATA": "a", "SystemRoot": "w",
           "QT_SCALE_FACTOR": "1", "OPENSSL_MODULES": "x", "QT_QPA_PLATFORM": "x", "PYTHONPATH": "x",
           "JAVA_HOME": "evil", "QT_PLUGIN_PATH": str(tmp_path / "PyQt6" / "plugins"),  # задає PyInstaller
           "QT_QPA_PLATFORM_PLUGIN_PATH": str(tmp_path) + os.pathsep + str(tmp_path.parent / "evil"),
           "OPTIMAX_TEST_CPU_FAULT": "5", "OPTIMAX_BENCH_FAST": "1", "VK_LAYER_PATH": "x", "=C:": "C:\\"}
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    SF.scrub_env(env, {"JAVA_HOME": "good", "TEMP": "sys", "QT_PLUGIN_PATH": "C:\\Qt"})
    assert env.pop("QT_PLUGIN_PATH") == str(tmp_path / "PyQt6" / "plugins")
    assert sorted(env) == ["=C:", "APPDATA", "JAVA_HOME", "OPTIMAX_BENCH_FAST", "QT_SCALE_FACTOR", "SystemRoot",
                           "_MEIPASS2", "_PYI_APPLICATION_HOME_DIR"]
    assert env["JAVA_HOME"] == "good"


# ───────── 12. clean_dir ─────────
def test_clean_dir_holds_every_folder_while_deleting(tmp_path, monkeypatch):
    root = tmp_path / "t"
    (root / "a" / "b").mkdir(parents=True)
    (root / "locked").mkdir()
    for p in ("f", "a/f", "a/b/f", "locked/f"):
        (root / p).write_text("12345")
    held, rm, rmdir = [], os.remove, os.rmdir

    def hold(d):
        if d.endswith("locked"):
            raise PermissionError(d)
        held.append(d)
        return d

    def remove(p, **k):
        d = os.path.dirname(p)
        assert d in held and all(x in held for x in (str(root),))  # папка й усі над нею — під рукою
        rm(p, **k)

    def drop(d, **k):
        assert d not in held and os.path.dirname(d) in held
        rmdir(d, **k)
    monkeypatch.setattr(SF, "data_root", lambda: "")  # на CI тимчасова папка — у захищеній папці OptimaX
    monkeypatch.setattr(SF, "hold_dir", hold)
    monkeypatch.setattr(SF, "release_dir", lambda d: held.remove(d))
    monkeypatch.setattr(os, "remove", remove)
    monkeypatch.setattr(os, "rmdir", drop)
    assert E.clean_dir(str(root)) == 15 and not held
    monkeypatch.undo()
    assert os.listdir(root) == ["locked"] and os.listdir(root / "locked") == ["f"]


def test_records_of_a_deleted_account_can_still_be_undone(monkeypatch):
    monkeypatch.setattr(SF, "user_sid", lambda: "S-1-5-21-1-2-3-1001", raising=False)
    rec = {"t": "reg", "p": "HKCU\\X", "n": "u", "old": [4, 1], "sid": "S-1-5-21-1-2-3-1002"}
    monkeypatch.setattr(E, "_account_exists", lambda sid: True)
    assert E.foreign(rec)
    monkeypatch.setattr(E, "_account_exists", lambda sid: False)
    assert not E.foreign(rec)


@pytest.mark.skipif(sys.platform != "win32", reason="Windows")
def test_clean_dir_really_deletes_on_windows(tmp_path, monkeypatch):
    monkeypatch.setattr(SF, "data_root", lambda: "")
    (tmp_path / "t" / "a" / "b").mkdir(parents=True)
    for p in ("f", "a/f", "a/b/f"):
        (tmp_path / "t" / p).write_text("12345")
    assert E.clean_dir(str(tmp_path / "t")) == 15 and os.listdir(tmp_path / "t") == []


@pytest.mark.skipif(sys.platform != "win32", reason="Windows")
def test_windows_dir_handle_and_sid(tmp_path):
    d = tmp_path / "d"
    d.mkdir()
    h = SF.hold_dir(str(d))
    with pytest.raises(OSError):
        os.rename(d, tmp_path / "e")
    SF.release_dir(h)
    os.rename(d, tmp_path / "e")
    subprocess.run(["cmd", "/c", "mklink", "/J", str(d), str(tmp_path / "e")], check=True, capture_output=True)
    with pytest.raises(OSError):
        SF.hold_dir(str(d))
    out = subprocess.run(["whoami", "/user"], capture_output=True, text=True).stdout
    assert SF.user_sid().startswith("S-1-") and SF.user_sid() in out
    assert E._account_exists(SF.user_sid()) and not E._account_exists("S-1-5-21-1-2-3-4999")


# ───────── 13 і видалення ─────────
def test_hybrid_cores_is_manual_on_ryzen():
    assert not E.auto_ok(E.BY_ID["hybrid_cores"], {"amd_cpu": True}) and E.auto_ok(E.BY_ID["hybrid_cores"], {})


ECO_LOCK = r"""
import json, os, sys
import engine as E, features as F, ecomode as ECO
G = E.run.__globals__; PW, SCHEMES, argv = G["PW"], G["SCHEMES"], G["run_argv"]
def run_argv(a):
    low = [x.lower() for x in a]
    if "powercfg" in low[0]:
        if low[1] == "-duplicatescheme" and len(a) > 3:
            SCHEMES[low[3]] = "copy"; return 0, low[3]
        if low[1] == "-delete" and low[2] == PW["active"]:
            return 1, "active"
    return argv(a)
G["run_argv"] = run_argv
F.CFG["eco"] = dict(F.CFG["eco"], gpu_limit=False, pause_bg=False)
start, log = PW["active"], []
E.apply_tweaks([E.BY_ID["lock_power"]], log.append, header=False)
on = ECO.enable(F.CFG, log.append)["eco"]
argv(["gpupdate"])  # перезавантаження: служба живлення тримає «Еко»
off = ECO.disable(F.CFG, log.append)
E.undo_ids(["lock_power"], log.append)
print("RESULT " + json.dumps([on, off["eco"], PW["active"] == start, ECO.ECO_GUID in SCHEMES, E.JOURNAL.count()]))
"""


def test_eco_goes_off_with_the_plan_locked_by_policy(tmp_path):
    f = tmp_path / "eco_lock.py"
    f.write_text(ECO_LOCK, encoding="utf-8")
    p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "fake_windows.py"), "--out", str(tmp_path)], cwd=ROOT,
                       env=env_for(FAKE_TARGET=str(f), FAKE_HW="gaming"), capture_output=True, text=True, timeout=100)
    line = next((x for x in p.stdout.splitlines() if x.startswith("RESULT ")), "")
    assert line and json.loads(line[7:]) == [True, False, True, False, 0], tail(p.stdout + p.stderr)


def test_uninstall_keeps_the_copy_of_a_lost_rollback(journal, tmp_path):
    assert L.uninstall_cleanup(True, quiet)["left"] == 0
    (tmp_path / (RS.KEPT_NAME + "1.cmd")).write_text("")
    assert L.uninstall_cleanup(True, quiet)["left"] == 1


@pytest.mark.parametrize("err", [None, "OSError: disk full"])
def test_eco_keeps_the_refresh_rate_when_the_old_one_is_not_saved(journal, monkeypatch, err):
    class Cfg(dict):
        save_error = err
    cfg, rates = Cfg(eco={"hz60": True, "gpu_limit": False, "pause_bg": False}, eco_state=None), []
    monkeypatch.setattr(ECO.PW, "rates", lambda: [60, 144])
    monkeypatch.setattr(ECO.PW, "current_rate", lambda: 144)
    monkeypatch.setattr(ECO.PW, "set_rate", lambda hz: rates.append(hz) or True)
    r = ECO.enable(cfg, quiet)
    assert r["eco"] and rates == ([] if err else [60]) and r["partial"] == int(bool(err))
    assert cfg["eco_state"].get("hz") == (None if err else 144)
