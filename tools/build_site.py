"""
OptimaX — збирання сайту для GitHub Pages: окрема статична сторінка для кожної мови.

Чому так. site/index.html малює текст скриптом і вибирає мову за navigator.language. Пошуковий робот
(Googlebot — en-US) бачив або порожні заголовки, або англійський текст під <html lang="uk"> і українським
описом, тож українською сайт майже не знаходився. Тут той самий словник T зі сторінки розбирається
на етапі збирання, і кожна мова отримує готову сторінку з текстом у HTML:

  index.html — українська (канонічна, x-default)
  en.html    — англійська

Плюс для пошуку: власні <title> і опис для кожної мови, canonical, hreflang, Open Graph і Twitter,
структуровані дані schema.org (SoftwareApplication), sitemap.xml і robots.txt. Скрипт на сторінці лишається: на
зібраній сторінці мову задає адреса, а кнопки UA/EN переходять на сторінку іншої мови.

Документація (docs/uk, docs/en) теж стає сторінками сайту — guide.html, faq.html, tweaks.html… (англійські — в en/): до
цього вона жила лише на GitHub, і запити на кшталт «вимкнути паркування ядер» вели не сюди. Для ШІ-помічників —
llms.txt (короткий зміст) і llms-full.txt (уся документація одним файлом).

Запуск: python tools/build_site.py <тека-джерела> <тека-сайту> [releases.json]   (у .github/workflows/pages.yml)
releases.json — відповідь GitHub API /releases: справжні версія й кількість завантажень одразу в HTML (робот скрипта не
чекає). Потрібен пакет markdown.
"""
from __future__ import annotations

import datetime
import html
import json
import os
import re
import sys

# 7.7: сайт переїхав на власний домен (Settings → Pages → Custom domain); старі адреси github.io GitHub перенаправляє сам
# 7.8: піддомен optimax.x44to.xyz (DNS у Cloudflare); x44to.xyz і www редіректом 301 ведуть сюди
BASE = "https://optimax.x44to.xyz/"
REPO = "https://github.com/hatogg/OptimaX-by-X44TO"

LANGS = {
    "uk": dict(
        file="index.html", url=BASE, locale="uk_UA", image="social-preview-uk.png", nav="Розділи",
        title="OptimaX — безкоштовний оптимізатор Windows 10 і 11 для ігор",
        desc="Безкоштовний оптимізатор Windows 10 і 11 для ігор: план під ваше залізо, тест FPS до і після, "
             "FPS-оверлей і відкат змін. Відкритий код, українською."),
    "en": dict(
        file="en.html", url=BASE + "en.html", locale="en_US", image="social-preview-en.png", nav="Sections",
        title="OptimaX — free Windows 10 & 11 optimizer for gaming",
        desc="Free, open-source Windows 10 and 11 optimizer for gaming: a plan for your hardware, before/after "
             "FPS tests, an FPS overlay and rollback."),
}
DEFAULT = "uk"
INDEXNOW_KEY = "7d1f0c5e9b3a4c62a8e4d2f6b0c79e15"  # відкритий за задумом: файл <ключ>.txt на сайті підтверджує власника

