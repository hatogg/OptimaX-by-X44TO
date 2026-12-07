"""7.5.3: розумна оптимізація не зупиняється через одну зміну, яку не вдалося відкотити чи повернути; відкат
параметра в спільному рядку реєстру (KV) перевіряє справжній результат."""
import os
import random
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from _util import ROOT, cases

sys.path.insert(0, ROOT)
import abtest as AB  # noqa: E402
import engine as E  # noqa: E402


def simulate(bad=(), stuck_undo=(), stuck_apply=(), seed=1, n_live=12):
    """Як у test_abtest, але частина змін «вперта»: stuck_undo не відкочується (лишається застосованою),
    stuck_apply після тимчасового відкату не повертається. Інтерфейс (smart_ui) у такому разі викликає exclude."""
    rnd = random.Random(seed)
    live = [f"t{i}" for i in range(n_live)]
    applied = set()
    s = AB.Session(live, [], [])
    for _ in range(400):
        a = s.next()
        if a["do"] == "done":
            break
        if a["do"] == "measure":
            f = 1.0
            for t in applied:
                f *= 0.93 if t in bad else 1.004
            f *= 1 + rnd.uniform(-0.004, 0.004)
            s.feed({"avg": 200 * f, "low1": 160 * f})
        elif a["do"] == "apply":
            first = a.get("why") == "apply"
            ok = [i for i in a["ids"] if first or i not in stuck_apply]
            applied |= set(ok)
            failed = [i for i in a["ids"] if i not in ok]
            if failed:
                assert s.exclude(failed) == failed
            s.ok(applied=sorted(applied))
        elif a["do"] == "undo":
            ok = [i for i in a["ids"] if i not in stuck_undo]
            applied -= set(ok)
            failed = [i for i in a["ids"] if i not in ok]
            if failed:
                assert s.exclude(failed) == failed
            s.ok()
        else:
            s.ok()
    else:
        raise AssertionError("session did not finish")
    return dict(s.summary(), applied=applied, session=s)


@cases("seed", (1, 2, 3))
def test_stuck_undo_does_not_stop_search(seed):
    r = simulate(bad={"t9"}, stuck_undo={"t2"}, seed=seed)
    assert r["result"] == "fixed" and r["removed"] == ["t9"], r
    assert "t2" in r["applied"] and "t2" not in r["kept"]
    assert r["skipped"] in ([], ["t2"])  # t2 могла й не потрапити в перевірювану половину


@cases("seed", (1, 2, 3))
def test_stuck_reapply_does_not_stop_search(seed):
    r = simulate(bad={"t9"}, stuck_apply={"t1", "t2", "t3"}, seed=seed)
    assert r["result"] == "fixed" and r["removed"] == ["t9"], r
    for i in r["skipped"]:
        assert i not in r["applied"] and i not in r["kept"]


def test_whole_half_excluded_moves_on():
    s = AB.Session(["a", "b", "c", "d"], [], [])
    s.stage, s.queue, s.half, s.purpose = "probe", ["a", "b", "c", "d"], ["a", "b"], "search"
    s.base = [{"avg": 100.0, "low1": 80.0}] * 3
    assert s.exclude(["a", "b", "zzz"]) == ["a", "b"]
    assert s.skipped == ["a", "b"] and s.queue == ["c", "d"] and s.live == ["c", "d"]
    a = s.next()
    assert a["do"] == "undo" and a["ids"] == ["c"], a  # пошук іде далі серед решти


def test_restore_after_exclusion_does_not_crash():
    s = AB.Session(["a"], [], [])
    s.stage, s.half, s.queue = "restore", ["a"], ["a"]
    s.pending = {"do": "apply", "ids": ["a"], "why": "restore"}
    s.exclude(["a"])
    s.ok()
    assert s.next()["do"] == "done"


def _catalog():
    ids = [t.id for t in E.TWEAKS if t.group in AB.PERF_GROUPS and t.reversible and not t.custom
           and not t.retired and not getattr(t, "risky", "") and getattr(t, "p", "") and not t.reboot][:4]
    return ids


def test_skipped_saved_and_restored():
    ids = _catalog()
    s = AB.Session(ids, [], [])
    s.exclude(ids[:1])
    d = s.to_dict()
    s2 = AB.Session.from_dict(d)
    assert s2.skipped == ids[:1] and ids[0] not in s2.live
    d["skipped"] = ["no_such_tweak", ids[0]]
    assert AB.Session.from_dict(d).skipped == [ids[0]]


