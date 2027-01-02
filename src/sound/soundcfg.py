"""
OptimaX 7.9 — «Звук»: що саме робити зі звуком. Чиста логіка без Windows: стан, пресети, крива еквалайзера, текст
конфігурації для Equalizer APO й параметри звукового модуля (native/sound).

Стан — CFG["sound"] (settings.json): дані, які може змінити будь-яка програма. Тож усе проходить через clean(): числа —
в межах, імена — зі сталих списків, шляхів і команд тут немає взагалі.
"""
from __future__ import annotations

import math
import re
import struct

MAGIC, PARAMS = 0x4E53584F, 80
BANDS_MAX = 10
KINDS = ("PK", "LS", "HS", "HP", "LP")  # порядок — як dsp::Kind у модулі
APO = {"PK": "PK", "LS": "LSC", "HS": "HSC", "HP": "HPQ", "LP": "LPQ"}
EARS = ("both", "left", "right")
# 7.9 (аудит 2): \Z, а не $ — той пропускає ще й перенос рядка в кінці, а id стає іменем файлу
GUID_RE = re.compile(r"^\{[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}\}\Z", re.I)
ID_RE = re.compile(r"^[0-9a-f]{12}\Z")
F_MIN, F_MAX, G_MAX = 20.0, 20000.0, 15.0

# Параметри мікрофона: ім'я -> (номер у модулі, найменше, найбільше, типове). Номери — ті самі, що в chain.rs
MIC = {
    "in_gain": (1, -20, 30, 0), "ns": (2, 0, 1, 0), "gate": (3, -100, -10, -100), "agc": (4, 0, 1, 0),
    "agc_target": (5, -34, -10, -20), "deess": (6, 0, 1, 0), "comp": (7, 0, 1, 0), "warmth": (8, 0, 1, 0),
    "lowcut": (9, 0, 300, 0), "out_gain": (10, -20, 20, 0),
}
FX = {"pitch": (11, -12, 12, 0), "robot": (12, 0, 1, 0), "radio": (13, 0, 1, 0), "echo": (14, 0, 1, 0),
      "reverb": (15, 0, 1, 0), "drive": (16, 0, 1, 0)}


def P(f, g, q=1.0, k="PK"):
    return [k, float(f), float(g), float(q)]


