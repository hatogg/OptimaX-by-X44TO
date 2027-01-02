"""7.10: картка «Для аудіофілів» на сторінці «Звук» у режимі перегляду. Знімки — у OPTIMAX_TEST_SHOTS."""
import _boot
import os
import sys
import time
import traceback

sys.argv = _boot.argv("--lang=uk")
import optimizer as O  # noqa: E402
import features as F  # noqa: E402
import pages_sound as PS  # noqa: E402
import soundengine as SE  # noqa: E402

F.CFG["first_run"], F.CFG["onboarded"], F.CFG["disclaimer_ok"], F.CFG["seen_version"] = False, True, True, O.E.VERSION
errors = []
app = O.QApplication(sys.argv)
O.apply_theme(app)


def pump(sec: float = 0.3) -> None:
    end = time.time() + sec
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


def shot(w, name: str) -> None:
    d = os.environ.get("OPTIMAX_TEST_SHOTS")
    if d and not _boot.STUB:
        os.makedirs(d, exist_ok=True)
        w.grab().save(os.path.join(d, f"audiophile-{name}.png"))


w = O.Main()
sys.excepthook = lambda tp, v, tb: errors.append("".join(traceback.format_exception(tp, v, tb))[-2000:])
w.resize(1280, 1000)
w.show()
pump(1)
w.go("sound")
pump(1)
p, R = w.pages["sound"], {}
p.st["active"] = p.st["tool"] = True
p.sync()


def choose(d):
    d.show()
    d.find.setText("hd 650")
    pump()
    shot(d, "pick")
    d.ok.click()
    return 1


PS.ModelDialog.exec = choose
p.b_hp.click()
pump()
R["picked"] = [p.s["hp"]["name"], p.s["hp"]["dev"], p.s["on"]]
p.feed.btns[2].click()
pump()
R["feed"] = p.s["hp"]["feed"]
shot(w, "card")
p.ab.btns[1].click()
pump()
R["ab"] = [SE.BYPASS[0], p.hp_warn.isVisible()]
shot(w, "ab")
w.go("home")
pump()
R["ab"].append(SE.BYPASS[0])
w.go("sound")
pump()
p.music["deep"].moved.emit(0.6)
p.music["dyn"].moved.emit(0.8)
pump()
p.sync()
R["music"] = [p.s["music"], SE.state()["music"]["deep"], round(p.music["dyn"].value(), 2)]
shot(w, "music")
p.b_hp_del.click()
pump()
R["removed"] = [p.s["hp"]["name"], p.s["hp"]["feed"]]
_boot.result(**R, errors=errors[:5])
