"""
OptimaX — жива плашка VirusTotal для README (.github/workflows/virustotal.yml).

Чому так. Стара плашка була картинкою з вписаним текстом «0 загроз · 7.5.3» і посиланням на звіт старого
інсталятора: після кожного релізу вона брехала про версію. Тут береться інсталятор з releases/latest, його
SHA256 шукається у VirusTotal (якщо файлу там ще немає — завантажується на перевірку), і з результату
пишуться JSON для shields.io (endpoint-плашка) та vt.json з адресою звіту для optimax.x44to.xyz/vt.html.

Запуск: VT_API_KEY=... python3 tools/vt_badge.py <owner/repo> <тека-виводу>
        VT_API_KEY=... python3 tools/vt_badge.py --file <інсталятор>   (тестова збірка: лише результат, без плашки)
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import uuid

VT = "https://www.virustotal.com/api/v3"
ASSET = re.compile(r"^OptimaX-Setup-[\w.\-]+\.exe$")
SMALL = 32 * 1024 * 1024           # більші файли — через окрему адресу завантаження (обмеження VT API)
POLL, POLL_MAX = 30, 40            # безкоштовний ключ — 4 запити на хвилину; чекаємо до 20 хв
STALE = 7 * 24 * 3600              # аудит 7.8: звіт старший за тиждень — просимо VirusTotal перевірити знову
COLOR_OK, COLOR_BAD, COLOR_WAIT = "394EFF", "E5484D", "6B7280"


def req(url: str, *, key: str = "", data: bytes | None = None, ctype: str = "", method: str = "") -> bytes:
    h = {"User-Agent": "OptimaX-vt-badge"}
    if key:
        h["x-apikey"] = key
    gh = os.environ.get("GH_TOKEN", "").strip()
    if gh and url.startswith("https://api.github.com/"):   # лише GitHub API: токен не йде ні на VT, ні на CDN
        h["Authorization"] = f"Bearer {gh}"
    if ctype:
        h["Content-Type"] = ctype
    r = urllib.request.Request(url, data=data, headers=h, method=method or ("POST" if data else "GET"))
    with urllib.request.urlopen(r, timeout=300) as resp:
        return resp.read()


def latest_installer(repo: str) -> tuple[str, str]:
    rel = json.loads(req(f"https://api.github.com/repos/{repo}/releases/latest"))
    for a in rel.get("assets", []):
        if ASSET.match(a["name"]):
            return rel["tag_name"].lstrip("v"), a["browser_download_url"]
    sys.exit(f"У релізі {rel.get('tag_name')} немає інсталятора OptimaX-Setup-*.exe")


def vt_file(sha: str, key: str) -> dict | None:
    try:
        return json.loads(req(f"{VT}/files/{sha}", key=key))["data"]["attributes"]
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def vt_upload(name: str, blob: bytes, key: str) -> str:
    url = f"{VT}/files"
    if len(blob) > SMALL:
        url = json.loads(req(f"{VT}/files/upload_url", key=key))["data"]
    b = uuid.uuid4().hex
    body = (f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n'
            f"Content-Type: application/octet-stream\r\n\r\n").encode() + blob + f"\r\n--{b}--\r\n".encode()
    return json.loads(req(url, key=key, data=body, ctype=f"multipart/form-data; boundary={b}"))["data"]["id"]


def wait_analysis(aid: str, key: str) -> dict:
    for _ in range(POLL_MAX):
        time.sleep(POLL)
        a = json.loads(req(f"{VT}/analyses/{aid}", key=key))["data"]["attributes"]
        if a.get("status") == "completed":
            return a
    sys.exit("VirusTotal не закінчив перевірку за 20 хв — плашку не змінено, наступний запуск доперевірить")


def counts(stats: dict) -> tuple[int, int]:
    bad = stats.get("malicious", 0) + stats.get("suspicious", 0)
    return bad, bad + stats.get("undetected", 0) + stats.get("harmless", 0)


def scan_file(path: str, key: str) -> None:
    """Перевірити тестовий інсталятор до релізу: хто з антивірусів що сказав — у журнал."""
    with open(path, "rb") as f:
        blob = f.read()
    sha = hashlib.sha256(blob).hexdigest()
    print(f"{os.path.basename(path)}: {len(blob)} байт, sha256 {sha}")
    attrs = vt_file(sha, key)
    if not attrs or not counts(attrs.get("last_analysis_stats") or {})[1]:
        wait_analysis(vt_upload(os.path.basename(path), blob, key), key)
        attrs = vt_file(sha, key) or {}
    bad, total = counts(attrs.get("last_analysis_stats") or {})
    if not total:
        sys.exit("VirusTotal не повернув результатів")
    print(f"Результат: {bad}/{total}")
    for name, r in sorted((attrs.get("last_analysis_results") or {}).items()):
        if r.get("category") in ("malicious", "suspicious"):
            print(f"  {name}: {r.get('result')}")


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    repo, out = sys.argv[1], sys.argv[2]
    key = os.environ.get("VT_API_KEY", "").strip()
    if not key:
        sys.exit("Немає секрету VT_API_KEY: Settings → Secrets and variables → Actions → New repository secret")
    if repo == "--file":
        scan_file(out, key)
        return

    version, dl = latest_installer(repo)
    name = dl.rsplit("/", 1)[-1]
    blob = req(dl)
    sha = hashlib.sha256(blob).hexdigest()
    print(f"{name}: {len(blob)} байт, sha256 {sha}")

    attrs = vt_file(sha, key)
    if not attrs or not attrs.get("last_analysis_stats") or not counts(attrs["last_analysis_stats"])[1]:
        aid = vt_upload(name, blob, key)
        print(f"Завантажено на VirusTotal, аналіз {aid}")
        a = wait_analysis(aid, key)
        attrs = vt_file(sha, key) or {"last_analysis_stats": a.get("stats", {})}
    elif time.time() - (attrs.get("last_analysis_date") or 0) > STALE:
        # аудит 7.8: без цього щоденний запуск роками показував би результат першої перевірки — рушії оновлюють
        # сигнатури, і плашка мала б відбивати сьогоднішній стан. Невдача повторної — лишаємо попередній звіт
        try:
            aid = json.loads(req(f"{VT}/files/{sha}/analyse", key=key, method="POST"))["data"]["id"]
            print(f"Звіт застарів — повторна перевірка {aid}")
            wait_analysis(aid, key)
            attrs = vt_file(sha, key) or attrs
        except urllib.error.HTTPError as e:
            print(f"Повторна перевірка не вдалася ({e.code}) — беру попередній звіт")

    bad, total = counts(attrs["last_analysis_stats"])
    if not total:
        sys.exit("VirusTotal не повернув результатів — плашку не змінено")
    print(f"Результат: {bad}/{total}")

    os.makedirs(out, exist_ok=True)
    base = {"schemaVersion": 1, "label": "VirusTotal", "namedLogo": "virustotal", "logoColor": "white",
            "style": "flat-square", "cacheSeconds": 3600, "color": COLOR_BAD if bad else COLOR_OK}
    msgs = {"uk": f"0 загроз · {version}" if not bad else f"{bad} з {total} · {version}",
            "en": f"0 threats · {version}" if not bad else f"{bad} of {total} · {version}"}
    for lang, msg in msgs.items():
        with open(os.path.join(out, f"vt-{lang}.json"), "w", encoding="utf-8") as f:
            json.dump(dict(base, message=msg), f, ensure_ascii=False)
    meta = {"version": version, "file": name, "sha256": sha, "detections": bad, "engines": total,
            "analysis_date": attrs.get("last_analysis_date"), "url": f"https://www.virustotal.com/gui/file/{sha}"}
    with open(os.path.join(out, "vt.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
