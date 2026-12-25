"""Лише для гілки defender-check: технічна команда --ci-apply=<журнал> --ci-mode=<режим> у пробній збірці."""
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
mark = '    if "--maintenance" in sys.argv:\n        sys.exit(maintenance_main())\n'
assert s.count(mark) == 1
s = s.replace(mark, '''    for _a in sys.argv:
        if _a.startswith("--ci-apply="):
            sys.exit(ci_apply(_a.split("=", 1)[1]))
''' + mark)
s = s.replace("def maintenance_main() -> int:", '''def ci_apply(out: str) -> int:
    import time as _t
    mode = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--ci-mode=")), "all")
    def log(*a):
        with open(out, "a", encoding="utf-8") as f:
            f.write(_t.strftime("%H:%M:%S ") + " ".join(map(str, a)) + "\\n")
    skip = {"nic_power", "wifi_gaming", "ethernet_latency", "remove_onedrive", "compact_os", "defender_limit"}
    plan = F.build_plan({"device": "gaming", "usage": "games", "goal": "fps", "av": "defender", "ms": []}, {})
    order = [t.id for t in E.TWEAKS if t.id in plan and t.id not in skip]
    drop = {"nojunk": {"clean_junk"}, "nosvc": {"disable_services"},
            "notask": {"disable_telemetry_tasks", "disable_spy_tasks"}, "noboth": {"clean_junk", "disable_services"}}.get(mode, set())
    if drop:
        order, mode = [i for i in order if i not in drop], "all"
    log("STAGE mode", mode, len(order), "without", sorted(drop))
    def exps():
        return [p for p, n in E.processes() if (n or "").lower() == "explorer.exe"]
    log("STAGE explorer pids", exps())
    def rm(l=None):
        import shellrestart as SR
        a = exps()
        with SR.Paused(a) as x:
            pass
        _t.sleep(3)
        log("STAGE rm ok", x.ok, "back", x.back, "err", x.err, a, "->", exps())
    _t.sleep(20)
    if mode == "idle":
        _t.sleep(240)
    elif mode == "all":
        r = E.apply_tweaks([E.BY_ID[i] for i in order], lambda *a: None, None)
        log("STAGE all applied ok", r.get("ok"), "fail", r.get("fail"))
        _t.sleep(90)
    elif mode in ("one", "rev"):
        for i in (order if mode == "one" else order[::-1]):
            log("STAGE", i)
            E.apply_tweaks([E.BY_ID[i]], lambda *a: None, None)
            _t.sleep(9)
        _t.sleep(60)
    elif mode in ("undo", "undonotask", "undonosvc", "undoone"):
        out_ = {"undonotask": {"disable_telemetry_tasks", "disable_spy_tasks"}, "undonosvc": {"disable_services"}}.get(mode, set())
        r = E.apply_tweaks([E.BY_ID[i] for i in order if i not in out_], lambda *a: None, None)
        log("STAGE plan ok", r.get("ok"), "fail", r.get("fail"))
        _t.sleep(60)
        if mode == "undoone":
            for i in E.JOURNAL.newest_first():
                log("STAGE undo", i)
                E.undo_ids([i], lambda *a: None, None)
                _t.sleep(7)
        else:
            E.undo_ids(E.JOURNAL.newest_first(), lambda *a: log("undo", *a), None)
        log("STAGE undo all left", len(E.JOURNAL.newest_first()))
        _t.sleep(80)
    elif mode == "sundo":
        import soundengine as SE
        SE._put_engine()
        E.apply_tweaks([SE.tweak()], lambda *a: None, None)
        log("STAGE sound on")
        _t.sleep(40)
        E.undo_ids(E.JOURNAL.newest_first(), lambda *a: None, None)
        log("STAGE undo all left", len(E.JOURNAL.newest_first()))
        _t.sleep(80)
    elif mode == "full":
        import soundengine as SE
        r = E.apply_tweaks([E.BY_ID[i] for i in order], lambda *a: None, None)
        log("STAGE plan ok", r.get("ok"), "fail", r.get("fail"))
        _t.sleep(60)
        SE._put_engine()
        r = E.apply_tweaks([SE.tweak()], lambda *a: None, None)
        log("STAGE sound ok", r.get("ok"))
        _t.sleep(60)
        r = E.undo_ids(E.JOURNAL.newest_first(), lambda *a: None, None)
        log("STAGE undo all", {k: r.get(k) for k in ("ok", "fail", "partial")}, "left", len(E.JOURNAL.newest_first()))
        _t.sleep(60)
        log("STAGE restart explorer on request", exps())
        E.restart_explorer(log)
        log("STAGE explorer", exps())
        _t.sleep(60)
    elif mode == "sound":
        import soundengine as SE
        SE._put_engine()
        r = E.apply_tweaks([SE.tweak()], log, None)
        log("STAGE sound applied ok", r.get("ok"), "fail", r.get("fail"))
        _t.sleep(90)
    log("STAGE end")
    return 0


def maintenance_main() -> int:''')
open(p, "w", encoding="utf-8").write(s)
