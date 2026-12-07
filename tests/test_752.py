"""7.5.2: розумна оптимізація на AMD, тест клавіатури (Qt 6.7+), миші на приймачах VXE / ATK, сніг."""
import datetime
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import engine as E  # noqa: E402
import mice  # noqa: E402
import smart_ui as SM  # noqa: E402


# ── розумна оптимізація: повернута зміна, що вже діє, — не збій ──
def test_reapply_already_is_not_failure():
    has = {"a"}.__contains__
    res = {"status": {"a": "ok", "b": "already", "c": "ok"}}
    assert SM.step_bad("apply", ["a", "b", "c"], res, has) == []


def test_reapply_real_failures_stop_search():
    has = set().__contains__
    res = {"status": {"a": "fail", "b": "partial", "c": "skipped"}}
    assert SM.step_bad("apply", ["a", "b", "c", "d"], res, has) == ["a", "b", "c", "d"]
    assert SM.step_bad("apply", ["a"], None, has) == ["a"]


def test_undo_left_in_journal_is_failure():
    has = {"a"}.__contains__
    assert SM.step_bad("undo", ["a", "b"], {"undone": 1}, has) == ["a"]


def test_apply_tweaks_reports_status_per_tweak():
    t = next(t for t in E.TWEAKS if t.reversible and not t.custom and not t.retired and not t.win11 and not t.win10)
    res = E.apply_tweaks([t], lambda *_: None, header=False)
    assert t.id in res["status"]
    assert res["status"][t.id] in ("ok", "already", "partial", "fail", "skipped")
    if E.JOURNAL.has(t.id):
        E.undo_ids([t.id], lambda *_: None)


# ── тест клавіатури: ознака розширеної клавіші з Qt 6.7+ ──
def test_scan_code_extended_forms():
    import pages_mouse as PM
    assert PM.sc_from_native(0xE047) == 0x147  # Home у Qt 6.7+
    assert PM.sc_from_native(0x147) == 0x147  # старіші Qt
    assert PM.sc_from_native(0x47, PM.EXTENDED_MOD) == 0x147  # ознака лише в nativeModifiers
    assert PM.sc_from_native(0x47) == 0x47  # 7 цифрового блоку
    assert PM.sc_from_native(0xE01D) == 0x11D  # правий Ctrl
    assert PM.sc_from_native(0) == 0
    codes = {k[5] for k in PM.KEYS}
    for raw in (0xE047, 0xE04F, 0xE049, 0xE051, 0xE052, 0xE053, 0xE048, 0xE04B, 0xE050, 0xE04D, 0xE038, 0xE01D):
        assert PM.sc_from_native(raw) in codes


# ── миші на приймачах, що першим інтерфейсом показують клавіатуру ──
VXE_COLS = [(0, 0x01, 0x06), (1, 0x01, 0x02), (2, 0xFF02, 0x02)]


def test_vxe_receiver_is_mouse():
    assert mice.classify(VXE_COLS, "Wireless mouse-1k dongle", None, 0x3554, 0xF58F) == "mouse"
    assert mice.vendor_name(0x3554, "Compx", 0xF58F) == "VXE"


def test_mouse_named_device_is_mouse():
    assert mice.classify(VXE_COLS, "2.4G Wireless Mouse", None, 0x1234, 0x5678) == "mouse"


def test_atk_vid_is_mouse_and_named():
    assert mice.classify(VXE_COLS, "ATK Receiver", None, 0x373B, 0x101A) == "mouse"
    assert mice.vendor_name(0x373B, "", 0x1085, "VXE R1 SE+") == "VXE"
    assert mice.vendor_name(0x373B, "", 0x101A, "ATK 1K Receiver") == "ATK"


def test_keyboard_with_macro_mouse_stays_keyboard():
    assert mice.classify(VXE_COLS, "Gaming Keyboard", None, 0x1234, 0x5678) == "keyboard"
    assert mice.classify(VXE_COLS, "USB Receiver", None, 0x1234, 0x5678) == "keyboard"


# ── сніг ──
def test_snow_season():
    import ui_motion as UM
    assert UM.snow_season(datetime.date(2026, 12, 1))
    assert UM.snow_season(datetime.date(2027, 2, 28))
    assert not UM.snow_season(datetime.date(2027, 3, 1))
    assert not UM.snow_season(datetime.date(2026, 11, 30))


_APP = []  # QApplication живе до кінця сесії тестів: інакше разом із ним зникають об'єкти ui_kit (LOG)


def test_snow_repaints_small_area_and_respawns():
    import sys
    from PyQt6.QtWidgets import QApplication, QWidget
    import ui_motion as UM
    app = QApplication.instance() or QApplication(sys.argv)
    _APP.append(app)
    host = QWidget()
    host.resize(1280, 840)
    snow = UM.SnowLayer(host)
    snow.set_on(True)
    try:
        assert 12 <= len(snow.flakes) <= UM.SnowLayer.MAX_FLAKES
        rects = snow.step(0.04)
        area = sum(r.width() * r.height() for r in rects)
        assert area < 0.15 * 1280 * 840
        for _ in range(400):  # 16 с — кожна сніжинка вже впала й з'явилася згори
            snow.step(0.04)
        assert all(-60 <= f[1] <= 840 + f[2] for f in snow.flakes)
        snow.set_on(False)
        assert not snow.flakes and not snow.running
    finally:
        snow.set_on(False)
        host.deleteLater()
        app.processEvents()
