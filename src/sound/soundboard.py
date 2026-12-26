"""
OptimaX 7.9 — саундпад. Звук готує й грає optimax-sound.exe (native/sound): у мікрофон — через кільце, яке читає модуль
в Equalizer APO, собі — на типовий пристрій. Процес запускається з першим звуком і завершується разом з OptimaX.
"""
from __future__ import annotations

import json
import os
import subprocess
import threading
import uuid

import engine as E
import hotkeys as HK
import soundcfg as SC
import soundengine as SE

EXTS = (".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac")
MAX_FILE = 200 << 20


def clip(cid: str) -> str:
    return SE.path("clips", cid + ".oxs") if SC.ID_RE.match(cid) else ""


def expand(paths: list) -> list:
    """Файли й папки (один рівень) -> лише звукові файли."""
    out = []
    for p in paths:
        if os.path.isdir(p):
            try:
                out += [os.path.join(p, n) for n in sorted(os.listdir(p))]
            except OSError:
                pass
        else:
            out.append(p)
    return [p for p in out if p.lower().endswith(EXTS) and os.path.isfile(p)][:200]


def add(paths: list, log, room: int = 200) -> dict:
    """-> {"added": [...], "bad": [(ім'я, причина)]}"""
    SE.prepare(log)
    added, bad = [], []
    files = expand(paths)
    for p in files[:room]:
        name = os.path.splitext(os.path.basename(p))[0]
        cid = uuid.uuid4().hex[:12]
        try:
            big = os.path.getsize(p) > MAX_FILE
        except OSError:  # файл щойно зник (флешка, хмара)
            bad.append((name, "format"))
            continue
        r = {"err": "big"} if big else SE.tool_run(["decode", p, clip(cid)], 180)
        if r.get("ok"):
            added.append(dict(id=cid, name=SC._name(name) or cid, gain=1.0, sec=r.get("seconds", 0), key=None))
            log(f"  ♪ {name}")
        else:
            why = r.get("err") if r.get("err") in ("format", "long", "big", "silent", "empty", "tool") else "format"
            bad.append((name, why))
            log(f"  ⚠ {name}: {why}")
    return {"ok": True, "added": added, "bad": bad, "over": max(0, len(files) - room)}


def remove(cid: str) -> None:
    try:
        os.remove(clip(cid))
    except OSError:
        pass


class Player:
    """Розмова з optimax-sound board. on_end(id) викликається з потоку читання — у Qt передавайте сигналом."""

    def __init__(self, on_end=lambda _i: None):
        self.on_end = on_end
        self.p = None
        self.live = set()
        self.lock = threading.Lock()

    def _start(self) -> bool:
        if self.p is not None and self.p.poll() is None:
            return True
        exe = SE.tool()
        if not exe or not os.path.isfile(SE.path("live", "board.bin")):
            return False
        flags = subprocess.CREATE_NO_WINDOW if E.IS_WIN else 0
        try:
            self.p = subprocess.Popen([exe, "board", SE.path("live")], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=subprocess.DEVNULL, creationflags=flags)
        except OSError:
            self.p = None
            return False
        threading.Thread(target=self._read, args=(self.p,), name="soundboard", daemon=True).start()
        return True

    def _read(self, p) -> None:
        for line in p.stdout:
            try:
                cid = json.loads(line).get("ended")
            except (ValueError, AttributeError):
                continue
            if isinstance(cid, str):
                self.live.discard(cid)
                self.on_end(cid)
        for cid in list(self.live):  # процес завершився — жоден звук уже не грає
            self.live.discard(cid)
            self.on_end(cid)

    def _send(self, text: str) -> bool:
        with self.lock:
            if not self._start():
                return False
            try:
                self.p.stdin.write((text + "\n").encode("utf-8"))
                self.p.stdin.flush()
                return True
            except OSError:
                return False

    def play(self, cid: str, gain: float = 1.0, mic: bool = True, own: bool = True, file: str = "") -> bool:
        f = file or clip(cid)
        if not f or not os.path.isfile(f) or not (mic or own):
            return False
        self.live.add(cid)  # до команди: дуже короткий звук встигає закінчитися раніше, ніж ми дізнаємось
        ok = self._send(f"play {cid} {gain:.3f} {int(mic)} {int(own)} {f}")
        if not ok:
            self.live.discard(cid)
        return ok

    def stop(self, cid: str = "") -> None:
        if self.p is not None and self.p.poll() is None:
            self._send(f"stop {cid}".strip())

    def close(self) -> None:
        p, self.p = self.p, None
        if p is not None and p.poll() is None:
            try:
                p.stdin.close()  # кінець вводу — процес завершується сам
                p.wait(2)
            except (OSError, subprocess.TimeoutExpired):
                p.kill()


# ───────────────────────── гарячі клавіші ─────────────────────────
MODS = ((2, "Ctrl"), (1, "Alt"), (4, "Shift"))  # біти MOD_* RegisterHotKey


def key_text(key) -> str:
    if not key:
        return ""
    mods, vk = key
    name = (f"Num {vk - 0x60}" if 0x60 <= vk <= 0x69 else f"F{vk - 0x6F}" if 0x70 <= vk <= 0x87 else
            {0x6A: "Num *", 0x6B: "Num +", 0x6D: "Num -", 0x6E: "Num .", 0x6F: "Num /", **SC.SIGNS,
             **SC.EXTRA_KEYS}.get(vk, chr(vk)))
    return "+".join([t for bit, t in MODS if mods & bit] + [name])


def table(s: dict) -> dict:
    """Набір клавіш для hotkeys.Watcher: зайняті програмою (Ctrl+Alt+G…) і повтори пропускаємо. Сполучення оверлея
    відсіює сам Watcher під час натискання: вимкнули оверлей — звук на них знову грає."""
    used = {(m, v) for _a, m, v, _t in HK.HOTKEYS.values()}
    out, hid = {}, 500
    items = [("stop", s["stop_key"])] + [(x["id"], x["key"]) for x in s["board"]]
    for action, key in items:
        if key and tuple(key) not in used:
            used.add(tuple(key))
            out[hid] = (action, key[0], key[1], key_text(key))
            hid += 1
    return out


def taken(s: dict, key, skip: str = "") -> bool:
    k = tuple(key)
    return (k in HK.reserved() or
            any(x["key"] and tuple(x["key"]) == k and x["id"] != skip for x in s["board"]) or
            bool(skip != "stop" and s["stop_key"] and tuple(s["stop_key"]) == k))
