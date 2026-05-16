# /firebase/

부산달리기 백엔드(Firebase) 설정. **`firebase init` 결과물이 이미 스캐폴딩
되어 있어** Firebase 프로젝트 ID만 연결하면 바로 배포 가능합니다.

## 파일 구조

```
firebase/
├── firebase.json           # Hosting(admin) / Firestore / Functions / Storage / 에뮬레이터
├── .firebaserc             # 프로젝트 별칭 (현재 placeholder)
├── firestore.rules         # Firestore 보안 규칙 (기본 deny + admin UID 허용)
├── firestore.indexes.json  # 복합 인덱스 (banners, reviews, schedules)
├── storage.rules           # Storage 규칙 (이미지 5MB, 관리자만 삭제)
└── functions/              # Cloud Functions (Node 20)
    ├── package.json
    ├── index.js            # healthCheck, triggerRebuild, onReviewCreated
    ├── .eslintrc.json
    └── .gitignore
```

연관: `admin/dist/index.html`은 `hosting:admin` 배포 검증용 부트스트랩
페이지입니다.

## 초기 부트스트랩 (1회)

### 1) Firebase CLI 설치 & 로그인
```bash
npm install -g firebase-tools
firebase login
```

### 2) Firebase Console에서 프로젝트 생성
- https://console.firebase.google.com 접속
- "프로젝트 추가" → 예: `busandalligi-prod`
- **Blaze(종량) 요금제 활성화** — Cloud Functions·외부 fetch 사용 시 필요
- Firestore Database "Native mode" 생성 (asia-northeast3 권장 — 서울)
- Storage 활성화 (asia-northeast3)
- Authentication → Email/Password, Phone 활성화

### 3) Hosting 사이트 분리 생성 (관리자 전용)
Firebase Console → Hosting → "다른 사이트 추가" → 사이트 ID 예: `busandalligi-admin`

### 4) 로컬 프로젝트와 연결
`firebase/.firebaserc`에서 `busandalligi-REPLACE-ME`를 실제 프로젝트 ID로
치환한 뒤:
```bash
cd firebase
firebase use --add        # 만든 프로젝트 선택, alias=default
firebase target:apply hosting admin busandalligi-admin
```

### 5) Functions 의존성 설치
```bash
cd firebase/functions
npm install
cd ..
```

### 6) GitHub PAT를 Secret으로 등록 (재빌드 트리거용)
`triggerRebuild` 함수가 GitHub Actions를 dispatch하려면 PAT가 필요합니다.
- GitHub → Settings → Developer settings → Personal access tokens → Fine-grained
- 권한: `busanrun1` 저장소에 **Actions: read and write**, **Contents: read**
- Firebase에 비밀로 등록:
```bash
cd firebase
firebase functions:secrets:set GITHUB_TOKEN
# 프롬프트에 PAT 붙여넣기
```

### 7) 관리자 UID 등록 (Firestore)
보안 규칙은 `admins/{uid}` 문서가 존재하는 사용자만 관리자로 인정합니다.
Firebase Console → Authentication → "사용자 추가"로 본인 계정 생성 후,
Firestore에 다음 문서를 수동 생성:
```
컬렉션: admins
문서 ID: <본인 Auth UID>
필드: { "name": "홍길동", "role": "owner" }
```

### 8) 전체 배포
```bash
cd firebase
firebase deploy
# 또는 부분 배포
firebase deploy --only firestore:rules
firebase deploy --only storage
firebase deploy --only functions
firebase deploy --only hosting:admin
```

## 로컬 개발 (에뮬레이터)

전체 백엔드를 로컬에서 띄울 수 있습니다.
```bash
cd firebase
firebase emulators:start
# UI: http://localhost:4000
# Auth: 9099, Firestore: 8080, Functions: 5001, Storage: 9199
```

## 데이터 모델 (Firestore 컬렉션)

| 컬렉션 | 역할 | 공개 읽기 | 쓰기 |
|---|---|---|---|
| `banners/{id}` | 메인 배너 (title, image_url, link, start_at, end_at, order, **active**) | active=true만 | 관리자만 |
| `managers/{id}` | 관리사 (nickname, certs[], years_exp, **active**) | active=true만 | 관리자만 |
| `reviews/{id}` | 후기 (district_slug, dong_slug, course, stars, body, date, **published**) | published=true만 | 누구나 create(published=false 강제), 관리자만 update/delete |
| `schedules/{id}` | 일정 (manager_id, date, time_slots[], status) | ❌ | 관리자만 |
| `admins/{uid}` | 관리자 메타 (role, name) | 본인만 | Console에서 수동 |
| `audit_logs/{id}` | 감사 로그 (action, actor, at) | 관리자만 | 함수만 (admin SDK) |

자세한 규칙은 `firestore.rules` 참고.

## Functions 목록

| 이름 | 트리거 | 설명 |
|---|---|---|
| `healthCheck` | HTTP | 배포 확인용 핑 |
| `triggerRebuild` | Callable (관리자) | GitHub Actions `pages.yml` workflow_dispatch 호출 |
| `onReviewCreated` | Firestore `reviews/{id}` create | 감사 로그 적재 + 알림 hook 자리 |

## 다음 단계

- [ ] 위 7단계 부트스트랩 완료
- [ ] `admin/`에 React/Svelte SPA 추가 (Firebase Auth 로그인 + 배너/일정 관리 UI)
- [ ] `triggerRebuild`를 admin SPA의 "변경사항 게시" 버튼에 연결
- [ ] 알림 채널(slack/이메일) 추가 — `onReviewCreated`에서 호출
