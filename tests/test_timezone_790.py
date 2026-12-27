"""7.9: місцевий час OptimaX — той, що на годиннику Windows, а не запасний тихоокеанський."""
import os
import subprocess
import sys

import pytest

from _util import IS_WIN, ROOT, skip, tail

CODE = r"""
import ctypes, sys
import optimax_path
import engine as E
mode = sys.argv[1]
if mode == "stale":      # бібліотека C запам'ятала тихоокеанський пояс
    c = ctypes.CDLL("ucrtbase"); c._putenv_s(b"TZ", b"PST8PDT"); c._tzset()
want = E._clock_offset()
if mode == "unread":     # Windows пояс не віддає: перечитування не допомагає
    real, n = E._clock_offset, [0]
    want = 330
    E._clock_offset = lambda: 330
before = E._python_offset()
ok = E.sync_timezone()
print("RESULT", want, before, E._python_offset(), ok, E.sync_timezone())
"""


@pytest.mark.parametrize("mode", ["env", "stale", "unread"])
def test_time_follows_the_windows_clock(mode):
    if not IS_WIN:
        skip("бібліотека C і годинник Windows — лише у Windows")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    if mode == "env":  # змінна TZ у системі від іншої програми
        env["TZ"] = "PST8PDT"
    p = subprocess.run([sys.executable, "-c", CODE, mode], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120,
                       encoding="utf-8")
    line = next((x for x in p.stdout.splitlines() if x.startswith("RESULT ")), None)
    assert line, tail(p)
    want, before, after, ok, again = line.split()[1:]
    print(line)
    # 7.9 (аудит 2): чужу TZ прибирає вже захист середовища (secfs.scrub_env)
    assert mode == "env" or before != want, "перевірка нічого не доводить: зсув і так збігався"
    assert after == want and ok == again == "True", line
