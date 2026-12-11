"""7.6: відкат «Максимального плану живлення» (engine._undo_powercfg, follow_lock) на фальшивій Windows. Розумна
оптимізація в 7.5.3 писала «Не перевірено (не вдалося відкотити чи повернути): Максимальний план живлення»."""
import json
import os
import subprocess
import sys
import tempfile

from _util import IS_WIN, ROOT, SCRIPTS, skip, tail

BALANCED = "381b4222-f694-41f0-9685-ff5bb260df2e"
HIGH = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"
_CACHE = {}


def report() -> dict:
    if IS_WIN:
        skip("fake Windows runs only outside Windows")
    if "r" not in _CACHE:
        out = tempfile.mkdtemp(prefix="oxplan_")
        env = dict(os.environ, FAKE_HW="gaming", FAKE_TARGET=os.path.join(SCRIPTS, "plan_fake.py"),
                   PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "fake_windows.py"), "--out", out], cwd=ROOT,
                           env=env, capture_output=True, timeout=600)
        text = (p.stdout + p.stderr).decode("utf-8", "replace")
        path = os.path.join(out, "roundtrip.json")
        assert p.returncode == 0 and os.path.exists(path), tail(text)
        with open(path, encoding="utf-8") as f:
            _CACHE["r"] = json.load(f)
    return _CACHE["r"]


def test_ultimate_undo_when_previous_plan_is_gone():
    r = report()["gone"]
    assert r == {"journal": False, "active": BALANCED, "ult_left": False, "fail": 0}, r


def test_ultimate_undo_when_user_deleted_it():
    r = report()["user_deleted"]
    assert r == {"journal": False, "active": HIGH, "fail": 0}, r


def test_locked_plan_follows_the_active_one():
    r = report()
    ult = r["lock_applied"][0]
    assert r["lock_applied"] == [ult, ult]
    assert r["lock_undo"] == [False, HIGH, HIGH], "the lock must not point to the deleted Ultimate plan"
    assert r["lock_re"][0] is True and r["lock_re"][1] == r["lock_re"][2] and r["lock_re"][3]
    assert r["lock_undo2"] == [False, HIGH, HIGH]
    assert r["lock_end"] == [False, False, HIGH, None]


def test_ultimate_undo_when_policy_lock_is_cached():
    # 7.6.0 (звіт): після перезавантаження служба живлення тримала закріплення Ultimate, і відкат падав з
    # «powercfg -setactive: Group policy override settings exist…» — тепер оновлюємо політики й пробуємо ще раз
    r = report()["gp_refresh"]
    assert r == [False, HIGH, HIGH, HIGH, 0], r


def test_ultimate_undo_after_restart_when_policy_is_read_only_on_boot():
    r = report()
    assert r["gp_reboot"] == [True, HIGH, True, True], r["gp_reboot"]
    assert r["gp_reboot_after"] == [False, HIGH, 0], r["gp_reboot_after"]


def test_foreign_policy_is_named_and_left_alone():
    r = report()
    assert r["gp_foreign"] == [True, None, True, True], r["gp_foreign"]
    assert r["gp_foreign_end"] == [False, HIGH], r["gp_foreign_end"]
