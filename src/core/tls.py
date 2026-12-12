"""OptimaX — перевірка сертифікатів HTTPS (7.7.2).

Python на Windows довіряє лише тим кореневим сертифікатам, що вже лежать у сховищі Windows. Сама Windows додає їх
туди тільки тоді, коли її власний стек (браузер, SChannel) уперше зустрічає сайт. Тож на свіжій системі завантаження
з GitHub (release-assets.githubusercontent.com) падало з CERTIFICATE_VERIFY_FAILED «unable to get local issuer
certificate». Довіряємо обом: сховищу Windows (антивірус чи корпоративний проксі зі своїм кореневим) і набору
certifi, вшитому в збірку (папка програми в Program Files — її звичайні програми не змінять).
"""
from __future__ import annotations

import ssl

_CTX = None
CERTIFI = ""  # шлях до набору certifi, якщо його завантажено (самоперевірка збірки дивиться сюди)


def context() -> ssl.SSLContext:
    global _CTX, CERTIFI
    if _CTX is None:
        ctx = ssl.create_default_context()  # сховище Windows; перевірку імені й сертифіката не вимикаємо
        try:
            import certifi
            ctx.load_verify_locations(cafile=certifi.where())
            CERTIFI = certifi.where()
        except (ImportError, OSError, ssl.SSLError):
            CERTIFI = ""  # запуск із вихідного коду без certifi — лишається сховище Windows, як і раніше
        _CTX = ctx
    return _CTX


def install() -> None:
    """urllib.request.urlopen без явного context бере ssl._create_default_https_context — підставляємо свій,
    щоб усі завантаження програми (оновлення, winget, PresentMon, телеметрія) перевіряли однаково."""
    ssl._create_default_https_context = context
