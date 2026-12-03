#!/usr/bin/env python3
"""담아온상회 index.html 생성기.

data/products.json -> index.html (정적 카드 + PRODUCTS 배열 + JSON-LD)
쿠팡파트너스 링크를 바꿀 때는 data/products.json 의 affiliateUrl 만 고치고
`python3 build.py` 를 다시 돌리면 된다.
"""
import datetime
import json
import pathlib

ROOT = pathlib.Path(__file__).parent
DATA = json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))
ITEMS = DATA["items"]
SITE = "https://mydaesu-lab.github.io/damaon/"
LASTMOD = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date().isoformat()

CAT_LABEL = {"sea": "🐟 제철 수산", "farm": "🍊 과일·농산"}
CAT_SHORT = {"sea": "수산", "farm": "과일·농산"}

sea = [i for i in ITEMS if i["category"] == "sea"]
farm = [i for i in ITEMS if i["category"] == "farm"]
pick_total = sum(len(i["detail"]["pick"]) for i in ITEMS)
keep_total = sum(len(i["detail"]["keep"]) for i in ITEMS)
regions = sorted({r.strip() for i in ITEMS for r in i["region"].replace("·", "·").split("·") if r.strip()})


def esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


EMOJI = {
    "buri": "🐟", "oyster": "🦪", "gwamegi": "🐟", "cockle": "🐚",
    "abalone": "🐌", "tangerine": "🍊", "strawberry": "🍓", "sweetpotato": "🍠",
}

# ---------------------------------------------------------------- cards
cards = []
for idx, it in enumerate(ITEMS):
    eager = ' loading="eager" fetchpriority="high"' if idx < 2 else ' loading="lazy"'
    cards.append(f"""      <article class="card" id="item-{it['id']}" data-id="{it['id']}" data-cat="{it['category']}">
        <div class="card-media">
          <img src="assets/items/{it['image']}-800.webp"
               srcset="assets/items/{it['image']}-400.webp 400w, assets/items/{it['image']}-800.webp 800w"
               sizes="(max-width: 560px) 92vw, (max-width: 860px) 45vw, 280px"
               width="800" height="600" alt="{esc(it['region'])} {esc(it['name'])} 일러스트"{eager} decoding="async">
          <span class="card-badge">{esc(it['badge'])}</span>
          <span class="card-season">{esc(it['seasonShort'])}</span>
        </div>
        <div class="card-body">
          <p class="card-region">{CAT_SHORT[it['category']]} · {esc(it['region']).replace(' · ', '·')}</p>
          <h3 class="card-title">
            <button class="card-open" type="button" data-open="{it['id']}">{esc(it['name'])}</button>
          </h3>
          <p class="card-hook">{esc(it['hook'])}</p>
          <ul class="card-tags">
{''.join(f'            <li class="tag">{esc(t)}</li>{chr(10)}' for t in it['tags'])}          </ul>
          <div class="card-foot">
            <span class="fake-btn" aria-hidden="true">고르는 법 · 손질 팁 <span class="arw">→</span></span>
            <a class="card-shop" href="{esc(it['affiliateUrl'])}" target="_blank" rel="noopener sponsored nofollow"
               aria-label="{esc(it['name'])} 쿠팡에서 보기 (새 창)">쿠팡 ↗</a>
          </div>
        </div>
      </article>""")
CARDS = "\n".join(cards)

# ---------------------------------------------------------------- quick chips
chips = "\n".join(
    f'          <button class="chip" type="button" data-open="{it["id"]}"><span aria-hidden="true">{EMOJI[it["id"]]}</span> {esc(it["name"])}</button>'
    for it in ITEMS
)

# ---------------------------------------------------------------- calendar rows
MONTHS = [11, 12, 1, 2, 3]
cal_rows = []
for it in ITEMS:
    cells = []
    for m in MONTHS:
        cls = "dot"
        if m in it["months"]:
            cls += " on"
        if m == 12:
            cls += " now"
        cells.append(f'            <td><span class="{cls}" aria-hidden="true"></span></td>')
    label = "12월" if 12 in it["months"] else ""
    cal_rows.append(f"""          <tr>
            <th scope="row" class="cal-name"><button type="button" class="cal-open" data-open="{it['id']}">{esc(it['name'])}</button><span class="cal-region">{esc(it['region'])}</span></th>
{chr(10).join(cells)}
          </tr>""")
CAL = "\n".join(cal_rows)

# ---------------------------------------------------------------- json-ld
ld = {
    "@context": "https://schema.org",
    "@graph": [
        {
            "@type": "WebSite",
            "@id": SITE + "#website",
            "url": SITE,
            "name": "담아온상회",
            "alternateName": "Damaon",
            "description": "12월 제철 농수산 8종을 산지별로 골라, 제철인 이유와 고르는 법·보관법을 정리한 큐레이션 사이트.",
            "inLanguage": "ko-KR",
            "publisher": {"@type": "Organization", "name": "담아온상회"},
        },
        {
            # 큐레이션/안내 목록이므로 항목은 Product 가 아니라 Thing 으로 둔다.
            # Product 로 두면 구글 제품 스니펫이 offers·review·aggregateRating 을 요구하고,
            # 이 사이트는 가격·재고·후기를 직접 제공하지 않으므로(지어낼 수 없으므로) 오류가 된다.
            "@type": "ItemList",
            "name": "12월 제철 농수산 8종",
            "description": "산지별로 고른 12월 제철 농수산 8종. 제철인 이유와 고르는 법, 보관·손질 팁을 정리했습니다.",
            "itemListOrder": "https://schema.org/ItemListOrderAscending",
            "numberOfItems": len(ITEMS),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": n,
                    "item": {
                        "@type": "Thing",
                        "name": f"{it['name']} ({it['region']})",
                        "description": it["hook"],
                        "url": f"{SITE}#item-{it['id']}",
                        "image": f"{SITE}assets/items/{it['image']}-800.webp",
                    },
                }
                for n, it in enumerate(ITEMS, start=1)
            ],
        },
    ],
}
JSONLD = json.dumps(ld, ensure_ascii=False, indent=2)
PRODUCTS_JS = json.dumps(ITEMS, ensure_ascii=False, separators=(",", ":"))

TITLE = "담아온상회 | 12월 제철 농수산 큐레이션 — 대방어·굴·과메기·감귤 고르는 법"
DESC = ("12월 제철 농수산 8종(대방어·통영 굴·과메기·새꼬막·활전복·감귤·딸기·꿀고구마)의 "
        "제철인 이유와 고르는 법, 보관·손질 팁을 한 장에 정리했습니다.")