# Пресети навушників — свої. Кроки й перезарядка — здебільшого 2–4 кГц, вибухи й двигуни — нижче 150 Гц; еквалайзер
# нічого не додає до звуку гри, лише прибирає те, що заважає почути.
GAMES = {
    "cs2": [P(90, -5, 0.7, "LS"), P(300, -2, 1.0), P(2600, 4, 1.1), P(4200, 2.5, 1.6), P(9000, -2, 0.7, "HS")],
    "valorant": [P(110, -4.5, 0.7, "LS"), P(420, -2, 1.1), P(2200, 3.5, 1.2), P(3800, 3, 1.5),
                 P(10000, -2.5, 0.7, "HS")],
    "tarkov": [P(80, -4, 0.7, "LS"), P(250, -1.5, 1.0), P(1800, 3, 1.0), P(3500, 3.5, 1.4), P(7500, 1.5, 1.2)],
    "pubg": [P(100, -5.5, 0.7, "LS"), P(500, -1.5, 1.0), P(2400, 4, 1.0), P(5000, 2, 1.4)],
    "apex": [P(100, -5, 0.7, "LS"), P(350, -2.5, 0.9), P(1900, 3.5, 1.1), P(3300, 3, 1.4), P(9500, -2, 0.7, "HS")],
    "warzone": [P(95, -6.5, 0.7, "LS"), P(260, -3, 1.0), P(2100, 4, 1.0), P(3900, 3, 1.4), P(9000, -2.5, 0.7, "HS")],
    "fortnite": [P(100, -4, 0.7, "LS"), P(600, -1.5, 1.1), P(2800, 4, 1.1), P(6000, 1.5, 1.4)],
    "rust": [P(85, -4, 0.7, "LS"), P(1500, 2.5, 1.0), P(3000, 3.5, 1.2), P(7000, 1.5, 1.2)],
    "r6": [P(90, -3.5, 0.7, "LS"), P(700, 1.5, 1.0), P(2300, 3.5, 1.1), P(4500, 2.5, 1.5), P(10000, -2, 0.7, "HS")],
    "gta": [P(70, 2, 0.8, "LS"), P(300, -1.5, 1.0), P(3000, 2, 1.0)],
    "game": [P(100, -4, 0.7, "LS"), P(400, -1.5, 1.0), P(2500, 3.5, 1.0), P(4000, 2, 1.4)],
}
MUSIC = {
    "flat": [],
    "bass": [P(80, 5.5, 0.8, "LS"), P(250, -1.5, 1.0), P(8000, 1.5, 0.7, "HS")],
    "vocal": [P(120, -2, 0.7, "LS"), P(1500, 2, 0.9), P(3200, 2.5, 1.0)],
    "air": [P(300, -1.5, 0.9), P(6000, 1.5, 1.0), P(10000, 4, 0.7, "HS")],
    "cinema": [P(60, 4, 0.8, "LS"), P(400, -1.5, 1.0), P(2500, 2.5, 0.9)],
}
COMFORT = {
    "night": [P(90, -4, 0.7, "LS"), P(2500, 2, 0.9)],  # + стискання гучності (night)
    "soft": [P(3500, -2, 0.9), P(7000, -4, 0.7, "HS")],
    "speech": [P(130, -5, 0.7, "LS"), P(400, -2, 1.0), P(2200, 4, 0.8), P(8000, -2, 0.7, "HS")],
}
GROUPS = {"games": GAMES, "music": MUSIC, "comfort": COMFORT}
PRESETS = {k: v for g in GROUPS.values() for k, v in g.items()}
NIGHT = {"night": 0.75, "cinema": 0.25}
# exe гри -> пресет, коли ввімкнено «Пресет під гру»
EXES = {"cs2.exe": "cs2", "valorant-win64-shipping.exe": "valorant", "escapefromtarkov.exe": "tarkov",
        "tslgame.exe": "pubg", "r5apex.exe": "apex", "r5apex_dx12.exe": "apex", "cod.exe": "warzone",
        "fortniteclient-win64-shipping.exe": "fortnite", "rustclient.exe": "rust", "rainbowsix.exe": "r6",
        "rainbowsix_vulkan.exe": "r6", "rainbowsix_dx11.exe": "r6", "gta5.exe": "gta", "gta5_enhanced.exe": "gta"}

# Голоси мікрофона — свої набори
VOICES = {
    "raw": {},
    "clean": dict(ns=0.95, lowcut=80, agc=1, agc_target=-20, deess=0.3, comp=0.25),
    "team": dict(ns=1, lowcut=110, gate=-52, agc=1, agc_target=-18, deess=0.35, comp=0.45),
    "stream": dict(ns=0.95, lowcut=90, gate=-55, agc=1, agc_target=-18, deess=0.5, comp=0.6, warmth=0.25),
    "podcast": dict(ns=0.85, lowcut=70, agc=1, agc_target=-20, deess=0.5, comp=0.5, warmth=0.5),
    "host": dict(ns=0.95, lowcut=60, agc=1, agc_target=-19, deess=0.45, comp=0.65, warmth=0.8),
    "noisy": dict(ns=1, lowcut=130, gate=-46, agc=1, agc_target=-20, deess=0.2, comp=0.35),
}
VOICE_EQ = {
    "clean": [P(300, -1.5, 1.0), P(3500, 1.5, 0.9)],
    "team": [P(320, -3, 0.9), P(2800, 3.5, 0.9)],
    "stream": [P(300, -2.5, 1.0), P(3200, 3, 0.9), P(9000, 2, 0.7, "HS")],
    "podcast": [P(140, 1.5, 0.9), P(350, -2, 1.0), P(4000, 1.5, 0.9), P(10000, 1.5, 0.7, "HS")],
    "host": [P(120, 4, 0.8), P(380, -2.5, 1.0), P(3500, 2, 0.9)],
    "noisy": [P(300, -3, 0.9), P(2500, 3, 0.9)],
}
EFFECTS = {
    "none": {}, "giant": dict(pitch=-5), "helium": dict(pitch=6), "robot": dict(robot=0.9, pitch=-1),
    "radio": dict(radio=1), "megaphone": dict(radio=0.7, drive=0.5), "cave": dict(reverb=0.75, echo=0.25),
    "echo": dict(echo=0.8), "demon": dict(pitch=-8, reverb=0.3, drive=0.12),
}
# 7.10: перехресна подача для навушників (crossfeed, як у bs2b): зріз, Гц, і рівень, дБ — менше дБ, сильніше.
# Рахує модуль (native/sound, chain::Feed); ChunkData — "xf1".."xf3", числа там ті самі
FEED = (None, (650, 9.5), (700, 6.0), (700, 4.5))
FEED_CHUNK = ("", "eGYx", "eGYy", "eGYz")
HP = {"dev": "", "name": "", "src": "", "bands": [], "feed": 0}  # корекція й crossfeed — лише для одного пристрою
# 7.10: ефекти для музики — модуль (native/sound, chain::Music), параметри 4…6; 7 — гучність Windows, дБ
MUSIC_FX = ("deep", "dyn", "warm")
DEFAULT = {"on": False, "auto": False, "guard": False, "mic_on": False, "out_dev": "", "mic_dev": "",
           "preset": "game", "ear": "both",
           "bands": {"both": GAMES["game"], "left": [], "right": []},
           "tone": {"bass": 0.0, "voice": 0.0, "wide": 0.0, "night": 0.0}, "own": [],
           "voice": "clean", "mic": dict(VOICES["clean"]), "mic_eq": VOICE_EQ["clean"], "mine": None,
           "effect": "none", "fx": {}, "hp": HP, "music": dict.fromkeys(MUSIC_FX, 0.0)}


