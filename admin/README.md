# /admin/

향후 Firebase 인증으로 보호되는 관리자 페이지가 들어갈 자리입니다.

## 예정된 기능

- **배너 관리** — 메인 페이지 상단 슬라이드 배너 추가/수정/순서 변경/노출 기간 설정
- **일정 관리** — 관리사별 가용 일정, 예약 확정·취소, 출장 동선 관리
- **후기 관리** — `/public/reviews.html`에 표시되는 후기 등록·삭제, 노출 여부 토글
- **요금/코스 관리** — `data/districts.json`의 코스 정보를 GUI로 편집
- **지역 콘텐츠 관리** — 동별 페이지의 랜드마크·문구 변경 (Firestore 저장 후 정적 재빌드 트리거)

## 기술 스택 (예정)

- Firebase Authentication (이메일 + 휴대폰 2FA)
- Firestore (배너/일정/후기 저장)
- Firebase Hosting (별도 사이트로 분리) — `admin.busandalligi.com` 등의 서브도메인 권장
- React 또는 Svelte SPA

## 보안 원칙

- `/public/`과 완전 분리된 호스팅으로 운영
- IP 화이트리스트 + OTP 2단계 인증
- Firestore 보안 규칙으로 관리자 UID만 쓰기 허용
- 모든 변경은 audit log에 기록

> ⚠️ 현재는 빈 디렉터리입니다. 코드를 추가하기 전 이 README의 보안 원칙을 먼저 검토하세요.