# ── відкат параметра в спільному рядку реєстру перевіряє справжній результат ──
class FakeReg:
    def __init__(self, value, rewrite=None):
        self.value, self.rewrite = value, rewrite

    def get(self, p, n):
        return None if self.value is None else (1, self.value)

    def set(self, p, n, v, kind):
        self.value = self.rewrite(v) if self.rewrite else v

    def delete(self, p, n):
        self.value = None


def _undo(reg, rec):
    old = (E.reg_get, E.reg_set, E.reg_del_value)
    E.reg_get, E.reg_set, E.reg_del_value = reg.get, reg.set, reg.delete
    try:
        E._undo_kv(rec)
    finally:
        E.reg_get, E.reg_set, E.reg_del_value = old


REC = {"t": "reg", "p": r"HKCU\Software\Microsoft\DirectX\UserGpuPreferences", "n": "DirectXUserGlobalSettings",
       "old": None, "kv": "SwapEffectUpgradeEnable", "kvold": None}


def test_kv_undo_keeps_foreign_params():
    reg = FakeReg("SwapEffectUpgradeEnable=1;VRROptimizeEnable=1;")
    _undo(reg, REC)
    assert reg.value == "VRROptimizeEnable=1;"


def test_kv_undo_removes_value_it_created():
    reg = FakeReg("SwapEffectUpgradeEnable=1;")
    _undo(reg, REC)
    assert reg.value is None


def test_kv_undo_rewritten_by_windows_is_reported():
    # хтось (Windows, інша програма) тут же дописує параметр назад — відкат не має вважатися вдалим
    reg = FakeReg("SwapEffectUpgradeEnable=1;VRROptimizeEnable=1;",
                  rewrite=lambda v: E.kv_set(v, "SwapEffectUpgradeEnable", "1"))
    try:
        _undo(reg, REC)
    except RuntimeError as e:
        assert "SwapEffectUpgradeEnable" in str(e) and "VRROptimizeEnable=1" in str(e)
    else:
        raise AssertionError("undo must fail")


def test_kv_show_is_one_short_line():
    assert E.kv_show(None) == "—"
    v = E.kv_show("a=1;\nb=2;" + "x" * 300)
    assert "\n" not in v and len(v) <= 101


def test_other_user():
    # 7.5.3: поза Windows дізнатися нема як; на Windows (CI) OptimaX працює від того ж, хто увійшов
    if not E.IS_WIN:
        assert E.session_users() is None and E.other_user() is None
        return
    u = E.session_users()
    assert u is None or (len(u) == 2 and all(u))
    assert E.other_user() is None


# ── 7.5.3: контрольні заміри перед «гірше» і метрика вердикту ──
def drive(measure, n_live=6, limit=200):
    """Сесія з заданою функцією заміру measure(label, applied, i) -> {"avg", "low1"}."""
    live = [f"t{i}" for i in range(n_live)]
    applied, labels = set(), []
    s = AB.Session(live, [], [])
    for i in range(limit):
        a = s.next()
        if a["do"] == "done":
            return s, labels
        if a["do"] == "measure":
            labels.append(a["label"])
            s.feed(measure(a["label"], applied, i))
        elif a["do"] == "apply":
            applied |= set(a["ids"])
            s.ok(applied=sorted(applied))
        elif a["do"] == "undo":
            applied -= set(a["ids"])
            s.ok()
        else:
            s.ok()
    raise AssertionError("session did not finish")


def test_random_low1_drop_is_not_reported_as_worse():
    """Звіт 7.5.2 (Ryzen): заміри «після» дали 1% low −4.8% — «гірше», пошук шкоди нічого не знайшов, а бейдж лишався.
    Тепер ще два заміри того ж стану ще до пошуку показують, що це був розкид: підсумок «у межах похибки», а не
    «гірше» і не «винна» зміна навмання."""
    ups = iter([1.0, 1.01, 0.99])
    lows = iter([57.1, 56.5, 58.0])

    def m(label, applied, i):
        if label == "base":
            return {"avg": 97 * next(ups), "low1": 60}
        if label == "after":
            return {"avg": 98, "low1": next(lows)}  # невдалий набір «після»
        return {"avg": 98, "low1": 60}
    s, labels = drive(m)
    sm = s.summary()
    assert labels[6:8] == ["recheck", "recheck"], labels  # одразу після «після», до будь-якого пошуку
    assert sm["result"] == "same" and not sm["removed"], sm
    assert sm["runs"]["after"] == AB.AFTER_RUNS + AB.RECHECK_RUNS, sm
    assert ("sm.ev_recheck_ok", {}) in s.events and not any(k == "sm.ev_worse" for k, _ in s.events)


