# 부산달리기 — 부산 출장 마사지 정적 사이트

부산 16개 구·군 + 약 100여 개 동 단위로 SEO 랜딩 페이지를 자동 생성하는
정적 사이트입니다. `data/districts.json`을 수정하고 `python3 generate.py`를
실행하면 사이트 전체가 재빌드됩니다.

## 구조

```
data/districts.json           # 지역·동·랜드마크·인근 숙소 데이터
generate.py                   # 정적 사이트 생성기
assets/css/style.css          # 공통 스타일
assets/js/main.js             # 모바일 메뉴 토글
index.html                    # 메인
about.html                    # 업체소개 (EEAT)
services.html                 # 서비스 안내
pricing.html                  # 요금 안내
reviews.html                  # 이용 후기
booking.html                  # 예약/문의
faq.html                      # 공지/FAQ
privacy.html / terms.html     # 개인정보처리방침 / 이용약관
area/busan/index.html         # 부산 지역 허브
area/busan/<gu>/index.html    # 구·군 허브 (×16)
area/busan/<gu>/<dong>/...    # 동 상세 (×105)
sitemap.xml / robots.txt      # SEO
```

## URL 컨벤션

명세서대로 영문 슬러그 기반의 깊은 경로 구조를 사용합니다.

```
/area/busan/                    → 부산 메인
/area/busan/haeundae-gu/         → 해운대구
/area/busan/haeundae-gu/u-dong/  → 우동 상세
```

## 빌드

```bash
python3 generate.py
```

빌드 결과는 모두 저장소 루트에 그대로 작성됩니다(서버 설정 없이 정적
호스팅 가능). GitHub Pages, Netlify, S3 어디든 그대로 업로드하면 됩니다.

## 변경 가이드

- 새 동 추가: `data/districts.json`의 해당 구 `dongs` 배열에 항목을 추가하고
  `python3 generate.py` 실행.
- 요금 변경: `generate.py` 상단의 `COURSES`를 수정.
- 사업자 정보 변경: `data/districts.json`의 `brand` 객체를 수정.
- 도메인 배포 시: `generate.py`의 `SITE_URL`을 실 도메인으로 교체 후 재빌드
  (canonical / OG / sitemap에 반영됨).

## SEO/EEAT 체크리스트

- [x] 동별 고유 랜드마크·인근 숙소·서면 기준 소요시간으로 본문 차별화
- [x] 메인/구·군/동 페이지 canonical, OG, description 메타 자동 생성
- [x] 푸터 사업자 정보(상호·대표자·번호·주소) 고정 노출
- [x] 개인정보처리방침 / 이용약관 페이지
- [x] sitemap.xml, robots.txt 자동 생성
- [x] 전화번호 `tel:` 링크 및 카카오톡 ID 노출
- [ ] 배포 시 HTTPS 강제 (호스팅 설정)
- [ ] 동별 실사 사진 추가(저작권 보유분만)

## 브랜드 정보

- 상호: 부산달리기
- 전화: 0508-202-4742