# Сторінки з docs/<мова>/<ім'я>.md: (title, опис). Решта документів (development.md) лишається на GitHub
DOCS = {
    "guide": dict(
        uk=("Посібник OptimaX: оптимізація Windows 10 і 11 для ігор",
            "Як користуватися OptimaX: режими й профілі, розумна оптимізація із замірами FPS, діагностика фризів, "
            "аварійний відкат, блок реклами й ігри на P106."),
        en=("OptimaX guide: optimizing Windows 10 & 11 for gaming",
            "How to use OptimaX: modes and profiles, smart optimization with FPS tests, freeze diagnostics, emergency "
            "rollback, ad blocking and gaming on a P106.")),
    "tweaks": dict(
        uk=("Усі оптимізації Windows в OptimaX: що робить кожна і чи є відкат",
            "Повний перелік оптимізацій Windows 10 і 11: паркування ядер, HAGS, Game Bar, VBS, таймер, служби, "
            "приватність. Що робить кожна, ризик і відкат."),
        en=("Every Windows tweak in OptimaX: what it does and rollback",
            "Full list of Windows 10 and 11 tweaks: core parking, HAGS, Game Bar, VBS, timer, services, privacy. What "
            "each one does, its risk and whether it can be undone.")),
    "faq": dict(
        uk=("Часті питання про OptimaX: безпека, SmartScreen, відкат",
            "Чи це вірус, чому SmartScreen пише «Невідомий видавець», як усе повернути, що робити, якщо Windows не "
            "завантажується, і чому ПК зависає."),
        en=("OptimaX FAQ: safety, SmartScreen and rollback",
            "Is it a virus, why SmartScreen says “Unknown publisher”, how to undo everything, what to do if Windows "
            "won't start, and why a PC freezes.")),
    "hardware-center": dict(
        uk=("Тест ПК, датчики й FPS-оверлей: інструменти OptimaX",
            "Тест процесора, пам'яті, диска й відеопам'яті, температури, SMART, затримки DPC і FPS-оверлей без "
            "ін'єкції в гру — безкоштовно в OptimaX."),
        en=("PC tests, sensors and FPS overlay: OptimaX tools",
            "CPU, RAM, disk and VRAM tests, temperatures, SMART, DPC latency and an FPS overlay that injects nothing "
            "into the game, free in OptimaX.")),
    "code-signing": dict(
        uk=("Приватність і перевірка файлів OptimaX",
            "Які дані OptimaX надсилає й коли, хто збирає релізи та як перевірити інсталятор за SHA-256."),
        en=("OptimaX privacy and file verification",
            "What data OptimaX sends and when, who builds the releases and how to check the installer by SHA-256.")),
}
DOC_NAV = {"uk": {"guide": "Посібник", "tweaks": "Усі оптимізації", "faq": "Часті питання",
                  "hardware-center": "Тести й датчики", "code-signing": "Приватність"},
           "en": {"guide": "Guide", "tweaks": "All tweaks", "faq": "FAQ", "hardware-center": "Tests & sensors",
                  "code-signing": "Privacy"}}


def doc_path(name: str, lang: str) -> str:
    return f"{name}.html" if lang == DEFAULT else f"{lang}/{name}.html"


def doc_url(name: str, lang: str) -> str:
    return BASE + doc_path(name, lang)


# ───────────────────────── розбір словника T (літерал JavaScript) ─────────────────────────
class JsLiteralError(ValueError):
    pass


def _skip(s: str, i: int) -> int:
    """Пропуск пробілів і коментарів."""
    while i < len(s):
        if s[i].isspace():
            i += 1
        elif s.startswith("//", i):
            j = s.find("\n", i)
            i = len(s) if j < 0 else j + 1
        elif s.startswith("/*", i):
            j = s.find("*/", i + 2)
            if j < 0:
                raise JsLiteralError("unterminated comment")
            i = j + 2
        else:
            break
    return i


def _string(s: str, i: int):
    q = s[i]
    j = i + 1
    while j < len(s):
        if s[j] == "\\":
            j += 2
            continue
        if s[j] == q:
            body = s[i + 1:j]
            if q == "'":
                body = body.replace('\\\'', "'").replace('"', '\\"')
            try:
                return json.loads('"' + body + '"'), j + 1
            except json.JSONDecodeError as e:
                raise JsLiteralError(f"bad string at {i}: {e}") from e
        if s[j] == "\n":
            break
        j += 1
    raise JsLiteralError(f"unterminated string at {i}")


