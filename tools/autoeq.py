"""Збирає assets/autoeq.json.xz із тек results проєкту AutoEq (MIT): одна корекція на модель навушників.

    git clone --depth 1 https://github.com/jaakkopasanen/AutoEq
    python tools/autoeq.py AutoEq/results

Беремо лише обчислені фільтри (ParametricEQ.txt), самих вимірювань в OptimaX немає. Модель є в кількох авторів —
залишаємо першого за ORDER (найпослідовніші стенди), його ім'я показуємо поруч."""
import json
import lzma
import os
import re
import sys

ORDER = ("oratory1990", "crinacle", "Rtings", "Innerfidelity", "Headphone.com Legacy", "Super Review")
KIND = {"PK": "PK", "LSC": "LS", "HSC": "HS"}
RE = re.compile(r"Filter \d+: ON (\w+) Fc ([\d.]+) Hz Gain (-?[\d.]+) dB Q ([\d.]+)")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "autoeq.json.xz")


def main(root: str) -> None:
    best = {}
    for d, _dirs, files in os.walk(root):
        for f in files:
            if not f.endswith(" ParametricEQ.txt"):
                continue
            src = os.path.relpath(d, root).split(os.sep)[0]
            name = "".join(c for c in f[:-len(" ParametricEQ.txt")] if c.isprintable()).strip()
            with open(os.path.join(d, f), encoding="utf-8") as fh:
                bands = [[KIND[k], float(a), float(g), float(q)] for k, a, g, q in RE.findall(fh.read())]
            rank = ORDER.index(src) if src in ORDER else len(ORDER)
            key = name.casefold()
            if bands and (key not in best or (rank, d) < best[key][0]):
                best[key] = ((rank, d), [name, src, bands])
    rows = [v[1] for _k, v in sorted(best.items())]
    with lzma.open(OUT, "wt", encoding="utf-8", preset=9) as fh:
        json.dump(rows, fh, ensure_ascii=False, separators=(",", ":"))
    print(len(rows), os.path.getsize(OUT))


if __name__ == "__main__":
    main(sys.argv[1])
