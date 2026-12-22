"""7.9: рівні проміжки між літерами. На масштабі Windows 100 % Qt округлює ширину літер до цілого пікселя, і дрібний
текст «плив» («Pro gram Fail Co unt», фото з Ryzen 5 5600)."""
import json
import subprocess
import sys

from _util import IS_WIN, ROOT, env_for, skip, tail

CODE = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
import optimax_path
from PyQt6.QtGui import QFont, QTextLayout
from PyQt6.QtWidgets import QApplication, QLabel
app = QApplication([])
from ui_kit import make_font
app.setFont(make_font(13))
lb = QLabel("x")
lb.setStyleSheet("QLabel { font-size: 12px; }")
lb.ensurePolished()


def advances(font):
    out = []
    for ch in "Program Fail Count":
        t = QTextLayout(ch * 4, font)
        t.beginLayout()
        t.createLine()
        t.endLayout()
        for run in t.glyphRuns():
            xs = [p.x() for p in run.positions()]
            out += [round(b - a, 3) for a, b in zip(xs, xs[1:])]
    return out


plain = QFont(make_font(12))
plain.setHintingPreference(QFont.HintingPreference.PreferDefaultHinting)
print("RESULT " + json.dumps({"platform": app.platformName(), "dpr": app.devicePixelRatio(),
      "family": lb.fontInfo().family(), "qss": lb.font().hintingPreference().name,
      "old": advances(plain), "new": advances(make_font(12)), "label": advances(lb.font())}))
"""


def measure(platform: str) -> dict:
    p = subprocess.run([sys.executable, "-c", CODE, ROOT], cwd=ROOT, env=env_for(QT_QPA_PLATFORM=platform),
                       capture_output=True, timeout=120)
    text = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in text.splitlines() if x.startswith("RESULT ")), None)
    assert line, tail(text)
    return json.loads(line[7:])


def test_stylesheet_fonts_inherit_even_spacing():
    assert measure("offscreen")["qss"] == "PreferVerticalHinting"


def test_letters_are_not_rounded_to_whole_pixels_on_windows():
    if not IS_WIN:
        skip("DirectWrite — лише на Windows")
    r = measure("windows")

    def whole(xs):
        return bool(xs) and all(abs(x - round(x)) < 0.01 for x in xs)
    # «old» — доказ, що перевірка ловить саме ту проблему: без налаштування ширини цілі
    assert r["dpr"] != 1 or whole(r["old"]), r
    assert r["new"] and not whole(r["new"]) and not whole(r["label"]), r