def num(v, lo, hi, default):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        return float(default)
    return float(min(hi, max(lo, v)))


def clean_bands(raw, g_max: float = G_MAX, q_min: float = 0.2, q_max: float = 10) -> list:
    out = []
    for b in raw if isinstance(raw, (list, tuple)) else []:
        if isinstance(b, (list, tuple)) and len(b) == 4 and _one(b[0], KINDS, ""):
            out.append([b[0], round(num(b[1], F_MIN, F_MAX, 1000), 1), round(num(b[2], -g_max, g_max, 0), 1),
                        round(num(b[3], q_min, q_max, 1), 2)])
    return out[:BANDS_MAX]


def _pick(raw, table: dict) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    return {k: num(raw.get(k), lo, hi, d) for k, (_i, lo, hi, d) in table.items()}


def _name(v, limit: int = 60) -> str:
    return "".join(c for c in v if c.isprintable()).strip()[:limit] if isinstance(v, str) else ""


def _id(v) -> bool:
    return isinstance(v, str) and bool(ID_RE.match(v))  # 7.9 (аудит 2): число з дванадцяти цифр — теж не id


def _one(v, options, default: str) -> str:
    return v if isinstance(v, str) and v in options else default


def clean(raw) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    s = {k: bool(raw.get(k, DEFAULT[k])) for k in ("on", "auto", "guard", "mic_on")}
    for k in ("out_dev", "mic_dev"):
        s[k] = raw[k].lower() if isinstance(raw.get(k), str) and GUID_RE.match(raw[k]) else ""
    own = []
    for o in raw.get("own") if isinstance(raw.get("own"), list) else []:
        if isinstance(o, dict) and _name(o.get("name")) and _id(o.get("id")):
            t = o.get("tone") if isinstance(o.get("tone"), dict) else {}
            own.append(dict(id=o["id"], name=_name(o["name"], 30), bands=clean_bands(o.get("bands")),
                            tone={k: num(t.get(k), 0, 1, 0) for k in DEFAULT["tone"]}))
    s["own"] = own[:20]
    ids = {o["id"] for o in s["own"]}
    s["preset"] = _one(raw.get("preset"), set(PRESETS) | ids | {"custom"}, DEFAULT["preset"])
    s["ear"] = _one(raw.get("ear"), EARS, "both")
    b = raw.get("bands") if isinstance(raw.get("bands"), dict) else DEFAULT["bands"]
    s["bands"] = {e: clean_bands(b.get(e)) for e in EARS}
    t = raw.get("tone") if isinstance(raw.get("tone"), dict) else {}
    s["tone"] = {k: num(t.get(k), 0, 1, 0) for k in DEFAULT["tone"]}
    s["voice"] = _one(raw.get("voice"), set(VOICES) | {"mine", "custom"}, "clean")
    s["mic"] = _pick(raw.get("mic", DEFAULT["mic"]), MIC)
    s["mic_eq"] = clean_bands(raw.get("mic_eq", DEFAULT["mic_eq"]))
    m = raw.get("mine")
    s["mine"] = dict(mic=_pick(m.get("mic"), MIC), eq=clean_bands(m.get("eq"))) if isinstance(m, dict) else None
    s["effect"] = _one(raw.get("effect"), EFFECTS, "none")
    s["fx"] = _pick(EFFECTS[s["effect"]], FX)
    m = raw.get("music") if isinstance(raw.get("music"), dict) else {}
    s["music"] = {k: num(m.get(k), 0, 1, 0) for k in MUSIC_FX}
    h = raw.get("hp") if isinstance(raw.get("hp"), dict) else {}
    dev = h["dev"].lower() if isinstance(h.get("dev"), str) and GUID_RE.match(h["dev"]) else ""
    s["hp"] = dict(dev=dev, name=_name(h.get("name"), 90), src=_name(h.get("src"), 40),
                   bands=clean_bands(h.get("bands"), 20, 0.1, 20),  # у профілів AutoEq межі ширші за повзунки
                   feed=int(num(h.get("feed"), 0, len(FEED) - 1, 0)))
    if not s["hp"]["name"]:
        s["hp"]["bands"] = []
    return s