def test_real_spread_drop_stays_unexplained():
    """Кожна зміна трохи шкодить, окремої винної немає: контрольні заміри погіршення підтверджують."""
    def m(label, applied, i):
        f = 0.985 ** len(applied)
        return {"avg": 100 * f * (1 + 0.002 * (i % 3)), "low1": 80 * f}
    s, labels = drive(m, n_live=8)
    sm = s.summary()
    assert sm["result"] == "unexplained" and labels.count("recheck") == AB.RECHECK_RUNS, (sm, labels)
    assert sm["by"] == "avg", sm


def test_summary_names_low1_when_it_decides():
    s = AB.Session(["a"], [], [])
    s.base = [{"avg": 100, "low1": 80, "low01": 70}] * 2 + [{"avg": 101, "low1": 81, "low01": 70}]
    s.after = [{"avg": 100.5, "low1": 70, "low01": 60}] * 3
    s.result = "unexplained"
    sm = s.summary()
    assert sm["by"] == "low1" and sm["margin_low1"] >= 4.0, sm


def test_recheck_stage_survives_resume():
    s = AB.Session(["a"], [], [])
    s.base = [{"avg": 100, "low1": 80, "low01": 70}] * 3
    s.after = [{"avg": 90, "low1": 70, "low01": 60}] * 4
    s.recheck = [{"avg": 90, "low1": 70, "low01": 60}]
    s.stage = "recheck"
    from types import SimpleNamespace as NS
    tw = {"a": NS(group="perf", reversible=True, custom=False, reboot=False, risky="", retired="", p="F")}
    r = AB.Session.from_dict(json_roundtrip(s.to_dict()), tw)
    assert r.stage == "recheck" and len(r.recheck) == 1
    a = r.next()
    assert a["do"] == "measure" and a["label"] == "recheck" and a["n"] == 2, a


def json_roundtrip(d):
    import json
    return json.loads(json.dumps(d))


def test_laptop_without_gpu_list_still_offers_high_performance(monkeypatch=None):
    """Звіт 7.5.2: Ryzen + RTX 2050, перелік відеокарт не отримано (план порожній) — і одразу «перевести тест не
    вдалося», хоча нічого не пробували. Тепер OptimaX пропонує «Високу продуктивність» для себе."""
    import smart_ui as SU
    import gpuselect as GS
    from types import SimpleNamespace as NS
    asked = []
    stub = NS(s=NS(base=[], after=[], probes=[], checks=[], current=None), gpu_plan={}, gpu_tried=set(),
              log=lambda t: None, _bench=lambda: None, _offer_mesa=lambda *a: asked.append("mesa"),
              _allow_pref=lambda then: asked.append("pref") or True)
    old = (E.IS_WIN, GS.winpref)
    E.IS_WIN, GS.winpref = True, (lambda exe=None: 0)
    try:
        res = {"gpu": "AMD Radeon(TM) Graphics", "idle_gpu": "NVIDIA GeForce RTX 2050"}
        assert SU.SmartDialog._retry_gpu(stub, res) is True and asked == ["pref"]
        # вдруге — уже пробували: чесна помилка, без нескінченного кола
        assert SU.SmartDialog._retry_gpu(stub, res) is False and asked == ["pref"]
        # «Висока продуктивність» уже стоїть — пропонувати нічого
        stub.gpu_tried = set()
        GS.winpref = lambda exe=None: 2
        assert SU.SmartDialog._retry_gpu(stub, res) is False
    finally:
        E.IS_WIN, GS.winpref = old


