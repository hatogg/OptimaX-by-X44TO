"""
OptimaX — вікно «Розумна оптимізація»: заміри до і після, застосування, пошук змін, які шкодять саме цьому ПК.

Логіка — в abtest.Session; тут лише виконання дій (GPU-тест або гра, застосування/відкат твіків,
перезавантаження) і показ ходу. Стан зберігається після кожного кроку, тож після перезавантаження
OptimaX продовжує з того ж місця.
"""
from __future__ import annotations

import os
import subprocess
import time

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QApplication, QDialog, QProgressBar, QPlainTextEdit, QWidget

import abtest as AB
import engine as E
import features as F
import gpubench as GB
import hwtests as HT
import mining as MG
import rescue as RS
import whyzero as WZ
from i18n import tr
from game_ui import HeroCard
from ui_kit import (T, label, button, vbox, hbox, badge, style_badge, Ask, Worker, LOG, append_log, make_font,
                    dark_titlebar, card, Segmented, outcome)

SMART_TASK = "OptimaX Smart"
GAME_SECONDS = 45
PROVIDERS = ("gpu", "cpu", "game")
STEP_KEYS = ("base", "apply", "after", "search", "done")
STAGE_STEP = {"init": 0, "base": 0, "apply": 1, "reboot": 1, "after": 2, "scan": 3, "search": 3, "probe": 3,
              "reapply": 3, "confirm": 3, "restore": 3, "recheck": 3, "verify": 4, "done": 4}
RESULT_KIND = {"better": "ok", "same": "acc", "fixed": "ok", "unexplained": "warn", "unstable": "warn", "blind": "warn",
               "weak": "warn"}


def perf_applied() -> list:
    """Уже застосовані зміни продуктивності, що діють без перезавантаження (для перевірки «чи допомагають»)."""
    out = []
    for tid in E.JOURNAL.newest_first():
        t = E.BY_ID.get(tid)
        if t and t.group in AB.PERF_GROUPS and t.reversible and not t.custom and not t.reboot:
            out.append(tid)
    return out


def new_session(ids=(), mode: str = "new", hw: dict = None) -> AB.Session:
    pref = F.CFG["smart_pref"] or {}
    prov, game = pref.get("provider", "gpu"), pref.get("game")
    if prov == "game" and not game or prov == "cpu" and not HT.gamecpu_ready():
        prov = "gpu"
    lap = bool((hw or {}).get("laptop") or (hw or {}).get("mobile_cpu"))
    if mode == "audit":
        return AB.Session(perf_applied(), [], [], mode="audit", provider=prov, game=game, laptop=lap)
    live, boot, other = AB.split_plan(ids, E.BY_ID)
    return AB.Session(live, boot, other, mode="new", provider=prov, game=game, laptop=lap)


def set_resume_task(on: bool, log=lambda *_: None) -> None:
    if not E.IS_WIN or E.DRY_RUN:
        return
    if on:
        if not F.elevated_tasks_ok(log):
            return
        cmd = subprocess.list2cmdline(F._self_command() + ["--smart"])
        if E.run(["schtasks", "/Create", "/TN", SMART_TASK, "/TR", cmd, "/SC", "ONLOGON", "/RL", "HIGHEST", "/IT",
                  "/DELAY", "0000:20", "/F"], 20, log)[0] == 0:
            E.task_anywhere(SMART_TASK, log)
    else:
        E.run(["schtasks", "/Delete", "/TN", SMART_TASK, "/F"], 20)


def to_restore(s) -> list:
    """7.5.1: зміни сесії, які зараз тимчасово відкочено й треба повернути, якщо сесію зупинили чи відкинули:
    під час пошуку винної — усі застосовані, що не в журналі; у перевірці вже застосованих — і на початку (перед
    заміром «до» сесія відкочує їх усі)."""
    stage = STAGE_STEP.get(s.stage, 0)
    if s.stage == "done" or not (stage >= 3 or s.mode == "audit"):
        return []
    return [i for i in s.applied_live() if not E.JOURNAL.has(i)]


def in_order(ids) -> list:
    """7.9 (аудит): зміни в порядку каталогу. Список перевірки йде від найновішої, і повернуті так «Ultimate» ставала
    останньою: інші параметри живлення лягали в попередню схему й не діяли."""
    want = set(ids)
    return [t for t in E.TWEAKS if t.id in want]


def power_again(ids, log, hw: dict) -> None:
    """7.9 (аудит): «Ultimate Performance» відкотили чи повернули — активна схема інша (її відкат видаляє створену), і
    параметри живлення решти змін лишилися в попередній. Записуємо їх у ту, що діє зараз."""
    if "ultimate_power" not in ids:
        return
    rest = [t for t in E.TWEAKS if t.id != "ultimate_power" and E.JOURNAL.has(t.id)
            and any(op[0] == "pw" for op in t.ops)]
    if rest:
        E.apply_tweaks(rest, log, header=False, hw=hw, by="smart")


def restore(ids, log, p, hw: dict) -> dict:
    """Повернути тимчасово відкочені зміни (зупинка, відмова продовжити)."""
    res = E.apply_tweaks(in_order(ids), log, p, header=False, hw=hw, by="smart")
    power_again(ids, log, hw)
    return res


def undo(ids, log, p, hw: dict, by: str = "") -> dict:
    res = E.undo_ids(ids, log, p, by=by)
    power_again(ids, log, hw)
    return res


def step_bad(do: str, ids, res, has) -> list:
    """7.5.1: які зміни кроку пошуку не дійшли до потрібного стану: відкочена лишилася в журналі, повернута — ні.

    7.5.2: повернута зміна, а система вже в потрібному стані («вже діє» чи кроки, яким нічого міняти, — службу вже
    вимкнено, задачі немає), записів відкату не має. Це не збій: на AMD (RX 6400) через це пошук зупинявся з «не
    вдалося відкотити чи повернути змін: 1». Збій — лише помилка, частковий результат чи пропуск (немає прав)."""
    if do == "undo":
        return [i for i in ids if has(i)]
    st = (res.get("status") if isinstance(res, dict) else None) or {}
    return [i for i in ids if not has(i) and st.get(i) not in ("ok", "already")]


LOG_MAX = 512 * 1024  # 7.5.3: файл журналу розумної оптимізації — останні ~0,5 МБ


def log_path() -> str:
    """Файл журналу: %ProgramData%\\OptimaX\\logs (захищена папка, як у maintenance.log), а не %APPDATA%: туди пише
    будь-яка програма користувача, і посилання на місці logs\\ змусило б OptimaX з правами адміністратора дописувати
    й перейменовувати файли в чужій папці. "" — папку не вдалося підготувати (тоді журнал лише у вікні)."""
    try:
        return os.path.join(E.admin_dir("logs"), "smart.log")
    except OSError:
        return ""


def _log_to_file(text: str) -> None:
    """7.5.3: журнал сесії — ще й у файл, щоб користувач міг надіслати його розробнику навіть після закриття
    вікна. Лише запис тексту (це дані, а не команда); не вдалося — вікно й сесія працюють як раніше."""
    p = log_path()
    if not p:
        return
    try:
        if os.path.isfile(p) and os.path.getsize(p) > LOG_MAX:
            os.replace(p, p + ".1")
        with open(p, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text.replace("\n", "\n    ") + "\n")
    except OSError:
        pass  # журнал на диску — лише копія того, що видно у вікні


def fps_text(x: float) -> str:
    return f"{x:.0f}" if x >= 30 else f"{x:.1f}"


MEM_IDS = ("xmp", "channel")  # що видно процесорним тестом: швидкість пам'яті й другий канал
MEM_RUNS = 4
MEM_DAYS = 30


def ram_state(hw: dict) -> list:
    return [int((hw or {}).get("ram_speed") or 0), int((hw or {}).get("ram_modules") or 0)]


