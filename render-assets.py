#!/usr/bin/env python3
"""og-image.png(1200x630) · apple-touch-icon.png(180) · icon-192.png 렌더."""
import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).parent

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
    page.goto((ROOT / "og-src.html").as_uri())
    page.wait_for_timeout(600)
    page.screenshot(path=str(ROOT / "assets" / "og-image.png"))
    print("og-image.png", (ROOT / "assets" / "og-image.png").stat().st_size // 1024, "KB")

    # 아이콘: SVG를 정사각형으로 렌더
    svg = (ROOT / "assets" / "favicon.svg").read_text(encoding="utf-8")
    for size, name in ((180, "apple-touch-icon.png"), (192, "icon-192.png"), (512, "icon-512.png")):
        icon_page = b.new_page(viewport={"width": size, "height": size}, device_scale_factor=1)
        icon_page.set_content(
            f'<html><body style="margin:0;background:#0d2436;width:{size}px;height:{size}px">'
            f'<div style="width:{size}px;height:{size}px">{svg.replace("<svg ", "<svg width=\"100%\" height=\"100%\" ", 1)}</div>'
            "</body></html>"
        )
        icon_page.wait_for_timeout(200)
        icon_page.screenshot(path=str(ROOT / "assets" / name))
        icon_page.close()
        print(name, (ROOT / "assets" / name).stat().st_size // 1024, "KB")
    b.close()
