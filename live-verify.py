#!/usr/bin/env python3
"""라이브(https://mydaesu-lab.github.io/damaon/) 확인 + 스크린샷."""
import json
import pathlib
from playwright.sync_api import sync_playwright

URL = "https://mydaesu-lab.github.io/damaon/"
OUT = pathlib.Path("/workspace/browser")
OUT.mkdir(exist_ok=True)
res = {"url": URL, "checks": [], "problems": []}

EXPECTED = [
    {"id": "buri", "name": "대방어", "url": "https://link.coupang.com/a/i8Pr4qGjq8"},
    {"id": "oyster", "name": "통영 생굴", "url": "https://link.coupang.com/a/i8PxZBUgdo"},
    {"id": "gwamegi", "name": "구룡포 과메기", "url": "https://link.coupang.com/a/i8PK6CKJs4"},
    {"id": "cockle", "name": "벌교 새꼬막", "url": "https://link.coupang.com/a/i8PUUPrUTA"},
    {"id": "abalone", "name": "완도 활전복", "url": "https://link.coupang.com/a/i8PX025bDE"},
    {"id": "tangerine", "name": "제주 감귤", "url": "https://link.coupang.com/a/i8Qh1jiOd2"},
    {"id": "strawberry", "name": "설향 딸기", "url": "https://link.coupang.com/a/i8QvcVrPCS"},
    {"id": "sweetpotato", "name": "해남 꿀고구마", "url": "https://link.coupang.com/a/i8QE649iaj"},
]


def note(name, ok, detail=""):
    res["checks"].append({"check": name, "ok": bool(ok), "detail": detail})
    if not ok:
        res["problems"].append(f"{name}: {detail}")