def test_smart_log_lives_in_the_protected_folder():
    """Аудит 7.5.3: журнал розумної оптимізації пишеться з правами адміністратора — лише в захищену папку
    (E.admin_dir: %ProgramData%\\OptimaX\\logs), а не в %APPDATA%, куди пише будь-яка програма користувача."""
    import smart_ui as SU
    seen = []
    old = E.admin_dir
    E.admin_dir = lambda sub, users_read=True: seen.append(sub) or os.path.join("C:\\ProgramData\\OptimaX", sub)
    try:
        assert SU.log_path().startswith("C:\\ProgramData\\OptimaX") and seen == ["logs"]
        E.admin_dir = lambda sub, users_read=True: (_ for _ in ()).throw(PermissionError("icacls"))
        assert SU.log_path() == ""  # папку не підготовано — журнал лише у вікні, сесія не падає
        SU._log_to_file("x")
    finally:
        E.admin_dir = old


def test_laptop_dgpu_detection():
    import gpuselect as GS
    lap = {"laptop": True, "gpus": [("AMD Radeon(TM) Graphics", 0.5, ""), ("NVIDIA GeForce RTX 2050", 4.0, "")]}
    assert GS.laptop_dgpu(lap) == "NVIDIA GeForce RTX 2050"
    intel = {"laptop": True, "gpus": [("Intel(R) Iris(R) Xe Graphics", 0.1, ""), ("NVIDIA GeForce RTX 4060 Laptop GPU",
                                                                                    8.0, "")]}
    assert GS.laptop_dgpu(intel) == "NVIDIA GeForce RTX 4060 Laptop GPU"
    assert GS.laptop_dgpu(dict(lap, laptop=False)) == ""  # настільний ПК (і майнінгова карта) — не чіпаємо
    assert GS.laptop_dgpu({"laptop": True, "gpus": [("Intel(R) UHD Graphics", 0.1, "")]}) == ""
    assert GS.laptop_dgpu({"laptop": True, "gpus": [("NVIDIA GeForce RTX 4070 Laptop GPU", 8.0, "")]}) == ""
    basic = {"laptop": True, "gpus": [("Intel(R) UHD Graphics", 0.1, ""), ("Microsoft Basic Display Adapter", 0, "")]}
    assert GS.laptop_dgpu(basic) == ""  # дискретна без драйвера — нічого не виставляємо


def test_auto_pref_only_once_and_only_when_needed():
    """Ноутбук із двома картами: OptimaX сама виставляє собі «Високу продуктивність» — раз для цього exe, не поверх
    уже виставленої й не вдруге, якщо користувач її відкотив."""
    import gpuselect as GS
    lap = {"laptop": True, "gpus": [("AMD Radeon(TM) Graphics", 0.5, ""), ("NVIDIA GeForce RTX 2050", 4.0, "")]}
    exe = r"C:\Program Files\OptimaX\OptimaX.exe"
    old = (E.IS_WIN, E.DRY_RUN, GS.exe_path, GS.winpref, E.JOURNAL.has)
    pref = {"v": 0}
    E.IS_WIN, E.DRY_RUN = True, False
    GS.exe_path, GS.winpref = (lambda: exe), (lambda exe=None: pref["v"])
    E.JOURNAL.has = lambda tid: False
    try:
        assert GS.auto_pref(lap) == "NVIDIA GeForce RTX 2050"
        assert GS.auto_pref(lap, done=exe.upper()) == ""  # уже виставляли для цього exe (а потім відкотили)
        assert GS.auto_pref(lap, done=r"D:\old\OptimaX.exe") == "NVIDIA GeForce RTX 2050"  # портативну перенесли
        pref["v"] = 2
        assert GS.auto_pref(lap) == ""  # Windows уже дає дискретну
        pref["v"] = 0
        E.JOURNAL.has = lambda tid: tid == GS.PREF_ID
        assert GS.auto_pref(lap) == ""  # уже в журналі
        E.JOURNAL.has = lambda tid: False
        E.DRY_RUN = True
        assert GS.auto_pref(lap) == ""  # режим перегляду нічого не змінює
    finally:
        E.IS_WIN, E.DRY_RUN, GS.exe_path, GS.winpref, E.JOURNAL.has = old