def choose_preset(s: dict, name: str) -> dict:
    """Готовий пресет — на обидва вуха; окремі правки для лівого й правого лишаються, вони про ваш слух, а не гру."""
    own = next((o for o in s["own"] if o["id"] == name), None)
    bands = own["bands"] if own else PRESETS.get(name)
    if bands is None:
        return s
    s = dict(s, preset=name, bands=dict(s["bands"], both=[list(b) for b in bands]))
    if own:
        s["tone"] = dict(own["tone"])
    elif name == "flat":  # «без змін» — справді без змін
        s["tone"] = dict(DEFAULT["tone"])
    else:
        s["tone"] = dict(s["tone"], night=NIGHT.get(name, 0.0))
    return s


def choose_voice(s: dict, name: str) -> dict:
    if name == "mine":
        if not s["mine"]:
            return s
        return dict(s, voice=name, mic=dict(s["mine"]["mic"]), mic_eq=[list(b) for b in s["mine"]["eq"]])
    return dict(s, voice=name, mic=_pick(VOICES[name], MIC), mic_eq=[list(b) for b in VOICE_EQ.get(name, [])])


def my_voice(v: dict) -> dict:
    """«Мій голос»: розбір 15-секундного запису (optimax-sound voice) -> налаштування. Кожне рішення — з виміряного:
    скільки шуму, чи бубнить, чи бракує розбірливості, чи свистять «с». Менше 3 с мови — {} (нема з чого рахувати)."""
    g = {k: num(v.get(k), -120, 120, 0) for k in ("noise", "speech", "low", "mud", "presence", "sib", "spoken")}
    if g["spoken"] < 3 or g["speech"] < -65:
        return {}
    snr = g["speech"] - g["noise"]
    mic = dict(lowcut=70 if g["low"] < 0 else 95, agc=1, agc_target=-20, comp=0.4,
               ns=round(num((45 - snr) / 25, 0.35, 1, 0.8), 2),
               deess=round(num((g["sib"] + 16) / 14, 0.1, 0.9, 0.3), 2),
               in_gain=round(num(-24 - g["speech"], -10, 24, 0), 1),
               warmth=round(num((-2 - g["low"]) / 14, 0, 0.6, 0.2), 2))
    if snr < 22:
        mic["gate"] = -50
    eq = []
    if g["low"] < -5:
        eq.append(P(130, min(4.0, (-5 - g["low"]) * 0.5), 0.8))
    if g["mud"] > -1:
        eq.append(P(310, -min(5.0, 1.5 + g["mud"] * 0.6), 1.0))
    if g["presence"] < -10:
        eq.append(P(3400, min(5.0, (-10 - g["presence"]) * 0.5), 0.9))
    return dict(mic=_pick(mic, MIC), eq=clean_bands(eq))