with sync_playwright() as p:
    b = p.chromium.launch()

    # ---- PC ----
    ctx = b.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1, locale="ko-KR")
    pg = ctx.new_page()
    errs, bad = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("response", lambda r: bad.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    r = pg.goto(URL, wait_until="load", timeout=45000)
    pg.wait_for_timeout(1200)
    note("PC 라이브 HTTP 200", r.status == 200, str(r.status))
    pg.screenshot(path=str(OUT / "live-damaon-pc.png"))
    pg.screenshot(path=str(OUT / "live-damaon-pc-full.png"), full_page=True)
    info = pg.evaluate("""() => ({
        sw: document.documentElement.scrollWidth, iw: window.innerWidth,
        cards: document.querySelectorAll('.card').length,
        title: document.title,
        h1: document.querySelector('h1').innerText.replace(/\\n/g,' '),
        broken: Array.from(document.images).filter(i => i.getAttribute('src') && (!i.complete || i.naturalWidth===0)).map(i=>i.currentSrc)
    })""")
    note("PC 넘침 없음", info["sw"] <= info["iw"], f"{info['sw']}/{info['iw']}")
    note("PC 카드 8개", info["cards"] == 8, str(info["cards"]))
    note("PC 이미지 정상", not info["broken"], ",".join(info["broken"]))
    note("PC 콘솔 오류 0", not errs, "; ".join(errs[:3]))
    note("PC 4xx/5xx 0", not bad, "; ".join(bad[:4]))
    pg.click('.card[data-id="buri"] .card-title .card-open')
    pg.wait_for_timeout(500)
    note("PC 모달 열림", pg.is_visible(".modal.open"), "")
    note("PC 모달 CTA 절대주소", pg.get_attribute("#modalBuy", "href").startswith("https://link.coupang.com/a/"), pg.get_attribute("#modalBuy", "href"))
    pg.screenshot(path=str(OUT / "live-damaon-modal-pc.png"))
    ctx.close()

    # ---- 모바일 ----
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True, locale="ko-KR",
                        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
    pg = ctx.new_page()
    errs2, bad2 = [], []
    pg.on("console", lambda m: errs2.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs2.append(str(e)))
    pg.on("response", lambda r: bad2.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    r2 = pg.goto(URL, wait_until="load", timeout=45000)
    pg.wait_for_timeout(1200)
    note("모바일 라이브 HTTP 200", r2.status == 200, str(r2.status))
    pg.screenshot(path=str(OUT / "live-damaon-mobile.png"))
    m = pg.evaluate("""() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth,
        cards: document.querySelectorAll('.card').length})""")
    note("모바일 넘침 없음", m["sw"] <= m["iw"], f"{m['sw']}/{m['iw']}")
    note("모바일 콘솔 오류 0", not errs2, "; ".join(errs2[:3]))
    note("모바일 4xx/5xx 0", not bad2, "; ".join(bad2[:4]))
    # 스크롤 후 카드 영역 캡처
    pg.evaluate("document.querySelector('.card[data-id=\"oyster\"]').scrollIntoView({block:'center'})")
    pg.wait_for_timeout(500)
    pg.screenshot(path=str(OUT / "live-damaon-mobile-cards.png"))
    pg.evaluate("window.scrollTo(0,0)")
    pg.wait_for_timeout(300)
    pg.tap('.card[data-id="tangerine"] .card-title .card-open')
    pg.wait_for_timeout(600)
    note("모바일 모달 열림(터치)", pg.is_visible(".modal.open"), "")
    pg.screenshot(path=str(OUT / "live-damaon-mobile-modal.png"))
    pg.tap(".modal-cta .btn-close")
    pg.wait_for_timeout(300)
    note("모바일 모달 닫힘", not pg.is_visible(".modal.open"), "")
    # 검색
    pg.fill("#search", "굴")
    pg.wait_for_timeout(300)
    n = pg.evaluate("() => Array.from(document.querySelectorAll('.card')).filter(c=>!c.hidden).length")
    note("라이브 검색 동작", n == 1, f"visible={n}")

    # ---- 8개 파트너스 링크 정확 반영 확인 (라이브 DOM) ----
    pg.fill("#search", "")
    pg.wait_for_timeout(250)
    for it in EXPECTED:
        href = pg.get_attribute(f'.card[data-id="{it["id"]}"] .card-shop', "href")
        note(f"라이브 카드 {it['id']} 링크 일치", href == it["url"], f"{href} != {it['url']}")
        pg.eval_on_selector(f'.card[data-id="{it["id"]}"] .card-title .card-open', "b => b.click()")
        pg.wait_for_timeout(300)
        mhref = pg.get_attribute("#modalBuy", "href")
        note(f"라이브 모달 {it['id']} CTA 일치", mhref == it["url"], f"{mhref} != {it['url']}")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(150)
    hrefs = pg.eval_on_selector_all(".card-shop", "els => els.map(e => e.getAttribute('href'))")
    note("라이브 링크 8개 모두 link.coupang.com/a/", len(hrefs) == 8 and all(h and h.startswith("https://link.coupang.com/a/") for h in hrefs), str(hrefs))
    note("라이브에 옛 검색 링크 없음", not any(h and "np/search" in h for h in hrefs), str([h for h in hrefs if h and "np/search" in h]))
    ctx.close()

    # ---- GA4 (라이브): 태그·config·쿠팡 클릭 이벤트 ----
    # 클릭 테스트가 실제 GA 통계에 섞이지 않도록 수집 요청만 막고 dataLayer 로 확인합니다.
    ctx = b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
    ctx.route("**/*google-analytics.com/**", lambda route: route.abort())
    ctx.route("**/g/collect*", lambda route: route.abort())
    pg = ctx.new_page()
    ga_errs = []
    pg.on("pageerror", lambda e: ga_errs.append(str(e)))
    pg.on("console", lambda m: ga_errs.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)
    pg.goto(URL, wait_until="load", timeout=45000)
    pg.wait_for_timeout(1800)
    note("라이브 GA4 gtag.js G-GFRNHP2GC4 태그", pg.evaluate(
        "() => Array.from(document.scripts).some(s => (s.src || '').includes('googletagmanager.com/gtag/js?id=G-GFRNHP2GC4'))"), "")
    note("라이브 GA4 config G-GFRNHP2GC4", pg.evaluate(
        "() => (window.dataLayer || []).some(a => a && a[0] === 'config' && a[1] === 'G-GFRNHP2GC4')"), "")
    pg.evaluate("""() => document.addEventListener('click', e => {
        if (e.target.closest('a[target="_blank"]')) e.preventDefault();
    }, true);""")
    pg.click('.card[data-id="buri"] .card-shop')
    pg.wait_for_timeout(300)
    evs = pg.evaluate("() => (window.dataLayer || []).filter(a => a && a[0] === 'event' && a[1] === 'coupang_click').map(a => a[2])")
    note("라이브 카드 클릭 → coupang_click", bool(evs) and evs[-1].get("item_id") == "buri" and evs[-1].get("item_name") == "대방어" and evs[-1].get("placement") == "card", str(evs))
    pg.click('.card[data-id="oyster"] .card-title .card-open')
    pg.wait_for_timeout(400)
    pg.click("#modalBuy")
    pg.wait_for_timeout(300)
    evs = pg.evaluate("() => (window.dataLayer || []).filter(a => a && a[0] === 'event' && a[1] === 'coupang_click').map(a => a[2])")
    note("라이브 모달 클릭 → coupang_click", bool(evs) and evs[-1].get("item_id") == "oyster" and evs[-1].get("placement") == "modal", str(evs))
    note("라이브 GA4 테스트 중 JS 오류 0", not ga_errs, "; ".join(ga_errs[:3]))
    ctx.close()
    b.close()

res["summary"] = {"checks": len(res["checks"]), "passed": sum(1 for c in res["checks"] if c["ok"]),
                  "failed": len(res["problems"])}
print(json.dumps(res, ensure_ascii=False, indent=2))