def mem_before() -> dict:
    """Збережені заміри «до» (settings.json пише будь-хто: лише числа) або {}."""
    d = F.CFG["mem_check"] or {}
    ram = d.get("ram")
    runs = [m for m in d.get("runs") or [] if AB._metric_ok(m)] if isinstance(d.get("runs"), list) else []
    if not (isinstance(ram, list) and len(ram) == 2 and all(type(x) is int for x in ram)) or len(runs) < 3 \
            or not 0 <= time.time() - (d.get("ts") or 0) < MEM_DAYS * 86400:
        return {}
    return dict(ram=ram, runs=runs)


def mem_text(ram: list) -> str:
    return tr("sm.mem_ram", mhz=ram[0] or "?", n=ram[1] or "?")


def mem_due(hw: dict) -> bool:
    """Пам'ять справді стала іншою, ніж під час замірів «до»."""
    d, now = mem_before(), ram_state(hw)
    return bool(d and all(now) and now != d["ram"] and HT.gamecpu_ready())


class MemDialog(QDialog):
    """7.10: процесорний тест до і після XMP чи другої планки. before — заміри «до»: тоді в кінці порівняння."""

    def __init__(self, main, before: dict = None):
        super().__init__(main)
        self.main, self.before = main, before
        self.runs, self.run, self.warm, self.over = [], None, False, False
        self.setWindowTitle(E.APP_TITLE)
        self.setModal(True)
        self.setMinimumWidth(560)
        v = vbox(self, (26, 24, 26, 20), 12)
        self.t = label(tr("sm.mem_t"), "h2", wrap=True)
        self.d = label(tr("sm.mem_d"), "sub", wrap=True)
        v.addWidget(self.t)
        v.addWidget(self.d)
        self.status = label("", "desc", wrap=True)
        v.addWidget(self.status)
        self.bar = QProgressBar()
        self.bar.setRange(0, MEM_RUNS + 1)
        self.bar.setTextVisible(False)
        v.addWidget(self.bar)
        h = hbox(spacing=8)
        h.addStretch()
        self.btn = button(tr("run.stop"), None, self.reject)
        h.addWidget(self.btn)
        v.addLayout(h)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._poll)
        QTimer.singleShot(100, self._next)

    def showEvent(self, e):
        dark_titlebar(self)
        super().showEvent(e)

    def _next(self):
        if self.over:
            return
        n = len(self.runs)
        self.bar.setValue(n + self.warm)
        if n >= MEM_RUNS:
            self._finish()
            return
        self.status.setText(tr("sm.mem_run", n=n + 1, of=MEM_RUNS) if self.warm else tr("sm.mem_warm"))
        try:
            self.run = HT.gamecpu_start()
        except OSError as e:
            self._fail(str(e))
            return
        self.timer.start(300)

    def _poll(self):
        st = self.run.poll()
        if st["state"] in ("starting", "warmup", "running"):
            return
        self.timer.stop()
        self.run.cleanup()
        self.run, m = None, st.get("result") or {}
        if st["state"] != "done" or not AB._metric_ok(m):
            self._fail(str(st.get("error") or st["state"]))
            return
        if self.warm:
            self.runs.append({k: m.get(k) for k in ("avg", "low1", "low01", "lat_ns", "bw_gbs")})
        self.warm = True  # перший запуск — прогрів: процесор ще не вийшов на свою частоту
        self._next()

    def _fail(self, err: str):
        self.over = True
        self.status.setText(tr("e.err", err=err))
        self.btn.setText(tr("btn.close"))

    def _finish(self):
        self.over = True
        if not self.before:
            self.accept()
            return
        r, old, now = AB.compare(self.before["runs"], self.runs), self.before["ram"], ram_state(self.main.hw)
        lines = [tr("sm.mem_res", a=fps_text(r["before"]["avg"]), b=fps_text(r["after"]["avg"]), d=f"{r['avg']:+.1f}",
                    low=f"{r['low1']:+.1f}", m=f"{r['margin']:.1f}")]

        def med(runs, k):
            return HT.median([x.get(k) for x in runs if isinstance(x.get(k), (int, float))])
        v = [med(x, k) for k in ("lat_ns", "bw_gbs") for x in (self.before["runs"], self.runs)]
        if all(v):
            lines.append(tr("sm.mem_raw", l0=f"{v[0]:.0f}", l1=f"{v[1]:.0f}", b0=f"{v[2]:.0f}", b1=f"{v[3]:.0f}"))
        lines.append(tr("sm.mem_note"))
        self.t.setText(tr(f"sm.mem_{r['result']}"))
        self.d.setText(f"{mem_text(old)} → {mem_text(now)}")
        self.status.setText("\n".join(lines))
        self.bar.hide()
        self.btn.setText(tr("btn.close"))
        LOG.write("  " + " ".join([self.t.text(), self.d.text(), *lines]))
        F.CFG["mem_check"] = None

    def done(self, r):
        self.over = True
        self.timer.stop()
        if self.run:
            self.run.stop()
            self.run = None
        super().done(r)


def mem_measure(main) -> None:
    """Заміри «до» — перш ніж людина піде в BIOS чи по другу планку."""
    d = MemDialog(main)
    if d.exec() == QDialog.DialogCode.Accepted:
        F.CFG["mem_check"] = dict(ts=int(time.time()), ram=ram_state(main.hw), runs=d.runs)


def mem_resume(main) -> None:
    """Після запуску OptimaX: пам'ять уже інша — пропонуємо замір «після»."""
    if not mem_due(main.hw) or F.CFG["smart"]:
        return
    main.show_window()
    d = mem_before()
    if Ask.ask(main, tr("sm.mem_ask_t"), tr("sm.mem_ask_d", a=mem_text(d["ram"]), b=mem_text(ram_state(main.hw))),
               tr("sm.mem_go")):
        MemDialog(main, d).exec()
    else:
        F.CFG["mem_check"] = None


class FirstDialog(QDialog):
    """7.10: «Спершу головне» — вимкнений XMP, одна планка, не та відеокарта дають більше, ніж усі зміни Windows разом.
    result(): Accepted — далі без виправлення; fix — що людина вирішила виправити спершу."""

    def __init__(self, parent, items: list):
        super().__init__(parent)
        self.fix, self.mem = None, False
        self.setWindowTitle(E.APP_TITLE)
        self.setModal(True)
        self.setMinimumWidth(620)
        mem = HT.gamecpu_ready()
        v = vbox(self, (26, 24, 26, 20), 12)
        v.addWidget(label(tr("sm.first_t"), "h2", wrap=True))
        v.addWidget(label(tr("sm.first_d"), "sub", wrap=True))
        for x in items:
            c = card()
            h = hbox(c, (18, 14, 18, 14), 14)
            t = vbox(spacing=3)
            t.addWidget(label(x["title"], "rowTitle", wrap=True))
            t.addWidget(label(tr("sm.first_gain", gain=x["gain"]), "desc", wrap=True))
            t.addWidget(label(x["detail"], "desc", wrap=True))
            h.addLayout(t, 1)
            fix = tuple(x["fix"]) if isinstance(x["fix"], (list, tuple)) and len(x["fix"]) == 2 else None
            m = mem and x["id"] in MEM_IDS
            if m:
                t.addWidget(label(tr("sm.mem_offer"), "desc", wrap=True))
            if fix or m:
                h.addWidget(button(tr("sm.mem_first" if m else "sm.first_fix"), None,
                                   lambda _=False, f=fix, m=m: self._pick(f, m)), 0, Qt.AlignmentFlag.AlignVCenter)
            v.addWidget(c)
        h = hbox(spacing=8)
        h.addStretch()
        h.addWidget(button(tr("btn.cancel"), None, self.reject))
        self.b_go = button(tr("sm.first_go"), "primary", self.accept)
        h.addWidget(self.b_go)
        v.addLayout(h)
        self.b_go.setDefault(True)
        self.b_go.setFocus()

    def _pick(self, fix: tuple, mem: bool = False) -> None:
        self.fix, self.mem = fix, mem
        self.reject()

    def showEvent(self, e):
        dark_titlebar(self)
        super().showEvent(e)


