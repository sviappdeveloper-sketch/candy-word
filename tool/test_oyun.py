"""Candy Word oyunu için otomatik Playwright duman testi.

Menüyü, bulmaca ve oyun tahtasını, klan ile nasıl oynanır ekranlarını açıp
kapatarak beklenmeyen JavaScript hatası olmadığını doğrular. Ağ bağlantısına
bağlı değildir ve ilerlemeyi sıfırlayan butona tıklamaz.

Elle: python3 tool/test_oyun.py
"""

from __future__ import annotations

import functools
import http.server
import sys
import threading
from pathlib import Path
from typing import Callable

from playwright.sync_api import Page, Route, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "app" / "src" / "main" / "assets"

IGNORED_ERRORS = (
    "Failed to fetch",
    "NetworkError",
    "gstatic",
    "firebase",
    "ERR_",
    "Load failed",
    "googleapis",
)


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass


def _start_server() -> tuple[http.server.ThreadingHTTPServer, int]:
    handler = functools.partial(_QuietHandler, directory=str(ASSETS_DIR))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, port


def _is_ignored_error(msg: str) -> bool:
    return any(token in msg for token in IGNORED_ERRORS)


def _block_external(route: Route) -> None:
    url = route.request.url
    if url.startswith(("http://127.0.0.1:", "data:", "blob:", "about:")):
        route.continue_()
    else:
        route.abort()


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if not (ASSETS_DIR / "index.html").is_file():
        print(f"✗ index.html bulunamadı: {ASSETS_DIR / 'index.html'}")
        return 1

    server, port = _start_server()
    url = f"http://127.0.0.1:{port}/index.html"

    passed = 0
    failed = 0
    skipped = 0
    page_errors: list[str] = []

    def run_check(name: str, fn: Callable[[], str | None]) -> None:
        nonlocal passed, failed, skipped
        try:
            note = fn()
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"✗ {name}: {exc}")
            return
        if note is not None and note.startswith("SKIP:"):
            skipped += 1
            reason = note.removeprefix("SKIP:").strip()
            print(f"- {name} (atlandı: {reason})")
        else:
            passed += 1
            suffix = f" ({note})" if note else ""
            print(f"✓ {name}{suffix}")

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 390, "height": 844})
            page: Page = context.new_page()
            page.set_default_timeout(5000)
            page.route("**/*", _block_external)

            def on_pageerror(err: Exception) -> None:
                text = str(err)
                if not _is_ignored_error(text):
                    page_errors.append(text)

            page.on("pageerror", on_pageerror)
            page.goto(url, wait_until="domcontentloaded")

            def check_menu() -> None:
                page.wait_for_selector("#menu.on", state="visible")
                if not page.locator("#mPlay").is_visible():
                    raise AssertionError("#mPlay görünür değil")

            def check_open_cross() -> str:
                page.locator("#mPlay").click()
                page.wait_for_selector("#cross.on", state="visible")
                cells = page.locator("#cxG .cc").count()
                if cells <= 0:
                    raise AssertionError("Bulmaca ızgarasında (#cxG .cc) hücre yok")
                return f"{cells} bulmaca hücresi"

            def check_start_game() -> str:
                page.locator("#cxPlay").click()
                page.wait_for_selector("#game.on", state="visible")
                tiles = page.locator("#board .t").count()
                slots = page.locator("#slots .slot").count()
                if tiles <= 0:
                    raise AssertionError("#board içinde tahta taşı (.t) yok")
                if slots <= 0:
                    raise AssertionError("#slots içinde harf yuvası (.slot) yok")
                return f"{tiles} taş, {slots} harf yuvası"

            def check_exit_to_menu() -> None:
                page.locator("#bExit").click()
                page.wait_for_selector("#ov.on", state="visible")
                page.locator("#ovb button", has_text="Çık").click()
                if page.locator("#cross.on").is_visible():
                    page.locator("#cxBack").click()
                page.wait_for_selector("#menu.on", state="visible")

            def check_clan_screen() -> str | None:
                page.locator("#bClan").click()
                if page.locator("#ov.on #ovNm").is_visible():
                    page.locator("#ovNm").fill("TestOyuncu")
                    page.locator("#ovb button", has_text="Devam").click()
                try:
                    page.wait_for_selector("#clan.on", state="visible", timeout=3000)
                except Exception:
                    if page.locator("#ov.on").is_visible():
                        page.locator("#ovb button").last.click()
                    return "SKIP: Klan ekranı çevrimdışı/oturum olmadan açılamadı"
                page.locator("#clBack").click()
                page.wait_for_selector("#menu.on", state="visible")
                return None

            def check_how_to_screen() -> None:
                page.locator("#bHow").click()
                page.wait_for_selector("#ov.on", state="visible")
                text = page.locator("#ovc").inner_text()
                if "Nasıl oynanır" not in text:
                    raise AssertionError("Nasıl oynanır başlığı bulunamadı")
                page.locator("#ovb button", has_text="Anladım").click()
                page.wait_for_selector("#ov.on", state="hidden")
                page.wait_for_selector("#menu.on", state="visible")

            def check_no_page_errors() -> None:
                if page_errors:
                    raise AssertionError(
                        f"{len(page_errors)} sayfa hatası: " + " | ".join(page_errors)
                    )

            run_check("Menü (#menu) yükleme sonrası görünür", check_menu)
            run_check("Oyna (#mPlay) bulmaca ekranını (#cross) açar", check_open_cross)
            run_check(
                "Kelime başlatma (#cxPlay) oyun ekranını (#game) ve tahtayı (#board) açar",
                check_start_game,
            )
            run_check(
                "Oyundan çıkış (#bExit -> #cxBack) menüye (#menu) döner",
                check_exit_to_menu,
            )
            run_check(
                "Klan ekranı (#bClan -> #clan) açılır ve geri (#clBack) ile menüye döner",
                check_clan_screen,
            )
            run_check(
                "Nasıl oynanır ekranı (#bHow) açılır ve kapatılır",
                check_how_to_screen,
            )
            run_check(
                "Yoksayılan ağ hataları dışında JavaScript sayfa hatası yok",
                check_no_page_errors,
            )

            browser.close()
    finally:
        server.shutdown()
        server.server_close()

    total = passed + failed
    skip_note = f" ({skipped} atlandı)" if skipped else ""
    print(f"\n{passed}/{total} test geçti{skip_note}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
