"""7.8 «Кадри»: чесні фризи (ковзна медіана, серія = один фриз, рівний перехід на інший FPS — не фриз) і генерація
кадрів (DLSS FG / FSR FG / AFMF / XeSS-FG): FPS на екрані, FPS самої гри, несумісні заміри «до/після»."""
import os
import random
import sys
import tempfile
import time

from _util import ROOT

sys.path.insert(0, ROOT)
import fpstest as FT  # noqa: E402
import gpudiag as GD  # noqa: E402
import overlay as OV  # noqa: E402


def level(ms, seconds, jitter=0.04, seed=1):
    rnd = random.Random(seed)
    n = int(seconds * 1000 / ms)
    return [ms * rnd.uniform(1 - jitter, 1 + jitter) for _ in range(n)]


def write_csv(lines):
    d = tempfile.mkdtemp(prefix="ox780_")
    path = os.path.join(d, "c.csv")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path


# ── фризи ──
def test_300fps_with_8ms_frames_is_not_stutter():
    ft = level(1000 / 300, 20)
    for i in range(100, len(ft), 400):
        ft[i] = 8.0  # раніше: > 2.5 × 3.3 мс — «фриз»
    assert FT.stutter_index(ft) == []
    assert FT.stats(ft)["stutters"] == 0


def test_one_long_frame_at_60fps():
    ft = level(1000 / 60, 20)
    ft[600] = 120.0
    assert FT.stutter_index(ft) == [600]
    assert FT.stats(ft)["stutters"] == 1


def test_series_of_long_frames_is_one_stutter():
    ft = level(1000 / 60, 10)
    ft[300:305] = [100.0] * 5
    assert len(FT.stutter_index(ft)) == 1


def test_fps_transition_is_not_stutter():
    for low in (60, 30):  # 144→60: кадри не «довгі» взагалі; 144→30: довгі, але рівні понад 0.5 с — новий рівень
        ft = level(1000 / 144, 5) + level(1000 / low, 2, seed=2) + level(1000 / 144, 5, seed=3)
        assert FT.stutter_index(ft) == [], low


def test_long_frame_inside_new_level_counts():
    lo = level(1000 / 30, 3, seed=2)
    lo[45] = 150.0  # посеред 30 FPS — справжній фриз
    ft = level(1000 / 144, 5) + lo + level(1000 / 144, 5, seed=3)
    assert len(FT.stutter_index(ft)) == 1


def test_low_fps_window_is_stable():
    ft = level(1000 / 20, 30, jitter=0.15)  # 20 FPS: секунда — лише 20 кадрів; вікно — не менше 30
    assert FT.stutter_index(ft) == []
    ft[300] = 200.0
    assert len(FT.stutter_index(ft)) == 1


def test_pauses_are_not_stutters():
    ft = level(10.0, 10) + [60_000.0] + level(10.0, 10, seed=4)
    assert FT.stutter_index(ft) == []


def test_spike_times_use_the_same_rule():
    ft = level(1000 / 300, 10)
    ft[1000] = 8.0
    ft[2000] = 60.0
    sp = GD.spike_times(ft)
    assert len(sp) == 1 and 6.5 < sp[0] < 7.0, sp


def test_stutter_index_is_fast():
    rnd = random.Random(5)
    ft = [2.0 * rnd.uniform(0.8, 1.3) * (6 if rnd.random() < 0.002 else 1) for _ in range(60 * 500)]
    t = time.perf_counter()
    FT.stutter_index(ft)
    assert time.perf_counter() - t < 2.0


# ── генерація кадрів ──
def fg_csv(seconds=10, with_type=True, sim=False):
    """Кожен кадр гри (75 FPS) + один згенерований: Present — пачкою (13 мс і 0.3 мс), на екрані — рівно 6.67 мс."""
    head = "Application,ProcessID,SwapChainAddress,PresentMode,MsBetweenPresents,MsBetweenDisplayChange"
    head += ",FrameType" if with_type else ""
    head += ",MsBetweenSimulationStart" if sim else ""
    rows = [head]
    for i in range(int(seconds * 75)):
        for gen in (False, True):
            r = f"game.exe,10,0x1,Hardware: Independent Flip,{0.33 if gen else 13.0},6.667"
            if with_type:
                r += ",AMD_AFMF" if gen else ",Application"
            if sim:
                r += ",NA" if gen else ",13.33"
            rows.append(r)
    return write_csv(rows)


def test_fg_record_by_frametype():
    ft = FT.parse_csv(fg_csv())
    st = FT.stats(ft)
    assert ft.fg is True and st["fg"] is True
    assert 148 <= st["avg"] <= 152 and 73 <= st["game_avg"] <= 77 and 1.9 <= st["fg_ratio"] <= 2.1, st
    assert st["stutters"] == 0 and st["low1"] > 140


def test_fg_record_by_simulation_start_dlss():
    ft = FT.parse_csv(fg_csv(with_type=False, sim=True))
    st = FT.stats(ft)
    assert st["fg"] is True and 73 <= st["game_avg"] <= 77 and st["stutters"] == 0, st