HTML = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{TITLE}</title>
<meta name="description" content="{DESC}">
<meta name="keywords" content="12월 제철, 제철 농수산, 대방어, 통영 생굴, 과메기, 벌교 새꼬막, 완도 활전복, 제주 감귤, 설향 딸기, 해남 꿀고구마, 고르는 법, 손질법, 제철 음식, 겨울 제철, 담아온상회">
<meta name="author" content="담아온상회">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
<meta name="theme-color" content="#0d2436">
<link rel="canonical" href="{SITE}">

<meta property="og:type" content="website">
<meta property="og:site_name" content="담아온상회">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="담아온상회 | 12월 제철 농수산 큐레이션">
<meta property="og:description" content="대방어 · 통영 생굴 · 구룡포 과메기 · 벌교 새꼬막 · 완도 활전복 · 제주 감귤 · 설향 딸기 · 해남 꿀고구마. 제철인 이유와 고르는 법, 보관·손질 팁을 한 장에.">
<meta property="og:image" content="{SITE}assets/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="담아온상회 — 12월 제철 농수산 큐레이션">
<meta property="og:url" content="{SITE}">

<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="담아온상회 | 12월 제철 농수산 큐레이션">
<meta name="twitter:description" content="12월 제철 8종, 고르는 법과 보관법까지. 담아온상회.">
<meta name="twitter:image" content="{SITE}assets/og-image.png">

<!-- Google Analytics 4 (방문·클릭 통계) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-GFRNHP2GC4"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', 'G-GFRNHP2GC4');
</script>

<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="assets/apple-touch-icon.png">
<link rel="alternate" type="application/rss+xml" title="담아온상회" href="{SITE}sitemap.xml">

<script type="application/ld+json">
{JSONLD}
</script>

<style>
:root{{
  --navy:#0d2436; --navy-2:#16374f; --forest:#1d4d38; --forest-2:#26654a;
  --ivory:#f7f1e4; --paper:#fffdf7; --line:#e7ddca;
  --ink:#1b2a33; --ink-2:#5b6b74; --terra:#c2552f; --gold:#c19a45;
  --shadow:0 1px 2px rgba(13,36,54,.05),0 10px 28px -16px rgba(13,36,54,.35);
  --radius:20px; --maxw:1180px;
}}
*,*::before,*::after{{box-sizing:border-box}}
html{{-webkit-text-size-adjust:100%;scroll-behavior:smooth}}
body{{
  margin:0;background:var(--ivory);color:var(--ink);
  font-family:"Pretendard",-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",system-ui,sans-serif;
  font-size:16px;line-height:1.6;letter-spacing:-.01em;
  overflow-x:hidden;
}}
body.modal-open{{overflow:hidden}}
img{{max-width:100%;height:auto;display:block}}
a{{color:inherit}}
button{{font:inherit;color:inherit;cursor:pointer;border:0;background:none}}
:focus-visible{{outline:2.5px solid var(--terra);outline-offset:2px;border-radius:6px}}
.sr-only{{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}}
.wrap{{max-width:var(--maxw);margin:0 auto;padding:0 18px}}

