# 부산달리기 — 부산 출장 마사지 사이트

부산 16개 구·군 + 약 100여 개 동 단위로 SEO 랜딩 페이지를 자동 생성합니다.
정적 사이트(`/public/`)와 향후 추가될 관리자/백엔드(`/admin/`, `/firebase/`)를
분리해 두어, 단계적 확장이 가능합니다.

## 폴더 구조

```
busanrun1/
├── data/districts.json       # 구·동·랜드마크·인근 숙소 데이터 (source of truth)
├── assets/                   # 빌드에 복사될 원본 CSS/JS
│   ├── css/style.css
│   └── js/main.js
├── generate.py               # 정적 사이트 생성기 — 결과를 public/에 작성
├── public/                   # 🟢 정적 HTML 빌드 산출물 (배포 대상)
│   ├── index.html, about.html, services.html, ...
│   ├── area/busan/...        # 구·군·동 랜딩 페이지 (122개)
│   ├── assets/               # 빌드 시 assets/에서 복사
│   ├── sitemap.xml
│   └── robots.txt
├── admin/                    # ⚠️ DEPRECATED — admin/DEPRECATED.md 참고 (사용 안 함)
├── firebase/                 # ⚠️ DEPRECATED — firebase/DEPRECATED.md 참고 (사용 안 함)
└── .github/workflows/pages.yml   # public/만 GitHub Pages로 배포
```

현재 운영 구조:

| 폴더 | 역할 | 배포처 |
|---|---|---|
| `public/` | 일반 사용자에게 노출되는 정적 HTML | GitHub Pages |
| `data/ads.json` | 광고 데이터 (엑셀에서 변환) | — |
| `worker/` (예정) | 광고 문의 → 텔레그램 알림 백엔드 | Cloudflare Workers |
| `admin/`, `firebase/` | **사용 중단**. 향후 재도입 가능성을 위해 자리만 유지 | — |

## URL 컨벤션

```
/                                    → 메인
/area/busan/                         → 부산 지역 허브
/area/busan/haeundae-gu/             → 해운대구
/area/busan/haeundae-gu/u-dong/      → 우동 상세
```

## 빌드

```bash
python3 generate.py
```

- `data/districts.json`을 읽어 `public/`에 131개 HTML + sitemap/robots 생성
- `assets/`를 `public/assets/`로 자동 복사
- 매 빌드는 `public/`만 다시 쓰며 `admin/`, `firebase/`는 건드리지 않음

## 배포

### Cloudflare Pages (현재 운영)

GitHub 리포지토리에 연결된 Cloudflare Pages 프로젝트(`busanrun1`)가
푸시될 때마다 자동 빌드·배포합니다. 정적 사이트(`public/`)와
서버리스 함수(`functions/contact.js`)를 한 도메인에서 같이 서빙합니다.

**Cloudflare Pages 빌드 설정** (Settings → Build):

| 항목 | 값 |
|---|---|
| Build command | `python3 generate.py` |
| Build output directory | `public` |
| Root directory | `/` (기본) |

**환경 변수 / Secrets** (Settings → Variables and Secrets,
모두 "암호" 유형):

| 이름 | 용도 |
|---|---|
| `TELEGRAM_BOT_TOKEN_1` | 봇1 토큰 |
| `TELEGRAM_CHAT_ID_1`   | 사장1 chat_id |
| `TELEGRAM_BOT_TOKEN_2` | 봇2 토큰 |
| `TELEGRAM_CHAT_ID_2`   | 사장2 chat_id |

### Pages Functions

- `functions/contact.js` → `POST /contact` 엔드포인트
- 광고 문의 폼이 같은 도메인의 `/contact`로 POST → 두 사장님 텔레그램 동시 알림
- 같은 origin이라 CORS 불필요

### GitHub Pages (백업)

`.github/workflows/pages.yml`로 GitHub Pages에도 동일하게 배포 가능.
주 운영은 Cloudflare Pages로 가고, GitHub Pages는 백업/이중화 용도.

## 변경 가이드

- **새 동 추가**: `data/districts.json`의 해당 구 `dongs` 배열에 항목 추가 → 재빌드
- **요금 변경**: `generate.py` 상단의 `COURSES` 수정 → 재빌드
- **사업자 정보**: `data/districts.json`의 `brand` 객체 수정 → 재빌드
- **도메인 배포**: `generate.py`의 `SITE_URL`을 실 도메인으로 교체 → 재빌드

## SEO/EEAT 체크리스트

- [x] 동별 고유 랜드마크·인근 숙소·서면 기준 소요시간으로 본문 차별화
- [x] canonical, OG, description 메타 자동 생성
- [x] 푸터 사업자 정보(상호·대표자·번호·주소) 고정 노출
- [x] 개인정보처리방침 / 이용약관 페이지
- [x] sitemap.xml, robots.txt 자동 생성
- [x] 전화번호 `tel:` 링크 및 텔레그램 핸들 노출
- [ ] HTTPS 강제 (호스팅 설정)
- [ ] 동별 실사 사진(저작권 보유분) 추가

## 브랜드 정보

- 상호: 부산달리기
- 전화: 0508-202-4742
