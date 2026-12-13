"""OptimaX 7.8 — рядки інтерфейсу (frames). Кожен ключ: (українська, English)."""

STRINGS = {
    # оверлей: FPS на екрані й FPS самої гри при генерації кадрів
    "v78f.ov_fps_fg": ("{fps} FPS · {game} гра (FG)", "{fps} FPS · {game} game (FG)"),
    "v78f.game_fps": ("FPS гри (FG)", "Game FPS (FG)"),
    "v78f.lib_fg": ("генерація кадрів, гра {game} FPS", "frame generation, game {game} FPS"),
    "v78f.log_fg": ("  Генерація кадрів: сама гра — {game} FPS, на екрані в {x}× більше",
                    "  Frame generation: the game itself runs at {game} FPS, the screen shows {x}× more"),
    # порівняння «до/після» із генерацією кадрів лише в одному замірі
    "v78f.fg_on": ("з генерацією кадрів", "with frame generation"),
    "v78f.fg_off": ("без генерації кадрів", "without frame generation"),
    "v78f.fg_unknown": ("генерацію не визначити", "frame generation unknown"),
    "v78f.fg_mixed": ("прогони змішані: частина з генерацією кадрів", "mixed runs: some with frame generation"),
    "v78f.mismatch": ("Заміри не порівняти: «до» — {b}, «після» — {a}. Генерація кадрів (DLSS FG, FSR FG, AFMF) "
                      "сама змінює FPS на екрані, тож приріст від оптимізації тут не видно. Повторіть обидва заміри "
                      "з однаковим налаштуванням генерації.",
                      "These runs can't be compared: \"before\" — {b}, \"after\" — {a}. Frame generation (DLSS FG, "
                      "FSR FG, AFMF) changes on-screen FPS by itself, so any gain from optimization is hidden. Repeat "
                      "both runs with the same frame generation setting."),
    "v78f.mismatch_short": ("Заміри не порівняти: генерація кадрів була лише в одному з них",
                            "Runs can't be compared: frame generation was on in only one of them"),
    "v78f.mismatch_smart": ("генерацію кадрів (DLSS FG, FSR FG, AFMF) увімкнули чи вимкнули між замірами — "
                            "FPS до і після вже не порівняти. Залиште її як була й почніть знову",
                            "frame generation (DLSS FG, FSR FG, AFMF) was turned on or off between runs — FPS before "
                            "and after can no longer be compared. Keep it as it was and start again"),
}
