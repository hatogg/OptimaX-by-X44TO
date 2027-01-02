"""
OptimaX — фонові процеси на Rust (optimax-native.exe, папка native/). 7.4.

Rust-версія має той самий інтерфейс, що й Python-процес тесту (--hw-test=<тест> --out=<json> …), тож програма лише
вибирає, який exe запустити. Rust береться, лише якщо все разом:
  • exe лежить поруч з OptimaX.exe у Program Files (інсталятор): OptimaX працює як адміністратор, а exe з папки, куди
    може писати будь-яка програма, запускати не можна (межа довіри — secfs). Портативна версія — завжди Python;
  • самоперевірка (--self-test) відповіла ok і назвала цей тест;
  • цей тест у Rust ще не падав у цьому запуску OptimaX (впав — далі Python);
  • не вимкнено змінною OPTIMAX_NATIVE=0.
Інакше — Python-версія, як раніше: нічого не ламається, якщо Rust-файлу немає.
"""
from __future__ import annotations

import optimax_path  # корінь репозиторію (запуск із вихідного коду)
import json
import os
import subprocess
import sys
import threading

import engine as E

EXE = "optimax-native.exe" if E.IS_WIN else "optimax-native"
KINDS = ("latency_stall", "latency_etw", "gamecpu")  # тести, які вже є в Rust
SELF_TEST_TIMEOUT = 3  # звичайна самоперевірка — мілісекунди; завис — Python

_lock = threading.Lock()
_info = None  # результат самоперевірки (кеш на запуск OptimaX); {} — недоступно
_bad: set = set()  # тести, що впали в Rust у цьому запуску


def _dev_path() -> str:
    """Запуск із вихідного коду: збірка cargo в native/target/release."""
    here = optimax_path.ROOT
    return os.path.join(here, "native", "target", "release", EXE)


def exe_path() -> str:
    """Шлях до Rust-exe, якому можна довіряти, або ""."""
    if getattr(sys, "frozen", False):
        p = os.path.join(os.path.dirname(os.path.abspath(sys.executable)), EXE)
    else:
        p = _dev_path()
    if not os.path.isfile(p):
        return ""
    if E.IS_WIN:
        import secfs as SF
        # лише з Program Files / Windows і не посилання: інакше підмінений exe запустився б із правами адміністратора
        # 7.8 (аудит): і власник — адміністратори / SYSTEM / TrustedInstaller, як для інших exe (apps, benchtools):
        # підкладений у папку з послабленими правами файл має власником користувача
        if SF.is_reparse(p) or not SF.trusted_location(p) or not SF.trusted_owner(p):
            return ""
    return p


def enabled() -> bool:
    return os.environ.get("OPTIMAX_NATIVE", "1").strip() not in ("0", "false", "no", "off")


def self_test(path: str) -> dict:
    flags = getattr(E, "CREATE_NO_WINDOW", 0) if E.IS_WIN else 0
    try:
        p = subprocess.run([path, "--self-test"], capture_output=True, timeout=SELF_TEST_TIMEOUT, creationflags=flags)
        line = (p.stdout or b"").decode("utf-8", "replace").strip().splitlines()[-1:]
        data = json.loads(line[0]) if line else {}
    except (OSError, subprocess.SubprocessError, ValueError):
        return {}
    if p.returncode != 0 or not isinstance(data, dict) or data.get("ok") is not True:
        return {}
    tests = data.get("tests")
    return dict(data, tests=[t for t in tests if isinstance(t, str)] if isinstance(tests, list) else [])


def info() -> dict:
    """Самоперевірка один раз на запуск: {"path", "version", "tests"} або {}."""
    global _info
    with _lock:
        if _info is None:
            path = exe_path()
            st = self_test(path) if path else {}
            _info = dict(st, path=path) if st else {}
        return _info


def available(kind: str) -> bool:
    if kind not in KINDS or kind in _bad or not enabled():
        return False
    return kind in (info().get("tests") or [])


def command(kind: str, out: str, args: dict) -> list:
    """Команда процесу тесту на Rust або [] — тоді Python."""
    if not available(kind):
        return []
    return [info()["path"], f"--hw-test={kind}", f"--out={out}"] + [f"--{k}={v}" for k, v in args.items()]


def mark_bad(kind: str) -> None:
    """Rust-версія тесту впала — до кінця цього запуску OptimaX лише Python."""
    _bad.add(kind)


def reset() -> None:
    """Для тестів: забути самоперевірку й збої."""
    global _info
    with _lock:
        _info = None
        _bad.clear()
