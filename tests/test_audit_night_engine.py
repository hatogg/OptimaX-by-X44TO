"""Нічний аудит 7.9.0 (ядро): відкат після збою, відмови служби, OptimaX-Rescue.cmd. Команди Windows не виконуються:
engine.run підмінений, журнал — тимчасовий файл."""
import os
import re
import sys
import tempfile

import pytest

from _util import APP_FILES  # noqa: F401  (шляхи модулів)
if "engine" not in sys.modules:  # окремий запуск файла: режим перегляду й чиста папка налаштувань
    sys.argv = ["x", "--dry-run", "--lang=en"]
    os.environ["APPDATA"] = tempfile.mkdtemp(prefix="oxt_")
import engine as E
import lifecycle as L
import rescue as RS

GUID = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"
REG = {"t": "reg", "p": r"HKCU\Software\OxTest", "n": "V", "old": None}


def quiet(*_a):
    return None


@pytest.fixture
def journal(monkeypatch, tmp_path):
    j = E.Journal(str(tmp_path / "back.json"))
    monkeypatch.setattr(E, "JOURNAL", j)
    monkeypatch.setattr(RS, "rescue_dir", lambda: str(tmp_path))
    return j


@pytest.fixture
def refusing(monkeypatch):
    """Наче на Windows: службу не дають змінити (sc config → 5, «доступ заборонено»), режим лишається auto."""
    calls = []

    def run(cmd, *_a, **_k):
        calls.append(cmd)
        return (5, "denied") if cmd[:2] == ["sc", "config"] else (0, "")
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(E, "run", run)
    monkeypatch.setattr(E, "svc_get_start", lambda _n: "auto")
    return calls


def script_of(journal, undo):
    journal.put("x", undo)
    return RS.build_script(journal)


# ───────── служба, яку Windows не дає змінити ─────────
def test_refused_service_leaves_no_undo_record_and_keeps_running(refusing):
    ctx = E.Ctx(quiet)
    ctx.begin()
    E.exec_op(E.S("DiagTrack"), ctx)
    assert ctx.failed and list(ctx.undo) == []
    assert ["sc", "stop", "DiagTrack"] not in refusing


def test_service_timeout_keeps_the_undo_record(refusing, monkeypatch):
    monkeypatch.setattr(E, "run", lambda *_a, **_k: (E.TIMEOUT_RC, ""))
    ctx = E.Ctx(quiet)
    ctx.begin()
    E.exec_op(E.S("DiagTrack"), ctx)
    assert list(ctx.undo) == [{"t": "svc", "n": "DiagTrack", "old": "auto"}]


def test_stuck_service_record_is_finished_when_mode_is_already_original(refusing, monkeypatch):
    rec = {"t": "svc", "n": "DiagTrack", "old": "auto"}
    assert E._rollback([rec], quiet) == []
    monkeypatch.setattr(E, "svc_get_start", lambda _n: "disabled")
    assert E._rollback([rec], quiet) == [rec]  # справді не повернулося — запис лишається


# ───────── журнал ─────────
def test_game_preset_reapplied_with_other_mode(journal):
    a = {"t": "gcfg", "g": "cs2", "p": "C:\\v.txt", "kv": {"q": "3"}}
    b = dict(a, kv={"q": "0", "s": "1"})
    journal.put("preset", [a])
    journal.put("preset", [b])
    journal.put("preset", [dict(b)])  # те саме — не вдруге
    assert journal.get("preset")["undo"] == [a, b]  # відкат іде з кінця: спершу b, тоді початкове a


def test_uninstall_rolls_back_half_applied_tweak(journal, monkeypatch):
    journal.begin("half", "Half")
    journal.note([REG])
    undone = []
    monkeypatch.setattr(E, "_undo_record", lambda rec, *_a: undone.append(rec))
    res = L.uninstall_cleanup(True, quiet)
    assert undone == [REG] and journal.interrupted() is None and res["left"] == 0


def test_uninstall_keeps_data_when_half_applied_tweak_is_still_pending(journal, monkeypatch):
    journal.begin("half", "Half")
    journal.note([REG])
    monkeypatch.setattr(E, "recover_interrupted", lambda *_a: {})
    assert L.uninstall_cleanup(True, quiet)["left"] == 1


def test_restore_point_without_rights_does_not_break_the_batch(journal, monkeypatch):
    def denied(*_a):
        raise PermissionError(5, "denied")
    monkeypatch.setattr(E, "DRY_RUN", False)
    monkeypatch.setattr(E, "reg_set", denied)
    monkeypatch.setattr(E, "last_restore_point", lambda: (0, ""))
    assert E.create_restore_point(quiet) == {"ok": False}


# ───────── OptimaX-Rescue.cmd ─────────
def test_change_applied_again_after_rescue_keeps_its_record(journal, tmp_path, monkeypatch):
    monkeypatch.setattr(E, "BEFORE_APPLY", [h for h in E.BEFORE_APPLY if h.__module__ == "rescue"])
    t = E.Tweak("again", "perf", [E.R(r"HKCU\Software\OxTest", "V", 1)], custom=True)
    t._title = "Again"
    E.apply_tweaks([t], quiet, header=False)
    (tmp_path / "done.txt").write_text("again\n")  # Rescue повернув зміну, поки OptimaX працює
    E.apply_tweaks([t], quiet, header=False)  # людина застосувала її знову
    RS.sync()  # наступний запуск
    assert journal.has("again")


def test_rescue_detects_admin_without_the_server_service(journal):
    head = script_of(journal, [REG]).split(":elevate")[0]
    assert "net session >nul 2>&1 && goto admin\r\nfltmc >nul 2>&1 && goto admin\r\n" in head


def test_rescue_power_plan_is_gone(journal):
    s = script_of(journal, [{"t": "cmd", "c": f"powercfg -delete {GUID}"},
                            {"t": "cmd", "c": f"powercfg -setactive {GUID}"}])
    assert f"powercfg -setactive {GUID} >nul 2>&1 || powercfg -setactive {E.BALANCED} >nul 2>&1 || (set /a" in s
    assert f"powercfg /query {GUID} >nul 2>&1 && (powercfg -delete {GUID} >nul 2>&1 || (set /a" in s


def test_rescue_dism_3010_is_success(journal):
    cmd = "DISM /Online /Enable-Feature /FeatureName:Recall /NoRestart"
    line = next(x for x in script_of(journal, [{"t": "cmd", "c": cmd}]).split("\r\n") if x.startswith("DISM"))
    bad = r'\(set /a FAIL\+=1 & >>"%~dp0failed\.txt" echo x: [^()]*\)'
    assert re.fullmatch(re.escape(cmd) + rf" >nul 2>&1 \|\| \(if errorlevel 3011 {bad} "
                        rf"else if not errorlevel 3010 {bad}\)", line), line
