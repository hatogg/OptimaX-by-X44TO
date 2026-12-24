"""OptimaX — папки з модулями (7.5.3). Модулі розкладено по папках у src/, але імпорти лишилися пласкими («import engine as
E»): цей файл додає папки в sys.path. Імпортувати першим у кожній точці входу з вихідного коду (optimizer.py,
скрипти тестів і інструментів). Зібраний exe його не потребує: PyInstaller збирає модулі з цих папок (--paths)."""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")  # 7.5.3: увесь код програми — у src\, корінь репозиторію лишається чистим
DIRS = ("core", "ui", "pages", "lang", "hw", "gpu", "games", "mouse", "net", "programs", "sound")

for _d in reversed(DIRS):
    _p = os.path.join(SRC, _d)
    if _p not in sys.path:
        sys.path.insert(0, _p)