def parse_js_value(s: str, i: int = 0):
    """Літерал JS з об'єктів, масивів, рядків у лапках, чисел, true/false/null -> (значення, кінець)."""
    i = _skip(s, i)
    if i >= len(s):
        raise JsLiteralError("unexpected end")
    c = s[i]
    if c == "{":
        out, i = {}, _skip(s, i + 1)
        while True:
            if i < len(s) and s[i] == "}":
                return out, i + 1
            if s[i] in "\"'":
                key, i = _string(s, i)
            else:
                m = re.compile(r"[A-Za-z_$][\w$]*").match(s, i)
                if not m:
                    raise JsLiteralError(f"bad key at {i}")
                key, i = m.group(0), m.end()
            i = _skip(s, i)
            if i >= len(s) or s[i] != ":":
                raise JsLiteralError(f"expected ':' at {i}")
            out[key], i = parse_js_value(s, i + 1)
            i = _skip(s, i)
            if i < len(s) and s[i] == ",":
                i = _skip(s, i + 1)
            elif i < len(s) and s[i] == "}":
                continue
            else:
                raise JsLiteralError(f"expected ',' or '}}' at {i}")
    if c == "[":
        out, i = [], _skip(s, i + 1)
        while True:
            if i < len(s) and s[i] == "]":
                return out, i + 1
            v, i = parse_js_value(s, i)
            out.append(v)
            i = _skip(s, i)
            if i < len(s) and s[i] == ",":
                i = _skip(s, i + 1)
            elif i < len(s) and s[i] == "]":
                continue
            else:
                raise JsLiteralError(f"expected ',' or ']' at {i}")
    if c in "\"'":
        return _string(s, i)
    m = re.compile(r"-?\d+(\.\d+)?").match(s, i)
    if m:
        return (float(m.group(0)) if m.group(1) else int(m.group(0))), m.end()
    m = re.compile(r"(true|false|null)\b").match(s, i)
    if m:
        return {"true": True, "false": False, "null": None}[m.group(1)], m.end()
    raise JsLiteralError(f"unexpected {c!r} at {i}")


def extract_dict(page: str) -> dict:
    m = re.search(r"\bconst T\s*=\s*", page)
    if not m:
        raise JsLiteralError("const T not found")
    t, _ = parse_js_value(page, m.end())
    if not isinstance(t, dict) or not all(isinstance(t.get(l), dict) for l in LANGS):
        raise JsLiteralError("T must have uk and en dictionaries")
    return t


# ───────────────────────── сторінка мови ─────────────────────────
def esc(s) -> str:
    return html.escape(str(s), quote=True)


def icon(name: str) -> str:
    """Значок зі спрайта на сторінці (#i-…), як icon() у скрипті."""
    return f'<svg class="ic" aria-hidden="true"><use href="#i-{esc(name)}"/></svg>'


AUTHOR = {"@type": "Person", "@id": BASE + "#x44to", "name": "X44TO", "url": "https://github.com/hatogg",
          "sameAs": ["https://github.com/hatogg", "https://t.me/OptimaX_by_X44TO"]}


def ld_script(graph: list) -> str:
    raw = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=1)
    return '<script type="application/ld+json">\n' + raw.replace("</", "<\\/") + "\n</script>\n"


