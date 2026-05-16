/**
 * 부산달리기 Cloud Functions (v2)
 *
 * 초기 스켈레톤:
 *   - healthCheck       HTTP    : 배포 검증용 핑
 *   - triggerRebuild    Callable: 관리자가 호출하면 GitHub Actions를 trigger해
 *                                  /public/을 재빌드·재배포
 *   - onReviewCreated   Trigger : 새 후기가 들어오면 audit_logs에 기록
 *
 * 배포:
 *   cd firebase && firebase deploy --only functions
 */

const { onRequest, onCall, HttpsError } = require("firebase-functions/v2/https");
const { onDocumentCreated } = require("firebase-functions/v2/firestore");
const { defineSecret } = require("firebase-functions/params");
const { initializeApp } = require("firebase-admin/app");
const { getFirestore, FieldValue } = require("firebase-admin/firestore");
const logger = require("firebase-functions/logger");

initializeApp();

// GitHub Personal Access Token (workflow trigger용)
// 설정:  firebase functions:secrets:set GITHUB_TOKEN
const GITHUB_TOKEN = defineSecret("GITHUB_TOKEN");

// 헬스 체크 — `curl https://<region>-<project>.cloudfunctions.net/healthCheck`
exports.healthCheck = onRequest({ cors: true }, (req, res) => {
  res.status(200).json({
    ok: true,
    service: "busandalligi-functions",
    time: new Date().toISOString(),
  });
});

/**
 * 관리자가 호출하면 GitHub Actions `pages.yml` workflow를 dispatch해서
 * 정적 사이트를 다시 빌드/배포한다.
 *
 * 호출 예 (관리자 SPA에서):
 *   const fn = httpsCallable(getFunctions(), "triggerRebuild");
 *   await fn({ reason: "배너 변경" });
 */
exports.triggerRebuild = onCall(
  { secrets: [GITHUB_TOKEN] },
  async (request) => {
    if (!request.auth) {
      throw new HttpsError("unauthenticated", "로그인이 필요합니다.");
    }
    const db = getFirestore();
    const adminDoc = await db.doc(`admins/${request.auth.uid}`).get();
    if (!adminDoc.exists) {
      throw new HttpsError("permission-denied", "관리자만 호출할 수 있습니다.");
    }

    const reason = (request.data && request.data.reason) || "manual";
    const owner = "guhara1";
    const repo = "busanrun1";
    const branch = "claude/busan-district-pages-AVZxg";

    const resp = await fetch(
      `https://api.github.com/repos/${owner}/${repo}/actions/workflows/pages.yml/dispatches`,
      {
        method: "POST",
        headers: {
          "Accept": "application/vnd.github+json",
          "Authorization": `Bearer ${GITHUB_TOKEN.value()}`,
          "X-GitHub-Api-Version": "2022-11-28",
        },
        body: JSON.stringify({ ref: branch, inputs: {} }),
      }
    );

    if (!resp.ok) {
      const text = await resp.text();
      logger.error("GitHub dispatch 실패", { status: resp.status, text });
      throw new HttpsError("internal", `GitHub dispatch 실패: ${resp.status}`);
    }

    await db.collection("audit_logs").add({
      action: "rebuild_triggered",
      actor: request.auth.uid,
      reason,
      at: FieldValue.serverTimestamp(),
    });

    return { ok: true, dispatched_branch: branch };
  }
);

/**
 * 후기가 생성되면 감사 로그에 기록 + 관리자 알림 트리거.
 */
exports.onReviewCreated = onDocumentCreated("reviews/{reviewId}", async (event) => {
  const data = event.data && event.data.data();
  if (!data) return;
  const db = getFirestore();
  await db.collection("audit_logs").add({
    action: "review_created",
    review_id: event.params.reviewId,
    district_slug: data.district_slug || null,
    dong_slug: data.dong_slug || null,
    at: FieldValue.serverTimestamp(),
  });
  logger.info("새 후기 접수", { reviewId: event.params.reviewId, district: data.district_slug });
});
