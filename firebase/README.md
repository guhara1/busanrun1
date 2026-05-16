# /firebase/

향후 추가될 Firebase 백엔드 설정·배포 산출물 자리입니다.

## 예정 파일

```
/firebase/
├── firebase.json           # Hosting / Firestore / Functions 라우팅
├── firestore.rules         # Firestore 보안 규칙 (관리자 UID만 쓰기)
├── firestore.indexes.json  # 복합 인덱스 정의
├── storage.rules           # 후기 이미지 업로드 권한
├── functions/              # Cloud Functions (예: 예약 알림, 재빌드 트리거)
│   ├── package.json
│   └── index.js
└── .firebaserc             # 프로젝트 별칭
```

## 분리 이유

- **정적 사이트(`/public/`)는 GitHub Pages**로 배포 — 무료, 빠른 CDN, SEO에 유리
- **관리자(`/admin/`)는 Firebase Hosting**으로 분리 배포 — 인증 보호, 빌드 파이프라인 별개
- **백엔드 설정(`/firebase/`)**은 Functions/Firestore 정의만 모아 관리

## 도입 순서 (제안)

1. `firebase init` — Hosting / Firestore / Functions / Storage 활성화
2. `firestore.rules` 작성 (모든 컬렉션 기본 deny → 관리자 UID만 allow)
3. `/admin/`에 React SPA 골격 추가, Firebase Auth 연동
4. Cloud Function으로 "배너/일정 변경 → GitHub Pages 재빌드 트리거" 구현
5. 도메인 연결: `admin.busandalligi.com` (Firebase) / `busandalligi.com` (Pages)

> ⚠️ 현재는 빈 디렉터리입니다. `firebase init` 실행 시 이 폴더를 CWD로 지정하세요.
