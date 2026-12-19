"""Спільне для тестів: кожен сценарій із станом (журнал, налаштування) іде в окремому процесі з тимчасовою APPDATA."""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 7.5.3: модулі програми лежать у папках (core/, ui/, pages/…) — optimax_path додає їх у sys.path
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import optimax_path  # noqa: E402,F401

# і для дочірніх процесів тестів (python -c …, скрипти з tests/scripts): ті самі папки через PYTHONPATH
os.environ["PYTHONPATH"] = os.pathsep.join([os.path.join(optimax_path.SRC, d) for d in optimax_path.DIRS] + [ROOT] + (
    [os.environ["PYTHONPATH"]] if os.environ.get("PYTHONPATH") else []))

# модулі програми: optimizer.py і optimax_path.py у корені, решта — у папках optimax_path.DIRS
APP_FILES = sorted([os.path.join(ROOT, "optimizer.py"), os.path.join(ROOT, "optimax_path.py")] + [
    os.path.join(optimax_path.SRC, d, f) for d in optimax_path.DIRS
    for f in os.listdir(os.path.join(optimax_path.SRC, d)) if f.endswith(".py")])


def src_path(name: str) -> str:
    """Шлях до файлу модуля за ім'ям («engine.py»): у корені чи в одній із папок."""
    return next((p for p in APP_FILES if os.path.basename(p) == name), os.path.join(ROOT, name))
SCRIPTS = os.path.join(ROOT, "tests", "scripts")
IS_WIN = sys.platform == "win32"


class Skip(Exception):
    """Пропуск тесту, коли pytest не встановлений (tests/run_tests.py)."""


def skip(reason: str):
    try:
        import pytest
    except ImportError:
        raise Skip(reason)
    pytest.skip(reason)


def has_qt() -> bool:
    """Справжній PyQt6 або (лише для локальної перевірки) заглушка з OPTIMAX_TEST_QTSTUB."""
    if os.environ.get("OPTIMAX_TEST_QTSTUB"):
        return True
    return importlib.util.find_spec("PyQt6") is not None


def env_for(demo: str = "gaming", **extra) -> dict:
    env = dict(os.environ)
    env.update(APPDATA=tempfile.mkdtemp(prefix="oxt_"), OPTIMAX_DEMO=demo, PYTHONIOENCODING="utf-8",
               PYTHONUTF8="1", OPTIMAX_BENCH_FAST="1")
    env.setdefault("QT_QPA_PLATFORM", "offscreen")
    env.update({k: str(v) for k, v in extra.items()})
    return env


def run_script(name: str, *args, demo: str = "gaming", timeout: int = 900, env: dict = None, **extra):
    """-> (код виходу, вивід, RESULT-словник або None). Скрипт друкує останнім рядком «RESULT {json}»."""
    e = env or env_for(demo, **extra)
    p = subprocess.run([sys.executable, os.path.join(SCRIPTS, name), *map(str, args)], cwd=ROOT, env=e,
                       capture_output=True, timeout=timeout)
    out = (p.stdout or b"").decode("utf-8", "replace") + (p.stderr or b"").decode("utf-8", "replace")
    res = None
    for line in reversed(out.splitlines()):
        if line.startswith("RESULT "):
            res = json.loads(line[7:])
            break
    return p.returncode, out, res


def tail(text: str, n: int = 60) -> str:
    return "\n".join(text.splitlines()[-n:])


def cases(argnames: str, values):
    """@pytest.mark.parametrize, який розуміє й tests/run_tests.py."""
    one = len([n for n in argnames.split(",") if n.strip()]) == 1
    values = [v[0] if one and isinstance(v, tuple) and len(v) == 1 else v for v in values]  # pytest: ("x",) → "x"

    def deco(fn):
        fn.cases = [v if isinstance(v, tuple) else (v,) for v in values]
        try:
            import pytest
        except ImportError:
            return fn
        return pytest.mark.parametrize(argnames, values)(fn)
    return deco



def ps_code(line):
    """7.8: код PowerShell із рядка .cmd чи аргументів (див. tests/scripts/_boot.ps_code)."""
    sys.path.insert(0, SCRIPTS) if SCRIPTS not in sys.path else None
    from _boot import ps_code as f
    return f(line)