def test_fg_kind_from_first_row():
    assert FT.frame_kind("AMD_AFMF", None, False) == "gen"
    assert FT.frame_kind("Intel_XEFG", None, False) == "gen"
    assert FT.frame_kind("Application", None, False) == "app"
    assert FT.frame_kind("NotSet", None, False) is None
    assert FT.frame_kind(None, None, False) is None
    assert FT.frame_kind(None, "NA", True) == "gen" and FT.frame_kind(None, "12.5", True) == "app"
    assert FT.frame_kind("Application", "NA", False) == "app"  # маркерів Reflex немає зовсім — не генерація
    # потік оверлея: перший же кадр гри з маркером — і наступний без маркера вже згенерований
    rows = OV.CsvRows()
    rows.feed_frame("Application,ProcessID,SwapChainAddress,MsBetweenPresents,MsBetweenDisplayChange,"
                    "MsBetweenSimulationStart")
    a = rows.feed_frame("g.exe,1,0x1,13.0,6.6,13.3")
    b = rows.feed_frame("g.exe,1,0x1,NA,6.7,NA")
    assert a[0] == 13.0 and a[7] == "13.3" and b[0] is None and b[5] == 6.7
    assert rows.feed("g.exe,1,0x1,NA,6.7,NA") is None  # старий інтерфейс — лише рядки з часом між Present


def test_no_fg_record():
    rows = ["Application,ProcessID,SwapChainAddress,MsBetweenPresents,MsBetweenDisplayChange,FrameType"]
    rows += [f"game.exe,10,0x1,{1000 / 144:.3f},{1000 / 144:.3f},Application" for _ in range(1440)]
    st = FT.stats(FT.parse_csv(write_csv(rows)))
    assert st["fg"] is False and "game_avg" not in st and round(st["avg"]) == 144


def test_old_csv_without_new_columns():
    vals = level(1000 / 144, 10)
    path = write_csv(["Application,ProcessID,SwapChainAddress,MsBetweenPresents"] +
                     [f"game.exe,10,0x1,{v}" for v in vals])
    ft = FT.parse_csv(path)
    st = FT.stats(ft)
    assert ft.fg is None and st["fg"] is None and "game_avg" not in st
    assert st["avg"] == FT.stats(vals)["avg"] and len(ft) == len(vals)
    by_app = FT.parse_csv_by_app(path)
    assert list(by_app) == ["game.exe"] and FT.stats(by_app["game.exe"])["avg"] == st["avg"]


def test_compare_fg_vs_no_fg_is_incompatible():
    fg = FT.summarize_runs([dict(FT.stats(FT.parse_csv(fg_csv())), ts=1)])
    plain = FT.summarize_runs([dict(FT.stats(level(1000 / 80, 10)), fg=False, ts=2)])
    c = FT.compare_runs(plain, fg)
    assert c["incompatible"] is True and c["verdict"] == "mismatch" and c["metrics"] == {}
    assert FT.compare_runs(fg, fg)["verdict"] in ("better", "same", "worse")
    unknown = FT.summarize_runs([dict(FT.stats(level(1000 / 80, 10)), ts=3)])  # старий PresentMon — не знаємо
    assert not FT.compare_runs(unknown, fg).get("incompatible")
    mixed = FT.summarize_runs([dict(FT.stats(level(1000 / 80, 10)), fg=False, ts=4),
                               dict(FT.stats(FT.parse_csv(fg_csv())), ts=5)])
    assert mixed.get("fg_mixed") and FT.compare_runs(mixed, mixed)["incompatible"]


# ── оверлей ──
def test_overlay_shows_game_fps_with_fg():
    now = 100.0
    frames, t = [], now - 5
    for i in range(750):
        gen = i % 2 == 1
        t += 0.00667
        frames.append((t, 0.33 if gen else 13.0, 6.667, "gen" if gen else "app"))
    st = OV.window_stats(frames, t)
    assert st["fg"] is True and 148 <= st["fps"] <= 152 and 73 <= st["game_fps"] <= 77, st
    line = OV.overlay_lines("minimal", st, {}, {})[0][0]
    assert "FG" in line and "150" in line and "75" in line, line
    plain = [(now - 5 + i * 0.01, 10.0) for i in range(500)]
    st2 = OV.window_stats(plain, now)
    assert not st2.get("fg") and "FG" not in OV.overlay_lines("minimal", st2, {}, {})[0][0]


def test_overlay_session_report_spikes():
    frames, t = [], 0.0
    for i in range(3000):
        ms = 120.0 if i == 1500 else 10.0
        t += ms / 1000
        frames.append((t, ms, ms, "app"))
    ft = OV._frames(frames, FT)
    idx = FT.stutter_index(ft)
    assert idx == [1500]


def test_csv_with_bom_keeps_first_column():
    """Аудит 7.8: CSV, пересохранений з BOM, — стовпець «Application» (перший) лишається впізнаваним."""
    head = "Application,ProcessID,SwapChainAddress,MsBetweenPresents\n"
    p = os.path.join(tempfile.mkdtemp(prefix="oxfr_"), "bom.csv")
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        f.write(head + "game.exe,1,0x1,16.6\n" * 60)
    assert len(FT.parse_csv(p)) == 60
    got = FT.parse_csv_by_app(p)
    assert list(got) == ["game.exe"] and len(got["game.exe"]) == 60
