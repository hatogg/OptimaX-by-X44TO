"""Збирання сайту (tools/build_site.py): текст у HTML для кожної мови, мітки для пошуковиків, sitemap."""
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_site as BS  # noqa: E402


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    rel = out / "releases.json"
    rel.write_text(json.dumps([
        dict(tag_name="v9.9.0-beta.1", prerelease=True, assets=[dict(name="a.exe", download_count=1000)]),
        dict(tag_name="v7.8.0", published_at="2026-12-19T22:00:30Z", assets=[
            dict(name="OptimaX-Setup-7.8.0.exe", download_count=500), dict(name="SHA256SUMS.txt", download_count=9)])]))
    files = BS.build(os.path.join(ROOT, "site"), str(out), date="2026-01-01", releases=str(rel))
    return {os.path.relpath(p, out).replace(os.sep, "/"): open(p, encoding="utf-8").read() for p in files}


def graph(page: str) -> dict:
    return {x["@type"]: x for x in json.loads(
        re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S).group(1))["@graph"]}


def test_js_literal_parser():
    v, end = BS.parse_js_value('{a: "x\\"y", "b": [1, 2.5, \'z\', true, null,], // c\n c: {d: []},}')
    assert v == {"a": 'x"y', "b": [1, 2.5, "z", True, None], "c": {"d": []}}
    with pytest.raises(BS.JsLiteralError):
        BS.parse_js_value('{a: "unterminated}')


def test_dictionaries_match():
    t = BS.extract_dict(open(os.path.join(ROOT, "site", "index.html"), encoding="utf-8").read())
    assert set(t["uk"]) == set(t["en"]), set(t["uk"]) ^ set(t["en"])
    for key in ("f", "q", "tabs"):
        assert len(t["uk"][key]) == len(t["en"][key]), key


@pytest.mark.parametrize("name,lang", [("index.html", "uk"), ("en.html", "en")])
def test_page_has_text_and_seo_tags(built, name, lang):
    s = built[name]
    m = BS.LANGS[lang]
    assert f'<html lang="{lang}" data-lang="{lang}">' in s
    # жодного порожнього елемента з data-t: пошуковик бачить текст без JavaScript
    assert not re.search(r'data-t="\w+"[^>]*>\s*</', s)
    assert re.search(r"<h1[^>]*>[^<]{10,}</h1>", s)
    assert s.count("<details>") >= 3 and s.count("<dt>") >= 6
    assert s.count("<title>") == 1 and f"<title>{BS.esc(m['title'])}</title>" in s
    assert s.count('name="description"') == 1
    assert f'<link rel="canonical" href="{m["url"]}">' in s
    for l in BS.LANGS:
        assert f'hreflang="{l}" href="{BS.LANGS[l]["url"]}"' in s
    assert 'hreflang="x-default"' in s
    g = graph(s)
    ld = g["SoftwareApplication"]
    assert ld["url"] == m["url"] and ld["offers"]["price"] == "0" and ld["softwareVersion"] == "7.8.0"
    assert '<b id="st-ver">7.8.0</b>' in s and re.search(r'<b id="st-dl">1.500</b>', s), "real numbers without JavaScript"
    for q in g["FAQPage"]["mainEntity"]:  # розмітка — лише те, що видно на сторінці
        assert BS.esc(q["name"]) in s and BS.esc(q["acceptedAnswer"]["text"]) in s
    assert "aggregateRating" not in ld  # без вигаданих оцінок
    assert f'src="screens/{lang}/' in s
    # 7.9: знімки й значки, на які посилається сторінка, справді є
    t = BS.extract_dict(open(os.path.join(ROOT, "site", "index.html"), encoding="utf-8").read())[lang]
    for i, _n, _c, ic in t["tabs"]:
        assert os.path.isfile(os.path.join(ROOT, "site", "screens", lang, i + ".webp")), i
        assert f'id="i-{ic}"' in s, ic
    assert all(f'id="i-{x[3]}"' in s for x in t["f"])
    assert len(m["title"]) <= 70 and len(m["desc"]) <= 170


def test_language_buttons_switch_pages(built):
    # на зібраній сторінці мова не береться з navigator.language (Googlebot — en-US)
    assert "const PAGE_LANG = document.documentElement.dataset.lang;" in built["index.html"]
    assert "let lang = PAGE_LANG ||" in built["index.html"]


