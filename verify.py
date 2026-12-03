#!/usr/bin/env python3
"""담아온상회 로컬 검증: 콘솔/JS 오류 · 가로 넘침 · 필터 · 검색 · 상세 모달."""
import json
import pathlib
import sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).parent
URL = (ROOT / "index.html").as_uri()
OUT = pathlib.Path("/workspace/browser")
OUT.mkdir(exist_ok=True)

VIEWPORTS = [
    ("pc", 1280, 800),
    ("mobile390", 390, 844),
    ("mobile360", 360, 800),
]

report = {"url": URL, "viewports": {}, "tests": [], "problems": []}


def note(name, ok, detail=""):
    report["tests"].append({"test": name, "ok": bool(ok), "detail": detail})
    if not ok:
        report["problems"].append(f"{name}: {detail}")


with sync_playwright() as p:
    browser = p.chromium.launch()
    for label, w, h in VIEWPORTS:
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        errors, failures = [], []
        page.on("console", lambda m: errors.append(f"{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on("requestfailed", lambda r: failures.append(f"{r.url} {r.failure}"))
        page.goto(URL, wait_until="load")
        page.wait_for_timeout(500)
        # lazy 이미지까지 모두 로드되도록 끝까지 스크롤
        page.evaluate("""async () => {
            const h = document.body.scrollHeight;
            for (let y = 0; y < h; y += 600) { window.scrollTo(0, y); await new Promise(r => setTimeout(r, 60)); }
            window.scrollTo(0, 0);
        }""")
        page.wait_for_timeout(900)

        m = page.evaluate("""() => ({
            sw: document.documentElement.scrollWidth,
            iw: window.innerWidth,
            bw: document.body.scrollWidth,
            imgs: Array.from(document.images).filter(i => i.getAttribute('src') && (!i.complete || i.naturalWidth === 0)).map(i => i.currentSrc || i.src),
            cards: document.querySelectorAll('.card').length,
            hiddenCards: Array.from(document.querySelectorAll('.card')).filter(c => c.hidden).length,
            h1: document.querySelector('h1') ? document.querySelector('h1').innerText.replace(/\\n/g, ' ') : '',
            title: document.title
        })""")
        info = {"viewport": f"{w}x{h}", **m, "console_errors": errors, "request_failures": failures}
        report["viewports"][label] = info
        note(f"[{label}] 콘솔·JS 오류 0", len(errors) == 0, "; ".join(errors[:4]))
        note(f"[{label}] 요청 실패 0", len(failures) == 0, "; ".join(failures[:4]))
        note(f"[{label}] 가로 넘침 없음", m["sw"] <= m["iw"], f"scrollWidth {m['sw']} > innerWidth {m['iw']}")
        note(f"[{label}] 이미지 8장 로드", len(m["imgs"]) == 0, ",".join(m["imgs"][:4]))
        note(f"[{label}] 카드 8개", m["cards"] == 8 and m["hiddenCards"] == 0, f"cards={m['cards']} hidden={m['hiddenCards']}")

        page.screenshot(path=str(OUT / f"local-damaon-{label}-top.png"))
        page.screenshot(path=str(OUT / f"local-damaon-{label}-full.png"), full_page=True)
        if label == "pc":
            page.click('.card[data-id="oyster"] .card-title .card-open')
            page.wait_for_timeout(400)
            page.screenshot(path=str(OUT / "local-damaon-modal-pc.png"))
            page.keyboard.press("Escape")
        ctx.close()

    # ---------------- 상호작용 (390 기준) ----------------
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, locale="ko-KR")
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(URL, wait_until="load")
    page.wait_for_timeout(400)

    def visible_cards():
        return page.evaluate("() => Array.from(document.querySelectorAll('.card')).filter(c => !c.hidden).length")

    # 필터
    page.click('.tab[data-cat="sea"]')
    page.wait_for_timeout(200)
    n_sea = visible_cards()
    note("필터: 제철 수산 5개", n_sea == 5, f"visible={n_sea}")
    page.click('.tab[data-cat="farm"]')
    page.wait_for_timeout(150)
    n_farm = visible_cards()
    note("필터: 과일·농산 3개", n_farm == 3, f"visible={n_farm}")
    note("필터: aria-pressed 갱신", page.get_attribute('.tab[data-cat="farm"]', "aria-pressed") == "true", "")
    page.click('.tab[data-cat="all"]')
    page.wait_for_timeout(150)
    note("필터: 전체 복귀 8개", visible_cards() == 8, "")

    # 검색
    for q, expect in [("굴", 1), ("숙성", 1), ("제주", 2), ("딸기", 1), ("없는품목zz", 0)]:
        page.fill("#search", q)
        page.wait_for_timeout(250)
        got = visible_cards()
        note(f"검색 '{q}' → {expect}개", got == expect, f"visible={got}")
    note("검색: 결과 없음 빈 상태 표시", page.is_visible("#empty"), "")
    note("검색: 필터 초기화 버튼 표시", page.evaluate("() => document.querySelector('#resetBtn').classList.contains('show')"), "")
    page.click("#emptyReset")
    page.wait_for_timeout(200)
    note("빈 상태 → 전체 보기 복귀", visible_cards() == 8 and not page.is_visible("#empty"), "")

    # 검색어 지우기 버튼
    page.fill("#search", "굴")
    page.wait_for_timeout(150)
    page.click("#searchClear")
    page.wait_for_timeout(150)
    note("검색어 지우기", page.input_value("#search") == "" and visible_cards() == 8, "")

    # 상세 모달 (카드 클릭)
    page.click('.card[data-id="buri"] .card-title .card-open')
    page.wait_for_timeout(350)
    note("모달 열림", page.is_visible(".modal.open"), "")
    note("모달 제목", page.inner_text("#modalTitle") == "대방어", page.inner_text("#modalTitle"))
    parts = page.eval_on_selector_all("#modalParts .m-part h3", "els => els.map(e => e.innerText.replace(/^\\S+\\s/, ''))")
    note("모달 주요 섹션 5개", len(parts) == 5, str(parts))
    note("모달: 고르는 법 5개", page.eval_on_selector_all("#modalParts .m-list.check li", "e => e.length") >= 5, "")
    href = page.get_attribute("#modalBuy", "href")
    note("모달 CTA = PRODUCTS 링크", href == json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))["items"][0]["affiliateUrl"], href)
    page.screenshot(path=str(OUT / "local-damaon-modal-390.png"))

    # 모달 스크롤 · 넘침
    ov = page.evaluate("""() => {
        const p = document.querySelector('.modal-panel');
        const r = p.getBoundingClientRect();
        return {left: r.left, right: r.right, iw: window.innerWidth, sw: document.documentElement.scrollWidth};
    }""")
    note("모달 패널 화면 안", ov["left"] >= -1 and ov["right"] <= ov["iw"] + 1, str(ov))

    # ESC 닫기
    page.keyboard.press("Escape")
    page.wait_for_timeout(250)
    note("ESC로 모달 닫힘", not page.is_visible(".modal.open"), "")
    note("닫은 뒤 body 스크롤 복구", page.evaluate("() => !document.body.classList.contains('modal-open')"), "")

    # 다른 카드로 열기 (딸기)
    page.click('.card[data-id="strawberry"] .card-title .card-open')
    page.wait_for_timeout(300)
    note("다른 카드 모달 제목", page.inner_text("#modalTitle") == "설향 딸기", page.inner_text("#modalTitle"))
    page.screenshot(path=str(OUT / "local-damaon-modal-strawberry.png"))
    page.click(".modal-cta .btn-close")
    page.wait_for_timeout(200)
    note("닫기 버튼 동작", not page.is_visible(".modal.open"), "")

    # 배경 클릭 닫기
    page.click('.card[data-id="oyster"] .card-title .card-open')
    page.wait_for_timeout(300)
    page.click(".modal-backdrop", position={"x": 5, "y": 5})
    page.wait_for_timeout(200)
    note("배경 클릭 닫기", not page.is_visible(".modal.open"), "")

    # 8개 카드·모달 CTA가 products.json 의 쿠팡파트너스 링크와 정확히 일치하는지
    items = json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))["items"]
    for it in items:
        card_href = page.get_attribute(f'.card[data-id="{it["id"]}"] .card-shop', "href")
        note(f"카드 링크 {it['id']} = 파트너스 링크", card_href == it["affiliateUrl"], f"{card_href} != {it['affiliateUrl']}")
        page.click(f'.card[data-id="{it["id"]}"] .card-title .card-open')
        page.wait_for_timeout(220)
        m_href = page.get_attribute("#modalBuy", "href")
        note(f"모달 CTA {it['id']} = 파트너스 링크", m_href == it["affiliateUrl"], f"{m_href} != {it['affiliateUrl']}")
        page.keyboard.press("Escape")
        page.wait_for_timeout(120)
    all_hrefs = page.eval_on_selector_all(".card-shop", "els => els.map(e => e.getAttribute('href'))")
    note("8개 링크 모두 link.coupang.com/a/", len(all_hrefs) == 8 and all(h and h.startswith("https://link.coupang.com/a/") for h in all_hrefs), str(all_hrefs))
    note("옛 쿠팡 검색 링크 잔존 없음", not any(h and "coupang.com/np/search" in h for h in all_hrefs), str([h for h in all_hrefs if h and "np/search" in h]))

    # 제철 달력 링크
    page.click('.cal-open[data-open="tangerine"]')
    page.wait_for_timeout(300)
    note("제철 달력에서 모달 열기", page.inner_text("#modalTitle") == "제주 감귤", page.inner_text("#modalTitle"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(150)

    # 키보드 접근: 카드 버튼 탭 포커스
    ok_focus = page.evaluate("""() => {
        const b = document.querySelector('.card .card-open');
        b.focus();
        return document.activeElement === b;
    }""")
    note("카드 버튼 키보드 포커스", ok_focus, "")

    # ---------------- 구조화 데이터(JSON-LD) ----------------
    # 제품 스니펫 대상이 되면 안 되는 큐레이션 목록이므로 Product 타입이 없어야 한다.
    ld_raw = page.eval_on_selector_all('script[type="application/ld+json"]', "els => els.map(e => e.textContent)")
    note("JSON-LD 블록 1개", len(ld_raw) == 1, str(len(ld_raw)))
    ld = None
    try:
        ld = json.loads(ld_raw[0])
        note("JSON-LD 유효한 JSON", True, "")
    except Exception as e:
        note("JSON-LD 유효한 JSON", False, repr(e))
    ld_text = ld_raw[0] if ld_raw else ""
    note("JSON-LD에 Product 타입 없음", '"Product"' not in ld_text, "Product 타입이 남아 있음")
    graph = (ld or {}).get("@graph", [])
    types = [n.get("@type") for n in graph]
    note("JSON-LD WebSite·ItemList 존재", "WebSite" in types and "ItemList" in types, str(types))
    il = next((n for n in graph if n.get("@type") == "ItemList"), {})
    els = il.get("itemListElement") or []
    note("ItemList 8개 항목", il.get("numberOfItems") == 8 and len(els) == 8,
         f"numberOfItems={il.get('numberOfItems')} elements={len(els)}")
    note("ListItem 항목 @type Thing", all((e.get("item") or {}).get("@type") == "Thing" for e in els),
         str([(e.get("item") or {}).get("@type") for e in els]))
    note("ListItem position 1~8", [e.get("position") for e in els] == list(range(1, 9)),
         str([e.get("position") for e in els]))
    frag = page.evaluate("""(urls) => urls.map(u => {
        const id = (u.split('#')[1] || '');
        const el = id ? document.getElementById(id) : null;
        return {id: id, ok: !!el && el.classList.contains('card')};
    })""", [(e.get("item") or {}).get("url", "") for e in els])
    note("항목 url 앵커가 실제 카드", bool(frag) and all(f["ok"] for f in frag), str(frag))
    imgs = [(e.get("item") or {}).get("image", "") for e in els]
    note("항목 image 절대주소", all(i.startswith("https://mydaesu-lab.github.io/damaon/assets/items/") for i in imgs), str(imgs[:2]))

    note("상호작용 중 콘솔 오류 0", len(errs) == 0, "; ".join(errs[:4]))
    ctx.close()

    # ---------------- GA4: 방문 통계 + 쿠팡 클릭 이벤트 ----------------
    def coupang_events(placement):
        return page.evaluate(
            """(placement) => (window.dataLayer || [])
                 .filter(a => a && a[0] === 'event' && a[1] === 'coupang_click')
                 .map(a => a[2])
                 .filter(p => p && p.placement === placement)""", placement)

    def block_link_navigation():
        page.evaluate("""() => document.addEventListener('click', e => {
            if (e.target.closest('a[target="_blank"]')) e.preventDefault();
        }, true);""")

    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
    page = ctx.new_page()
    ga_errs = []
    page.on("console", lambda m: ga_errs.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: ga_errs.append(str(e)))
    page.goto(URL, wait_until="load")
    page.wait_for_timeout(800)
    note("GA4: gtag.js G-GFRNHP2GC4 태그", page.evaluate(
        "() => Array.from(document.scripts).some(s => (s.src || '').includes('googletagmanager.com/gtag/js?id=G-GFRNHP2GC4'))"), "")
    note("GA4: gtag config G-GFRNHP2GC4 호출", page.evaluate(
        "() => (window.dataLayer || []).some(a => a && a[0] === 'config' && a[1] === 'G-GFRNHP2GC4')"), "")
    block_link_navigation()
    page.click('.card[data-id="buri"] .card-shop')
    page.wait_for_timeout(250)
    ev = coupang_events("card")
    note("GA4: 카드 쿠팡 클릭 → coupang_click", len(ev) >= 1, str(ev))
    note("GA4: 카드 이벤트 item_id/item_name", bool(ev) and ev[-1].get("item_id") == "buri" and ev[-1].get("item_name") == "대방어", str(ev[-1] if ev else ""))
    page.click('.card[data-id="oyster"] .card-title .card-open')
    page.wait_for_timeout(300)
    page.click("#modalBuy")
    page.wait_for_timeout(250)
    ev = coupang_events("modal")
    note("GA4: 모달 CTA 클릭 → coupang_click", len(ev) >= 1, str(ev))
    note("GA4: 모달 이벤트 item_id/item_name", bool(ev) and ev[-1].get("item_id") == "oyster" and ev[-1].get("item_name") == "통영 생굴", str(ev[-1] if ev else ""))
    note("GA4: 클릭 후 콘솔 오류 0", len(ga_errs) == 0, "; ".join(ga_errs[:4]))
    ctx.close()

    # 광고 차단기로 gtag.js 가 막힌 상황에서도 오류 없이 동작해야 함
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
    ctx.route("**/*googletagmanager.com/**", lambda route: route.abort())
    page = ctx.new_page()
    blocked_errs = []
    page.on("console", lambda m: blocked_errs.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)
    page.on("pageerror", lambda e: blocked_errs.append(str(e)))
    page.goto(URL, wait_until="load")
    page.wait_for_timeout(600)
    block_link_navigation()
    page.click('.card[data-id="tangerine"] .card-shop')
    page.wait_for_timeout(250)
    note("GA4: gtag.js 차단 시 JS 오류 0", len(blocked_errs) == 0, "; ".join(blocked_errs[:4]))
    # gtag 함수 자체가 없는 환경 시뮬레이션
    page.evaluate("() => { window.gtag = undefined; }")
    page.click('.card[data-id="strawberry"] .card-shop')
    page.wait_for_timeout(250)
    note("GA4: gtag 없을 때 클릭해도 JS 오류 0", len(blocked_errs) == 0, "; ".join(blocked_errs[:4]))
    note("GA4: gtag 없어도 쿠팡 링크 유지", page.evaluate(
        "() => (document.querySelector('.card[data-id=\"strawberry\"] .card-shop') || {}).href || ''").startswith("https://link.coupang.com/a/"), "")
    ctx.close()

    browser.close()

# ---------------- 1280 / 360 중간 스크롤 화면 ----------------
report["summary"] = {
    "tests": len(report["tests"]),
    "passed": sum(1 for t in report["tests"] if t["ok"]),
    "failed": sum(1 for t in report["tests"] if not t["ok"]),
}
print(json.dumps(report, ensure_ascii=False, indent=2))
sys.exit(0 if report["summary"]["failed"] == 0 else 1)