def test_gpu_probe_keeps_dxgi_when_vulkan_crashes(tmp_path=None):
    """Аудит 7.5.3: процес перевірки відеокарт падав у Vulkan (код поза Python) — і губився перелік DXGI, а з ним
    вибір карти для GPU-тесту на ноутбуці. Тепер DXGI записано до Vulkan, і програма бере те, що процес устиг."""
    import subprocess
    import sys
    import tempfile
    import gpuinfo as GI
    out = os.path.join(tempfile.mkdtemp(), "probe.json")
    code = ("import os, optimax_path, gpuinfo as GI\n"
            "GI._dxgi_adapters = lambda: [dict(name='NVIDIA GeForce RTX 2050', ven=0x10DE)]\n"
            "GI._vulkan_devices = lambda: os._exit(3)\n"  # падіння в драйвері / шарі: процес просто зникає
            f"GI.probe_child([{'--out=' + out!r}])\n")  # repr: шлях Windows з «\\t» не стане табуляцією
    p = subprocess.run([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    assert p.returncode == 3
    res = GI.read_probe(out, ["exit 3"])
    assert [a["name"] for a in res["dxgi"]] == ["NVIDIA GeForce RTX 2050"]
    assert "exit 3" in res["errors"] and "stopped at vulkan" in res["errors"]
    assert GI.read_probe(out + ".missing", ["timeout"])["dxgi"] == []  # процес не встиг нічого — чесна помилка


def test_failed_gpu_probe_is_not_served_from_cache():
    import time
    import features as F
    import gpuinfo as GI
    old = F.CFG["gpu_probe"]
    try:
        F.CFG["gpu_probe"] = {"ts": int(time.time()), "dxgi": [], "vulkan": [], "errors": ["timeout"]}
        assert GI.probe()["errors"] == []  # поза Windows — демо-перелік, тобто справді перевірили знову
        F.CFG["gpu_probe"] = {"ts": int(time.time()), "dxgi": [{"name": "x"}], "vulkan": [], "errors": []}
        assert GI.probe()["dxgi"] == [{"name": "x"}]  # вдалу — з кешу
    finally:
        F.CFG["gpu_probe"] = old


def test_overlay_presentmon_dies_with_optimax():
    """Аудит 7.5.3: PresentMon FPS-оверлея — у тому ж об'єкті завдання, що й інші дочірні процеси (E.bind_child)."""
    import subprocess
    import overlay as OV
    bound, old = [], (E.IS_WIN, E.bind_child, subprocess.Popen)

    class FakeProc:
        def __init__(self, *a, **k):
            import io
            self.stdout, self.stderr = io.BytesIO(), io.BytesIO()
    E.IS_WIN, E.bind_child, subprocess.Popen = False, bound.append, FakeProc
    try:
        s = OV.Stream("PresentMon.exe", 1234, "game.exe")
        assert bound == [s.proc]
    finally:
        E.IS_WIN, E.bind_child, subprocess.Popen = old


def test_apu_graphics_is_not_an_amd_card_for_ulps():
    """Аудит 7.5.3: вбудована Radeon Ryzen-APU з UMA 2 ГБ рахувалась «відеокартою AMD» — і їй вимикався ULPS
    (дискретна функція; на ноутбуці лише садить батарею). Тепер — лише дискретна Radeon; на ноутбуці — з попередженням."""
    import copy
    import hardware as H
    old = copy.deepcopy(H.DEMO_HW["x3d"])
    try:
        H.DEMO_HW["x3d"]["gpus"] = [("AMD Radeon(TM) Graphics", 2.0, "2025-01-20")]
        assert not H._from_demo("x3d")["amd_gpu"]
        H.DEMO_HW["x3d"]["gpus"] = [("AMD Radeon RX 6400", 4.0, "2025-01-20"), ("AMD Radeon(TM) Graphics", 2.0, "")]
        assert H._from_demo("x3d")["amd_gpu"]
    finally:
        H.DEMO_HW["x3d"] = old
    assert E._integrated_gpu("AMD Radeon(TM) Graphics") and not E._integrated_gpu("AMD Radeon RX 6400")
    assert "laptop" in E.BY_ID["amd_ulps"].warn_on


def test_missing_own_exe_is_named_in_the_error():
    """Звіт 7.5.0 (RTX 3060 Laptop): GPU-тест падав з голим «[WinError 2] … cannot find the file specified» — exe
    OptimaX зник з місця запуску. Тепер помилка каже, який файл і що робити."""
    import sys
    import gpubench as GB
    old = (getattr(sys, "frozen", None), sys.executable)
    sys.frozen, sys.executable = True, os.path.join(os.sep, "nowhere", "OptimaX-7.5.0-portable.exe")
    try:
        GB.self_command()
    except FileNotFoundError as e:
        assert "OptimaX-7.5.0-portable.exe" in str(e)
    else:
        raise AssertionError("must fail with the path")
    finally:
        if old[0] is None:
            del sys.frozen
        else:
            sys.frozen = old[0]
        sys.executable = old[1]


# ───────── 7.5.3: слабкий процесор (≤4 потоки) — OptimaX не смикає кадри у грі ─────────
WEAK = r"""
import json, sys
sys.argv = ["x", "--dry-run", "--lang=uk"]
import engine as E
E.IS_WIN = False
import features as F
F.CFG["booster"] = dict(F.CFG["booster"], services=True, kill=True, purge=True, timer=True, dnd=False, power=True)
F.service_running = lambda s: s in ("SysMain", "WSearch")
cmds = []
E.run = lambda cmd, *a, **k: (cmds.append(cmd), (0, ""))[1]
logs = []
F.BOOSTER.start(logs.append, game=None, auto=True)
R = {"weak": F.weak_cpu(), "stops": [c for c in cmds if "net stop" in str(c)],
     "deferred": "deferred" in F.CFG["booster_state"], "said": any(E.tr("g.weak_skip") in x for x in logs)}
F.BOOSTER.stop(logs.append)
cmds.clear()
F.BOOSTER.start(logs.append)  # вручну — як і раніше
R["manual"] = [c for c in cmds if "net stop" in str(c)]
F.BOOSTER.stop(logs.append)
print("RESULT " + json.dumps(R))
"""


def test_weak_cpu_threshold():
    import features as F
    assert F.weak_cpu(4) and F.weak_cpu(2) and not F.weak_cpu(6) and not F.weak_cpu(0)


def test_weak_cpu_auto_game_mode_never_touches_services_mid_game():
    import json
    import subprocess
    from _util import env_for, tail
    p = subprocess.run([sys.executable, "-c", WEAK], cwd=ROOT, env=env_for("old"), capture_output=True, timeout=60)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, tail(out)
    r = json.loads(line[7:])
    assert r["weak"] and not r["stops"] and not r["deferred"] and r["said"]
    assert len(r["manual"]) == 2, "вручну увімкнений режим гри зупиняє служби, як і раніше"


def test_smart_fps_cap():
    import nvdrs as NV
    assert NV.smart_cap(85, 119) == 100  # CS2 на i5-3570K
    assert NV.smart_cap(100, 100) == 95, "ліміт нижче середнього — інакше він не діє"
    assert NV.smart_cap(0, 120) == 0 and NV.smart_cap(90, 0) == 0 and NV.smart_cap(130, 120) == 0
    assert NV.smart_cap(20, 25) == 0, "менше 30 FPS — не ліміт"
    assert NV.smart_cap("x", None) == 0
    assert NV.valid_value("fps", NV.smart_cap(141, 212))
    rows = [dict(avg=119, low1=85), dict(avg=60, low1=10), dict(avg=121, low1=86), dict(avg=118, low1=84),
            dict(avg=0, low1=0)]
    sm = NV.smart_from_history(rows)
    assert sm == dict(cap=95, low1=84, avg=118, runs=3), sm  # невдалий замір (10) медіана відкидає
    assert NV.smart_from_history([]) == {} and NV.smart_from_history(None) == {}


def test_weak_cpu_background_guards_in_source():
    from _util import src_path
    with open(src_path("optimizer.py"), encoding="utf-8") as f:
        s = f.read()
    assert 'F.CFG["pm_auto"] and not F.weak_cpu()' in s
    assert "F.weak_cpu() and LB.fps_history([fg])" in s


# ───────── 7.5.3: «Прогрів гри» для HDD ─────────
def _fake_cs2(tmp):
    root = os.path.join(tmp, "Counter-Strike Global Offensive", "game", "csgo")
    os.makedirs(os.path.join(root, "maps"))
    for name, size in (("de_mirage.vpk", 3), ("de_mirage_vanity.vpk", 1), ("de_dust2.vpk", 2), ("readme.txt", 1)):
        with open(os.path.join(root, "maps", name), "wb") as f:
            f.write(b"x" * size * 2**20)
    with open(os.path.join(root, "pak01_dir.vpk"), "wb") as f:
        f.write(b"y" * 2**20)
    os.symlink(os.path.join(root, "pak01_dir.vpk"), os.path.join(root, "maps", "de_evil.vpk"))
    return os.path.dirname(os.path.dirname(root)), root


def test_warmup_reads_only_map_files_inside_the_game(tmp_path, monkeypatch):
    import engine as E
    import hardware as H
    import warmup as WU
    monkeypatch.setattr(E, "IS_WIN", True)
    game, root = _fake_cs2(str(tmp_path))
    assert WU.cs2_root(game) == root and WU.cs2_root(str(tmp_path)) == ""
    ms = {m["name"]: m for m in WU.maps(root)}
    assert set(ms) == {"de_mirage", "de_dust2"}, "підфайл — частина карти; не .vpk і посилання — не карти"
    assert ms["de_mirage"]["mb"] == 4 and len(ms["de_mirage"]["files"]) == 2
    monkeypatch.setattr(H, "memory_lists", lambda: dict(free_mb=2048 + 5, standby_mb=0, total_mb=16384))
    logs = []
    r = WU.warm(root, ["de_mirage", "de_dust2", "nope"], logs.append)
    assert r["maps"] == ["de_mirage"] and r["skipped"] == ["de_dust2"], r  # бюджет 5 МБ
    assert r["mb"] == 5, "карта (4 МБ) і покажчик pak01_dir (1 МБ)"


def test_warmup_budget_and_hdd():
    import warmup as WU
    assert WU.budget_mb(dict(free_mb=4000, standby_mb=6000, total_mb=16384)) == 7952  # 10000 − 2048 запасу
    assert WU.budget_mb(dict(free_mb=9000, standby_mb=0, total_mb=8192)) == 4096
    assert WU.budget_mb(dict(free_mb=1000, standby_mb=500, total_mb=8192)) == 0
    hw = dict(disks=[dict(media="SSD", letters=["C"]), dict(media="HDD", letters=["D", "E"])])
    assert WU.on_hdd("D:\\Steam\\cs2", hw) and not WU.on_hdd("C:\\Games", hw) and not WU.on_hdd("", hw)


def test_hdd_no_sleep_is_a_journaled_power_tweak():
    import engine as E
    t = E.BY_ID["hdd_no_sleep"]
    assert t.ops == [("pw", "SUB_DISK", "DISKIDLE", 0, "ac")] and not t.p


def test_render_check_not_repeated_on_weak_cpu_after_a_good_result(monkeypatch):
    import time as _t
    import features as F
    import mining as MG
    g = dict(name="CS2", dir="D:\\Steam\\cs2", exes=[])
    now = _t.time()
    monkeypatch.setattr(MG, "current_mode", lambda _g: "auto")
    for checks, want in (([], False),
                         ([dict(ts=now - 3600, mode="auto", verdict="mining")], True),
                         ([dict(ts=now - 8 * 86400, mode="auto", verdict="mining")], False),
                         ([dict(ts=now - 60, mode="auto", verdict="igpu")], False),
                         ([dict(ts=now - 60, mode="native", verdict="mining")], False),
                         ([dict(ts="x", mode="auto", verdict="mining")], False)):
        monkeypatch.setattr(MG, "profile", lambda _g, c=checks: dict(checks=c))
        assert MG.recently_checked(g, now) is want, checks
    from _util import src_path
    with open(src_path("optimizer.py"), encoding="utf-8") as f:
        s = f.read()
    assert "and not self.game_running()" in s and "MG.recently_checked(g)" in s
    assert F.weak_cpu(4)


def test_quiet_mode_during_games_on_weak_cpu_in_source():
    from _util import src_path
    with open(src_path("optimizer.py"), encoding="utf-8") as f:
        s = f.read()
    assert 'quiet = F.weak_cpu() and self.game_running()' in s
    assert "G.due() and not self.game_running()" in s and "(auto and self.game_running())" in s
    assert 'if c.get("enabled") and not quiet:' in s
    assert 'F.CFG["booster"].get("balance_always")) and not quiet:' in s
