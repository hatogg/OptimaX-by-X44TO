"""Підключається першим рядком кожного скрипта тестів: шлях до програми і (лише локально) заглушка Qt."""
import json
import os
import sys
import tempfile

# кожен запуск — з чистою тимчасовою папкою налаштувань (і ніколи — з налаштуваннями користувача)
os.environ["APPDATA"] = tempfile.mkdtemp(prefix="oxt_")

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import optimax_path  # noqa: E402,F401  (7.5.3: папки модулів)

_stub = os.environ.get("OPTIMAX_TEST_QTSTUB")
STUB = bool(_stub)
if _stub:  # каталог із qtstub2.py — для перевірки тестів без справжнього PyQt6; у CI не використовується
    sys.path.insert(0, _stub)
    import qtstub2
    qtstub2.install()


def argv(*extra) -> list:
    """sys.argv для скрипта: завжди режим перегляду — тести ніколи не змінюють систему, на якій їх запущено."""
    return ["x", *extra, "--dry-run"]


def result(**kw) -> None:
    print("RESULT " + json.dumps(kw, ensure_ascii=False, default=str), flush=True)


def ps_code(line: str):
    """7.8: код PowerShell із рядка .cmd (rescue._ps_line) чи аргументів — і відкритий (-Command "…"), і закодований
    (-EncodedCommand). Не крок PowerShell — None."""
    import base64
    import re
    if isinstance(line, (list, tuple)):
        low = [str(x).lower() for x in line]
        if "-encodedcommand" in low:
            return base64.b64decode(line[low.index("-encodedcommand") + 1]).decode("utf-16-le")
        return line[low.index("-command") + 1] if "-command" in low else None
    m = re.search(r"-EncodedCommand (\S+)", line)
    if m:
        return base64.b64decode(m.group(1)).decode("utf-16-le")
    m = re.search(r'-NonInteractive -ExecutionPolicy \w+ -Command "([^"]*)"', line)  # код без лапок (rescue)
    return m.group(1).rstrip().replace("%%", "%") if m else None