# ───────────────────────── крива ─────────────────────────
def _coef(b, sr=48000.0):
    k, f, g, q = b
    w = 2 * math.pi * min(f, sr * 0.45) / sr
    sn, cs = math.sin(w), math.cos(w)
    al, a = sn / (2 * q), 10 ** (g / 40)
    if k == "PK":
        return (1 + al * a, -2 * cs, 1 - al * a), (1 + al / a, -2 * cs, 1 - al / a)
    if k in ("LS", "HS"):
        d, sq = (1 if k == "LS" else -1), 2 * math.sqrt(a) * al
        return ((a * ((a + 1) - d * (a - 1) * cs + sq), d * 2 * a * ((a - 1) - d * (a + 1) * cs),
                 a * ((a + 1) - d * (a - 1) * cs - sq)),
                ((a + 1) + d * (a - 1) * cs + sq, -d * 2 * ((a - 1) + d * (a + 1) * cs),
                 (a + 1) + d * (a - 1) * cs - sq))
    if k == "HP":
        return ((1 + cs) / 2, -(1 + cs), (1 + cs) / 2), (1 + al, -2 * cs, 1 - al)
    return ((1 - cs) / 2, 1 - cs, (1 - cs) / 2), (1 + al, -2 * cs, 1 - al)


GRID = tuple(F_MIN * (F_MAX / F_MIN) ** (i / 239) for i in range(240))


_WIDE = tuple(1.0 * F_MAX ** (i / 179) for i in range(180)) + (20700.0, 21400.0, 22000.0)


def response(bands, freqs=GRID, sr=48000.0) -> list:
    """Підсилення в дБ на кожній частоті — та сама математика, що в Equalizer APO."""
    out = [0.0] * len(freqs)
    zs = [complex(math.cos(2 * math.pi * f / sr), -math.sin(2 * math.pi * f / sr)) for f in freqs]
    for b in bands:
        n, d = _coef(b, sr)
        for i, z in enumerate(zs):
            h = abs((n[0] + n[1] * z + n[2] * z * z) / (d[0] + d[1] * z + d[2] * z * z))
            out[i] += 20 * math.log10(max(h, 1e-6))
    return out


def tone_bands(t: dict) -> list:
    out = []
    if t["bass"] > 0.01:
        out.append(P(85, 9 * t["bass"], 0.75, "LS"))
    if t["voice"] > 0.01:
        out += [P(2400, 5 * t["voice"], 0.8), P(250, -2.5 * t["voice"], 0.9)]
    return out


def ear_bands(s: dict, ear: str) -> list:
    return s["bands"]["both"] + tone_bands(s["tone"]) + (s["bands"][ear] if ear != "both" else [])


def loudness(bands) -> float:
    """Широкосмугова зміна гучності EQ (дБ, рожевий шум — рівна енергія на октаву) відносно обходу. GRID — лог-сітка."""
    resp = response(bands)
    return 10 * math.log10(sum(10 ** (d / 10.0) for d in resp) / len(resp))


def makeup(s: dict) -> float:
    """Скільки гучності (дБ) повернути у вихідному модулі, щоб увімкнений «Звук» не був тихішим за вимкнений: широка
    втрата EQ разом із запасом Preamp. Піки підсиленої смуги втримає лімітер модуля (chain::Night), тож без хрипу."""
    if not s["on"]:
        return 0.0
    want = -(loudness(ear_bands(s, "both")) + preamp(s))
    return max(0.0, min(7.0, round(want, 1)))


def preamp(s: dict, extra: list = ()) -> float:
    """extra — ще й корекція навушників. На скільки притишити все, щоб підсилені частоти не хрипіли: з інфразвуком і вузькими точками, які сітка графіка
    могла б проминути, і для найгіршого випадку «Простору» — протилежних каналів."""
    top = 0.0
    for e in ("left", "right"):
        bands = ear_bands(s, e) + list(extra)
        freqs = _WIDE + tuple(b[1] * k for b in bands for k in (0.94, 1, 1.06) if b[1] * k < 21000)
        top = max(top, max(response(bands, freqs)), max(response(bands, freqs[60:], 44100.0)))
    return -math.ceil((top + 20 * math.log10(1 + 0.5 * s["tone"]["wide"])) * 10 - 1e-6) / 10


# ───────────────────────── корекція навушників, crossfeed, A/B ─────────────────────────
def feed_response(level: int, freqs=GRID) -> list:
    """Гучність спільного для обох каналів звуку після crossfeed, дБ: низ лишається, верх трохи тихішає."""
    if not level:
        return [0.0] * len(freqs)
    fc, db = FEED[level]
    lo, hi = 10 ** ((-db * 5 / 6 - 3) / 20), 1 - 10 ** ((db / 6 - 3) / 20)
    fh = fc * 2 ** ((20 * math.log10(lo) - 20 * math.log10(hi)) / 12)
    k = 1 / (1 - hi + lo)
    return [20 * math.log10(abs(k * (lo / (1 + 1j * f / fc) + 1 - hi / (1 + 1j * f / fh)))) for f in freqs]


