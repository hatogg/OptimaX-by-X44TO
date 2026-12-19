"""7.8 (безпека, хибні спрацювання антивірусів): PowerShell — відкритим текстом (-Command) з політикою RemoteSigned,
без -EncodedCommand і Bypass; кроки Rescue — так само, а значення, які cmd.exe міг би розібрати, — як і раніше в base64.
На Windows — справжній запуск: та сама поведінка, що й із закодованим текстом."""
import os
import subprocess
import sys

import pytest

from _util import ROOT  # noqa: F401  (шляхи модулів)
import engine as E
import rescue as RS
import secfs as SF

WIN = sys.platform == "win32"


def test_ps_argv_is_plain_and_remotesigned():
    a = E.ps_argv("Write-Output 'x'")
    assert a[:6] == ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "RemoteSigned", "-Command"]
    assert a[6] == E.PS_PREFIX + "Write-Output 'x'"
    assert not any(x.lower() in ("-encodedcommand", "bypass") for x in a)


def test_rescue_ps_line_plain_when_cmd_safe_else_encoded():
    plain = RS._ps_line("Write-Output '100% ok & (x) ^'")
    assert plain.startswith('powershell -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -Command "')
    assert "100%% ok & (x) ^" in plain and "EncodedCommand" not in plain and "Bypass" not in plain
    # лапка, CR/LF, не-ASCII — закодовано: жоден символ не проходить розбір cmd.exe
    for code in ('Write-Output "x"', "Write-Output 'a'\r\ncalc", "Write-Output 'Тека'"):
        line = RS._ps_line(code)
        assert " -EncodedCommand " in line and "RemoteSigned" in line and '"' not in line, code
    assert RS._ps_line("Write-Output 'a' # C:\\dir\\").endswith('\\ "')  # \ перед лапкою — пробіл
    assert RS._ps_text("HKLM\\Soft ware") == "'HKLM\\Soft ware'"
    assert "FromBase64String" in RS._ps_text('a" & calc') and "FromBase64String" in RS._ps_text("Тека")


@pytest.mark.skipif(not WIN, reason="справжній PowerShell")
@pytest.mark.parametrize("script,out,rc", [
    ('Write-Output "a ""q"" b"', 'a "q" b', 0),
    ('$p = "C:\\dir\\"; Write-Output $p', "C:\\dir\\", 0),
    ("Write-Output 'Тека ’’ x'", "Тека ’ x", 0),
    ("if ($true) {\n  Write-Output 'multi'\n}", "multi", 0),
    ("Write-Output '%PATH% & | < > ^'", "%PATH% & | < > ^", 0),
    ("Write-Output 'x'; exit 7", "x", 7),
])
def test_plain_command_behaves_like_encoded(script, out, rc):
    E_dry = E.DRY_RUN
    try:
        E.DRY_RUN = False
        got_rc, got = E.ps(script, 60, ro=True)
    finally:
        E.DRY_RUN = E_dry
    assert got_rc == rc and got.strip() == out, (got_rc, got)


@pytest.mark.skipif(not WIN, reason="справжній PowerShell")
def test_remotesigned_still_autoloads_system_modules():
    rc, out = E.ps("(Get-Command Get-ScheduledTask).Source; (Get-Command Get-NetAdapter).Source", 60, ro=True)
    assert rc == 0 and "ScheduledTasks" in out and "NetAdapter" in out, out


@pytest.mark.skipif(not WIN, reason="справжній cmd.exe")
def test_rescue_steps_run_through_cmd(tmp_path):
    a, b = tmp_path / "a.txt", tmp_path / "b.txt"
    # як у rescue._reg_ps: значення — у виразі ($v=…), а не голим аргументом (там [..]::… не обчислюється)
    lines = [RS._ps_line(f"$v={RS._ps_text(v)};Set-Content -LiteralPath {SF.psq(str(p))} -Value $v "
                         "-Encoding UTF8;exit 0")
             for p, v in ((a, "100% ok & (x) ^ !y!"), (b, 'evil " & echo pwn & rem "'))]
    assert "-Command" in lines[0] or not str(tmp_path).isascii()
    # шкідливе значення — лише в base64: самого тексту («pwn», лапки) у рядку немає, тож рядок може бути й відкритим
    assert "FromBase64String" in lines[1] and "pwn" not in lines[1] and lines[1].count('"') == 2
    bat = tmp_path / "t.cmd"
    bat.write_text("@echo off\r\nsetlocal EnableExtensions DisableDelayedExpansion\r\n" + "\r\n".join(lines)
                   + "\r\nexit /b 0\r\n", encoding="utf-8")
    p = subprocess.run([SF.sysexe("cmd.exe"), "/d", "/c", str(bat)], capture_output=True, text=True, timeout=120)
    assert p.returncode == 0 and "pwn" not in p.stdout, p.stdout + p.stderr
    assert a.read_text(encoding="utf-8-sig").strip() == "100% ok & (x) ^ !y!"
    assert b.read_text(encoding="utf-8-sig").strip() == 'evil " & echo pwn & rem "'
    assert os.path.exists(bat)
