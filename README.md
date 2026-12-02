# 🌾 담아온상회 (Damaon)

**12월 제철 농수산 큐레이션 · 산지 고르는 법 & 추천** — 정적 단일 페이지 사이트입니다.

- 라이브: https://mydaesu-lab.github.io/damaon/
- 구성: 서버·프레임워크 없음. `index.html` + `assets/` 만으로 동작합니다.

## 폴더 구조

```
index.html        # 배포되는 페이지 (build.py로 생성)
sitemap.xml       # build.py로 생성
robots.txt        # build.py로 생성
assets/
  items/          # 상품 일러스트 (800w / 400w webp)
  og-image.png    # 공유 미리보기 1200x630
  favicon.svg · apple-touch-icon.png · icon-192.png · icon-512.png
data/products.json  # 상품 데이터 원본 (문구·링크·제철 개월)
build.py          # data/products.json → index.html · sitemap.xml · robots.txt
render-assets.py  # og-image · 아이콘 렌더 (og-src.html 사용)
verify.py         # Playwright 로컬 검증 (1280/390/360, 넘침·콘솔·필터·검색·모달)
og-src.html       # og-image 소스
```

## 쿠팡파트너스 링크 교체

1. `data/products.json` 의 각 상품 `affiliateUrl` 값을 파트너스 링크로 바꿉니다.
2. `python3 build.py` 를 실행하면 카드 링크·상세 모달 CTA가 모두 바뀝니다.
3. 커밋·푸시하면 라이브에 반영됩니다.

`index.html` 안의 `PRODUCTS` 배열(스크립트 상단)에도 같은 링크가 들어가므로, 급하면 그 배열만
직접 고쳐도 됩니다. 현재 8개 상품 모두 쿠팡파트너스 단축 링크(`https://link.coupang.com/a/...`)로
연결되어 있습니다.

## 문구·품목 추가

`data/products.json` 의 `items` 배열에 항목을 추가하고 `python3 build.py`.
`sitemap.xml`의 `lastmod`도 `build.py` 안에서 함께 갱신됩니다.

## 방문 통계 (GA4)

Google Analytics 4 측정 ID `G-GFRNHP2GC4` 로 방문과 상품 링크 클릭을 집계합니다(제로포켓과 같은 속성).

- 모든 페이지: `gtag('config', 'G-GFRNHP2GC4')` — gtag.js·스니펫은 `build.py` 의 `<head>` 에서 생성됩니다.
- 상품 클릭: 카드의 `쿠팡 ↗`·상세 모달의 `쿠팡에서 상품 보기 ↗` 를 누르면 `coupang_click` 이벤트가 `item_id`, `item_name`, `placement`(`card` / `modal`)와 함께 전송됩니다.
- 광고 차단기로 gtag.js 가 막혀도 `typeof gtag === 'function'` 확인 후 조용히 건너뛰므로 JS 오류가 나지 않습니다.

## 검증

```bash
LD_LIBRARY_PATH=/workspace/.tmp-chromelibs/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH python3 verify.py
```

70개 항목(3개 뷰포트 콘솔 오류·가로 넘침·이미지 로드 + 필터·검색·모달·키보드 + GA4 클릭 이벤트·차단기 환경)을 검사합니다.

## 고지

이 사이트는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.
