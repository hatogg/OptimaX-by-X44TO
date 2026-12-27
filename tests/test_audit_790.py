"""Аудит перед 7.9: записи відкату, що губилися; «готово» там, де крок не вдався; стан, який не скидався; дані з
чужих файлів. Команди Windows не виконуються: engine.run / engine.ps підмінені, журнал — тимчасовий файл."""
import json
import os
import sys
import tempfile

import pytest

from _util import APP_FILES  # noqa: F401  (шляхи модулів)
if "engine" not in sys.modules:  # окремий запуск файла: режим перегляду й чиста папка налаштувань
    sys.argv = ["x", "--dry-run", "--lang=en"]
    os.environ["APPDATA"] = tempfile.mkdtemp(prefix="oxt_")
import engine as E
import features as F

REC = {"t": "reg", "p": r"HKCU\Software\OxTest", "n": "V", "old": None}
REC2 = dict(REC, n="W")


def quiet(*_a):
    return None


@pytest.fixture
def journal(monkeypatch, tmp_path):
    j = E.Journal(str(tmp_path / "back.json"))
    monkeypatch.setattr(E, "JOURNAL", j)
    return j


@pytest.fixture
def cfg(monkeypatch, tmp_path):
    c = F.Config(str(tmp_path / "settings.json"))
    monkeypatch.setattr(F, "CFG", c)
    return c


@pytest.fixture
def live(monkeypatch):
    """Наче на Windows: команди «виконуються» через підмінений run, що повертає rc за початком команди."""
    calls, rcs = [], {}

    def run(cmd, *_a, **_k):
        s = cmd if isinstance(cmd, str) else " ".join(cmd)
        calls.append(s)
        return next(((r if isinstance(r, tuple) else (r, "")) for p, r in rcs.items() if s.startswith(p)), (0, ""))
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(E, "run", run)
    run.calls, run.rcs = calls, rcs
    return run


# ───────── журнал відкату ─────────
def test_interrupted_reapply_keeps_wal_when_journal_is_not_writable(journal, monkeypatch):
    journal.put("a", [REC])
    journal.begin("a")
    journal.note([REC2])

    def full(*_a, **_k):
        raise E.JournalError("disk full")
    with monkeypatch.context() as m:
        m.setattr(journal, "put", full)
        E.recover_interrupted(quiet)
    assert journal.interrupted()["undo"] == [REC2]
    E.recover_interrupted(quiet)  # диск звільнили — наступний запуск дописує запис
    assert REC2 in journal.get("a")["undo"] and journal.interrupted() is None


def test_begin_moves_leftover_wal_to_journal(journal):
    journal.begin("old", "Old")
    journal.note([REC])
    journal.detach()  # відкат не вдався, журнал тоді не записався
    journal.begin("new")
    journal.commit("new", [REC2])
    assert journal.get("old")["undo"] == [REC] and journal.has("new")


def test_reapply_clears_partial_mark(journal):
    journal.put("a", [REC, REC2])
    journal.replace_undo("a", [REC])
    journal.begin("a")
    journal.commit("a", [REC2])
    assert not journal.get("a").get("partial")
    assert not json.load(open(journal.path, encoding="utf-8"))["applied"]["a"].get("partial")


# ───────── чесний результат ─────────
def ctx_of(fn, **hw):
    ctx = E.Ctx(quiet, hw=hw)
    ctx.begin()
    fn(ctx)
    return ctx


def test_memory_compression_unknown_state_changes_nothing(live, monkeypatch):
    seen = []
    monkeypatch.setattr(E, "ps", lambda s, *_a, **_k: (seen.append(s), (1, "Access denied"))[1])
    ctx = ctx_of(E.f_memory_compression, ram_gb=64)
    assert ctx.failed and not ctx.undo and len(seen) == 1


def test_pagefile_unknown_state_is_not_done(live, monkeypatch):
    monkeypatch.setattr(E, "ps", lambda *_a, **_k: (1, "error"))
    assert ctx_of(E.f_pagefile).failed
    monkeypatch.setattr(E, "ps", lambda *_a, **_k: (0, "False"))  # заданий вручну — свідомо не чіпаємо
    assert not ctx_of(E.f_pagefile).failed