def faq_ld(url: str, lang: str, items: list) -> dict:
    """items — [(питання, відповідь)], які справді видно на цій сторінці."""
    return {"@type": "FAQPage", "@id": url + "#faq", "inLanguage": lang, "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]}


def head_block(lang: str, t: dict, rel: dict = None) -> str:
    m = LANGS[lang]
    rel = rel or {}
    alts = "".join(f'<link rel="alternate" hreflang="{l}" href="{LANGS[l]["url"]}">\n' for l in LANGS)
    alts += f'<link rel="alternate" hreflang="x-default" href="{LANGS[DEFAULT]["url"]}">\n'
    other = [LANGS[l]["locale"] for l in LANGS if l != lang]
    app = {
        "@type": "SoftwareApplication",
        "@id": BASE + "#app",
        "name": "OptimaX",
        "alternateName": "OptimaX by X44TO",
        "description": m["desc"],
        "url": m["url"],
        "applicationCategory": "UtilitiesApplication",
        "operatingSystem": "Windows 10, Windows 11",
        "downloadUrl": REPO + "/releases/latest",
        "installUrl": REPO + "/releases/latest",
        "releaseNotes": REPO + "/releases/latest",
        "softwareRequirements": t.get("req", ""),
        "featureList": [f"{x[1]}: {x[2]}" for x in t.get("f") or []],
        "softwareHelp": doc_url("guide", lang),
        "license": "https://www.gnu.org/licenses/agpl-3.0.html",
        "isAccessibleForFree": True,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        "inLanguage": list(LANGS),
        **({"softwareVersion": rel["version"], "dateModified": rel["date"]} if rel.get("version") else {}),
        "image": BASE + "assets/logo.png",
        "screenshot": f"{BASE}screens/{lang}/home.webp",
        "author": AUTHOR,
        "sameAs": [REPO, "https://t.me/OptimaX_by_X44TO"],
    }
    site = {"@type": "WebSite", "@id": BASE + "#site", "url": BASE, "name": "OptimaX", "inLanguage": list(LANGS),
            "publisher": {"@id": AUTHOR["@id"]}}
    ld = ld_script([app, site, faq_ld(m["url"], lang, [tuple(x) for x in t.get("q") or []])])
    return (
        f'<title>{esc(m["title"])}</title>\n'
        f'<meta name="description" content="{esc(m["desc"])}">\n'
        f'<meta name="robots" content="index, follow, max-image-preview:large">\n'
        f'<link rel="canonical" href="{m["url"]}">\n'
        f"{alts}"
        f'<meta property="og:type" content="website">\n'
        f'<meta property="og:site_name" content="OptimaX">\n'
        f'<meta property="og:title" content="{esc(m["title"])}">\n'
        f'<meta property="og:description" content="{esc(m["desc"])}">\n'
        f'<meta property="og:url" content="{m["url"]}">\n'
        f'<meta property="og:image" content="{BASE}assets/{m["image"]}">\n'
        f'<meta property="og:locale" content="{m["locale"]}">\n'
        + "".join(f'<meta property="og:locale:alternate" content="{o}">\n' for o in other) +
        f'<meta name="twitter:card" content="summary_large_image">\n'
        f'<meta name="twitter:title" content="{esc(m["title"])}">\n'
        f'<meta name="twitter:description" content="{esc(m["desc"])}">\n'
        f'<meta name="twitter:image" content="{BASE}assets/{m["image"]}">\n'
        + ld)


HEAD_TAGS = re.compile(
    r'[ \t]*(<title>.*?</title>|<meta\s+(name="(description|robots|twitter:[\w:]+)"|property="og:[\w:]+")[^>]*>|'
    r'<link\s+rel="(canonical|alternate)"[^>]*>|<script type="application/ld\+json">.*?</script>)[ \t]*\n?', re.S)


def render(page: str, lang: str, t_all: dict, rel: dict = None) -> str:
    t = t_all[lang]
    m = LANGS[lang]
    out = HEAD_TAGS.sub("", page)
    out = re.sub(r'(<meta name="viewport"[^>]*>\n)', lambda g: g.group(1) + head_block(lang, t, rel), out, count=1)
    out = re.sub(r"<html[^>]*>", f'<html lang="{lang}" data-lang="{lang}">', out, count=1)

    # текст елементів із data-t (як apply() у скрипті, але одразу в HTML)
    def fill(g):
        key = g.group(3)
        val = t.get(key)
        return g.group(1) + (esc(val) if isinstance(val, str) else "") + g.group(4)
    out = re.sub(r'(<(\w+)\b[^>]*\sdata-t="(\w+)"[^>]*>)\s*(</\2>)', fill, out)

    # списки можливостей, питання, вкладки зі скриншотами
    for g in ("fg1", "fg2", "fg3"):
        items = "".join(f'<div class="tile"><i class="chip">{icon(ic)}</i><dt>{esc(title)}</dt><dd>{esc(d)}</dd></div>'
                        for grp, title, d, ic in t.get("f") or [] if grp == g)
        out = re.sub(rf'(<dl class="tiles" id="{g}">)\s*(</dl>)', lambda x: x.group(1) + items + x.group(2), out, count=1)
    faq = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in t.get("q") or [])
    out = re.sub(r'(<div id="faq-list">)\s*(</div>)', lambda x: x.group(1) + faq + x.group(2), out, count=1)
    tabs = t.get("tabs") or []
    if tabs:
        btns = "".join(
            f'<button type="button" role="tab" id="tab-{esc(i)}" aria-selected="{"true" if n == 0 else "false"}" '
            f'aria-controls="shot-panel" tabindex="{0 if n == 0 else -1}">{icon(ic)}{esc(name)}</button>'
            for n, (i, name, _cap, ic) in enumerate(tabs))
        out = re.sub(r'(<div class="tabs" role="tablist" id="tabs">)\s*(</div>)', lambda x: x.group(1) + btns + x.group(2),
                     out, count=1)
        sid, sname, scap, _ic = tabs[0]
        out = re.sub(r'<img id="shot" src="[^"]*" alt="[^"]*"',
                     f'<img id="shot" src="screens/{lang}/{esc(sid)}.webp" alt="{esc(sname)}: {esc(scap)}"', out, count=1)
        out = re.sub(r'<img id="hero-shot" src="[^"]*" alt="[^"]*"',
                     f'<img id="hero-shot" src="screens/{lang}/home.webp" alt="{esc(sname)}"', out, count=1)
        out = re.sub(r'(<p class="caption" id="caption"[^>]*>)\s*(</p>)', lambda x: x.group(1) + esc(scap) + x.group(2),
                     out, count=1)
    out = re.sub(r'href="doc:([\w-]+)"', lambda x: f'href="{doc_path(x.group(1), lang)}"', out)
    if rel:  # справжні числа — одразу в HTML: робот і ШІ читають сторінку без скрипта
        out = re.sub(r'(<b id="st-ver">)[^<]*', lambda x: x.group(1) + esc(rel["version"]), out, count=1)
        if rel["downloads"]:
            n = f"{rel['downloads']:,}".replace(",", "\u00a0" if lang == "uk" else ",")
            out = re.sub(r'(<b id="st-dl">)[^<]*', lambda x: x.group(1) + n, out, count=1)
    out = re.sub(r'(<nav class="links" aria-label=")[^"]*(")', lambda x: x.group(1) + m["nav"] + x.group(2), out, count=1)
    return out