/* ---------- header ---------- */
.site-header{{position:sticky;top:0;z-index:50;background:rgba(13,36,54,.94);backdrop-filter:saturate(140%) blur(10px);border-bottom:1px solid rgba(247,241,228,.12)}}
.header-in{{max-width:var(--maxw);margin:0 auto;padding:11px 18px;display:flex;align-items:center;gap:12px}}
.brand{{display:flex;align-items:center;gap:9px;text-decoration:none;min-width:0}}
.brand-mark{{font-size:21px;line-height:1}}
.brand-txt{{display:flex;flex-direction:column;min-width:0}}
.brand-name{{color:var(--ivory);font-weight:800;font-size:17px;letter-spacing:-.03em;line-height:1.25}}
.brand-sub{{color:rgba(247,241,228,.6);font-size:10.5px;letter-spacing:.01em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.nav{{margin-left:auto;display:flex;align-items:center;gap:20px}}
.nav a{{color:rgba(247,241,228,.75);text-decoration:none;font-size:13.5px;font-weight:600;white-space:nowrap}}
.nav a:hover{{color:#fff}}
.header-month{{display:inline-flex;align-items:center;gap:5px;margin-left:8px;background:rgba(194,85,47,.9);color:#fff;font-size:12px;font-weight:700;padding:6px 11px;border-radius:999px;white-space:nowrap}}
@media (max-width:820px){{.nav{{display:none}}}}
@media (max-width:400px){{.brand-sub{{display:none}}.header-month{{margin-left:auto}}}}

/* ---------- hero ---------- */
.hero{{position:relative;overflow:hidden;color:var(--ivory);
  background:
    radial-gradient(110% 85% at 8% 0%,#1e523d 0%,rgba(30,82,61,0) 58%),
    radial-gradient(95% 80% at 92% 6%,#1b4260 0%,rgba(27,66,96,0) 58%),
    linear-gradient(158deg,#0b1f2f 0%,#0f3038 58%,#16382c 100%);}}
.hero::before{{content:"";position:absolute;inset:0;opacity:.5;pointer-events:none;
  background-image:repeating-linear-gradient(118deg,rgba(247,241,228,.06) 0 1px,transparent 1px 16px);}}
.hero::after{{content:"";position:absolute;width:520px;height:520px;right:-180px;top:-220px;border-radius:50%;
  background:radial-gradient(circle,rgba(193,154,69,.22),rgba(193,154,69,0) 68%);pointer-events:none}}
.hero-in{{position:relative;z-index:1;max-width:var(--maxw);margin:0 auto;padding:44px 18px 40px}}
.eyebrow{{display:inline-flex;align-items:center;gap:8px;font-size:12.5px;font-weight:700;letter-spacing:.08em;
  color:#e8d6a8;border:1px solid rgba(232,214,168,.35);border-radius:999px;padding:6px 13px;margin:0 0 18px}}
.eyebrow .dot{{width:6px;height:6px;border-radius:50%;background:#e8a86a;box-shadow:0 0 0 4px rgba(232,168,106,.18)}}
.hero h1{{margin:0;font-size:clamp(27px,5.4vw,46px);line-height:1.24;letter-spacing:-.04em;font-weight:800;max-width:15em}}
.hero h1 em{{font-style:normal;color:#f0cf9a;position:relative;white-space:nowrap}}
.hero-lead{{margin:16px 0 0;max-width:40em;color:rgba(247,241,228,.8);font-size:15px;line-height:1.7}}
.hero-stats{{display:flex;flex-wrap:wrap;gap:0;margin:28px 0 0;padding:0;list-style:none;
  border-top:1px solid rgba(247,241,228,.16);padding-top:18px}}
.hero-stats li{{padding:0 22px;border-left:1px solid rgba(247,241,228,.14)}}
.hero-stats li:first-child{{padding-left:0;border-left:0}}
.hero-stats b{{display:block;font-size:24px;font-weight:800;letter-spacing:-.03em;color:#fbf3e2}}
.hero-stats span{{font-size:12px;color:rgba(247,241,228,.62)}}
.hero-feature{{position:absolute;right:18px;top:50%;transform:translateY(-50%) rotate(1.6deg);width:290px;
  display:flex;flex-direction:column;background:var(--paper);border:1px solid rgba(247,241,228,.45);
  border-radius:20px;padding:10px 10px 2px;box-shadow:0 26px 50px -22px rgba(0,0,0,.62);text-align:left;
  transition:transform .25s ease,box-shadow .25s ease}}
.hero-feature:hover{{transform:translateY(-52%) rotate(0deg);box-shadow:0 30px 60px -18px rgba(0,0,0,.72)}}
.hf-img{{display:block;border-radius:13px;overflow:hidden;aspect-ratio:16/10;background:#efe7d7}}
.hf-img img{{width:100%;height:100%;object-fit:cover}}
.hf-txt{{display:flex;flex-direction:column;gap:2px;padding:11px 6px 10px}}
.hf-k{{font-size:10.5px;font-weight:800;letter-spacing:.1em;color:var(--terra)}}
.hf-t{{font-size:14.5px;font-weight:800;letter-spacing:-.03em;color:var(--ink)}}
@media (max-width:1060px){{.hero-feature{{display:none}}}}
@media (max-width:520px){{.hero-stats{{display:grid;grid-template-columns:1fr 1fr;gap:16px 0}}
  .hero-stats li{{padding:0 16px;border-left:0}}
  .hero-stats li:nth-child(2),.hero-stats li:nth-child(4){{border-left:1px solid rgba(247,241,228,.14)}}
  .hero-stats li:nth-child(3){{padding-left:0}}
  .hero-stats b{{font-size:20px}}.hero-stats span{{font-size:11px}}}}

/* ---------- quick chips ---------- */
.quick{{border-bottom:1px solid var(--line);background:linear-gradient(180deg,#fbf6ec,#f7f1e4)}}
.quick-in{{max-width:var(--maxw);margin:0 auto;padding:14px 18px;display:flex;gap:8px;align-items:center;overflow-x:auto;scrollbar-width:none}}
.quick-in::-webkit-scrollbar{{display:none}}
.quick-label{{font-size:12px;font-weight:800;color:var(--terra);white-space:nowrap;letter-spacing:.02em;padding-right:2px}}
.chip{{flex:0 0 auto;white-space:nowrap;border:1px solid var(--line);background:var(--paper);border-radius:999px;
  padding:7px 13px;font-size:13px;font-weight:600;color:#3d4d56;transition:.15s}}
.chip:hover{{border-color:var(--forest);color:var(--forest);transform:translateY(-1px)}}

/* ---------- controls ---------- */
.controls{{max-width:var(--maxw);margin:0 auto;padding:26px 18px 0}}
.search-box{{position:relative}}
.search-box .ic{{position:absolute;left:16px;top:50%;transform:translateY(-50%);font-size:16px;opacity:.5;pointer-events:none}}
#search{{width:100%;padding:15px 48px;border:1.5px solid var(--line);border-radius:16px;background:var(--paper);
  font-size:15.5px;color:var(--ink);box-shadow:var(--shadow);transition:border-color .15s,box-shadow .15s}}
#search::placeholder{{color:#9aa7ad}}
#search:focus{{outline:none;border-color:var(--forest);box-shadow:0 0 0 4px rgba(29,77,56,.12)}}
.search-clear{{position:absolute;right:10px;top:50%;transform:translateY(-50%);width:30px;height:30px;border-radius:50%;
  display:none;align-items:center;justify-content:center;background:#eee6d6;color:#6b6250;font-size:15px;line-height:1}}
.search-clear.show{{display:flex}}
.tabs{{display:flex;gap:8px;margin-top:14px;overflow-x:auto;scrollbar-width:none;padding:2px 0 6px}}
.tabs::-webkit-scrollbar{{display:none}}
.tab{{flex:0 0 auto;white-space:nowrap;border:1.5px solid var(--line);background:var(--paper);color:var(--ink-2);
  border-radius:999px;padding:9px 16px;font-size:14px;font-weight:700;transition:.15s}}
.tab:hover{{border-color:#c9bda6}}
.tab[aria-pressed="true"]{{background:var(--forest);border-color:var(--forest);color:#fff;box-shadow:0 6px 16px -10px rgba(29,77,56,.9)}}
.tab .n{{font-size:12px;font-weight:700;opacity:.62;margin-left:5px}}
.result-bar{{display:flex;align-items:baseline;justify-content:space-between;gap:12px;margin:14px 0 0;font-size:13px;color:var(--ink-2)}}
.result-bar strong{{color:var(--ink);font-weight:800}}
.reset{{font-size:12.5px;font-weight:700;color:var(--terra);text-decoration:underline;text-underline-offset:3px;visibility:hidden}}
.reset.show{{visibility:visible}}

/* ---------- grid ---------- */
.grid{{max-width:var(--maxw);margin:0 auto;padding:16px 18px 8px;display:grid;gap:18px;
  grid-template-columns:repeat(4,minmax(0,1fr))}}
@media (max-width:1080px){{.grid{{grid-template-columns:repeat(3,minmax(0,1fr))}}}}
@media (max-width:880px){{.grid{{grid-template-columns:repeat(2,minmax(0,1fr));gap:15px}}}}
@media (max-width:560px){{.grid{{grid-template-columns:1fr;gap:14px;padding:14px 14px 4px}}}}
.card{{position:relative;display:flex;flex-direction:column;background:var(--paper);border:1px solid var(--line);
  border-radius:var(--radius);overflow:hidden;box-shadow:var(--shadow);transition:transform .2s,box-shadow .2s,border-color .2s;min-width:0}}
.card:hover{{transform:translateY(-3px);box-shadow:0 2px 4px rgba(13,36,54,.06),0 18px 34px -18px rgba(13,36,54,.45);border-color:#dbcdb2}}
.card[hidden]{{display:none}}
.card-media{{position:relative;aspect-ratio:4/3;overflow:hidden;background:#efe7d7}}
.card-media img{{width:100%;height:100%;object-fit:cover;transition:transform .55s ease}}
.card:hover .card-media img{{transform:scale(1.045)}}
.card-badge{{position:absolute;left:10px;top:10px;background:rgba(13,36,54,.84);color:#fbf3e2;font-size:11px;font-weight:700;
  padding:5px 9px;border-radius:999px;backdrop-filter:blur(4px)}}
.card-season{{position:absolute;right:10px;top:10px;background:rgba(255,253,247,.92);color:#7a4a22;font-size:11px;font-weight:800;
  padding:5px 9px;border-radius:999px;border:1px solid rgba(193,154,69,.35)}}
.card-body{{padding:14px 15px 15px;display:flex;flex-direction:column;gap:7px;flex:1;min-width:0}}
.card-region{{margin:0;font-size:11.5px;font-weight:800;color:var(--forest);letter-spacing:.01em}}
.card-title{{margin:0;font-size:18.5px;font-weight:800;letter-spacing:-.035em;line-height:1.3}}
.card-open{{text-align:left;padding:0;font:inherit;letter-spacing:inherit}}
.card-open::after{{content:"";position:absolute;inset:0;z-index:1}}
.card-hook{{margin:0;font-size:13px;line-height:1.6;color:var(--ink-2)}}
.card-tags{{list-style:none;margin:2px 0 0;padding:0;display:flex;flex-wrap:wrap;gap:5px}}
.tag{{font-size:11px;font-weight:600;color:#6d5e42;background:#f2ebdc;border:1px solid #e9dfcc;padding:3px 7px;border-radius:6px}}
.card-foot{{margin-top:auto;padding-top:11px;border-top:1px dashed var(--line);display:flex;align-items:center;gap:8px}}
.fake-btn{{flex:1;min-width:0;display:inline-flex;align-items:center;gap:5px;background:var(--forest);color:#fff;
  font-size:12.5px;font-weight:700;padding:9px 11px;border-radius:10px;letter-spacing:-.01em;white-space:nowrap;
  overflow:hidden;text-overflow:ellipsis}}
.card:hover .fake-btn{{background:var(--forest-2)}}
.fake-btn .arw{{font-size:13px}}
.card-shop{{position:relative;z-index:2;flex:0 0 auto;font-size:11.5px;font-weight:700;color:#8a6a2c;text-decoration:none;
  border:1px solid #e3d4b4;border-radius:9px;padding:8px 9px;background:#fdf8ec}}
.card-shop:hover{{background:#f7edd6;border-color:#d6bf8d}}
@media (max-width:560px){{.card-media{{aspect-ratio:16/10}}.card-title{{font-size:19px}}}}

.empty{{max-width:var(--maxw);margin:8px auto 0;padding:46px 18px 54px;text-align:center;display:none}}
.empty.show{{display:block}}
.empty div{{font-size:34px}}
.empty h3{{margin:10px 0 6px;font-size:17px;font-weight:800}}
.empty p{{margin:0 0 16px;color:var(--ink-2);font-size:13.5px}}
.empty button{{background:var(--forest);color:#fff;font-weight:700;font-size:13.5px;padding:10px 18px;border-radius:10px}}

/* ---------- section ---------- */
.section{{max-width:var(--maxw);margin:0 auto;padding:46px 18px 0}}
.sec-head{{display:flex;align-items:flex-end;justify-content:space-between;gap:16px;margin:0 0 18px;flex-wrap:wrap}}
.sec-kicker{{margin:0 0 6px;font-size:11.5px;font-weight:800;letter-spacing:.12em;color:var(--terra)}}
.sec-head h2{{margin:0;font-size:clamp(21px,3.2vw,28px);font-weight:800;letter-spacing:-.04em;line-height:1.3}}
.sec-head p{{margin:6px 0 0;font-size:13.5px;color:var(--ink-2);max-width:44em}}

/* calendar */
.cal-scroll{{overflow-x:auto;border:1px solid var(--line);border-radius:16px;background:var(--paper);box-shadow:var(--shadow);-webkit-overflow-scrolling:touch}}
table.cal{{width:100%;min-width:540px;border-collapse:collapse}}
table.cal thead th{{font-size:12px;font-weight:800;color:var(--ink-2);padding:13px 6px;border-bottom:1px solid var(--line);background:#fbf6ec;text-align:center}}
table.cal thead th:first-child{{text-align:left;padding-left:15px}}
table.cal thead th.now{{color:#fff;background:var(--terra);border-radius:8px 8px 0 0}}
table.cal tbody th{{text-align:left;padding:9px 10px 9px 15px;white-space:nowrap;border-bottom:1px solid #f1e9d9}}
table.cal tbody tr:last-child th,table.cal tbody tr:last-child td{{border-bottom:0}}
table.cal tbody td{{text-align:center;padding:9px 6px;border-bottom:1px solid #f1e9d9}}
.cal-open{{font-size:13.5px;font-weight:800;letter-spacing:-.02em;padding:0}}
.cal-open:hover{{color:var(--forest);text-decoration:underline;text-underline-offset:3px}}
.cal-region{{display:block;font-size:10.5px;font-weight:600;color:#8b8b7d;margin-top:1px}}
.dot{{display:inline-block;width:20px;height:20px;border-radius:7px;background:#efe8d8;border:1px solid #e4dbc7}}
.dot.on{{background:#2a6b4d;border-color:#235a41}}
.dot.now{{background:var(--terra);border-color:#a8451f;box-shadow:0 0 0 3px rgba(194,85,47,.13)}}
.cal-note{{margin:12px 0 0;font-size:12px;color:var(--ink-2)}}
.cal-note b{{color:var(--ink);font-weight:700}}

/* principles */
.principles{{display:grid;gap:14px;grid-template-columns:repeat(3,minmax(0,1fr));margin-top:4px}}
@media (max-width:820px){{.principles{{grid-template-columns:1fr}}}}
.pr{{background:var(--paper);border:1px solid var(--line);border-radius:16px;padding:20px 19px;box-shadow:var(--shadow)}}
.pr .no{{font-size:11.5px;font-weight:800;letter-spacing:.1em;color:var(--gold)}}
.pr h3{{margin:8px 0 6px;font-size:15.5px;font-weight:800;letter-spacing:-.03em}}
.pr p{{margin:0;font-size:13px;line-height:1.65;color:var(--ink-2)}}

/* ---------- footer ---------- */
.site-footer{{margin-top:54px;background:var(--navy);color:rgba(247,241,228,.72)}}
.footer-in{{max-width:var(--maxw);margin:0 auto;padding:40px 18px 26px;display:grid;gap:26px;grid-template-columns:1.4fr 1fr}}
@media (max-width:760px){{.footer-in{{grid-template-columns:1fr;gap:22px;padding-top:32px}}}}
.f-brand{{display:flex;align-items:center;gap:9px;color:var(--ivory);font-weight:800;font-size:17px;letter-spacing:-.03em;margin-bottom:10px}}
.f-about p{{margin:0 0 8px;font-size:13px;line-height:1.75;max-width:44em}}
.f-about b{{color:#f0cf9a;font-weight:700}}
.f-links{{display:flex;flex-wrap:wrap;gap:14px;margin-top:14px;font-size:12.5px}}
.f-links a{{color:rgba(247,241,228,.7);text-decoration:none;border-bottom:1px solid rgba(247,241,228,.25);padding-bottom:1px}}
.disclosure{{background:rgba(247,241,228,.06);border:1px solid rgba(247,241,228,.16);border-radius:14px;padding:16px 17px}}
.disclosure h3{{margin:0 0 8px;font-size:12px;font-weight:800;letter-spacing:.06em;color:#e8d6a8}}
.disclosure p{{margin:0;font-size:12.5px;line-height:1.7}}
.disclosure p+p{{margin-top:8px}}
.disclosure h3.disc-sub{{margin-top:14px;padding-top:13px;border-top:1px solid rgba(247,241,228,.16)}}
.disclosure code{{font-size:11.5px;background:rgba(247,241,228,.1);padding:1px 5px;border-radius:5px;white-space:nowrap}}
.footer-bottom{{max-width:var(--maxw);margin:0 auto;padding:16px 18px 30px;border-top:1px solid rgba(247,241,228,.12);
  display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;font-size:11.5px;color:rgba(247,241,228,.45)}}
.top-link{{color:rgba(247,241,228,.7);text-decoration:none;font-weight:700}}

/* ---------- modal ---------- */
.modal{{position:fixed;inset:0;z-index:120;display:none}}
.modal.open{{display:block}}
.modal-backdrop{{position:absolute;inset:0;background:rgba(9,20,28,.58);backdrop-filter:blur(3px);animation:fade .2s ease}}
.modal-panel{{position:absolute;left:0;right:0;bottom:0;display:flex;flex-direction:column;background:var(--paper);
  border-radius:24px 24px 0 0;max-height:93dvh;overflow:hidden;box-shadow:0 -12px 40px rgba(0,0,0,.3);animation:up .28s cubic-bezier(.22,.9,.3,1)}}
@keyframes up{{from{{transform:translateY(24px);opacity:.6}}to{{transform:translateY(0);opacity:1}}}}
@keyframes fade{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes pop{{from{{transform:translate(-50%,-48%);opacity:.4}}to{{transform:translate(-50%,-50%);opacity:1}}}}
@media (min-width:900px){{
  .modal-panel{{left:50%;right:auto;bottom:auto;top:50%;transform:translate(-50%,-50%);width:min(900px,92vw);
    max-height:88vh;border-radius:22px;animation:pop .22s ease}}
}}
.modal-scroll{{overflow-y:auto;overscroll-behavior:contain;-webkit-overflow-scrolling:touch}}
.modal-hero{{position:relative;width:100%;height:clamp(190px,34vh,340px);overflow:hidden;background:#e9e0cf}}
.modal-hero img{{width:100%;height:100%;object-fit:cover}}
.modal-close{{position:absolute;right:12px;top:12px;width:38px;height:38px;border-radius:50%;background:rgba(13,36,54,.72);
  color:#fff;font-size:18px;line-height:1;display:flex;align-items:center;justify-content:center;backdrop-filter:blur(4px);z-index:2}}
.modal-close:hover{{background:rgba(13,36,54,.92)}}
.modal-body{{padding:22px 20px 26px}}
@media (max-width:520px){{.modal-body{{padding:18px 16px 22px}}}}
.m-eyebrow{{margin:0 0 6px;font-size:11.5px;font-weight:800;letter-spacing:.06em;color:var(--forest)}}
.m-title{{margin:0;font-size:clamp(22px,4.6vw,30px);font-weight:800;letter-spacing:-.04em;line-height:1.28}}
.m-meta{{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0 0}}
.m-meta span{{font-size:11.5px;font-weight:700;padding:5px 10px;border-radius:999px;background:#f2ebdc;color:#6d5e42;border:1px solid #e9dfcc}}
.m-meta .season{{background:#1d4d38;color:#fff;border-color:#1d4d38}}
.m-hook{{margin:14px 0 0;font-size:15px;line-height:1.7;font-weight:600;color:#33434c}}
.m-part{{margin:26px 0 0;padding-top:22px;border-top:1px solid var(--line)}}
.m-part:first-of-type{{border-top:0;padding-top:0}}
.m-part h3{{display:flex;align-items:center;gap:8px;margin:0 0 10px;font-size:14.5px;font-weight:800;letter-spacing:-.02em}}
.m-part h3 .ico{{width:26px;height:26px;flex:0 0 auto;border-radius:8px;display:inline-flex;align-items:center;justify-content:center;font-size:13px;background:#eef3ee;color:var(--forest)}}
.m-part p{{margin:0;font-size:14px;line-height:1.8;color:#3d4b53}}
.m-list{{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:9px}}
.m-list li{{position:relative;padding-left:26px;font-size:13.5px;line-height:1.72;color:#3d4b53}}
.m-list.check li::before{{content:"✓";position:absolute;left:0;top:1px;width:18px;height:18px;border-radius:50%;
  background:#e7f0e9;color:var(--forest);font-size:11px;font-weight:900;display:flex;align-items:center;justify-content:center}}
.m-list.num{{counter-reset:n}}
.m-list.num li{{counter-increment:n;padding-left:30px}}
.m-list.num li::before{{content:counter(n);position:absolute;left:0;top:0;width:21px;height:21px;border-radius:7px;
  background:#f3e9d5;color:#8a6a2c;font-size:11px;font-weight:900;display:flex;align-items:center;justify-content:center}}
.m-note{{margin:22px 0 0;background:#fdf4e8;border:1px solid #f0dfc4;border-left:4px solid var(--gold);border-radius:12px;
  padding:13px 15px;font-size:12.8px;line-height:1.72;color:#6a5330}}
.m-note b{{color:#8a5a1c}}
.m-scale{{margin:10px 0 0;background:#f2f6f2;border:1px dashed #cfe0d3;border-radius:12px;padding:13px 15px;font-size:13px;line-height:1.72;color:#37543f}}
.modal-cta{{flex:0 0 auto;padding:12px 16px calc(12px + env(safe-area-inset-bottom));border-top:1px solid var(--line);
  background:rgba(255,253,247,.96);backdrop-filter:blur(8px);display:flex;gap:10px;align-items:center}}
.btn-buy{{flex:1;min-width:0;display:inline-flex;align-items:center;justify-content:center;gap:8px;background:var(--forest);color:#fff;
  font-size:15px;font-weight:800;padding:15px 18px;border-radius:14px;text-decoration:none;letter-spacing:-.02em;
  box-shadow:0 8px 20px -12px rgba(29,77,56,.9);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.btn-buy:hover{{background:var(--forest-2)}}
.btn-buy .ext{{font-size:13px;opacity:.85}}
.btn-close{{flex:0 0 auto;font-size:13.5px;font-weight:700;color:var(--ink-2);padding:15px 12px;border-radius:12px;background:#f2ead9}}
@media (max-width:420px){{.btn-buy{{font-size:14px;padding:14px 10px}}.modal-cta{{padding:10px 12px calc(10px + env(safe-area-inset-bottom))}}}}
.shop-note{{margin:10px 0 0;font-size:11.5px;color:#8d8776;line-height:1.6}}
</style>
</head>
<body>

<header class="site-header">
  <div class="header-in">
    <a class="brand" href="./">
      <span class="brand-mark" aria-hidden="true">🌾</span>
      <span class="brand-txt">
        <span class="brand-name">담아온상회</span>
        <span class="brand-sub">12월 제철 농수산 큐레이션</span>
      </span>
    </a>
    <nav class="nav" aria-label="주요 섹션">
      <a href="#pick">제철 8종</a>
      <a href="#calendar">제철 달력</a>
      <a href="#about">큐레이션 기준</a>
    </nav>
    <span class="header-month">12월</span>
  </div>
</header>

<main>
  <section class="hero">
    <div class="hero-in">
      <p class="eyebrow"><span class="dot"></span>2026년 12월 · 산지에서 고른 제철</p>
      <h1>12월, 한 달 중 가장 <em>맛있는 때</em><br>바다와 밭을 담았습니다</h1>
      <p class="hero-lead">겨울 바다가 기름을 올린 대방어, 찬바람에 알이 찬 통영 굴, 노지에서 익은 제주 감귤까지.
        장보기 전에 3초만 훑어보면 실패 없는 <b>고르는 법</b>과 <b>손질·보관 팁</b>을 한 장에 정리했습니다.</p>
      <button class="hero-feature" type="button" data-open="buri" aria-label="대방어 상세 보기">
        <span class="hf-img"><img src="assets/items/buri-800.webp" alt="" width="800" height="600" loading="eager"></span>
        <span class="hf-txt">
          <span class="hf-k">이번 달 첫 담음</span>
          <span class="hf-t">대방어 뱃살, 12월이 절정</span>
        </span>
      </button>
      <ul class="hero-stats">
        <li><b>8가지</b><span>12월 제철 먹거리</span></li>
        <li><b>{pick_total}개</b><span>신선한 것 고르는 법</span></li>
        <li><b>{keep_total}개</b><span>보관 · 손질 팁</span></li>
        <li><b>{len(sea)} : {len(farm)}</b><span>바다 : 밭</span></li>
      </ul>
    </div>
  </section>

  <section class="quick" aria-label="제철 품목 바로가기">
    <div class="quick-in">
      <span class="quick-label">이번 달</span>
{chips}
    </div>
  </section>

  <section class="controls" id="pick">
    <div class="search-box">
      <span class="ic" aria-hidden="true">🔍</span>
      <input id="search" type="search" inputmode="search" autocomplete="off"
             placeholder="제철 먹거리 검색 (예: 굴, 딸기, 숙성)" aria-label="제철 먹거리 검색">
      <button class="search-clear" id="searchClear" type="button" aria-label="검색어 지우기">✕</button>
    </div>
    <div class="tabs" role="group" aria-label="카테고리 필터">
      <button class="tab" type="button" data-cat="all" aria-pressed="true">전체 <span class="n">{len(ITEMS)}</span></button>
      <button class="tab" type="button" data-cat="sea" aria-pressed="false">🐟 제철 수산 <span class="n">{len(sea)}</span></button>
      <button class="tab" type="button" data-cat="farm" aria-pressed="false">🍊 과일·농산 <span class="n">{len(farm)}</span></button>
    </div>
    <div class="result-bar">
      <p id="resultText" aria-live="polite"><strong>{len(ITEMS)}</strong>가지 제철을 담았습니다</p>
      <button class="reset" id="resetBtn" type="button">필터 초기화</button>
    </div>
  </section>

  <div class="grid" id="grid">
{CARDS}
  </div>

  <div class="empty" id="empty">
    <div aria-hidden="true">🧺</div>
    <h3>그 품목은 이번 달 목록에 없어요</h3>
    <p>다른 이름으로 찾아보시거나, 12월 제철 8종을 모두 보세요.</p>
    <button type="button" id="emptyReset">전체 보기</button>
  </div>

  <section class="section" id="calendar">
    <div class="sec-head">
      <div>
        <p class="sec-kicker">SEASON CALENDAR</p>
        <h2>언제가 가장 맛있는지, 한눈에</h2>
        <p>진한 칸이 그 품목의 제철입니다. 12월 칸은 지금 이 달.</p>
      </div>
    </div>
    <div class="cal-scroll">
      <table class="cal">
        <caption class="sr-only">품목별 제철 개월 (11월~3월)</caption>
        <thead>
          <tr>
            <th scope="col">품목</th>
            <th scope="col">11월</th>
            <th scope="col" class="now">12월</th>
            <th scope="col">1월</th>
            <th scope="col">2월</th>
            <th scope="col">3월</th>
          </tr>
        </thead>
        <tbody>
{CAL}
        </tbody>
      </table>
    </div>
    <p class="cal-note"><b>읽는 법</b> · 칸이 칠해진 달이 제철입니다. 산지와 작황에 따라 조금씩 앞뒤로 움직일 수 있어요.</p>
  </section>

  <section class="section" id="about">
    <div class="sec-head">
      <div>
        <p class="sec-kicker">HOW WE PICK</p>
        <h2>담아온상회가 고르는 기준</h2>
        <p>많이 파는 것을 나열하지 않고, 지금 이 달에 가장 맛있는 것만 담았습니다.</p>
      </div>
    </div>
    <div class="principles">
      <div class="pr">
        <p class="no">01</p>
        <h3>제철과 산지가 먼저</h3>
        <p>가격이나 인기보다 그 달에 가장 맛이 오르는 시기와 대표 산지를 기준으로 골랐습니다. 대방어는 겨울, 감귤은 노지가 익는 12월처럼요.</p>
      </div>
      <div class="pr">
        <p class="no">02</p>
        <h3>장보기 전 3초 체크</h3>
        <p>고르는 법은 눈·손·코로 바로 확인할 수 있는 것만 적었습니다. 눈이 맑은지, 입을 다물었는지, 눌렀을 때 탄력이 있는지.</p>
      </div>
      <div class="pr">
        <p class="no">03</p>
        <h3>사 온 뒤까지</h3>
        <p>제철 재료는 보관에서 맛이 갈립니다. 온도와 기간, 씻는 순서까지 담아 두었으니 사 온 날 한 번만 확인해 보세요.</p>
      </div>
    </div>
  </section>
</main>

<footer class="site-footer">
  <div class="footer-in">
    <div class="f-about">
      <div class="f-brand"><span aria-hidden="true">🌾</span> 담아온상회</div>
      <p>12월 제철 농수산을 산지별로 골라, <b>제철인 이유 · 고르는 법 · 보관과 손질</b>을 한 장에 정리하는 큐레이션 가이드입니다.
        장을 보러 가기 전에 필요한 것만 빠르게 확인하세요.</p>
      <p>가격과 재고, 실제 상품의 상태는 판매처와 산지 사정에 따라 달라집니다. 제철 시기도 작황에 따라 조금씩 움직입니다.</p>
      <div class="f-links">
        <a href="#pick">제철 8종</a>
        <a href="#calendar">제철 달력</a>
        <a href="#about">큐레이션 기준</a>
      </div>
    </div>
    <div class="disclosure">
      <h3>쿠팡 파트너스 고지</h3>
      <p>이 사이트는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</p>
      <p>상품 링크는 쿠팡 파트너스 링크로 연결되며, 구매 가격은 일반 구매와 동일합니다.</p>
      <h3 class="disc-sub">방문 통계</h3>
      <p>방문자 수와 상품 링크 클릭 같은 이용 기록을 Google Analytics 4(<code>G-GFRNHP2GC4</code>)로 익명 수집합니다. 이름·전화번호처럼 개인을 알아볼 수 있는 값은 보내지 않습니다.</p>
    </div>
  </div>
  <div class="footer-bottom">
    <span>© 2026 담아온상회 · 12월 기준 정보 · 개인이 운영하는 정보 사이트입니다.</span>
    <a class="top-link" href="#top">맨 위로 ↑</a>
  </div>
</footer>

<div class="modal" id="modal" aria-hidden="true">
  <div class="modal-backdrop" data-close></div>
  <div class="modal-panel" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
    <button class="modal-close" id="modalClose" type="button" aria-label="상세 닫기" data-close>✕</button>
    <div class="modal-scroll" id="modalScroll">
      <div class="modal-hero"><img id="modalImg" alt="" width="800" height="600"></div>
      <div class="modal-body">
        <p class="m-eyebrow" id="modalEyebrow"></p>
        <h2 class="m-title" id="modalTitle"></h2>
        <div class="m-meta" id="modalMeta"></div>
        <p class="m-hook" id="modalHook"></p>
        <div id="modalParts"></div>
        <p class="shop-note">링크는 쿠팡 파트너스 링크로 연결됩니다. 가격·재고는 판매처 기준이며, 구매 시 이 사이트가 일정액의 수수료를 받을 수 있습니다.</p>
      </div>
    </div>
    <div class="modal-cta">
      <a class="btn-buy" id="modalBuy" href="#" target="_blank" rel="noopener sponsored nofollow">쿠팡에서 상품 보기 <span class="ext" aria-hidden="true">↗</span></a>
      <button class="btn-close" type="button" data-close>닫기</button>
    </div>
  </div>
</div>

<script>
/* ============================================================
   PRODUCTS — 상품 데이터. 쿠팡파트너스 링크로 바꿀 때는
   각 항목의 affiliateUrl 값만 교체하면 카드·상세·버튼이 모두 바뀝니다.
   (원본: data/products.json → build.py 로 이 배열이 생성됩니다)
   ============================================================ */
const PRODUCTS = {PRODUCTS_JS};

(function () {{
  "use strict";
  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));

  const CATS = {{ sea: "🐟 제철 수산", farm: "🍊 과일·농산" }};
  const byId = {{}};
  PRODUCTS.forEach(p => {{ byId[p.id] = p; }});

  /* ---------- filter & search ---------- */
  const grid = $("#grid");
  const cards = $$(".card", grid);
  const resultText = $("#resultText");
  const resetBtn = $("#resetBtn");
  const empty = $("#empty");
  const search = $("#search");
  const clearBtn = $("#searchClear");
  const tabs = $$(".tab");
  let cat = "all";
  let q = "";

  const norm = s => (s || "").toLowerCase().replace(/\\s+/g, "");

  function haystack(p) {{
    return norm([p.name, p.region, p.hook, p.season, p.badge,
      (p.tags || []).join(" "), (p.keywords || []).join(" ")].join(" "));
  }}
  const HAY = {{}};
  PRODUCTS.forEach(p => {{ HAY[p.id] = haystack(p); }});

  function apply() {{
    const needle = norm(q);
    let shown = 0;
    cards.forEach(card => {{
      const p = byId[card.dataset.id];
      const catOk = cat === "all" || p.category === cat;
      const qOk = !needle || HAY[p.id].indexOf(needle) !== -1;
      const ok = catOk && qOk;
      card.hidden = !ok;
      if (ok) shown++;
    }});
    const active = cards[0] && (cat !== "all" || needle);
    empty.classList.toggle("show", shown === 0);
    grid.style.display = shown === 0 ? "none" : "";
    resetBtn.classList.toggle("show", !!active);
    clearBtn.classList.toggle("show", !!q);
    resultText.innerHTML = needle || cat !== "all"
      ? "<strong>" + shown + "</strong>가지가 조건에 맞습니다"
      : "<strong>" + shown + "</strong>가지 제철을 담았습니다";
  }}

  search.addEventListener("input", e => {{ q = e.target.value; apply(); }});
  search.addEventListener("keydown", e => {{
    if (e.key === "Escape") {{ search.value = ""; q = ""; apply(); }}
  }});
  clearBtn.addEventListener("click", () => {{
    search.value = ""; q = ""; apply(); search.focus();
  }});
  tabs.forEach(t => t.addEventListener("click", () => {{
    cat = t.dataset.cat;
    tabs.forEach(x => x.setAttribute("aria-pressed", String(x === t)));
    apply();
  }}));
  function resetAll() {{
    cat = "all"; q = ""; search.value = "";
    tabs.forEach(x => x.setAttribute("aria-pressed", String(x.dataset.cat === "all")));
    apply();
  }}
  resetBtn.addEventListener("click", resetAll);
  $("#emptyReset").addEventListener("click", resetAll);

  /* ---------- affiliate links ---------- */
  cards.forEach(card => {{
    const p = byId[card.dataset.id];
    const a = $(".card-shop", card);
    if (p && a && p.affiliateUrl) a.href = p.affiliateUrl;
  }});

  /* ---------- GA4: 쿠팡 CTA 클릭 이벤트 ----------
     광고 차단기로 gtag.js 가 막혀도 오류 없이 넘어가도록 함수 존재를 먼저 확인합니다. */
  function trackCoupang(id, placement) {{
    const p = byId[id];
    if (!p || typeof gtag !== "function") return;
    gtag("event", "coupang_click", {{
      item_id: p.id,
      item_name: p.name,
      placement: placement
    }});
  }}
  cards.forEach(card => {{
    const a = $(".card-shop", card);
    if (a) a.addEventListener("click", () => trackCoupang(card.dataset.id, "card"));
  }});

  /* ---------- modal ---------- */
  const modal = $("#modal");
  const panel = $(".modal-panel", modal);
  const scroll = $("#modalScroll");
  const modalImg = $("#modalImg");
  const modalEyebrow = $("#modalEyebrow");
  const modalTitle = $("#modalTitle");
  const modalMeta = $("#modalMeta");
  const modalHook = $("#modalHook");
  const modalParts = $("#modalParts");
  const modalBuy = $("#modalBuy");
  modalBuy.addEventListener("click", () => trackCoupang(currentId, "modal"));
  const closeBtn = $("#modalClose");
  let lastFocus = null;
  let currentId = null;
  const esc = s => String(s).replace(/[&<>"']/g, c => ({{ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }})[c]);

  function part(ico, title, inner, cls) {{
    return '<section class="m-part"><h3><span class="ico" aria-hidden="true">' + ico + '</span>' + title + "</h3>" + inner + "</section>";
  }}
  function ul(items, cls) {{
    return '<ul class="m-list ' + cls + '">' + items.map(t => "<li>" + esc(t) + "</li>").join("") + "</ul>";
  }}

  function open(id) {{
    const p = byId[id];
    if (!p) return;
    currentId = p.id;
    lastFocus = document.activeElement;
    modalImg.src = "assets/items/" + p.image + "-800.webp";
    modalImg.alt = p.region + " " + p.name;
    modalEyebrow.textContent = CATS[p.category] + " · " + p.region;
    modalTitle.textContent = p.name;
    modalMeta.innerHTML = '<span class="season">' + esc(p.season) + "</span>" +
      p.tags.map(t => "<span>" + esc(t) + "</span>").join("");
    modalHook.textContent = p.hook;
    let html = part("🌡️", "왜 지금이 제철일까", "<p>" + esc(p.detail.why) + "</p>");
    if (p.detail.sizes) html += part("📏", "크기 · 부위 · 종류 안내", '<p class="m-scale">' + esc(p.detail.sizes) + "</p>");
    html += part("👀", "신선한 것 고르는 법", ul(p.detail.pick, "check"));
    html += part("🧊", "보관 · 손질 팁", ul(p.detail.keep, "num"));
    html += part("🍽️", "이렇게 먹으면 좋아요", ul(p.detail.enjoy, "check"));
    if (p.detail.note) html += '<p class="m-note"><b>알아두세요</b> · ' + esc(p.detail.note) + "</p>";
    modalParts.innerHTML = html;
    modalBuy.href = p.affiliateUrl || "#";
    modalBuy.setAttribute("aria-label", p.name + " 쿠팡에서 보기 (새 창)");
    scroll.scrollTop = 0;
    modal.classList.add("open");
    modal.setAttribute("aria-hidden", "false");
    document.body.classList.add("modal-open");
    closeBtn.focus({{ preventScroll: true }});
  }}

  function close() {{
    modal.classList.remove("open");
    modal.setAttribute("aria-hidden", "true");
    document.body.classList.remove("modal-open");
    if (lastFocus && lastFocus.focus) lastFocus.focus({{ preventScroll: true }});
  }}

  document.addEventListener("click", e => {{
    const opener = e.target.closest("[data-open]");
    if (opener) {{ e.preventDefault(); open(opener.dataset.open); return; }}
    if (e.target.closest("[data-close]")) {{ e.preventDefault(); close(); }}
  }});

  document.addEventListener("keydown", e => {{
    if (!modal.classList.contains("open")) return;
    if (e.key === "Escape") {{ e.preventDefault(); close(); return; }}
    if (e.key === "Tab") {{
      const f = $$('a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])', modal)
        .filter(el => el.offsetParent !== null);
      if (!f.length) return;
      const first = f[0], last = f[f.length - 1];
      if (e.shiftKey && document.activeElement === first) {{ e.preventDefault(); last.focus(); }}
      else if (!e.shiftKey && document.activeElement === last) {{ e.preventDefault(); first.focus(); }}
    }}
  }});

  apply();
}})();
</script>
</body>
</html>
"""

(ROOT / "index.html").write_text(HTML, encoding="utf-8")

sitemap = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>{SITE}</loc>
    <lastmod>{LASTMOD}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>1.0</priority>
  </url>
</urlset>
"""
(ROOT / "sitemap.xml").write_text(sitemap, encoding="utf-8")

robots = f"""User-agent: *
Allow: /
Disallow: /og-src.html
Disallow: /build.py
Disallow: /verify.py
Disallow: /render-assets.py
Disallow: /data/

Sitemap: {SITE}sitemap.xml
"""
(ROOT / "robots.txt").write_text(robots, encoding="utf-8")

print(f"index.html {len(HTML)/1024:.1f}KB · items {len(ITEMS)} · pick {pick_total} · keep {keep_total}")
print(f"{len(sea)} sea / {len(farm)} farm")
