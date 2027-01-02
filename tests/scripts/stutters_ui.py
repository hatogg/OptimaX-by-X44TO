"""7.10: «Чому були фризи» у звіті після гри й «Захист від вибухів» — у режимі перегляду. Оверлей сам веде запис фризів."""
import _boot
import os
import sys
import time
import traceback

sys.argv = _boot.argv("--lang=uk")
import optimizer as O  # noqa: E402
import features as F  # noqa: E402
import soundengine as SE  # noqa: E402
from PyQt6.QtWidgets import QLabel  # noqa: E402

F.CFG["first_run"], F.CFG["onboarded"], F.CFG["disclaimer_ok"], F.CFG["seen_version"] = False, True, True, O.E.VERSION
now = int(time.time())
F.CFG["stutters"] = [dict(game="cs2.exe", start=now - 3000, end=now - 60, seconds=2900,
                          causes=dict(disk=6, vram=2, unknown=1),
                          top=[[now - 2000.5, 310, "disk"], [now - 1500.1, 120, "vram"], [now - 900, 95, "unknown"]])]
import gamereport as GR  # noqa: E402
GR.save(GR.build("Counter-Strike 2", {"cs2.exe"}, now - 3000, now - 60))
errors = []
app = O.QApplication(sys.argv)
O.apply_theme(app)


def pump(sec: float = 0.3) -> None:
    end = time.time() + sec
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


w = O.Main()
sys.excepthook = lambda tp, v, tb: errors.append("".join(traceback.format_exception(tp, v, tb))[-2000:])
w.resize(1280, 1000)
w.show()
pump(1)
w.go("games")
pump(0.6)
d = os.environ.get("OPTIMAX_TEST_SHOTS")
if d and not _boot.STUB:
    os.makedirs(d, exist_ok=True)
    w.pages["games"].report.grab().save(os.path.join(d, "stutters-report.png"))
R = {"report": any("диск не встигав" in x.text() for x in w.pages["games"].report.findChildren(QLabel))}
# гра без свого пресета: crossfeed і захист перемикаються, коли гра починається й закінчується
w.tracker.active = {"some.exe": 0}
w._sound_game()
R["playing"] = [SE.PLAYING[0], SE.GAME]
w.tracker.active = {}
w._sound_game()
R["after"] = [SE.PLAYING[0], SE.GAME]
# оверлей: запис фризів живе разом із грою
ov = w.overlay
ov.switch({"exe": "some.exe", "pid": 1})
if ov.stream is None:  # справжня Windows без PresentMon: кадрів немає — і запису фризів теж
    import overlay as OV  # noqa: E402
    import stutters as ST  # noqa: E402
    R["no_pm"] = ov.slog is None
    ov.stream, ov.slog = OV.DemoStream(), ST.Log("some.exe")
R["log"] = ov.slog is not None
ov.slog.tick(list(ov.stream.frames), ov.sensors.sample(1.0))
ov.slog.seconds = 100
ov.hide()
R["saved"] = [ov.slog is None, F.CFG["stutters"][-1]["game"]]
_boot.result(**R, errors=errors[:5])