def first_things(main) -> bool:
    """Показати «Спершу головне», якщо є що. -> чи продовжувати розумну оптимізацію зараз."""
    skip = [i for i in F.CFG["first_skip"] if isinstance(i, str)]
    items = WZ.first(main.checks, {t.id for t in E.TWEAKS if E.JOURNAL.has(t.id)}, skip)
    if not items:
        return True
    d = FirstDialog(main, items)
    if d.exec() == QDialog.DialogCode.Accepted:
        F.CFG["first_skip"] = sorted({*skip, *(x["id"] for x in items)})
        return True
    if d.mem:
        mem_measure(main)
        if F.CFG["mem_check"]:
            Ask.info(main, tr("sm.mem_saved_t"), tr("sm.mem_saved_d"))
    if d.fix:
        main.do_fix(*d.fix)
    return False


class SmartDialog(QDialog):
    def __init__(self, main, session: AB.Session, restore_point: bool = False):
        super().__init__(main)
        self.main = main
        self.s = session
        self.rp = restore_point
        self.run = None
        self.worker = None
        self.started = False
        self.stopping = False
        self.finished_ok = False
        self.gpu_plan = None  # 7.4.3: план вибору карти для GPU-тесту — один на всю сесію (None — ще не готували)
        self.own_plan = False  # 7.9: схему живлення повернуто з тимчасової (режим гри) до першого заміру
        self.finished.connect(lambda _r: setattr(F, "OWN_PLAN", False))
        self.gpu_tried = set()  # способи, якими вже переводили тест на ігрову карту (pref, mesa)
        self.setWindowTitle(f"{E.APP_TITLE} — {tr('sm.title')}")
        self.setModal(True)
        scr = self.screen().availableGeometry()  # 7.9 (аудит): 1366×768 при 125 % — як у RunDialog
        self.resize(min(900, scr.width() - 20), min(640, scr.height() - 50))
        v = vbox(self, (24, 22, 24, 20), 12)
        top = hbox()
        top.addWidget(label(tr("sm.title") + (" · " + tr("sm.audit_t") if session.mode == "audit" else ""), "h2"))
        top.addStretch()
        self.state = badge(tr("run.running"), "acc")
        top.addWidget(self.state)
        v.addLayout(top)
        v.addWidget(label(tr(f"sm.how_{session.provider}", s=GAME_SECONDS),
                          "desc", wrap=True))
        steps = hbox(spacing=14)
        self.step_dots, self.step_lbls = [], []
        for i, key in enumerate(STEP_KEYS):
            s = hbox(spacing=8)
            n = label(str(i + 1), "stepNum")
            n.setFixedSize(24, 24)
            n.setAlignment(Qt.AlignmentFlag.AlignCenter)
            s.addWidget(n)
            lb = label(tr(f"sm.step.{key}"), "desc")
            s.addWidget(lb)
            steps.addLayout(s)
            self.step_dots.append(n)
            self.step_lbls.append(lb)
        steps.addStretch()
        v.addLayout(steps)
        self.status = label(tr("run.prepare"), "rowTitle", wrap=True)
        v.addWidget(self.status)
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(8)
        self.bar.setRange(0, 0)
        v.addWidget(self.bar)

        self.res = card()
        rv = vbox(self.res, (22, 16, 22, 16), 6)
        rh = hbox(spacing=20)
        self.res_big = label("", "display")
        rh.addWidget(self.res_big)
        rt = vbox(spacing=3)
        self.res_t = label("", "h3", wrap=True)
        self.res_d = label("", "desc", wrap=True)
        rt.addWidget(self.res_t)
        rt.addWidget(self.res_d)
        rh.addLayout(rt, 1)
        rv.addLayout(rh)
        self.res_margin = label("", "desc", wrap=True)
        rv.addWidget(self.res_margin)
        self.res_removed = label("", "desc", wrap=True)
        rv.addWidget(self.res_removed)
        self.res_skipped = label("", "desc", wrap=True)
        rv.addWidget(self.res_skipped)
        self.res_skipped.hide()
        # 7.7: чому приросту немає — замість голого «+0%» (whyzero)
        self.res_why = label("", "desc", wrap=True)
        rv.addWidget(self.res_why)
        self.res_why.hide()
        self.btn_why = button(tr("wz.open"), "ghost", self._open_limits)
        rv.addWidget(self.btn_why, 0, Qt.AlignmentFlag.AlignLeft)
        self.btn_why.hide()
        self.res.hide()
        v.addWidget(self.res)

        self.logw = QPlainTextEdit()
        self.logw.setObjectName("log")
        self.logw.setReadOnly(True)
        self.logw.setFont(make_font(12, mono=True))
        v.addWidget(self.logw, 1)
        bh = hbox(spacing=8)
        self.btn_share = button(tr("sc.share"), "good", self.share)
        self.btn_share.hide()
        bh.addWidget(self.btn_share)
        self.btn_revert = button(tr("sm.revert_all"), "danger", self.revert_all)
        self.btn_revert.hide()
        bh.addWidget(self.btn_revert)
        self.btn_noeffect = button(tr("sm.no_effect_btn"), None, self.revert_no_effect)
        self.btn_noeffect.hide()
        bh.addWidget(self.btn_noeffect)
        bh.addStretch()
        bh.addWidget(button(tr("sm.copy_log"), "ghost", self.copy_log))
        self.btn_main = button(tr("run.stop"), None, self._main_clicked)
        bh.addWidget(self.btn_main)
        v.addLayout(bh)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._poll)
        self._sync_steps()

    # ── службове ──
    def showEvent(self, e):
        dark_titlebar(self)
        super().showEvent(e)
        if not self.started:
            self.started = True
            self._diag_header()
            QTimer.singleShot(250, self.step)

    def log(self, text: str):
        append_log(self.logw, text)
        LOG.write(text)
        _log_to_file(text)

    def _diag_header(self):
        """7.5.3: на початку журналу — версія, Windows і відеокарти, а якщо OptimaX запущено від імені іншого
        користувача, ніж той, що увійшов у Windows, — попередження: зміни HKCU тоді йдуть не в той профіль."""
        _log_to_file("─" * 40)
        gpus = ", ".join(str(g[0]) for g in (self.main.hw or {}).get("gpus") or [] if g) or "?"
        self.log(tr("sm.diag", v=E.VERSION, build=E.win_build(), gpu=gpus))
        u = E.other_user()
        if u:
            self.log(tr("sm.other_user", sess=u[0], proc=u[1]))
        if log_path():
            self.log(tr("sm.log_file", path=log_path()))

    def copy_log(self):
        QApplication.clipboard().setText(self.logw.toPlainText())
        self.main.toast(tr("sm.copied"))

    def save(self):
        F.CFG["smart"] = self.s.to_dict() if self.s.stage not in ("done", "verify") else None

    def _sync_steps(self):
        cur = STAGE_STEP.get(self.s.stage, 0)
        for i, (n, lb) in enumerate(zip(self.step_dots, self.step_lbls)):
            col = T["ok"] if i < cur or self.s.stage == "done" else T["acc_h"] if i == cur else T["mute"]
            n.setStyleSheet(f"color:{col}; border-color:{col};")
            lb.setStyleSheet(f"color:{T['text'] if i == cur else T['sub']};")

    # ── хід ──
    def step(self):
        if self.stopping:
            self._stopped()
            return
        a = self.s.next()
        self.save()
        self._sync_steps()
        do = a["do"]
        if do == "measure":
            self._measure(a)
        elif do in ("apply", "undo"):
            self._job(a)
        elif do == "reboot":
            self._reboot()
        elif do == "done":
            self._verified() if self.s.verify else self._done()

    @staticmethod
    def _release_plan(log, _p):
        with E.CHANGE_LOCK:  # той самий порядок замків, що й у apply_tweaks: спершу зміни, потім режим гри
            F.OWN_PLAN = True  # до закриття вікна: інакше фоновий такт повернув би схему гри посеред замірів
            F.BOOSTER.release_plan(log)

    def _measure(self, a: dict):
        self.status.setText(tr(f"sm.m.{a['label']}", n=a.get("n", 1), of=a.get("of", AB.AFTER_RUNS), m=a.get("m", 0)))
        self.log(f"[►] {self.status.text()}")
        if not self.own_plan:
            self.own_plan = True
            s = self.s
            if any(map(F.touches_plan, s.live + s.boot + s.other)):
                # 7.9 (аудит): режим гри тримає свою схему, а зміни живлення лягають у вашу: без цього «до» міряли б на
                # одній схемі, а «після» — на іншій, і корисна зміна виглядала б шкідливою
                self._start_worker(self._release_plan,
                                   lambda _r: self._stopped() if self.stopping else self._measure(a))
                return
        if self.s.provider == "game":
            self._measure_game()
            return
        if self.s.provider == "cpu":
            self._run(HT.gamecpu_start)
            return
        if self.gpu_plan is None:
            self._prepare_gpu()
            return
        self._bench()

    def _bench(self):
        if self.stopping:
            self._stopped()
            return
        plan, scene = self.gpu_plan or {}, self.s.scene or "ab"
        self._run(lambda: GB.start(scene, "bench", quality=scene, seconds=GB.AB_SECONDS,
                                   mesa="" if plan else MG.bench_mesa(self.main.hw or {}), adapter=plan or None))

    def _run(self, start):
        try:
            self.run = start()
        except Exception as e:
            self._fail(str(e))
            return
        self.bar.setRange(0, 0)
        self.timer.start(400)

    # ── 7.4.3: тест має малювати ігрова карта, а не вбудована графіка ──
    def _gpu_selection(self) -> dict:
        """План вибору карти (та сама, що вибрана для GPU-тесту); карта одна — {} (малює, хто дасть)."""
        import gpuselect as GS
        plan = GS.selection(self.main.hw or {}, prefer_mesa=self.s.gpu_via == "mesa")
        return plan if plan.get("count", 0) > 1 else {}

    def _prepare_gpu(self):
        """До першого заміру: перелік адаптерів (до 7.4.3 без відкритої сторінки GPU-тесту його не було — і тест
        малювала карта з монітором), а майнінговій карті без Mesa чи AMD без «Високої продуктивності» — підготовка."""
        import gpuinfo as GI
        # 7.5 (аудит): щоразу через GI.probe — він сам віддає кеш, якщо той свіжий і з цього завантаження Windows;
        # після перезавантаження LUID карт інші, і старий перелік дав би «малювала не та карта»
        self.status.setText(tr("sm.gpu_probe"))
        self.log(tr("sm.gpu_probe"))
        self._start_worker(lambda log, p: GI.probe(), lambda _: self._prepare_plan()).cancellable = True

    def _prepare_plan(self):
        if self.stopping:
            self._stopped()
            return
        import gpuselect as GS
        plan = self._gpu_selection()
        errs = (GS.cached_probe() or F.CFG["gpu_probe"] or {}).get("errors") if E.IS_WIN else None
        if not plan and errs:
            # 7.5.3: без переліку карт тест не знає, яку просити, — причину видно в журналі, а не лише її наслідок
            self.log(tr("sm.gpu_probe_err", err="; ".join(str(e) for e in errs)[:300]))
        s = self.s
        if s.base or s.after or s.probes or s.checks or s.current:
            # сесія продовжується (після перезавантаження): спосіб уже вибрано першими замірами — нічого не питаємо
            # і не міняємо. Mesa зникла — чесна помилка, а не замір рідним драйвером проти бази з Mesa
            if s.gpu_via == "mesa" and plan.get("method") != "mesa":
                self._fail(tr("sm.mesa_gone"))
                return
            self._use_plan(plan)
            return
        # демо поза Windows: тест-імітація малює на будь-якій карті, а Mesa там не підключається (gpuselect) —
        # підготовка лише на справжній Windows
        need = GS.preflight(plan) if E.IS_WIN else ""
        if need == "game":
            self._fail(tr("sm.no_dx12", gpu=plan.get("name") or "?"))
            return
        if need == "mesa":
            self._offer_mesa(plan, GS.igpu_name() or "?", "")
            return
        if need == "pref" and E.IS_WIN and "pref" not in self.gpu_tried:
            self.gpu_tried.add("pref")
            if self._allow_pref(lambda: self._use_plan(self._gpu_selection())):
                return
        self._use_plan(plan)

    def _use_plan(self, plan: dict):
        self.gpu_plan = plan
        if plan.get("name"):
            self.log(tr("sm.gpu_on", gpu=plan["name"]) + (" · Mesa" if plan.get("method") == "mesa" else ""))
        self._bench()

    def _allow_pref(self, then) -> bool:
        """«Графіка» Windows «Висока продуктивність» для exe OptimaX — за згодою, через журнал відкату."""
        import gpuselect as GS
        exe = GS.exe_path()
        if not Ask.ask(self, tr("gs.pref_t"), tr("gs.pref_q", exe=exe), tr("gs.pref_ok")):
            return False
        t = GS.pref_tweak(exe)

        def done(res):
            if outcome(res)[0] in ("error", "partial"):
                self.log(tr("sm.pref_fail"))
            then()
        self._start_worker(lambda log, p: E.apply_tweaks([t], log, header=False), done)
        return True

    def _offer_mesa(self, plan: dict, igpu: str, why: str):
        """Mesa — OpenGL через DirectX 12 саме на вибраній карті. Уже є — просто вмикаємо; немає — питаємо, чи
        завантажити (з релізу OptimaX, перевірена сума). Відмова — чесна помилка до будь-яких змін."""
        gpu = plan.get("name") or "?"
        if self._mesa_x64():
            self._switch_mesa(gpu)
            return
        if not Ask.ask(self, tr("sm.mesa_t"), (why + "\n\n" if why else "") + tr("sm.mesa_q", gpu=gpu, igpu=igpu),
                       tr("sm.mesa_ok")):
            self._fail(tr("sm.mesa_no", gpu=gpu))
            return
        self.status.setText(tr("sm.mesa_dl"))
        self.log(f"[►] {tr('sm.mesa_dl')}")

        def done(res):
            if self.stopping:
                self._stopped()
            elif self._mesa_x64():
                self._switch_mesa(gpu)
            else:
                err = res.get("error") if isinstance(res, dict) else ""
                self._fail(tr("sm.mesa_fail", err=err or "?"))
        self._start_worker(lambda log, p: MG.install_layer("mesa", log, p), done).cancellable = True

    @staticmethod
    def _mesa_x64() -> bool:
        """Mesa, якою справді може малювати тест (він 64-бітний): лише x86-збірка — як немає (gpuselect.selection)."""
        info = MG.mesa_info()
        return bool(info) and "x64" in (info.get("arch") or ())

    def _switch_mesa(self, gpu: str):
        self.s.gpu_via = "mesa"
        self.save()
        plan = self._gpu_selection()
        if plan.get("method") != "mesa":
            self._fail(tr("sm.mesa_no", gpu=gpu))
            return
        self.log(tr("sm.via_mesa", gpu=gpu))
        self._use_plan(plan)

    def _retry_gpu(self, res: dict) -> bool:
        """Тест малювала не та карта. Поки нічого не заміряно, пробуємо по черзі «Високу продуктивність» Windows і
        Mesa; після першого заміру спосіб уже не міняємо — бали різних способів між собою не порівнюються."""
        import gpuselect as GS
        s = self.s
        if s.base or s.after or s.probes or s.checks or s.current:
            return False
        plan = self.gpu_plan or {}
        how = GS.next_fix(plan, self.gpu_tried, GS.winpref())
        if not how and not plan.get("name") and res.get("idle_gpu") and E.IS_WIN and "pref" not in self.gpu_tried \
                and GS.winpref() != 2:
            # 7.5.3: перелік відеокарт не отримано (план порожній), але тест сам побачив, що NVIDIA простоювала.
            # У 7.5.2 тут одразу була помилка «перевести не вдалося», хоча нічого не пробували (звіт: Ryzen + RTX 2050).
            # «Висока продуктивність» для exe OptimaX не потребує переліку карт: її слухають і Optimus, і AMD
            how = "pref"
        if not how:
            return False
        self.gpu_tried.add(how)
        why = tr("sm.idle_why", gpu=res.get("gpu") or "?", dgpu=plan.get("name") or res.get("idle_gpu") or "?")
        if how == "pref":
            self.log(f"[i] {why} {tr('sm.try_pref')}")
            if self._allow_pref(self._bench):
                return True
            how = GS.next_fix(plan, self.gpu_tried | {"pref"}, 2)
            if how != "mesa":
                return False
            self.gpu_tried.add("mesa")
        self.log(f"[i] {why} {tr('sm.try_mesa')}")
        self._offer_mesa(plan, res.get("gpu") or "?", why)
        return True

    def _measure_game(self):
        import fpstest as FT
        game = self.s.game
        if not FT.find_presentmon():
            self._fail(tr("fps.pm_missing"))
            return
        if not Ask.ask(self, tr("sm.game_t"), tr("sm.game_q", game=F.game_name(game), s=GAME_SECONDS), tr("fps.start")):
            self.stop()
            return
        import ntpath
        exe = ntpath.basename(game)
        self.bar.setRange(0, GAME_SECONDS)

        def job(log, prog):
            return FT.capture(exe, GAME_SECONDS, log, prog)
        self._start_worker(job, self._game_done).cancellable = True  # 7.5.1: «Зупинити» не чекає всі 45 с

    def _game_done(self, res):
        if isinstance(res, dict) and res.get("avg"):
            import fpstest as FT
            m = {"avg": res["avg"], "low1": res.get("low1") or res["avg"], "low01": res.get("low01"),
                 "fg": res.get("fg"), "fg_mixed": res.get("fg_mixed")}
            first = next((x for x in self.s.base if isinstance(x, dict)), None)
            if first is not None and FT.fg_mismatch(first, m):
                # 7.8: генерацію кадрів увімкнули чи вимкнули посеред оптимізації — заміри вже не порівняти
                self._fail(tr("v78f.mismatch_smart"))
                return
            import power as PW
            power = "ac" if PW.on_ac() else "battery"
            if self.s.power and self.s.power != power:
                # 7.9 (аудит): як і в GPU-тесті (7.5.1) — зарядку від'єднали чи під'єднали посеред замірів у грі: FPS
                # змінився від живлення, а «гірше» отримали б зміни OptimaX
                self._fail(tr("sm.power_changed"))
                return
            self.s.power = power
            self._fed(m)
        elif self.stopping:
            self._stopped()
        else:
            err = res.get("error") if isinstance(res, dict) else ""
            self._fail(err or tr("fps.no_frames", exe=os.path.basename((self.s.game or "?").replace("\\", "/"))))

    def _poll(self):
        if not self.run:
            self.timer.stop()
            return
        st = self.run.poll()
        s = st.get("state")
        if s in ("starting", "warmup", "running"):
            if s == "running":
                self.bar.setRange(0, int(st.get("duration") or GB.AB_SECONDS))
                self.bar.setValue(int(st.get("t") or 0))
            return
        self.timer.stop()
        run, self.run = self.run, None
        run.cleanup()
        res = st.get("result") or {}
        wrong = s == "done" and (res.get("idle_gpu") or (res.get("gpu_check") or {}).get("status") == "wrong")
        if wrong and not self.stopping and self._retry_gpu(res):
            return  # 7.4.3: ще нічого не заміряно — переводимо тест на ігрову карту й міряємо ще раз
        if s == "done" and res.get("idle_gpu"):
            # тест малювала вбудована графіка, а ігрова NVIDIA простоювала: такий замір нічого не скаже про ігри
            self._fail(tr("sm.idle_gpu", gpu=res.get("gpu") or "?", dgpu=res["idle_gpu"]))
        elif s == "done" and (res.get("gpu_check") or {}).get("status") == "wrong":
            # вибрали одну карту, а малювала інша (gpuselect.py): заміри на різних картах між собою не порівнюються
            self._fail(tr("gs.wrong_d", got=res.get("gpu") or "?", want=res["gpu_check"].get("want") or "?"))
        elif s == "done" and res.get("avg") and self.s.power and self.s.power != (res.get("power") or "ac"):
            # 7.5.1: ноутбук перейшов з мережі на батарею (чи навпаки) — FPS змінився від живлення, не від змін
            self._fail(tr("sm.power_changed"))
        elif s == "done" and res.get("avg"):
            self.s.power = self.s.power or (res.get("power") or "ac")
            if self._slow(res["avg"]):
                return
            self._fed({"avg": res["avg"], "low1": res.get("low1") or res["avg"], "low01": res.get("low01")})
        elif s == "cancelled" and self.stopping:
            self._stopped()
        elif s == "error":
            self._fail(st.get("error") or "?")
        else:
            self._fail(tr("gb.v.crash.t") if s in ("crash", "lost") else tr("gb.cancelled"))

    def _slow(self, avg: float) -> bool:
        """7.10: перший замір показав дуже слабку графіку — міряємо легшою сценою, а якщо й вона ледь рухається,
        чесно зупиняємося до будь-яких змін."""
        s = self.s
        if s.provider != "gpu" or s.base or s.warm or s.after or s.probes:
            return False
        if not s.scene and avg < AB.SLOW_FPS:
            s.scene = "lite"
            self.save()
            self.log(tr("sm.scene_lite", fps=fps_text(avg)))
            self._bench()
            return True
        if s.scene and avg < AB.WEAK_FPS and s.mode == "new":
            s._finish("weak")
            self._log_events()
            QTimer.singleShot(0, self.step)
            return True
        return False

    def _fed(self, m: dict):
        self.log(tr("sm.l.measured", avg=f"{m['avg']:.1f}", low=f"{m['low1']:.1f}"))
        self.s.feed(m)
        self._log_events()
        self.save()
        QTimer.singleShot(300, self.step)

    def _log_events(self):
        for key, kw in self.s.events[getattr(self, "_ev_seen", 0):]:
            if key in ("sm.ev_culprit", "sm.ev_false"):
                kw = dict(kw, title=E.entry_title(kw.get("id", "")))
            self.log(tr(key, **kw))
        self._ev_seen = len(self.s.events)

    def _start_worker(self, job, on_done):
        w = Worker(job)
        self.worker = w
        w.log.connect(self.log)
        w.progress.connect(lambda i, n, t: (self.bar.setRange(0, max(n, 1)), self.bar.setValue(min(i, n))))

        def done(res):
            self.worker = None
            on_done(res)
        w.result.connect(done)
        self.main._workers.add(w)
        w.finished.connect(lambda: self.main._workers.discard(w))
        w.start()
        return w

    def _job(self, a: dict):
        ids, why = list(a["ids"]), a["why"]
        self.status.setText(tr(f"sm.j.{a['do']}_{why}", n=len(ids)))
        self.log(f"[►] {self.status.text()}")
        hw = self.main.hw or {}
        first = a["do"] == "apply" and why == "apply"
        before = set(E.JOURNAL.data["applied"])
        rp = self.rp and first

        def job(log, prog):
            if a["do"] == "apply":
                res = E.apply_tweaks(in_order(ids), log, prog, header=False, hw=hw, restore_point=rp, by="smart")
                power_again(ids, log, hw)
                if first:  # 7.8 (аудит): schtasks і запис Rescue — у фоні, а не в потоці вікна (зависало до 20 с)
                    RS.record_batch(before, "smart", log)
                return res
            return undo(ids, log, prog, hw, by="smart")

        def done(res):
            # 7.5.1: відкат для заміру не вдався (частково, потрібні права) чи зміну не повернуто — замір порівнював би
            # той самий стан, а «винна» зміна лишилася б у системі. Зупиняємо пошук чесно, а не йдемо далі
            if a["why"] != "apply":
                bad = step_bad(a["do"], ids, res, E.JOURNAL.has)
                # 7.5.3: такі зміни прибираємо з пошуку й ідемо далі; зупиняємося, лише якщо прибрати не вдалося
                gone = self.s.exclude(bad) if bad else []
                for i in gone:
                    self.log(tr("sm.skip_undo" if a["do"] == "undo" else "sm.skip_apply", title=E.entry_title(i)))
                if set(bad) - set(gone):
                    self.s.pending = None
                    self._fail(tr("sm.step_fail", n=len(bad)))
                    return
            elif self.s.mode == "audit":  # 7.9 (аудит): повертаємо ваші ж зміни — про неповернуту кажемо, а не мовчимо
                for i in self.s.exclude(step_bad("apply", ids, res, E.JOURNAL.has)):
                    self.log(tr("sm.skip_apply", title=E.entry_title(i)))
            if a["do"] == "apply":
                self.s.ok(applied=[i for i in ids if E.JOURNAL.has(i)])
            else:
                self.s.ok()
            self._log_events()
            self.save()
            QTimer.singleShot(300, self.step)
        self._start_worker(job, done)

    def _reboot(self):
        self.save()
        self.status.setText(tr("sm.reboot_t"))
        self.log(tr("sm.reboot_log"))
        if not E.IS_WIN or E.DRY_RUN:  # перегляд: перезавантаження лише позначаємо
            self.log("  [dry-run] shutdown /r /t 10")
            self.s.ok()
            self.save()
            QTimer.singleShot(300, self.step)
            return
        # 7.1.1: schtasks (до 20 с) — у фоні, а не в потоці інтерфейсу; перезавантаження пропонуємо, коли задача,
        # що продовжить сесію після входу, уже створена
        def ready(_res):
            if self.stopping:
                self._stopped()
                return
            self.bar.setRange(0, 1)
            self.bar.setValue(1)
            style_badge(self.state, tr("sm.wait_reboot"), "warn")
            self.btn_main.setText(tr("btn.close"))
            self.finished_ok = True
            if Ask.ask(self, tr("sm.reboot_t"), tr("sm.reboot_q"), tr("run.reboot")):
                E.run(["shutdown", "/r", "/t", "10", "/c", "OptimaX"], 15, self.log)
                self.main.quit_app()
        self._start_worker(lambda log, _p: set_resume_task(True, log), ready)

    def _done(self):
        sm = self.s.summary()
        # 7.10: зміни, яких пошук не зміг відкотити чи повернути, діють і далі — у «залишено» їх не рахували (звіт
        # i7-10875H: «гірше», відкочено 0, лишилось 0)
        sm["kept"] += [i for i in sm["skipped"] if E.JOURNAL.has(i) and i not in sm["kept"]]
        F.CFG["smart_last"] = sm
        F.CFG["smart"] = None
        res = sm["result"]
        # 7.7.1: доведено «гірше», а винну не знайдено — зміни продуктивності відкочуємо самі (звіт 7.7.0: −43% на
        # ноутбуці, а 34 зміни лишались, поки людина не натисне «Відкотити»)
        # 7.8: тест не бачить різниці, а FPS скоріше впав — приросту не доведено, тож зміни продуктивності теж
        # відкочуємо (звіт i5-3570K + P106: −9,8% з похибкою ±10% лишав 11 змін під написом «без змін»)
        auto = self._perf_left() if res == "unexplained" or AB.lean_down(sm) else []
        if not auto:  # 7.9: з автоматичним відкатом — після нього, щоб піти зі справжнім числом відкочених
            self._offer_stats(sm)
        F.CFG["tweak_evidence"] = AB.update_evidence(F.CFG["tweak_evidence"], sm)
        self._drop_resume_task()
        # 7.8 (аудит): з автоматичним відкатом вікно закривається лише після нього — інакше підсумок і кнопка
        # «відкотити решту» лишилися б на закритому вікні
        self.finished_ok = not auto
        self.timer.stop()
        self.bar.setRange(0, 1)
        self.bar.setValue(1)
        self._sync_steps()
        style_badge(self.state, tr(f"sm.r.{res}.badge"), RESULT_KIND.get(res, "acc"))
        d = sm.get("delta") or {}
        self.res.show()
        self.res_big.setText(f"{d.get('avg', 0):+.1f}%" if d else "—")
        # 7.5.3: колір — за вердиктом, а не за знаком середнього FPS (зелений «+0,8%» поруч із «гірше» плутав)
        warn = ("unexplained", "unstable", "blind", "weak")
        col = T["ok"] if res in ("better", "fixed") and not auto else T["warn"] if res in warn else T["text"]
        self.res_big.setStyleSheet(f"color:{col};")
        self.res_t.setText(tr(f"sm.r.{res}.t", n=len(sm["removed"]), m=f"{sm.get('margin') or 0:.1f}"))
        if res == "unstable":  # 7.7.1: після замірів «до» нічого не змінено — порівнювати нема з чим
            self.res_d.setText(tr("sm.r.unstable.d", s=f"{(AB.cv(self.s.base) or 0) * 100:.0f}"))
        elif res == "weak":
            self.res_d.setText(tr("sm.r.weak.d"))
        else:
            self.res_d.setText(tr("sm.r.detail", avg0=fps_text((sm.get("base") or {}).get("avg", 0)),
                                  avg1=fps_text((sm.get("final") or {}).get("avg", 0)),
                                  low=f"{d.get('low1', 0):+.1f}", n=sm["measures"]) + " " + tr(f"sm.r.{res}.d"))
        if sm.get("by") == "low1" and sm.get("margin_low1") is not None and d:
            # 7.5.3: вердикт поставив 1% low — показуємо його зміну і його похибку, а не похибку середнього FPS
            self.res_margin.setText(tr("sm.margin_low1", d=f"{d.get('low1', 0):+.1f}", m=f"{sm['margin_low1']:.1f}",
                                       ma=f"{sm['margin']:.1f}", nb=sm["runs"]["base"], na=sm["runs"]["after"]))
            self.res_margin.show()
        elif sm.get("margin") is not None and d and not sm.get("removed"):
            # чи перевищує зміна похибку вимірювання (7.8: після прибраної винної похибка до «final» не стосується)
            self.res_margin.setText(tr("sm.margin_sig" if sm.get("significant") else "sm.margin_ns",
                                       m=f"{sm['margin']:.1f}", nb=sm["runs"]["base"], na=sm["runs"]["after"]))
            self.res_margin.show()
        else:
            self.res_margin.hide()
        if sm["removed"]:
            self.res_removed.setText(tr("sm.removed", items=", ".join(E.entry_title(i) for i in sm["removed"])))
            self.res_removed.show()
        else:
            self.res_removed.hide()
        skipped = sm.get("skipped") or []
        self.res_skipped.setVisible(bool(skipped))
        if skipped:
            self.res_skipped.setText(tr("sm.skipped", items=", ".join(E.entry_title(i) for i in skipped)))
            self.log(tr("sm.skipped_log", n=len(skipped)))
        why = WZ.explain(sm, getattr(self.main, "checks", None), {t.id: t.group for t in E.TWEAKS},
                         {t.id for t in E.TWEAKS if E.JOURNAL.has(t.id)})
        self.res_why.setText(WZ.text(why, tr))
        self.res_why.setVisible(bool(why))
        self.btn_why.setVisible(any(x["kind"] == "limit" for x in why))
        self.status.setText(tr("sm.done_status", kept=len(sm["kept"])))
        if sm.get("margin") is not None and res in ("same", "blind"):  # 7.8: «без змін» — завжди з похибкою
            self.log(tr("sm.done_log_m", res=tr(f"sm.r.{res}.badge"), d=f"{d.get('avg', 0):+.1f}",
                        m=f"{sm['margin']:.1f}"))
        else:
            self.log(tr("sm.done_log", res=tr(f"sm.r.{res}.badge"), d=f"{d.get('avg', 0):+.1f}"))
        if self.s.provider == "cpu":  # кадри процесорного тесту — не FPS у грі: так і кажемо, і не ділимося як FPS
            self.res_d.setText(self.res_d.text() + " " + tr("sm.cpu_note"))
        self.btn_share.setVisible(self.s.provider != "cpu")
        self.btn_revert.setVisible(res in ("unexplained", "blind") and not auto)
        # доведеного приросту немає — можна прибрати зміни продуктивності, які нічого не дали
        no_effect = [i for i in sm.get("measured") or [] if E.JOURNAL.has(i)]
        self.btn_noeffect.setVisible(res == "same" and bool(no_effect) and not auto)
        self.btn_noeffect.setText(tr("sm.no_effect_btn_n", n=len(no_effect)))
        if not auto:
            self._finish_buttons()
        self.main.refresh_all()
        if auto:
            self._auto_revert(auto, sm)

    def _perf_left(self) -> list:
        """Зміни продуктивності сесії, які зараз застосовано. 7.9 (аудит): і skipped — ті, що їх не вдалося тимчасово
        відкотити під час пошуку: вони діють і далі, а підсумок казав «зміни продуктивності відкочено» й «0%»."""
        return [i for i in dict.fromkeys(self.s.live + self.s.boot + self.s.skipped) if E.JOURNAL.has(i)]

    def _offer_stats(self, sm: dict, reverted=()):
        import telemetry as TM  # 7.6: анонімний результат — лише за згодою (перший раз питає)
        tele = dict(sm, kept=[i for i in sm["kept"] if i not in reverted], reverted=len(reverted))
        if self.s.verify_result():
            tele.update(check=AB.mean_metric(self.s.verify), check_res=self.s.verify_result())
        QTimer.singleShot(600, lambda: TM.offer(self.main, "smart", tele, LOG.write))

    def _auto_revert(self, ids: list, sm: dict):
        """7.7.1: відкат без запитання — після доведеного погіршення, як кнопка «Відкотити всі зміни продуктивності»."""
        k = self.s.result if self.s.result in ("blind", "same") else "unexplained"
        key = "sm.auto_revert_log" if k == "unexplained" else "sm.auto_revert_log_blind"
        if k == "unexplained" and self.s.removed:
            key = "v78.sm_more_log"  # 7.9 (аудит): винну якраз знайдено — не «причину не знайдено»
        self.log(tr(key, n=len(ids)))
        boot = any(getattr(E.BY_ID.get(i), "reboot", False) for i in ids)

        def done(_r):
            left = [i for i in ids if E.JOURNAL.has(i)]
            if left:  # чесно: що не відкотилось, лишається на кнопці
                self.log(tr("sm.auto_revert_part", n=len(left)))
                self.btn_revert.show()
            n = len(ids) - len(left)
            self._after_revert = (sm, [i for i in ids if i not in left])
            F.CFG["smart_last"] = dict(sm, reverted=n)
            self.res_t.setText(tr(f"sm.r.{k}.auto_t", n=n))
            # 7.9 (аудит): одну винну прибрали, а FPS досі нижчий — не «окрему винну зміну не знайдено» поруч із її назвою
            text = tr("v79.sm_more_d" if k == "unexplained" and self.s.removed else f"sm.r.{k}.auto_d") + (" " + tr("sm.auto_revert_reboot") if boot else "")
            if n and not left:
                # 7.9: усе повернуто — великим показуємо, що є зараз (0%), а заміряний мінус — словами: «−2,9%» поруч із
                # «відкочено» читали як «OptimaX забрала FPS»
                d = sm.get("delta") or {}
                self.res_big.setText("0%")
                self.res_big.setStyleSheet(f"color:{T['text']};")
                text = tr("v79.sm_was", avg0=fps_text((sm.get("base") or {}).get("avg", 0)),
                          avg1=fps_text((sm.get("final") or {}).get("avg", 0)), d=f"{d.get('avg', 0):+.1f}",
                          low=f"{d.get('low1', 0):+.1f}") + " " + text
            if self.s.provider == "cpu":
                text += " " + tr("sm.cpu_note")
            self.res_d.setText(text)
            self.status.setText(tr("sm.done_status", kept=max(0, len(sm["kept"]) - n)))
            self.main.refresh_all()
            # 7.10: чи справді FPS повернувся: мінус міг бути від нагріву, фону чи решти змін
            if self.s.provider != "game" and n and not left and not boot and not self.stopping and self.s.base:
                self.s.stage = "verify"
                self._kept = self.status.text()
                QTimer.singleShot(300, self.step)
            else:
                self._verified()
            if left:  # 7.8 (аудит): частковий відкат — не зелене «Відкочено»
                self.main.toast(tr("sm.auto_revert_part", n=len(left)).strip(), "warn")
            elif n:
                self.main.toast(tr("sm.reverted", n=n))
        self._start_worker(lambda log, p: undo(ids, log, p, self.main.hw or {}), done)

    def _verified(self):
        """Контрольні заміри завершено (чи їх пропущено, зупинено, не вдалося зробити) — кінцевий підсумок."""
        self.s.stage, self.s.pending = "done", None
        res = self.s.verify_result()
        if res:
            m, b = AB.mean_metric(self.s.verify), self.s.baseline
            text = tr(f"sm.ver_{res}", a=fps_text(m["avg"]), b=fps_text(b["avg"]), la=fps_text(m["low1"]),
                      lb=fps_text(b["low1"]))
            self.res_d.setText(self.res_d.text() + " " + text)
            self.log(text)
            F.CFG["smart_last"] = dict(F.CFG["smart_last"] or {}, check=m, check_res=res)
        self._sync_steps()
        self.bar.setRange(0, 1)
        self.bar.setValue(1)
        if getattr(self, "_kept", ""):
            self.status.setText(self._kept)
        self._offer_stats(*self._after_revert)
        self.finished_ok = True
        self._finish_buttons()

    def _open_limits(self):
        self.accept()
        self.main.open_hwc("build")

    def _finish_buttons(self):
        self.btn_main.setText(tr("btn.close"))
        self.btn_main.setObjectName("primary")
        self.btn_main.style().unpolish(self.btn_main)
        self.btn_main.style().polish(self.btn_main)

    def _drop_resume_task(self):
        """7.1.1: видалити задачу продовження — у фоні (schtasks до 20 с не блокує інтерфейс)."""
        if E.IS_WIN and not E.DRY_RUN:
            self.main.run_quick("smart", lambda _log, _p: set_resume_task(False), silent=True)

    # ── зупинка й помилки ──
    def _restore_consistent(self, then):
        """Після зупинки посеред пошуку частина змін могла бути тимчасово відкочена — повертаємо їх.
        then(bad) — bad: id змін, які повернути не вдалося."""
        missing = to_restore(self.s)
        F.CFG["smart"] = None
        self._drop_resume_task()
        if not missing:
            then([])
            return
        hw = self.main.hw or {}
        self._start_worker(lambda log, p: restore(missing, log, p, hw),
                           lambda res: then(step_bad("apply", missing, res, E.JOURNAL.has)))

    def _end_text(self, head: str, plain: str, bad: list) -> str:
        """7.9 (аудит): підсумок після зупинки чи збою. Після застосування зміни лишаються неперевіреними, а
        повернення могло не вдатися — тоді не «система як була», а що є насправді."""
        tail = []
        if bad:
            tail.append(tr("v78.sm_not_back", n=len(bad)))
        left = self._perf_left() if self.s.mode == "new" and STAGE_STEP.get(self.s.stage, 0) >= 1 else []
        if left:
            tail.append(tr("v78.sm_unverified", n=len(left)))
            self.btn_revert.show()
        return " ".join([head] + tail) if tail else plain

    def _stopped(self):
        # 7.8 (аудит): «Зупинити» між кроками викликало _stopped двічі (stop() і відкладений step()) — двічі
        # поверталися ті самі зміни й двічі видалялась задача продовження
        if getattr(self, "_stop_done", False):
            return
        self._stop_done = True
        if self.s.stage == "verify":  # 7.10: усе вже відкочено й підсумовано — просто без контрольного заміру
            self._verified()
            return

        def then(bad):
            self.finished_ok = True
            self.bar.setRange(0, 1)
            style_badge(self.state, tr("run.stopped"), "warn")
            text = self._end_text(tr("v78.sm_stopped"), tr("sm.stopped"), bad)
            self.status.setText(text)
            self.log(text)
            self._finish_buttons()
            self.main.refresh_all()
        self._restore_consistent(then)

    def _fail(self, err: str):
        if self.s.stage == "verify":
            self.log(tr("e.err", err=err))
            self._verified()
            return

        def then(bad):
            self.finished_ok = True
            self.bar.setRange(0, 1)
            style_badge(self.state, tr("run.error"), "bad")
            text = self._end_text(tr("v78.sm_failed", err=err), tr("sm.failed", err=err), bad)
            self.status.setText(text)
            self.log(tr("e.err", err=err))
            if text != tr("sm.failed", err=err):
                self.log(text)
            self._finish_buttons()
            self.main.refresh_all()
        self._restore_consistent(then)

    def stop(self):
        if self.finished_ok:
            return
        self.stopping = True
        self.status.setText(tr("run.stopping_text"))
        if self.worker is not None and getattr(self.worker, "cancellable", False):
            self.worker.stop()  # 7.5: завантаження Mesa / перелік карт — перериваємо; зміни системи — ні
        if self.run:
            self.run.stop()
        elif self.worker is None:
            self._stopped()

    def _main_clicked(self):
        if self.finished_ok:
            self.accept()
        else:
            self.stop()

    def reject(self):
        if self.finished_ok:
            super().reject()
        else:
            self.stop()

    def closeEvent(self, e):
        if not self.finished_ok:
            e.ignore()
            self.stop()
            return
        super().closeEvent(e)

    # ── після завершення ──
    def revert_all(self):
        ids = self._perf_left()
        if not ids or not Ask.ask(self, tr("sm.revert_all"), tr("sm.revert_all_q", n=len(ids)), tr("bk.undo"), "danger"):
            return
        self._revert(ids, self.btn_revert)

    def revert_no_effect(self):
        ids = [i for i in (self.s.summary().get("measured") or []) if E.JOURNAL.has(i)]
        if not ids or not Ask.ask(self, tr("sm.no_effect_btn"), tr("sm.no_effect_q", n=len(ids)), tr("bk.undo")):
            return
        self._revert(ids, self.btn_noeffect)

    def _revert(self, ids: list, btn):
        def done(_r):
            # 7.9 (аудит): що не відкотилось — не зелене «Відкочено», а кнопка лишається
            left = [i for i in ids if E.JOURNAL.has(i)]
            self.main.refresh_all()
            if left:
                self.log(tr("sm.auto_revert_part", n=len(left)))
                self.main.toast(tr("sm.auto_revert_part", n=len(left)).strip(), "warn")
                return
            btn.hide()
            self.main.toast(tr("sm.reverted", n=len(ids)))
        self._start_worker(lambda log, p: undo(ids, log, p, self.main.hw or {}), done)

    def share(self):
        import sharecard as SC
        SC.ShareDialog(self.main).exec()