def hp_bands(s: dict, guid: str) -> list:
    return s["hp"]["bands"] if guid and guid == s["hp"]["dev"] else []


def _loud(s: dict, guid: str, pre: float) -> float:
    """Гучність обробленого звуку відносно початкового, дБ (pre — увесь Preamp цього пристрою)."""
    resp = response(ear_bands(s, "both") + hp_bands(s, guid))
    if guid and guid == s["hp"]["dev"]:
        resp = [a + b for a, b in zip(resp, feed_response(s["hp"]["feed"]))]
    return 10 * math.log10(sum(10 ** (d / 10.0) for d in resp) / len(resp)) + pre + makeup(s)


def hp_preamp(s: dict) -> float:
    """Запас корекції навушників понад preamp(s): обидва еквалайзери разом не хрипнуть і не гучніші за початковий звук
    (makeup рахували для пресета без корекції)."""
    full = preamp(s, s["hp"]["bands"])
    return round(full - preamp(s) - max(0.0, _loud(s, s["hp"]["dev"], full)), 1)


def matched(s: dict, guid: str) -> float:
    """A/B: на скільки притишити звук без обробки, щоб він був такий самий гучний, як з обробкою. Гучніше завжди здається
    кращим, тож без цього порівняння нечесне. shortcut: «Ніч», ефекти для музики й плагіни VST не враховано — їхня
    гучність залежить від музики; треба буде точніше — міряти рівень у модулі."""
    return min(0.0, round(_loud(s, guid, preamp(s) + (hp_preamp(s) if hp_bands(s, guid) else 0.0)), 1))


# ───────────────────────── Equalizer APO ─────────────────────────
def _filters(bands) -> list:
    out = []
    for k, f, g, q in bands:
        gain = f" Gain {g:.2f} dB" if k in ("PK", "LS", "HS") else ""
        line = f"Filter: ON {APO[k]} Fc {f:.1f} Hz{gain} Q {q:.2f}"
        # вище половини частоти дискретизації фільтр двигуна нестійкий і реве: Bluetooth-гарнітура з мікрофоном — 16 кГц
        out += [f"If: sampleRate > {2.05 * f:.0f}", line, "EndIf:"] if f > 3500 else [line]
    return out


def config_text(s: dict, outs: list, mics: list, dll: str, bypass: bool = False) -> str:
    """config.txt для Equalizer APO. outs / mics — GUID пристроїв; порожній список — цього напряму не чіпаємо.
    bypass — порівняння A/B: навушники без обробки, але тієї самої гучності."""
    lines = ["# OptimaX — створено автоматично, зміни тут будуть перезаписані"]
    outs = [g for g in outs if GUID_RE.match(g)]
    mics = [g for g in mics if GUID_RE.match(g)]
    hp = s["hp"]
    if s["on"] and outs and bypass:
        for g in outs:
            lines += [f"Device: {g}", f"Preamp: {matched(s, g):.1f} dB"]
    elif s["on"] and outs:
        lines += ["Device: " + "; ".join(outs), f"Preamp: {preamp(s):.1f} dB"]
        lines += _filters(s["bands"]["both"] + tone_bands(s["tone"]))
        for ear, ch in (("left", "L"), ("right", "R")):
            if s["bands"][ear]:
                lines += [f"Channel: {ch}"] + _filters(s["bands"][ear])
        lines.append("Channel: all")
        w = s["tone"]["wide"]
        if w > 0.01:  # ширше: різницю каналів — гучніше, спільне — ледь тихіше
            a, b = 1 + 0.18 * w, -0.32 * w
            lines.append(f"Copy: L={a:.3f}*L+{b:.3f}*R R={b:.3f}*L+{a:.3f}*R")
        lines.append("Include: plugins_out.txt")
        feed = hp["feed"] if dll else 0
        if hp["dev"] in outs and (hp["bands"] or feed):  # лише ці навушники: колонкам чужа корекція зіпсувала б звук
            lines += [f"Device: {hp['dev']}", "Channel: all"]
            if hp["bands"]:  # запас — на обидва еквалайзери разом, без уже знятого вище
                lines += [f"Preamp: {hp_preamp(s):.1f} dB"] + _filters(hp["bands"])
            if feed:
                lines.append(f'VSTPlugin: Library "{dll}" ChunkData "{FEED_CHUNK[feed]}"')
            lines.append("Device: " + "; ".join(outs))
        if dll and (s["tone"]["night"] > 0.01 or makeup(s) > 0.05 or s["guard"] or
                    max(s["music"].values()) > 0.01):  # або повернення гучності
            lines.append(f'VSTPlugin: Library "{dll}" ChunkData "b3V0"')  # base64("out")
    if s["mic_on"] and mics and dll:
        lines += ["Device: " + "; ".join(mics), "Channel: all", f'VSTPlugin: Library "{dll}" ChunkData "bWlj"',
                  "Include: plugins_mic.txt"]
    return "\r\n".join(lines) + "\r\n"