def test_sitemap(built):
    root = ET.fromstring(built["sitemap.xml"])
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [e.text for e in root.findall("s:url/s:loc", ns)]
    assert locs == [BS.LANGS[l]["url"] for l in BS.LANGS] + [BS.doc_url(n, l) for n in BS.DOCS for l in BS.LANGS]
    assert set(BS.indexnow()["urlList"]) == set(locs) and built[BS.INDEXNOW_KEY + ".txt"] == BS.INDEXNOW_KEY


def test_every_page_and_anchor_exists(built):
    """Кожне посилання в межах сайту веде на зібрану сторінку, а якір — на наявний заголовок."""
    pages = {BS.BASE + ("" if n == "index.html" else n): s for n, s in built.items() if n.endswith(".html")}
    bad = []
    for url, s in pages.items():
        assert "doc:" not in re.sub(r"<script.*?</script>", "", s, flags=re.S)
        for href in re.findall(r'<a\b[^>]*?href="([^"]+)"', s):
            href = url.rsplit("/", 1)[0] + "/" + href if not re.match(r"[a-z]+:|#", href) else href
            target, _, anchor = (url + href if href.startswith("#") else href).partition("#")
            if target.startswith(BS.BASE) and target != BS.BASE + "vt.html" and (
                    target not in pages or anchor and f'id="{anchor}"' not in pages[target]):
                bad.append((url, href))
    assert not bad, bad


@pytest.mark.parametrize("lang", list(BS.LANGS))
@pytest.mark.parametrize("name", list(BS.DOCS))
def test_doc_pages(built, name, lang):
    s = built[BS.doc_path(name, lang)]
    title, desc = BS.DOCS[name][lang]
    assert len(title) <= 72 and 70 <= len(desc) <= 170
    assert s.count("<h1") == 1 and f'<link rel="canonical" href="{BS.doc_url(name, lang)}">' in s and f'<html lang="{lang}">' in s
    body = s[s.index("<article>"):s.index("</article>")]
    assert "**" not in re.sub(r"<code>.*?</code>", "", body) and "| ---" not in body and "←" not in body, "raw markdown"
    g = graph(s)
    assert g["TechArticle"]["url"] == BS.doc_url(name, lang) and g["BreadcrumbList"]
    if name == "faq":
        qs = [q["name"] for q in g["FAQPage"]["mainEntity"]]
        assert len(qs) >= 20 and len(qs) == body.count("<h2") and all(q["acceptedAnswer"]["text"] for q in
                                                                      g["FAQPage"]["mainEntity"])


def test_llms_txt(built):
    s = built["llms.txt"]
    assert s.startswith("# OptimaX\n\n> ") and "7.8.0" in s and "AGPL-3.0" in s
    assert all(BS.doc_url(n, l) in s for n in BS.DOCS for l in BS.LANGS)
    assert len(built["llms-full.txt"]) > 100_000 and "](guide.md" not in built["llms-full.txt"]


def test_number_of_optimizations_matches_the_catalog():
    """Число на сайті — те саме, що в переліку з коду програми (docs/*/tweaks.md)."""
    page = open(os.path.join(ROOT, "site", "index.html"), encoding="utf-8").read()
    for lang, word in (("uk", "оптимізац"), ("en", "optimizations")):
        n = re.search(rf"(\d+) {word}", open(os.path.join(ROOT, "docs", lang, "tweaks.md"), encoding="utf-8").read()).group(1)
        assert set(re.findall(rf"(\d{{3}}) {word}", page)) == {n} and f"<b>{n}</b>" in page


def test_privacy_link_per_language(built):
    assert 'href="code-signing.html" data-t="privacy_link"' in built["index.html"]
    assert 'href="en/code-signing.html" data-t="privacy_link"' in built["en.html"]
    assert "Чого OptimaX не робить" in built["index.html"] and "What OptimaX never does" in built["en.html"]


def test_robots_points_to_sitemap(built):
    assert BS.BASE.startswith("https://") and BS.BASE.endswith("/")
    assert f"Sitemap: {BS.BASE}sitemap.xml" in built["robots.txt"]


def test_workflows_are_valid_yaml():
    """Зламаний файл GitHub мовчки не запускає: сайт просто не оновлюється."""
    yaml = pytest.importorskip("yaml")
    folder = os.path.join(ROOT, ".github", "workflows")
    for name in os.listdir(folder):
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            assert yaml.safe_load(f)["jobs"], name
