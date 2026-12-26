"""7.9 (аудит): згода на анонімні результати, ліцензії в архівах релізу, числа в документації, переклади, мова."""
import importlib.util
import json
import os
import re
import sys
import zipfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from _util import ROOT  # noqa: E402

sys.path.insert(0, ROOT)
import optimax_path  # noqa: E402,F401
import engine as E  # noqa: E402
import features as F  # noqa: E402
import i18n  # noqa: E402
import telemetry as TM  # noqa: E402


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


def test_old_consent_is_asked_again_and_old_refusal_stays(monkeypatch):
    import ui_kit as UK
    asked, sent, answer = [], [], [False]
    monkeypatch.setattr(TM, "RELAY_URL", "https://relay.example/v1/result")
    monkeypatch.setattr(UK.Ask, "ask", staticmethod(lambda *a, **k: asked.append(a[2]) or answer[0]))
    real_send = TM.send
    monkeypatch.setattr(TM, "send", lambda p, log=None: sent.append(p))
    main = type("M", (), {"hw": {"cpu": "i5"}})()
    data = {"base": {"avg": 100}, "final": {"avg": 110}}
    opened = []
    monkeypatch.setattr(TM.urllib.request, "urlopen", lambda *a, **k: opened.append(1))
    monkeypatch.setattr(E, "IS_WIN", True)
    monkeypatch.setattr(E, "DRY_RUN", False)
    try:
        F.CFG["share_results"] = True  # згода 7.6–7.8
        assert TM.consent() is None  # і перемикач у «Налаштуваннях» — вимкнений
        real_send({"v": 1}).join(10)
        assert not opened, "nothing goes out before the new answer"
        TM.offer(main, "smart", data)
        assert len(asked) == 1 and '"laptop": false' in asked[0] and '"reverted"' in asked[0] and not sent
        assert TM.consent() is False
        TM.offer(main, "smart", data)
        assert len(asked) == 1 and not sent
        F.CFG["share_results"], answer[0] = True, True
        TM.offer(main, "smart", data)
        TM.offer(main, "smart", data)
        assert len(asked) == 2 and len(sent) == 2 and TM.consent() is True
        assert json.loads(json.dumps(F.CFG["share_results"])) == F.CFG["share_results"]
        for junk in (1, 99, 2.0, "yes", None):
            F.CFG["share_results"] = junk
            assert TM.consent() is None, junk
        F.CFG["share_results"] = False
        assert TM.consent() is False
    finally:
        F.CFG["share_results"] = None


def test_roll_back_is_never_called_cancel():
    old = i18n.LANG
    try:
        for lang, _ in i18n.LANGS:
            i18n.set_language(lang)
            for key in ("trial.revert", "mouse.win.undo", "gp.undo"):
                assert i18n.tr(key) != i18n.tr("btn.cancel"), (lang, key)
    finally:
        i18n.set_language(old)


def test_visible_library_and_trial_strings_are_translated():
    keys = ["lib.never", "lib.fps_last", "lib.fps_title", "lib.fps_none", "lib.fps_need_pm", "lib.sessions",
            "v78m.nofile", "v78m.applied", "v78m.done",
            "v78m.n", "v78m.running", "v78p.state_quality", "v79.fps_change",
            "v79.fps_same", "v79.fps_scenes", "v79.fps_avg", "v79.fps_low",
            "v79.fps_prof", "v79.fps_noprof", "trial.title",
            "trial.active", "trial.decide", "trial.ask_t", "trial.ask_d", "trial.keep", "trial.revert"]
    keys += [k for k in i18n.STR if k.startswith("v78p.ask.")]
    for lang, d in i18n.EXTRA.items():
        assert not [k for k in keys if k not in d], lang
    assert "安全问题" not in i18n.EXTRA["zh"]["hc.fix_all"]  # «проблеми безпеки», а не «безпечне»
    assert "Szybk" in i18n.EXTRA_TW["pl"]["remove_quickassist"][0]