def _pack(v: list, seq: int) -> bytes:
    return struct.pack("<4I", MAGIC, 1, seq & 0xFFFFFFFF, PARAMS) + struct.pack(f"<{PARAMS}f", *v)


def mic_values(s: dict, raw: bool = False) -> list:
    """raw — обробку на хвилинку вимкнено (запис для «Мій голос»)."""
    v = [0.0] * PARAMS
    v[0] = 0.0 if raw else 1.0
    for table, vals in ((MIC, s["mic"]), (FX, s["fx"])):
        for k, (i, *_r) in table.items():
            v[i] = float(vals[k])
    v[19] = float(len(s["mic_eq"]))
    for i, (k, f, g, q) in enumerate(s["mic_eq"]):
        v[20 + i * 4:24 + i * 4] = [float(KINDS.index(k)), f, g, q]
    return v


def vol_db(x: float) -> float:
    """Повзунок гучності Windows (0…1) у дБ: 50 % ≈ −10, 20 % ≈ −24."""
    return max(-60.0, 34 * math.log10(max(x, 1e-3)))


def out_values(s: dict, vol: float = 1.0) -> list:
    v = [1.0, s["tone"]["night"], makeup(s), float(s["guard"]), *(s["music"][k] for k in MUSIC_FX), vol_db(vol)]
    return v + [0.0] * (PARAMS - len(v))


def write_params(path: str, values: list) -> None:
    """У той самий файл, а не через тимчасовий: модуль тримає його відкритим. Непарний номер — «саме пишуть»."""
    import os
    if not os.path.isfile(path) or os.path.getsize(path) != 16 + PARAMS * 4:
        with open(path, "wb") as f:
            f.write(_pack(values, 2))
        return
    with open(path, "r+b", buffering=0) as f:
        head = f.read(16)
        seq = struct.unpack("<4I", head)[2] if len(head) == 16 else 0
        seq = (seq + 2) & 0xFFFFFFFE
        f.seek(8)
        f.write(struct.pack("<I", (seq - 1) & 0xFFFFFFFF))
        f.seek(16)
        f.write(struct.pack(f"<{PARAMS}f", *values))
        f.seek(0)
        f.write(struct.pack("<4I", MAGIC, 1, seq, PARAMS))


def write_volume(path: str, vol: float) -> None:
    """Лише гучність Windows: решта значень — ті, що вже діють (makeup не має розійтися з config.txt)."""
    with open(path, "rb") as f:
        v = list(struct.unpack(f"<{PARAMS}f", f.read(16 + PARAMS * 4)[16:]))
    v[7] = vol_db(vol)
    write_params(path, v)


def read_gain(path: str) -> float:
    """Повернення гучності (makeup), яке зараз діє у вихідному модулі; не прочитати — 0."""
    try:
        with open(path, "rb") as f:
            f.seek(16 + 2 * 4)
            return num(struct.unpack("<f", f.read(4))[0], 0, 7, 0)
    except (OSError, struct.error):
        return 0.0


def read_meter(path: str):
    """-> (лічильник, рівень на вході, на виході, підсилення, чи чути голос) або None."""
    try:
        with open(path, "rb") as f:
            c, a, b, g, v = struct.unpack("<I4f", f.read(20))
    except (OSError, struct.error):
        return None
    ok = all(math.isfinite(x) for x in (a, b, g, v))
    return (c, a, b, g, v) if ok else None
