"""7.4: тест клавіатури з розкладкою — розкладка без накладань і повторів, стан натискань, одночасні клавіші,
дребезг, PrtSc лише відпусканням."""
import os
import sys
import tempfile

from _util import ROOT

sys.path.insert(0, ROOT)
if "engine" not in sys.modules:
    sys.argv = ["x", "--dry-run", "--lang=en"]
    os.environ.setdefault("APPDATA", tempfile.mkdtemp(prefix="oxt_"))

import pages_mouse as PM  # noqa: E402


def test_layout_is_a_full_104_key_board():
    codes = [k[5] for k in PM.KEYS]
    # 7.6: 104 клавіші, правий Win замінено на Fn, плюс 4 медіа-клавіші
    assert len(codes) == len(set(codes)) == 108
    for x, y, w, h, _lab, _sc in PM.KEYS:
        assert 0 <= x and x + w <= PM.KEY_W and 0 <= y and y + h <= PM.KEY_H
    # клавіші не накладаються
    ks = PM.KEYS
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            overlap = a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]
            assert not overlap, (a, b)
    # фізичні місця: Esc 0x01, Space 0x39, правий Ctrl і Enter цифрового блоку — розширені E0
    assert PM.key_label(0x01) == "Esc" and PM.key_label(0x39) == "Space" and PM.key_label(0x11C) == "Enter"


def test_key_state():
    s = PM.KeyState()
    s.press(0x1E, 1.000)
    s.press(0x1E, 1.010)  # автоповтор — не нова клавіша
    s.press(0x1F, 1.020)
    s.press(0x20, 1.030)
    assert s.down == {0x1E, 0x1F, 0x20} and s.max_down == 3
    s.release(0x1E, 1.100)
    s.press(0x1E, 1.110)  # через 10 мс після відпускання — дребезг
    assert s.chatter == {0x1E: 1}
    s.release(0x1E, 1.200)
    s.press(0x1E, 1.400)  # 200 мс — людина
    assert s.chatter == {0x1E: 1}
    s.release(0x137, 2.0)  # PrtSc — лише відпускання
    assert 0x137 in s.tested and 0x137 not in s.down
    s.reset()
    assert not s.tested and s.max_down == 0
