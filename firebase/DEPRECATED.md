# ⚠️ DEPRECATED — 사용 중단

이 폴더(`/firebase/`)는 **현재 사용되지 않습니다**.

## 배경

2026-05-16 이전 단계에서 Firebase Hosting/Auth/Firestore/Functions/Storage
스캐폴딩을 진행했으나, 운영 단순화를 위해 Firebase 도입은 **무기한 보류**
되었습니다. 대안 구조는 다음과 같습니다:

| 원래 Firebase로 하려던 일 | 변경된 방식 |
|---|---|
| 광고 데이터 관리 (Firestore) | `data/ads.json` (엑셀 변환) |
| 관리자 SPA 호스팅 (Hosting) | 사용 안 함 — 사장님이 직접 운영 |
| 광고 문의 백엔드 (Functions) | **Cloudflare Worker 1개**로 대체 |
| 인증 (Authentication) | 사용 안 함 |
| 이미지 저장 (Storage) | GitHub 저장소 `/assets/img/ads/` |

## 이 폴더에 어떤 변경도 하지 마세요

기존 스캐폴딩 파일(`firebase.json`, `firestore.rules`, `functions/` 등)은
**아카이브 목적으로만 남겨둡니다**. 만지지 마세요.

- 새 Function 추가 ❌
- 규칙 수정 ❌
- `firebase deploy` 실행 ❌ (프로젝트 ID도 placeholder 상태)

## 만약 미래에 다시 Firebase로 돌아간다면

이 README들이 그대로 다시 살아납니다. 그때 이 폴더의 `DEPRECATED.md`만
삭제하고 `firebase/README.md`의 8단계 부트스트랩을 따라가면 됩니다.

## 같이 보세요

- `/admin/DEPRECATED.md` — 관리자 SPA 폴더도 같은 사유로 사용 중단
- `/worker/` (예정) — 광고 문의 전용 Cloudflare Worker (대체 백엔드)
- 루트 `README.md` — 현재 운영 구조
