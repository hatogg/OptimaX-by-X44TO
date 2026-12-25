"""Лише для гілки defender-check: технічна команда --ci-apply=<файл журналу> у пробній збірці (у програму не потрапляє)."""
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
    import soundengine as SE
    def log(*a):
        with open(out, "a", encoding="utf-8") as f:
            f.write(_t.strftime("%H:%M:%S ") + " ".join(map(str, a)) + "\\n")
    skip = {"nic_power", "wifi_gaming", "ethernet_latency", "remove_onedrive", "compact_os", "defender_limit"}
    plan = F.build_plan({"device": "gaming", "usage": "games", "goal": "fps", "av": "defender", "ms": []}, {})
    has_def = "defender_limit" in plan
    log("STAGE plan", len(plan), "defender_limit in plan:", has_def)
    _t.sleep(20)
    r = E.apply_tweaks([E.BY_ID[i] for i in plan if i not in skip], lambda *a: None, None)
    log("STAGE plan applied ok", r.get("ok"), "fail", r.get("fail"))
    _t.sleep(80)
    if has_def:
        log("STAGE defender_limit")
        r = E.apply_tweaks([E.BY_ID["defender_limit"]], log, None)
        log("STAGE defender_limit applied ok", r.get("ok"), "fail", r.get("fail"))
        _t.sleep(100)
    log("STAGE sound engine")
    try:
        SE._put_engine()
        r = E.apply_tweaks([SE.tweak()], log, None)
        log("STAGE sound engine applied ok", r.get("ok"), "fail", r.get("fail"))
    except Exception as e:
        log("sound failed", repr(e))
    _t.sleep(100)
    log("STAGE end")
    return 0


def maintenance_main() -> int:''')
open(p, "w", encoding="utf-8").write(s)