def _release():
    spec = importlib.util.spec_from_file_location("release_py_docs", os.path.join(ROOT, "packaging", "release.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_dxvk_archive_carries_its_licence(monkeypatch, tmp_path):
    import io
    import tarfile
    R = _release()
    arc = tmp_path / "dxvk-2.6.2.tar.gz"
    with tarfile.open(arc, "w:gz") as t:
        for d in R.DXVK_DIRS.values():
            for n in R.DXVK_FILES:
                ti = tarfile.TarInfo(f"dxvk-2.6.2/{d}/{n}")
                ti.size = 2
                t.addfile(ti, io.BytesIO(b"MZ"))
    monkeypatch.setattr(R, "_release_asset", lambda *a: (str(arc), "2.6.2", "v2.6.2", "0" * 64))
    with zipfile.ZipFile(R.build_dxvk(str(tmp_path / "o"))) as z:
        text = z.read("LICENSE.txt").decode("utf-8")
    assert "Philip Rebohle" in text and "provided 'as-is'" in text
    src = read("packaging", "release.py")
    assert 'z.writestr("LICENSE.txt", MESA_LICENSE)' in src and "Permission is hereby granted" in R.MESA_LICENSE
    flat = " ".join(read("THIRD_PARTY_NOTICES.txt").split())
    for lic in (R.DXVK_LICENSE, R.MESA_LICENSE, "Copyright (C) 2017-2024 Intel Corporation"):
        assert " ".join(lic.split()) in flat


def test_notices_name_every_crate_we_link():
    """Нова бібліотека в Cargo.lock → її автор і ліцензія в THIRD_PARTY_NOTICES (крім тих, що лише для збірки)."""
    notes = read("THIRD_PARTY_NOTICES.txt")
    not_linked = {"optimax-sound", "autocfg", "rustversion", "proc-macro2", "quote", "syn", "unicode-ident",
                  "serde_derive", "redox_syscall", "libc"}  # макроси; останні два — не для Windows
    for name, ver in re.findall(r'name = "(.+?)"\nversion = "(.+?)"', read("native", "sound", "Cargo.lock")):
        if name not in not_linked and not name.startswith("symphonia") and (name, ver[0]) != ("bitflags", "2"):
            assert f"{name} {ver}" in notes, f"{name} {ver}"


def test_docs_say_the_same_numbers_as_the_catalog():
    live = [t for t in E.TWEAKS if not t.custom and not t.retired]
    n, g = len(live), len(E.GROUP_IDS)
    assert any(not t.reversible for t in live)
    for p, tweaks, groups in ((("README.md",), "оптимізацій у", "розділах"),
                              (("docs", "uk", "guide.md"), "оптимізацій у", "розділах"),
                              (("README.en.md",), "optimizations in", "sections"),
                              (("docs", "en", "guide.md"), "optimizations in", "sections")):
        assert set(re.findall(rf"(\d+) {tweaks} (\d+) {groups}", read(*p))) == {(str(n), str(g))}, p
    site = read("site", "index.html")
    for lie in ("кожна з відкатом", "each with rollback", "every tweak is applied", "кожен твік застосовується"):
        assert lie not in site
    assert "**кожен** твік" not in read("README.md") and "**every** tweak" not in read("README.en.md")


def test_privacy_table_lists_every_host():
    for lang in ("uk", "en"):
        t = read("docs", lang, "code-signing.md")
        ids = "id прибраних змін" if lang == "uk" else "ids of removed changes"
        assert all(x in t for x in ("UnhobbleX", "WinGet", "download.microsoft.com", "VID/PID", ids)), lang


def test_release_stops_without_unhobblex_and_smoke_checks_sound(tmp_path):
    wf = read(".github", "workflows", "release.yml")
    check, create = wf.index('compgen -G "dist/OptimaX-UnhobbleX-*.zip"'), wf.index("gh release create")
    assert check < create and "exit 1" in wf[check:create]
    ps = read("tests", "windows", "smoke_install.ps1")
    assert all(f in ps for f in ("optimax_sound.dll", "optimax-sound.exe", r"soundengine\EqualizerAPO.dll"))


def test_whats_new_strings_exist():
    import whatsnew as WN
    assert {"wn.790.langs", "wn.790.defender"} <= set(WN.NOTES["7.9.0"])
    assert all(k in i18n.STR for k in WN.NOTES["7.9.0"])


def test_language_card_paints_only_the_name_and_fits():
    """1100×720: по три картки в ряд (~290 px), під назвою нічого — друге речення обрізалося."""
    from PyQt6.QtGui import QFontMetrics
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    import ui_kit as UK
    assert 'OptionCard(name, "")' in read("src", "pages", "pages_tools.py")
    fm = QFontMetrics(UK.make_font(14, UK.QFont.Weight.Medium))
    assert max(fm.horizontalAdvance(n) for _, n in i18n.LANGS) <= 290 - 64
    c = UK.OptionCard("Українська", "")
    c.setMinimumHeight(48)
    c.resize(142, 48)
    img = c.grab().toImage()
    ink = [y for y in range(4, 44) for x in range(52, 126) if img.pixelColor(x, y) != img.pixelColor(134, 24)]
    assert ink and abs((min(ink) + max(ink)) / 2 - 24) <= 4, "the name is centred, not in the first line of two"
    assert app is not None
