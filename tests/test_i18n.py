"""Переклади: три мови для кожного рядка, однакові {підстановки}, жодного ключа, якого немає в таблицях."""
import glob
import os
import os
import re
import string
import sys

from _util import APP_FILES, ROOT

sys.path.insert(0, ROOT)
import i18n  # noqa: E402  (без Qt і без стану — можна в цьому ж процесі)


def _ph(s):
    return {f for _, f, _, _ in string.Formatter().parse(s) if f is not None}


def test_every_string_has_both_languages():
    bad = []
    for k, v in i18n.STR.items():
        assert isinstance(v, tuple) and len(v) == 2, k
        filled = [x for x in v if x]
        if filled and len(filled) < 2:  # повністю порожній рядок — навмисний (наприклад, опис «усе гаразд»)
            bad.append(k)
    assert not bad, bad


def test_placeholders_match():
    bad = []
    for k, v in i18n.STR.items():
        sets = [_ph(x) for x in v if x]
        if any(s != sets[0] for s in sets):
            bad.append((k, sets))
    assert not bad, bad[:20]


def test_tweak_texts():
    import engine as E
    for t in E.TWEAKS:
        if t._title:
            continue
        v = i18n.TWEAK_TEXT.get(t.id)
        assert v and len(v) == 4 and all(v[i] for i in (0, 2)), t.id


def test_keys_used_in_code_exist():
    missing = {}
    for p in APP_FILES:
        name = os.path.basename(p)
        if name.startswith("lang_"):
            continue
        src = open(p, encoding="utf-8").read()
        for m in re.finditer(r"""\btr\(\s*["']([A-Za-z0-9_.\-]+)["']""", src):
            k = m.group(1)
            if not k.endswith(".") and k not in i18n.STR:  # «d.» + змінна — префікс, а не ключ
                missing.setdefault(k, set()).add(name)
    assert not missing, missing


def test_language_switch():
    old = i18n.LANG
    try:
        got = set()
        for code, _ in i18n.LANGS:
            i18n.set_language(code)
            got.add(i18n.tr("rs.shortcut"))
        assert len(got) == 2
    finally:
        i18n.set_language(old)


def test_no_key_in_two_language_files():
    """7.3: однаковий ключ у двох lang_*.py — пізніший файл тихо перекриває ранній. Так картка результату
    показувала «Кеш шейдерів» замість «Мій ПК після OptimaX», а системний звіт називався «Звіт про залізо»."""
    import importlib
    where = {}
    dup = []
    for path in sorted(glob.glob(os.path.join(ROOT, "src", "lang", "lang_*.py"))):
        mod = importlib.import_module(os.path.basename(path)[:-3])
        for k in getattr(mod, "STRINGS", {}):
            if k in where and getattr(sys.modules[where[k]], "STRINGS")[k] != mod.STRINGS[k]:
                dup.append(f"{k}: {where[k]} / {mod.__name__}")
            where.setdefault(k, mod.__name__)
    assert not dup, dup


def test_russian_is_gone_and_maps_to_ukrainian():
    """7.6: російської мови немає; збережене «ru» і --lang=ru відкривають програму українською."""
    assert [c for c, _ in i18n.LANGS][:2] == ["uk", "en"] and {"fr", "zh", "hi", "pl"} <= {c for c, _ in i18n.LANGS}
    assert i18n._known("ru") == "uk" and i18n._known("en") == "en" and i18n._known("xx") is None
    old = i18n.LANG
    try:
        i18n.set_language("ru")
        assert i18n.LANG == "uk"
    finally:
        i18n.set_language(old)
    import re
    for v in i18n.STR.values():
        assert not any(re.search("[ыэъё]", x or "") for x in v)


def test_extra_languages_placeholders_and_fallback():
    """Шар перекладів (fr/zh/hi/pl): ті самі {підстановки}, що в англійській; невідомий ключ — відкіт на en."""
    import string

    def ph(s):
        return {f for _, f, _, _ in string.Formatter().parse(s) if f is not None}
    for lang, d in i18n.EXTRA.items():
        for k, v in d.items():
            assert k in i18n.STR, (lang, k)
            assert ph(v) == ph(i18n.STR[k][1]), (lang, k, v)
    old = i18n.LANG
    try:
        i18n.set_language("fr")
        assert i18n.tr("nav.settings") == "Paramètres"          # перекладено
        assert "e.svc_missing" not in i18n.EXTRA["fr"] and i18n.tr("e.svc_missing") == i18n.STR["e.svc_missing"][1]  # відкіт на en
        i18n.set_language("hi")
        assert i18n.tweak_text("disable_defender")[0] == "Windows Defender बंद करें"
        assert i18n.tweak_text("disable_defender")[1] == i18n.TWEAK_TEXT["disable_defender"][3]  # опис — en
    finally:
        i18n.set_language(old)


def test_system_language_detects_overlay_langs(monkeypatch):
    """Мапінг коду мови ОС. На Windows system_language читає GetUserDefaultUILanguage, тож форсуємо запасну гілку
    (змінна LANG), щоб перевірити мапінг на будь-якій платформі."""
    import i18n as I

    class _NoWinDLL:
        def __getattr__(self, _n):
            raise OSError("no windll")
    monkeypatch.setattr(I.ctypes, "windll", _NoWinDLL(), raising=False)
    for env, want in (("fr_FR.UTF-8", "fr"), ("zh_CN.UTF-8", "zh"), ("hi_IN", "hi"),
                      ("pl_PL.UTF-8", "pl"), ("en_US", "en"), ("uk_UA", "uk"), ("ru_RU", "uk")):
        monkeypatch.setenv("LANG", env)
        assert I.system_language() == want, (env, I.system_language())


def test_installer_choice_beats_windows_language(monkeypatch, tmp_path):
    """7.9: на польській Windows вибір «Українська» в інсталяторі лишається; без вибору — мова Windows."""
    import types
    got = {"v": "uk"}

    class Key:
        def __enter__(self):
            return self

        def __exit__(self, *_a):
            return False

    def query(_k, _n):
        if got["v"] is None:
            raise OSError
        return got["v"], 1
    monkeypatch.setitem(sys.modules, "winreg", types.SimpleNamespace(
        HKEY_CURRENT_USER=0, OpenKey=lambda *_a: Key(), QueryValueEx=query))
    monkeypatch.setattr(i18n, "CONFIG_PATH", str(tmp_path / "none.json"))
    monkeypatch.setattr(i18n, "system_language", lambda: "pl")
    monkeypatch.setattr(sys, "argv", ["x"])
    assert i18n._initial() == "uk"
    got["v"] = None
    assert i18n._initial() == "pl"


def test_extra_languages_are_complete_and_equal():
    """Кожен ключ шару перекладено всіма чотирма мовами; нотатки оновлення цими мовами — англійською."""
    import updater
    keys = [set(d) for d in i18n.EXTRA.values()]
    assert len(keys) == 4 and all(k == keys[0] for k in keys) and all(v for d in i18n.EXTRA.values() for v in d.values())
    old = i18n.LANG
    try:
        i18n.set_language("pl")
        assert updater.clean_notes("Українською\n<details><summary>English</summary>\nIn English\n</details>") == "In English"
    finally:
        i18n.set_language(old)
