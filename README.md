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
├── admin/                    # 🔵 관리자 사이트 (현재: hosting 부트스트랩 페이지)
│   ├── README.md
│   └── dist/index.html       # firebase deploy --only hosting:admin 검증용
├── firebase/                 # 🟠 Firebase 백엔드 (스캐폴딩 완료)
│   ├── README.md             # 부트스트랩 가이드 (8단계)
│   ├── firebase.json         # Hosting/Firestore/Functions/Storage/Emulator
│   ├── .firebaserc           # 프로젝트 별칭 (REPLACE-ME)
│   ├── firestore.rules       # 보안 규칙
│   ├── firestore.indexes.json
│   ├── storage.rules
│   └── functions/            # Cloud Functions (Node 20)
│       ├── package.json
│       └── index.js          # healthCheck / triggerRebuild / onReviewCreated
└── .github/workflows/pages.yml   # public/만 GitHub Pages로 배포
```

세 영역의 역할:

| 폴더 | 역할 | 배포처(예정) |
|---|---|---|
| `public/` | 일반 사용자에게 노출되는 정적 HTML | GitHub Pages |
| `admin/` | 운영자만 접근하는 관리 콘솔(배너·일정·후기 관리) | Firebase Hosting (서브도메인) |
| `firebase/` | Firestore 규칙·Cloud Functions·`firebase.json` | Firebase 프로젝트 |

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

`main`(또는 `claude/busan-district-pages-AVZxg`) 푸시 시 GitHub Actions가
자동으로 `python3 generate.py`를 돌려 `public/`을 GitHub Pages에 게시합니다.

GitHub 저장소 → Settings → Pages → Source를 **"GitHub Actions"**로 설정하세요.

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
- [x] 전화번호 `tel:` 링크 및 카카오톡 ID 노출
- [ ] HTTPS 강제 (호스팅 설정)
- [ ] 동별 실사 사진(저작권 보유분) 추가

## 브랜드 정보

- 상호: 부산달리기
- 전화: 0508-202-4742
