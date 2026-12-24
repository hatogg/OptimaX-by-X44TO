"""Повний аудит 7.9.0 (23.12), ядро. Сценарій — tests/scripts/audit790_core.py на фальшивій Windows."""
import json
import os
import subprocess
import sys

import pytest

from _util import IS_WIN, ROOT, SCRIPTS, env_for, tail
import engine as E
import modes as M

_R = {}


@pytest.fixture(scope="module")
def r():
    if IS_WIN:
        pytest.skip("fake Windows only")
    if not _R:
        env = env_for("gaming", FAKE_HW="gaming", FAKE_TARGET=os.path.join(SCRIPTS, "audit790_core.py"))
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "fake_windows.py")], cwd=ROOT, env=env,
                           capture_output=True, timeout=300)
        out = (p.stdout + p.stderr).decode("utf-8", "replace")
        line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
        assert line, tail(out)
        _R.update(json.loads(line[7:]))
    return _R


def test_overlapping_changes_return_to_the_original_value_in_any_order(r):
    assert r["lock_after_first"] is None and r["lock_end"] == [None, True, []]
    assert r["wu_kept"] and r["wu_end"] == [None, False]
    assert r["msi_kept"] == 0 and r["msi_end"] is None


def test_undo_does_not_switch_recall_on(r):
    assert r["recall_undo"] == []


def test_no_answer_from_windows_is_a_failure_not_done(r):
    assert r["msi_timeout"] == "fail" and r["pw_timeout"] == "fail"


def test_unread_power_plan_is_left_alone(r):
    assert r["scheme_unread"] == [True, ["fail", "fail", "fail"], None]


def test_refused_bcdedit_keeps_the_journal_record(r):
    assert r["bcd_denied"] == [1, True] and r["bcd_end"] == [None, False]


def test_sysmain_stays_on_8_gb_and_rescue_knows_empty_values(r):
    import hardware as H
    assert r["sysmain_8"] == ["block", "ok"]
    hw = dict(cpu="Intel Core i5-3570", cores=4, gpus=[], disk_type="SSD")
    assert [H._finish(dict(hw, ram_gb=g))["low_ram_ssd"] for g in (7.9, 16.0, 0.0)] == [True, False, False]
    assert r["rescue"] == ["reg ", "powe", "powe"]


def test_weak_pc_plan_keeps_hibernation_on_a_laptop():
    lap = {"laptop": True, "device": "laptop", "ram_gb": 8, "ssd": True, "build": 26100}
    assert "hibernation_off" not in M.plan("lowend", lap, {}, {}, set())["ids"]
    pc = dict(lap, laptop=False, device="old")
    assert "hibernation_off" in M.plan("lowend", pc, {}, {}, set())["ids"]


def test_maintenance_keeps_fresh_temp_files(tmp_path, monkeypatch):
    monkeypatch.setattr(E.SF, "data_root", lambda: "")  # з правами адміністратора тимчасова папка — у даних OptimaX
    new, old = tmp_path / "setup.tmp", tmp_path / "old.tmp"
    new.write_text("x")
    old.write_text("x")
    os.utime(old, (1, 1))
    assert E.clean_dir(str(tmp_path), 86400) == 0  # час створення обох — щойно (розпакований інсталятор)
    assert new.exists() and old.exists()
    assert E.clean_dir(str(tmp_path)) == 2 and not new.exists()


def test_clipboard_is_cleared_without_a_nested_cmd(monkeypatch):
    seen = []
    monkeypatch.setattr(E, "run", lambda cmd, *_a, **_k: seen.append(cmd) or (0, ""))
    E.a_clear_clipboard(E.Ctx(lambda *_a: None))
    assert seen == ["echo off | clip"]


def test_hand_over_of_one_dx_value_and_of_a_reapplied_change(monkeypatch, tmp_path):
    """Незалежна перевірка 3, 6: рядок цілком і один його параметр — те саме значення; старіша зміна, застосована
    ще раз після новішої, справді повертається."""
    import engine as E
    reg = {}
    monkeypatch.setattr(E, "reg_get", lambda p, n: (1, reg[(p, n)]) if (p, n) in reg else None)
    monkeypatch.setattr(E, "reg_set", lambda p, n, v, _t: reg.__setitem__((p, n), v))
    monkeypatch.setattr(E, "reg_del_value", lambda p, n: reg.pop((p, n), None))
    monkeypatch.setattr(E, "DRY_RUN", False)
    at = (E.DX_PREF, r"C:\g\a.exe")

    def full(old):
        return {"t": "reg", "p": at[0], "n": at[1], "old": old}

    def kv(old, was):
        return dict(full(old), kv="GpuPreference", kvold=was)

    def run(a, b, cur):
        reg.clear()
        reg[at] = cur
        monkeypatch.setattr(E, "JOURNAL", E.Journal(str(tmp_path / f"{len(list(tmp_path.iterdir()))}.json")))
        E.JOURNAL.put("old", [a])
        E.JOURNAL.put("new", [b])
        E.undo_ids(["old"], lambda *_: None)
        mid = reg.get(at)
        E.undo_ids(["new"], lambda *_: None)
        return mid, reg.get(at)
    one, two = "GpuPreference=1;", "GpuPreference=2;"
    assert run(kv(None, None), full([1, one]), two) == (two, None)
    assert run(full(None), kv([1, two], "2"), one) == (one, None)
    assert run(kv([1, "AutoHDR=1;"], None), full([1, "AutoHDR=1;" + one]), two) == (two, "AutoHDR=1;")

    reg.clear()
    monkeypatch.setattr(E, "JOURNAL", E.Journal(str(tmp_path / "re.json")))
    monkeypatch.setattr(E.time, "time", lambda: 1000.0)  # годинник Windows за цей час міг і не зрушити
    E.JOURNAL.put("a", [full([1, "x"])])
    E.JOURNAL.put("b", [full([1, "a"])])
    E.JOURNAL.put("a", [full([1, "b"])])
    reg[at] = "a"
    E.undo_ids(["a"], lambda *_: None)
    assert reg[at] == "x"
    E.undo_ids(["b"], lambda *_: None)
    assert reg[at] == "x" and not E.JOURNAL.count()
