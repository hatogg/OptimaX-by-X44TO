"""Переклади: три мови для кожного рядка, однакові {підстановки}, жодного ключа, якого немає в таблицях."""
import glob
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
    assert [c for c, _ in i18n.LANGS] == ["uk", "en"]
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