def test_nic_read_failure_is_not_done(live, monkeypatch):
    monkeypatch.setattr(E, "ps", lambda *_a, **_k: (E.TIMEOUT_RC, "[TIMEOUT]"))
    assert ctx_of(E.f_nic_power).failed
    monkeypatch.setattr(E, "ps", lambda *_a, **_k: (0, ""))  # змінювати справді нічого
    assert not ctx_of(E.f_nic_power).failed


@pytest.mark.parametrize("fn", [E.a_fix_audio, E.a_fix_search])
def test_service_that_did_not_start_is_failure(live, fn):
    live.rcs["net start"] = 2
    assert ctx_of(fn).failed
    live.rcs["sc query"] = (0, "STATE : 4  RUNNING")  # вже працює — net start теж повертає 2
    assert not ctx_of(fn).failed


def test_net_actions_report_failure(live):
    live.rcs.update({"netsh int ip reset": 1, "arp": 1})
    assert not ctx_of(E.a_net_reset).failed
    live.rcs["netsh winsock"] = 1
    assert ctx_of(E.a_net_reset).failed == ["netsh winsock reset"]
    live.rcs["ipconfig /flushdns"] = 1
    assert ctx_of(E.a_flush_dns).failed


def test_amd_ulps_describes_the_change():
    t = next(t for t in E.TWEAKS if any(op[0] == "dyn" and op[1] is E.dyn_amd_ulps for op in t.ops))
    assert any("EnableUlps=0" in line for line in E.describe_ops(t))


def test_restore_point_result_is_reported(journal, monkeypatch):
    monkeypatch.setattr(E, "BEFORE_APPLY", [])
    t = E.Tweak("ox_test", "perf", [], custom=True)
    for ok in (True, False):
        monkeypatch.setattr(E, "create_restore_point", lambda _log, ok=ok: {"ok": ok})
        assert E.apply_tweaks([t], quiet, restore_point=True)["restore_point"] is ok
    assert "restore_point" not in E.apply_tweaks([t], quiet)


def test_baseline_restore_checks_deletion(live, monkeypatch):
    import baseline as BL
    monkeypatch.setattr(BL, "base_ok", lambda *_a: True)
    monkeypatch.setattr(E, "reg_del_value", quiet)
    monkeypatch.setattr(E, "reg_get", lambda *_a: (4, 1))
    it = dict(kind="reg", key="k", path="HKLM\\X", name="V", base=None)
    assert BL.restore([it], quiet) == {"ok": 0, "fail": 1}
    monkeypatch.setattr(E, "reg_get", lambda *_a: None)
    assert BL.restore([it], quiet) == {"ok": 1, "fail": 0}


def test_missing_task_counts_as_deleted(live):
    live.rcs["schtasks"] = 1
    assert F.delete_task("OptimaX") and F.set_autostart(False)
    live.rcs.clear()
    live.rcs["schtasks /Delete"] = 1  # задача є, але не видаляється
    assert not F.delete_task("OptimaX")


# ───────── сторож і пробний режим ─────────
def test_guard_forget_keeps_records_still_changed(journal, cfg, live, monkeypatch):
    import guard as G
    monkeypatch.setattr(E, "reg_get", lambda _p, n: None if n == "V" else (4, 1))
    journal.put("a", [REC, REC2])
    journal.put("b", [REC])
    G.forget(["a", "b"])
    assert journal.get("a")["undo"] == [REC2] and not journal.has("b")


def test_guard_ignores_partly_undone_tweak(journal, cfg, live, monkeypatch):
    import guard as G
    tid = next(t.id for t in E.TWEAKS if G.guarded(t.id) and any(op[0] == "reg" for op in t.ops))
    monkeypatch.setattr(E, "op_state", lambda *_a: False)
    journal.put(tid, [REC])
    assert G.check_reverted() == [tid]
    journal.replace_undo(tid, [REC])
    assert G.check_reverted() == []


