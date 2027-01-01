"""7.8: знайомство на першому запуску на справжньому Qt (offscreen) у режимі перегляду на демо-залізі.
Новий користувач: вікно з'являється саме; «Навчання, робота» → «Просто» → «Показати, що покращити». Далі —
простий вигляд із підписаним меню без ігрових розділів, обережний план у перегляді змін і проста головна.
Аргумент: мова. Знімки — у теку з OPTIMAX_TEST_SHOTS (якщо задано)."""
import _boot
import os
import sys
import time
import traceback

LANG = sys.argv[1] if len(sys.argv) > 1 else "uk"
sys.argv = _boot.argv(f"--lang={LANG}")
import optimizer as O  # noqa: E402
import features as F  # noqa: E402
import onboarding as OB  # noqa: E402
from PyQt6.QtWidgets import QDialog  # noqa: E402

SHOTS = os.environ.get("OPTIMAX_TEST_SHOTS")
DEMO = os.environ.get("OPTIMAX_DEMO", "gaming")
errors, seen = [], []
sys.excepthook = lambda tp, v, tb: errors.append("".join(traceback.format_exception(tp, v, tb))[-2000:])
app = O.QApplication(sys.argv)
O.apply_theme(app)


def pump(cond=lambda: False, timeout: float = 5.0) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        app.processEvents()
        if cond():
            return True
        time.sleep(0.01)
    return cond()


def shot(widget, name: str) -> None:
    if SHOTS and not _boot.STUB:
        os.makedirs(SHOTS, exist_ok=True)
        widget.grab().save(os.path.join(SHOTS, f"{DEMO}-{LANG}-{name}.png"))


_orig_exec = QDialog.exec


def auto_exec(dlg, *a):
    seen.append(type(dlg).__name__)
    if not isinstance(dlg, OB.OnboardDialog):
        dlg.show()
        pump(timeout=0.1)
        dlg.hide()
        return 1
    dlg.show()
    pump(timeout=0.2)
    # мета наперед — за залізом, навіть якщо аналіз закінчився вже при відкритому вікні
    dlg.set_hw({"device": "laptop"})
    early = dlg.ans["purpose"]
    dlg.set_hw({"device": "gaming"})
    st = {"step1": [dlg.step.text(), len(dlg.cards), dlg.ans["purpose"], dlg.btn_back.isVisible(), early,
                    [o for o, c in dlg.cards if c.isChecked()]]}
    shot(dlg, "onboard-1")
    dlg.pick("purpose", "work")
    dlg.set_hw({"device": "gaming"})  # вибір людини аналіз не перебиває
    st["kept"] = dlg.ans["purpose"]
    dlg.next()
    pump(timeout=0.1)
    st["step2"] = [dlg.step.text(), [o for o, _ in dlg.cards], dlg.ans["view"], dlg.btn_back.isVisible()]
    shot(dlg, "onboard-2")
    dlg.next()
    pump(timeout=0.1)
    st["step3"] = [dlg.step.text(), dlg.btn_next.text(), dlg.btn_later.isVisible(), dlg.body.count()]
    shot(dlg, "onboard-3")
    dlg.btn_next.click()
    st["result"] = dlg.result_data
    dlg.hide()
    R["dialog"] = st
    return 1


QDialog.exec = auto_exec
R = {"first_run": F.CFG["first_run"], "onboarded_before": F.CFG["onboarded"]}
w = O.Main()
sys.excepthook = lambda tp, v, tb: errors.append("".join(traceback.format_exception(tp, v, tb))[-2000:])
w._toast.show_msg = lambda text, kind="ok", area=None: None
w.show()
R["hw"] = pump(lambda: w.hw is not None, 120)
R["shown"] = pump(lambda: "OnboardDialog" in seen, 30)
pump(lambda: F.CFG["opt_mode"] in ("safe", "lowend") and w.stack.currentWidget() is w.pages["optimize"], 30)
R["cfg"] = {"onboarded": F.CFG["onboarded"], "purpose": F.CFG["purpose"], "simple": F.CFG["simple_ui"],
            "pinned": w.rail_pinned, "mode": F.CFG["opt_mode"]}
R["on_optimize"] = w.stack.currentWidget() is w.pages["optimize"]
import modes as MD  # noqa: E402
R["expect_mode"] = MD.for_purpose("work", w.hw)  # на слабкому ПК (раннер CI) — «Слабкий ПК», інакше «Безпечний»
R["nav"] = [k for i, k in enumerate(w.nav_keys) if w.nav.button(i).isVisible()]
R["nav_home"] = w.nav.button(w.nav_keys.index("home")).text()
shot(w, "onboard-plan")
home = w.pages["home"]
w.go("home")
pump(timeout=0.6)
R["home"] = {"title": home.h_title.text(), "next": home.s_next.isVisible(), "safe": home.s_safe.isVisible(),
             "tiles": home.s_tiles.count(), "live": home.live_box.isVisible(), "bottom": home.bottom.isVisible(),
             "reanalyze": home.btn_an.isVisible(), "btn": home.s_btn.text()}
shot(w, "onboard-home")
# плашка про відповідальність: новачок бачить, «Зрозуміло» ховає назавжди (і в повному вигляді)
R["legal"] = [home.legal.isVisible(), F.CFG["disclaimer_ok"]]
home.legal_ok.click()
R["legal"] += [home.legal.isVisible(), F.CFG["disclaimer_ok"]]
# повний вигляд — усе повертається
w.apply_simple(False)
pump(timeout=0.2)
R["full"] = {"title": home.h_title.text(), "live": home.live_box.isVisible(), "bottom": home.bottom.isVisible(),
             "next": home.s_next.isVisible(), "library": w.nav_visible("library"),
             "nav_home": w.nav.button(w.nav_keys.index("home")).text()}
# другий запуск: знайомство не повторюється
n = seen.count("OnboardDialog")
w2_first = F.CFG["first_run"]
R["again"] = {"first_run_after": w2_first, "dialogs": n}
# перший запуск одразу в трей: знайомство — коли вікно вперше відкриють
w.hide()
F.CFG["onboarded"] = False
w.show_onboarding()  # вікно сховане — лише позначка «показати потім»
R["tray"] = {"pending": w._ob_pending, "dialogs": seen.count("OnboardDialog")}
w.show()
R["tray"]["shown"] = pump(lambda: seen.count("OnboardDialog") == n + 1, 10)
R["tray"]["onboarded"] = F.CFG["onboarded"]
_boot.result(**R, errors=errors[:5])