# ───────────────────────── документація ─────────────────────────
def slug(text: str, sep: str = "-") -> str:
    """Якір заголовка, як на GitHub, — посилання всередині документів лишаються робочими."""
    return re.sub(r"[^\w\- ]", "", re.sub(r"<[^>]+>", "", text).lower()).strip().replace(" ", sep)


def doc_link(href: str, lang: str) -> str:
    """Посилання з docs/<мова>/x.md -> адреса на сайті, а чого на сайті немає — на GitHub."""
    if re.match(r"[a-z]+:|#", href):
        return href
    path, _, anchor = href.partition("#")
    path = os.path.normpath(os.path.join("docs", lang, path)).replace(os.sep, "/")
    tail = "#" + anchor if anchor else ""
    if path in ("README.md", "README.en.md"):
        return LANGS[lang]["url"]
    m = re.fullmatch(r"docs/(\w+)/([\w-]+)\.md", path)
    if m and m.group(2) in DOCS:
        return doc_url(m.group(2), m.group(1)) + tail
    return f"{REPO}/blob/main/{path}{tail}"


def read_doc(root: str, name: str, lang: str) -> str:
    """Текст документа без рядка навігації GitHub під заголовком."""
    with open(os.path.join(root, "docs", lang, name + ".md"), encoding="utf-8") as f:
        text = f.read()
    text = re.sub(r"\A(# .*\n)\s*\[←[^\n]*\n", r"\1", text)
    if name == "faq":  # «**Питання?** Відповідь» — у заголовок: так його бачать і пошук, і людина в змісті
        text = re.sub(r"^\*\*(.+?)\*\* +", r"## \1\n\n", text, flags=re.M)
    return text


def plain(md: str) -> str:
    md = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", md)
    return re.sub(r"\s+", " ", re.sub(r"[*`]", "", md)).strip()


def faq_items(text: str) -> list:
    return [(plain(q), plain(a)) for q, a in re.findall(r"^## (.+)\n\n((?:.+\n?)+)", text, re.M)]