def test_trial_stays_until_everything_is_undone(journal, cfg, monkeypatch):
    import guard as G
    journal.put("a", [REC])
    journal.put("b", [REC2])
    cfg["trial"] = {"ids": ["a", "b"], "ts": 1, "boot": 1}
    lines = []
    with monkeypatch.context() as m:
        m.setattr(E, "undo_ids", lambda *_a, **_k: (journal.pop("a"), {"undone": 1, "partial": 1})[1])
        assert G.end_trial(False, lines.append)["ok"] is False
    assert cfg["trial"]["ids"] == ["b"] and not any(E.tr("trial.reverted") in x for x in lines)
    assert G.end_trial(False, lines.append)["ok"] and cfg["trial"] is None


# ───────── «Еко» і режим гри ─────────
def test_eco_auto_turns_off_after_restart_on_mains(cfg, monkeypatch):
    import ecomode as ECO
    monkeypatch.setattr(ECO, "active", lambda: True)
    cfg["eco"] = dict(cfg["eco"], auto=True)
    cfg["eco_state"] = {"ts": 1, "auto": True}
    a = ECO.AutoSwitch()
    assert [a.tick(cfg, True), a.tick(cfg, True)] == ["perf", None]
    cfg["eco_state"] = {"ts": 1, "auto": False}  # увімкнене вручну — не чіпаємо
    assert ECO.AutoSwitch().tick(cfg, True) is None


def test_eco_gpu_limit_is_retried(journal, cfg, monkeypatch):
    import ecomode as ECO
    g = {"key": "k", "prev": 200, "set": 140}
    cfg["eco_state"] = {"ts": 1, "gpu": g}
    monkeypatch.setattr(ECO, "_gpu_restore", lambda *_a: False)
    assert ECO.disable(cfg, quiet)["partial"] == 1
    assert cfg["eco_state"] == {"gpu": g, "tries": 0}
    for n in (1, 2, 3):
        ECO.startup(cfg, quiet)
        assert cfg["eco_state"]["tries"] == n
    ECO.startup(cfg, quiet)
    assert cfg["eco_state"] is None  # не без кінця
    cfg["eco_state"] = {"gpu": g, "tries": 0}
    monkeypatch.setattr(ECO, "_gpu_restore", lambda *_a: True)
    ECO.startup(cfg, quiet)
    assert cfg["eco_state"] is None


def test_booster_stop_reports_what_did_not_return(journal, cfg, live, monkeypatch):
    b = F.GameBooster(cfg)
    monkeypatch.setitem(sys.modules, "winkey", type("W", (), {"BLOCKER": type("B", (), {
        "stop": staticmethod(quiet), "active": False})}))
    back = []
    monkeypatch.setattr(E, "active_scheme", lambda: E.HIGH_PERF)
    monkeypatch.setattr(E, "_undo_powercfg", lambda *a: back.append(a[:2]))
    live.rcs.update({"net start": 5, "sc query": 1, "powercfg": 1})
    cfg["booster_state"] = {"services": ["WSearch"], "plan": E.BALANCED, "dnd": None}
    lines = []
    r = b._stop(lines.append)
    assert r == {"ok": False, "partial": 1} and back == [("setactive", E.BALANCED)]
    assert E.tr("g.restored") not in lines and cfg["booster_state"] is None
    live.rcs.clear()
    cfg["booster_state"] = {"services": ["WSearch"], "plan": E.BALANCED, "dnd": None}
    assert b._stop(lines.append) == {"ok": True} and E.tr("g.restored") in lines


# ───────── дані з файлів ─────────
def test_locked_settings_are_not_replaced_by_backup(monkeypatch, tmp_path):
    p = tmp_path / "settings.json"
    p.write_text(json.dumps({"theme": "light"}), encoding="utf-8")
    (tmp_path / "settings.json.bak").write_text(json.dumps({"theme": "dark"}), encoding="utf-8")
    real, n = F.Config._read, []

    def locked(path):
        if path == str(p) and len(n) < 2:
            n.append(1)
            raise PermissionError(13, "locked")
        return real(path)
    monkeypatch.setattr(F.Config, "_read", staticmethod(locked))
    monkeypatch.setattr(F.time, "sleep", quiet)
    c = F.Config(str(p))
    assert c["theme"] == "light" and c.problem is None and p.exists()


