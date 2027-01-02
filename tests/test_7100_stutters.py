"""7.10: «Чому були фризи» (stutters.py) і затримка «клік → екран» (fpstest.py)."""
import json
import os

import features as F
import fpstest as FT
import gamereport as GR
import stutters as ST
from test_780_frames import write_csv

OK = dict(util=40, ram_total=16.0, ram_used=8.0, pages_in=0, disk=5.0, disk_ms=1.0, disk_q=0, vram_used=3000,
          vram_total=8000, gpu_throttle=[], passive=None)


def play(seconds, hits, samples=None, skip=()):
    """Гра 100 FPS: hits {секунда: мс довгого кадру}, samples {секунда: зміни датчиків}. Час — від 1000."""
    log, t, frames, hits = ST.Log("Game.exe", 1000.0), 1000.0, [], dict(hits)
    for sec in range(1, seconds + 1):
        while t < 1000 + sec:
            ms = hits.pop(int(t - 1000), 10.0)
            t += ms / 1000
            frames.append((t, ms))
        frames = [x for x in frames if t - x[0] < 10]
        if sec not in skip:
            log.tick(frames, dict(OK, **(samples or {}).get(sec, {})), 1000.0 + sec)
    return log


def test_every_stutter_gets_its_own_cause_once():
    log = play(140, {50: 120, 60: 90, 70: 200, 80: 80, 90: 80, 100: 80, 5: 100},
               {51: dict(disk_ms=900, disk_q=9), 61: dict(vram_used=7990), 71: dict(ram_used=15.9, pages_in=9000),
                81: dict(gpu_throttle=["thermal"]), 91: dict(util=100)})
    assert [(round(e[0] - 1000), e[1], e[2]) for e in log.events] == [
        (5, 100, "shader"), (50, 120, "disk"), (60, 90, "vram"), (70, 200, "ram"), (80, 80, "heat"), (90, 80, "cpu"),
        (100, 80, "unknown")]
    s = log.summary()
    assert sum(s["causes"].values()) == 7 and len(s["top"]) == 5 and ST.valid(json.loads(json.dumps(s)))


def test_steady_game_and_alt_tab_have_no_stutters():
    assert play(90, {}).events == []
    log = play(90, {42: 300}, skip=range(30, 42))  # повернулися в гру на 42-й секунді: фриз від самого перемикання
    assert log.events == [] and 70 < log.seconds < 80


def test_report_joins_and_survives_garbage():
    old = F.CFG["stutters"]
    try:
        F.CFG["stutters"] = []
        play(30, {20: 99}).save()
        assert F.CFG["stutters"] == [], "коротше хвилини — не гра"
        play(100, {50: 99}).save()
        play(100, {60: 150}, {61: dict(disk_ms=900, disk_q=9)}).save()
        F.CFG["stutters"] += [5, {}, {"game": "game.exe", "start": 1000, "end": 1100, "causes": {"<b>": 1}, "top": []}]
        r = ST.of_game({"game.exe"}, 1000, 1100)
        assert r["causes"] == {"unknown": 1, "disk": 1} and [e[1] for e in r["top"]] == [99, 150]
        assert ST.of_game({"other.exe"}, 1000, 1100) is None and ST.of_game({"game.exe"}, 9000, 9100) is None
        rep = GR.build("Game", {"Game.exe"}, 1000, 1100)
        assert rep["stutters"] == r and GR.valid(json.loads(json.dumps(rep)))
        assert GR.valid({k: v for k, v in rep.items() if k != "stutters"}), "звіти 7.9 без фризів відкриваються"
        for bad in (5, [], {"causes": {"disk": "x"}, "top": []}, {"causes": {}, "top": [[1, 2, "zz"]]}):
            assert not GR.valid(dict(rep, stutters=bad))
    finally:
        F.CFG["stutters"] = old


def test_every_cause_has_words():
    import i18n
    for c in ST.CAUSES:
        assert f"stut.c.{c}" in i18n.STR and f"stut.do.{c}" in i18n.STR


def _csv(ms, clicks):
    rows = ["Application,ProcessID,SwapChainAddress,FrameTime,MsClickToPhotonLatency"]
    rows += [f"g.exe,1,0x1,10.0,{ms if i < clicks else 'NA'}" for i in range(600)]
    return write_csv(rows)


def test_click_to_screen():
    def run(ms, clicks=40):
        st = FT.stats(FT.parse_csv(_csv(ms, clicks)))
        return dict(st, ts=1)
    assert run(31.5)["click_ms"] == 31.5
    assert "click_ms" not in run(31.5, FT.CLICK_MIN - 1), "мало кліків — числа немає"
    b, a = FT.summarize_runs([run(x) for x in (30, 31, 32)]), FT.summarize_runs([run(x) for x in (24, 25, 26)])
    c = FT.compare_runs(b, a)
    assert c["d_click"] == -6 and c["click_sig"]
    assert not FT.compare_runs(b, FT.summarize_runs([run(x) for x in (29, 30, 32)]))["click_sig"]
    assert "d_click" not in FT.compare_runs(b, dict(a, click_ms=None))
    path = write_csv(["Application,ProcessID,SwapChainAddress,FrameTime"] + ["g.exe,1,0x1,10.0"] * 100)
    assert "click_ms" not in FT.stats(FT.parse_csv(path)) and os.path.exists(path)


def test_report_card_and_game_hooks():
    from _util import run_script, tail
    rc, out, r = run_script("stutters_ui.py", timeout=300)
    assert rc == 0 and r, tail(out)
    assert not r["errors"], r["errors"]
    assert r["report"] and r["playing"] == [True, ""] and r["after"] == [False, ""]
    assert r.get("no_pm", r["log"]) and r["saved"] == [True, "some.exe"]