class SmartCard(QWidget):
    """Картка на сторінці «Бенчмарки»: що міряти, перевірити застосовані зміни, останній результат."""

    def __init__(self, main):
        super().__init__()
        self.main = main
        c = HeroCard()
        outer = vbox(self)
        outer.addWidget(c)
        v = vbox(c, (24, 20, 24, 20), 10)
        v.addWidget(label(tr("sm.title"), "h1"))
        v.addWidget(label(tr("sm.card_d"), "sub", wrap=True))
        steps = hbox(spacing=18)
        for i in (1, 2, 3):
            s = hbox(spacing=8)
            n = label(str(i), "stepNum")
            n.setFixedSize(24, 24)
            n.setAlignment(Qt.AlignmentFlag.AlignCenter)
            s.addWidget(n, 0, Qt.AlignmentFlag.AlignTop)
            s.addWidget(label(tr(f"sm.card_s{i}"), "desc", wrap=True), 1)
            steps.addLayout(s, 1)
        v.addLayout(steps)
        r = hbox(spacing=10)
        r.addWidget(label(tr("sm.measure_by"), "desc"))
        self.seg = Segmented([tr(f"sm.by_{p}") for p in PROVIDERS])
        self.seg.changed.connect(self._provider)
        r.addWidget(self.seg)
        self.btn_game = button(tr("fps.pick_game"), None, self.pick_game)
        r.addWidget(self.btn_game)
        r.addStretch()
        v.addLayout(r)
        # 7.8: GPU-тест майже не бачить змін Windows — кажемо це до заміру, а не лише в підсумку
        self.gpu_hint = label(tr("sm.gpu_hint"), "desc", wrap=True)
        v.addWidget(self.gpu_hint)
        b = hbox(spacing=10)
        self.last = label("", "desc", wrap=True)
        b.addWidget(self.last, 1)
        self.btn_audit = button(tr("sm.audit_btn"), None, main.smart_audit)
        b.addWidget(self.btn_audit)
        self.btn_new = button(tr("sm.new_btn"), "primary", main.open_smart_plan)
        b.addWidget(self.btn_new)
        v.addLayout(b)
        self.sync()

    def _provider(self, i: int):
        pref = dict(F.CFG["smart_pref"] or {})
        pref["provider"] = PROVIDERS[i]
        if PROVIDERS[i] == "cpu" and not HT.gamecpu_ready():
            pref["provider"] = "gpu"
            self.main.toast(tr("sm.cpu_none"), "warn")
        F.CFG["smart_pref"] = pref
        self.sync()

    def pick_game(self):
        from PyQt6.QtWidgets import QMenu
        m = QMenu(self)
        games = F.CFG["games"] or []
        run = F.running_apps()
        for g in games:
            m.addAction(F.game_name(g["path"])).triggered.connect(lambda _=False, p=g["path"]: self._set_game(p))
        if run:
            m.addSeparator()
            for name, path in run[:20]:
                m.addAction(f"{name}    {path}").triggered.connect(lambda _=False, p=path: self._set_game(p))
        if not (games or run):
            Ask.info(self, tr("games.running_none_t"), tr("fps.no_games"))
            return
        m.exec(self.btn_game.mapToGlobal(self.btn_game.rect().bottomLeft()))
        self.menu = m

    def _set_game(self, path: str):
        pref = dict(F.CFG["smart_pref"] or {})
        pref.update(provider="game", game=path)
        F.CFG["smart_pref"] = pref
        self.sync()

    def sync(self):
        pref = F.CFG["smart_pref"] or {}
        prov = pref.get("provider") if pref.get("provider") in PROVIDERS else "gpu"
        game = prov == "game"
        self.seg.select(PROVIDERS.index(prov))
        self.btn_game.setVisible(game)
        self.gpu_hint.setText(tr("sm.cpu_hint" if prov == "cpu" else "sm.gpu_hint"))
        self.gpu_hint.setVisible(not game)
        self.btn_game.setText(tr("fps.game", name=F.game_name(pref["game"])) if pref.get("game") else tr("fps.pick_game"))
        self.btn_audit.setEnabled(bool(perf_applied()))
        sm = F.CFG["smart_last"] or {}
        when = time.strftime("%d.%m %H:%M", time.localtime(sm.get("ts", 0)))
        if sm.get("result") and sm.get("reverted"):
            self.last.setText(tr("v79.sm_last_rev", when=when, n=sm["reverted"]))
        elif sm.get("result"):
            d = sm.get("delta") or {}
            self.last.setText(tr("sm.last", when=when, res=tr(f"sm.r.{sm['result']}.badge"),
                                 d=f"{d.get('avg', 0):+.1f}", n=len(sm.get("removed") or [])))
        else:
            self.last.setText(tr("sm.never"))