def test_import_profile_takes_only_known_types(cfg, tmp_path, monkeypatch):
    import transfer as TR
    monkeypatch.setattr(TR, "_local_exe", lambda p: p.lower().endswith(".exe"))  # exe наче є на цьому ПК
    f = tmp_path / "p.json"
    f.write_text(json.dumps({"app": E.APP_NAME, "selected": [["x"], 5], "booster": {"dnd": "yes", "evil": 1,
                 "winkey": True}, "cleaner": {"standby_mb": "багато", "free_mb": 512},
                 "games": [{"path": 5}, {"path": "C:\\G\\a.exe"}, {"path": "c:\\g\\A.exe"}]}), encoding="utf-8")
    d = F.import_profile(str(f))
    assert d["selected"] == []
    assert cfg["booster"]["dnd"] is True and cfg["booster"]["winkey"] is True and "evil" not in cfg["booster"]
    assert cfg["cleaner"]["standby_mb"] == 1024 and cfg["cleaner"]["free_mb"] == 512
    assert [g["path"] for g in cfg["games"]] == ["C:\\G\\a.exe"]


def test_transfer_carries_all_booster_options_and_checks_types(cfg):
    import transfer as TR
    assert set(TR.BOOSTER_KEYS) == set(F.DEFAULTS["booster"])
    TR.apply_settings({"booster": {"wu_hold": True, "kill": "no"}, "cleaner": {"free_mb": []}})
    assert cfg["booster"]["wu_hold"] is True and cfg["booster"]["kill"] is True
    assert cfg["cleaner"]["free_mb"] == 1024


def test_library_survives_foreign_records(cfg):
    import library as LB
    ok = {"exe": "a.exe", "name": "A", "start": 100, "last": 160, "end": None}
    cfg["play"] = {"sessions": [1, {"exe": 2}, {"exe": "b.exe", "start": "x"}, ok], "totals": [1]}
    assert LB.close_lost() == 1 and LB.totals() == {"a.exe": 60}
    good = dict(key="k", name="G", dir="C:\\G", exes=["g.exe"])
    cfg["library"] = {"games": [1, {"name": "x"}, good]}
    assert LB.games() == [good]
    cfg["library"] = {"games": "x"}
    assert LB.games() == [] and LB.known_exes() == {}


def test_empty_shader_backup_does_not_hide_previous(live, monkeypatch, tmp_path):
    import gpudiag as GD
    old = tmp_path / "b" / "100" / "0"
    old.mkdir(parents=True)
    (old / "x.bin").write_bytes(b"1234")
    monkeypatch.setattr(GD, "backup_dir", lambda: str(tmp_path / "b"))
    monkeypatch.setattr(GD, "shader_dirs", lambda: [])
    assert GD.shader_backup_clear(quiet)["moved"] == 0
    assert GD.last_backup()["ts"] == 100


def test_afterburner_outside_program_files_is_not_elevated(live, monkeypatch, tmp_path):
    pytest.importorskip("PyQt6")
    import benchtools as BT
    import pages_tools as PT
    exe = tmp_path / "MSI" / "MSIAfterburner.exe"
    exe.parent.mkdir()
    exe.write_bytes(b"MZ")
    started, opened = [], []
    monkeypatch.setattr(PT, "APP_DIR", str(tmp_path))
    monkeypatch.setattr(PT.subprocess, "Popen", lambda a, **_k: started.append(a[0]))
    monkeypatch.setattr(PT.SF, "open_external", lambda p: opened.append(p) or True)
    cls = next(c for c in vars(PT).values() if isinstance(c, type) and "open_afterburner" in vars(c))
    me = type("P", (), {"main": type("M", (), {"toast": staticmethod(quiet)}), "page": None})()
    cls.open_afterburner(me)
    assert opened == [str(exe)] and not started
    monkeypatch.setattr(BT, "trusted", lambda _p: True)
    cls.open_afterburner(me)
    assert started == [str(exe)]