def doc_page(root: str, name: str, lang: str, date: str, css: str) -> str:
    import markdown
    text = read_doc(root, name, lang)
    title, desc = DOCS[name][lang]
    url, up = doc_url(name, lang), "" if lang == DEFAULT else "../"
    text = re.sub(r"(\]\()([^)\s]+)(\))", lambda g: g.group(1) + doc_link(g.group(2), lang) + g.group(3), text)
    body = markdown.markdown(text, extensions=["tables", "toc", "sane_lists", "fenced_code"], tab_length=2,
                             extension_configs={"toc": {"slugify": slug}})
    body = body.replace("<table>", '<div class="tbl"><table>').replace("</table>", "</table></div>")
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", body).group(1)
    alts = "".join(f'<link rel="alternate" hreflang="{l}" href="{doc_url(name, l)}">\n' for l in LANGS)
    alts += f'<link rel="alternate" hreflang="x-default" href="{doc_url(name, DEFAULT)}">\n'
    graph = [{"@type": "TechArticle", "@id": url + "#article", "headline": title, "description": desc, "url": url,
              "inLanguage": lang, "dateModified": date, "author": AUTHOR, "about": {"@id": BASE + "#app"},
              "isPartOf": {"@id": BASE + "#site"}},
             {"@type": "BreadcrumbList", "itemListElement": [
                 {"@type": "ListItem", "position": 1, "name": "OptimaX", "item": LANGS[lang]["url"]},
                 {"@type": "ListItem", "position": 2, "name": DOC_NAV[lang][name], "item": url}]}]
    if name == "faq":
        graph.append(faq_ld(url, lang, faq_items(read_doc(root, name, lang))))
    nav = "".join(f'<a href="{doc_url(n, lang)}"{" aria-current=page" if n == name else ""}>{esc(cap)}</a>'
                  for n, cap in DOC_NAV[lang].items())
    other = next(l for l in LANGS if l != lang)
    get = "Завантажити безкоштовно" if lang == "uk" else "Download for free"
    upd = "Оновлено" if lang == "uk" else "Updated"
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index, follow, max-image-preview:large">
<link rel="canonical" href="{url}">
{alts}<meta property="og:type" content="article">
<meta property="og:site_name" content="OptimaX">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}assets/{LANGS[lang]["image"]}">
<meta property="og:locale" content="{LANGS[lang]["locale"]}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0F0F10">
<link rel="icon" type="image/png" href="{up}assets/logo.png">
{ld_script(graph)}<style>
{css.replace('url("fonts/', f'url("{up}fonts/')}</style>
</head>
<body>
<header><div class="bar">
<a class="brand" href="{LANGS[lang]["url"]}"><img src="{up}assets/logo.png" alt="" width="32" height="32"><b>OptimaX</b></a>
<nav aria-label="{LANGS[lang]["nav"]}">{nav}</nav>
<a class="lang" hreflang="{other}" href="{doc_url(name, other)}">{"EN" if other == "en" else "UA"}</a>
</div></header>
<main>
<article>
{body}
</article>
<p class="get"><a href="{REPO}/releases/latest">{get}</a> <span>{esc(plain(h1))} · {upd} {date}</span></p>
</main>
</body>
</html>
"""


# ───────────────────────── llms.txt ─────────────────────────
def llms(root: str, t_all: dict, rel: dict = None) -> tuple:
    """(llms.txt, llms-full.txt) — для ШІ-помічників: що це, перевірні факти, посилання й уся документація англійською та
    українською. Факти — ті самі, що на сторінці."""
    t = t_all["en"]
    head = ["# OptimaX", "", f"> {t['lead']}", "", "Facts:", "",
            f"- Requirements: {t['req']}", "- Price: free, no ads, no paid features. License: GNU AGPL-3.0.",
            *([f"- Latest stable version: {rel['version']} ({rel['date']})."] if rel else []),
            f"- Author: X44TO. Source code and releases: {REPO}",
            "- Interface languages: Ukrainian, English, French, Chinese, Hindi, Polish.", ""]
    out = head + ["## Documentation", ""]
    for lang, word in (("en", "English"), ("uk", "Ukrainian")):
        out += [f"- [{DOCS[n][lang][0]}]({doc_url(n, lang)}): {DOCS[n][lang][1]}" for n in DOCS]
        out += [f"- [{LANGS[lang]['title']}]({LANGS[lang]['url']}): home page, {word}"]
    out += ["", "## FAQ", ""] + [f"- {q} {a}" for q, a in t["q"]] + [""]
    full = head + ["## FAQ", ""] + [f"### {q}\n\n{a}\n" for q, a in t["q"]]
    for lang in ("en", "uk"):
        for n in DOCS:
            text = re.sub(r"(\]\()([^)\s]+)(\))", lambda g, l=lang: g.group(1) + doc_link(g.group(2), l) + g.group(3),
                          read_doc(root, n, lang))
            full += ["", "---", "", f"Source: {doc_url(n, lang)}", "", text.strip(), ""]
    return "\n".join(out), "\n".join(full)


def release_info(path: str):
    """{version, date, downloads} з відповіді GitHub API /releases; рахунок — як у скрипті сторінки."""
    if not path:
        return None
    with open(path, encoding="utf-8") as f:
        items = json.load(f)
    stable = next((r for r in items if not r.get("draft") and not r.get("prerelease")), None)
    if not stable or not re.fullmatch(r"v\d+(\.\d+)+", stable.get("tag_name") or ""):
        return None
    total = sum(a.get("download_count") or 0 for r in items for a in r.get("assets") or []
                if re.search(r"\.(exe|zip)$", a.get("name") or "", re.I))
    return dict(version=stable["tag_name"][1:], date=(stable.get("published_at") or "")[:10], downloads=total)


def sitemap(date: str) -> str:
    out = []
    for urls in [{l: LANGS[l]["url"] for l in LANGS}] + [{l: doc_url(n, l) for l in LANGS} for n in DOCS]:
        alts = "".join(f'    <xhtml:link rel="alternate" hreflang="{l}" href="{u}"/>\n' for l, u in urls.items())
        alts += f'    <xhtml:link rel="alternate" hreflang="x-default" href="{urls[DEFAULT]}"/>\n'
        out += [f'  <url>\n    <loc>{u}</loc>\n    <lastmod>{date}</lastmod>\n{alts}  </url>\n' for u in urls.values()]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
            f"{''.join(out)}</urlset>\n")


def robots() -> str:
    return f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n"


def build(src_dir: str, out_dir: str, date: str = None, releases: str = None) -> list:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    date = date or datetime.date.today().isoformat()
    with open(os.path.join(src_dir, "index.html"), encoding="utf-8") as f:
        page = f.read()
    with open(os.path.join(src_dir, "doc.css"), encoding="utf-8") as f:
        css = f.read()
    t = extract_dict(page)
    rel = release_info(releases)
    files = {m["file"]: render(page, lang, t, rel) for lang, m in LANGS.items()}
    files.update({doc_path(n, l): doc_page(root, n, l, date, css) for n in DOCS for l in LANGS})
    files["llms.txt"], files["llms-full.txt"] = llms(root, t, rel)
    files.update({"sitemap.xml": sitemap(date), "robots.txt": robots(), INDEXNOW_KEY + ".txt": INDEXNOW_KEY})
    for name, text in files.items():
        path = os.path.join(out_dir, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return [os.path.join(out_dir, n) for n in files]


def indexnow() -> dict:
    """Тіло запиту IndexNow: Bing (з нього бере джерела й частина ШІ-помічників) дізнається про зміни одразу."""
    urls = [m["url"] for m in LANGS.values()] + [doc_url(n, l) for n in DOCS for l in LANGS]
    return {"host": BASE.split("/")[2], "key": INDEXNOW_KEY, "urlList": urls}


if __name__ == "__main__":
    if sys.argv[1:] == ["--indexnow"]:
        print(json.dumps(indexnow()))
        sys.exit()
    if len(sys.argv) not in (3, 4):
        sys.exit("usage: build_site.py <site-src-dir> <out-dir> [releases.json] | --indexnow")
    for p in build(sys.argv[1], sys.argv[2], releases=sys.argv[3] if len(sys.argv) > 3 else None):
        print("wrote", p)
