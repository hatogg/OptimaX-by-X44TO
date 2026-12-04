"""7.5.1: повний аудит коду — тести на виправлені знахідки (чесні результати тестів, A/B, залізо, миші, журнал)."""
import array
import os
import sys

from _util import ROOT

sys.path.insert(0, ROOT)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import abtest as AB  # noqa: E402
import engine as E  # noqa: E402
import features as F  # noqa: E402
import gpubench as GB  # noqa: E402
import hardware as H  # noqa: E402
import hwtests as HT  # noqa: E402
import mouse_atk as ATK  # noqa: E402
import sensors as S  # noqa: E402


def _stress(states):
    from PyQt6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    import pages_hwcenter as P
    return P.HwCenterPage.stress_result("gpu", states, [], "", {})


def test_stress_part_error_is_not_pass():
    assert _stress({"gpu": {"state": "error", "error": "gl33"}})["status"] != HT.PASS


def test_stress_cancelled_part_is_skipped_not_pass():
    assert _stress({"cpu": {"state": "done"}, "gpu": {"state": "cancelled"}})["status"] == HT.SKIPPED


def test_stress_wrong_gpu_is_warn():
    r = _stress({"gpu": {"state": "done", "result": {"gpu_check": {"status": "wrong"}}}})
    assert r["status"] == HT.WARN


def test_cpu_error_is_not_stable():
    r = HT.cpu_result({"state": "error", "error": "boom"}, [], {}, "cpu_stress")
    assert r["status"] == HT.NA


def test_frame_stats_same_numbers_without_full_copy():
    fr = [5.0] * 990 + [50.0] * 10 + [0.0]
    a, b = GB.frame_stats(fr), GB.frame_stats(array.array("f", fr))
    assert a == b and a["frames"] == 1000 and a["low1"] == 20.0 and a["max"] == 200.0


def test_same_gpu_rejects_battery_vs_ac():
    base = {"gpu": "RTX 2050", "preset": "1080p"}
    assert not GB.same_gpu(dict(base), dict(base, power="battery"))


def test_session_power_field_validated():
    s = AB.Session.from_dict(dict(AB.Session("new", ["a"]).to_dict(), power="mains"))
    assert s.power == ""


def test_tctl_offsets():
    assert S.tctl_offset("AMD Ryzen 7 1700X Eight-Core Processor") == 20
    assert S.tctl_offset("AMD Ryzen Threadripper 2950X") == 27
    assert S.tctl_offset("AMD Ryzen 7 5800X3D") == 0


def test_arc_pro_is_discrete():
    assert not H.is_integrated("Intel(R) Arc(TM) Pro A60 Graphics")
    assert not H.is_integrated("Intel(R) Arc(TM) B580 Graphics")
    assert H.is_integrated("Intel(R) Arc(TM) 140V GPU (16GB)")


def test_atk_catalog_wins_for_known_pid_and_cidmid():
    assert ATK.resolve(0x373B, 0x129E, "1,8")["sensor"] != "PAW3950Ultra"
    assert ATK.resolve(0x373B, 0x11E4, "1,8")["name"]  # F1 Ultimate 2.0 лишається F1 Ultimate 2.0


def test_latency_goal_has_no_manual_only_tweaks():
    plan = F.build_plan({"device": "gaming", "goal": "latency", "usage": "games"}, {"cpu": "x", "gpus": []})
    ids = {t.id if hasattr(t, "id") else t for t in plan}
    assert not ids & {"dynamic_tick", "processor_idle"}


def test_journal_detach_keeps_wal_file(tmp_path=None):
    import tempfile
    d = tempfile.mkdtemp(prefix="oxj_")
    j = E.Journal(os.path.join(d, "back.json"))
    j.begin("x", "X", "g")
    j.note([{"t": "cmd", "c": "echo"}])
    j.detach()
    assert j.interrupted() and j.interrupted().get("undo")
