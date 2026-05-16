/**
 * Cloudflare Pages Function — POST /contact
 *
 * 광고 문의를 받아 두 사장님 텔레그램에 동시(병렬)로 알림 전송.
 * - 봇1 → 사장1 / 봇2 → 사장2 (Promise.all)
 * - 둘 중 하나만 성공해도 광고주에게는 "접수 완료" 응답
 * - 둘 다 실패한 경우에만 502 에러 반환
 * - 각 발송별 재시도 2회 (지수 백오프)
 *
 * 보안:
 *   - 같은 origin만 허용 (Origin 헤더 검사, 미존재 시 허용 — 동일 출처 fetch)
 *   - 입력값 sanitize (태그·컨트롤문자 제거)
 *   - 길이 제한 (상호 50자, 전화 20자, 문의 500자, 지역 20자)
 *   - 허니팟(website 필드)이 채워졌으면 200 OK 응답 + 발송 X
 *   - IP당 1분 쿨다운 (in-memory, 동일 워커 인스턴스 한정)
 *   - 환경변수 누락 시 명확한 에러 응답
 *
 * Cloudflare Pages Secrets (모두 "암호" 유형으로 등록):
 *   - TELEGRAM_BOT_TOKEN_1   봇1 토큰
 *   - TELEGRAM_CHAT_ID_1     사장1 chat_id
 *   - TELEGRAM_BOT_TOKEN_2   봇2 토큰
 *   - TELEGRAM_CHAT_ID_2     사장2 chat_id
 */

const COOLDOWN_MS = 60 * 1000;
const MAX_RETRIES = 2;
const MAX_LEN = { region: 20, company: 50, phone: 20, message: 500 };
const PHONE_REGEX = /^0\d{1,2}-?\d{3,4}-?\d{4}$/;

// In-memory rate limit (Workers 인스턴스 격리 — 베스트에포트)
const rateLimitCache = new Map();

export async function onRequestPost(context) {
  const { request, env } = context;

  // ① Origin 검증 (같은 도메인만)
  const originErr = checkOrigin(request);
  if (originErr) return json({ ok: false, error: originErr }, 403);

  // ② JSON 파싱
  let body;
  try {
    body = await request.json();
  } catch {
    return json({ ok: false, error: "invalid_json" }, 400);
  }

  // ③ 허니팟 — 봇이면 200으로 위장(스팸봇 학습 차단)
  if (typeof body.website === "string" && body.website.trim() !== "") {
    return json({ ok: true, honeypot: true }, 200);
  }

  // ④ Rate limit
  const ip = request.headers.get("CF-Connecting-IP") || "unknown";
  const now = Date.now();
  const lastSubmit = rateLimitCache.get(ip) || 0;
  if (now - lastSubmit < COOLDOWN_MS) {
    const retryAfter = Math.ceil((COOLDOWN_MS - (now - lastSubmit)) / 1000);
    return json(
      { ok: false, error: "rate_limited", retry_after_seconds: retryAfter },
      429
    );
  }

  // ⑤ 입력 sanitize + 검증
  const region = sanitize(body.region, MAX_LEN.region);
  const company = sanitize(body.company, MAX_LEN.company);
  const phoneRaw = sanitize(body.phone, MAX_LEN.phone);
  const phone = phoneRaw.replace(/\s+/g, "");
  const message = sanitize(body.message, MAX_LEN.message);

  const errors = [];
  if (!region) errors.push("region");
  if (!company || company.length < 2) errors.push("company");
  if (!PHONE_REGEX.test(phone)) errors.push("phone");

  if (errors.length > 0) {
    return json({ ok: false, error: "validation_failed", fields: errors }, 400);
  }

  // ⑥ 환경변수 누락 검사
  const bots = [
    {
      label: "bot1",
      token: env.TELEGRAM_BOT_TOKEN_1,
      chatId: env.TELEGRAM_CHAT_ID_1,
    },
    {
      label: "bot2",
      token: env.TELEGRAM_BOT_TOKEN_2,
      chatId: env.TELEGRAM_CHAT_ID_2,
    },
  ];
  const usable = bots.filter((b) => b.token && b.chatId);
  if (usable.length === 0) {
    return json(
      {
        ok: false,
        error: "config_missing",
        hint: "Cloudflare Pages → Settings → Variables and Secrets에 TELEGRAM_BOT_TOKEN_1/2 + TELEGRAM_CHAT_ID_1/2 4개를 모두 '암호' 유형으로 등록하세요.",
      },
      500
    );
  }

  // ⑦ 메시지 포맷
  const ts = formatKST(new Date());
  const lines = [
    "📢 새 광고 문의",
    "",
    `🏢 상호명: ${company}`,
    `📍 지역: ${region}`,
    `📞 전화번호: ${phoneRaw}`,
  ];
  if (message) lines.push(`💬 문의내용: ${message}`);
  lines.push("", `🕐 접수시각: ${ts}`, `🌐 접속IP: ${ip}`);
  const text = lines.join("\n");

  // ⑧ 병렬 발송
  const results = await Promise.allSettled(
    usable.map((b) => sendWithRetry(b, text, MAX_RETRIES))
  );

  const summary = results.map((r, i) => ({
    bot: usable[i].label,
    ok: r.status === "fulfilled" && r.value && r.value.ok === true,
    error:
      r.status === "rejected"
        ? String(r.reason)
        : r.value && r.value.error
        ? r.value.error
        : null,
  }));

  const anySuccess = summary.some((s) => s.ok);

  if (anySuccess) {
    // 성공 케이스에만 rate limit 기록 (실패 시 재시도 허용)
    rateLimitCache.set(ip, now);
    return json({ ok: true, sent: summary }, 200);
  }

  console.error("contact: 모든 텔레그램 전송 실패", JSON.stringify(summary));
  return json(
    { ok: false, error: "telegram_failed", sent: summary },
    502
  );
}

// 다른 메서드는 거부 (GET, PUT, DELETE 등)
export function onRequest(context) {
  if (context.request.method === "OPTIONS") {
    // 같은 origin이라 preflight 거의 발생 안 하지만 안전망
    const origin = context.request.headers.get("Origin") || "";
    const host = new URL(context.request.url).host;
    const sameOrigin = !origin || tryHost(origin) === host;
    return new Response(null, {
      status: sameOrigin ? 204 : 403,
      headers: sameOrigin
        ? {
            "Access-Control-Allow-Origin": origin || "*",
            "Access-Control-Allow-Methods": "POST",
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Max-Age": "86400",
          }
        : {},
    });
  }
  return json({ ok: false, error: "method_not_allowed" }, 405);
}

/* ───────────────── 헬퍼 ───────────────── */

function checkOrigin(request) {
  const origin = request.headers.get("Origin");
  if (!origin) return null; // 동일 출처 fetch는 Origin 헤더가 없을 수 있음 → 허용
  const reqHost = new URL(request.url).host;
  const originHost = tryHost(origin);
  if (!originHost) return "invalid_origin";
  // 같은 호스트면 통과
  if (originHost === reqHost) return null;
  // *.pages.dev 미리보기 도메인이 동일 프로젝트면 허용
  // (예: abc123.busanrun1.pages.dev 가 busanrun1.pages.dev API 호출)
  const projectName = reqHost.split(".")[0];
  if (originHost.endsWith(`.${projectName}.pages.dev`)) return null;
  return "origin_not_allowed";
}

function tryHost(url) {
  try {
    return new URL(url).host;
  } catch {
    return null;
  }
}

async function sendWithRetry(bot, text, maxRetries) {
  let lastErr = null;
  for (let attempt = 0; attempt <= maxRetries; attempt++) {
    try {
      const res = await fetch(
        `https://api.telegram.org/bot${bot.token}/sendMessage`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            chat_id: bot.chatId,
            text,
            disable_web_page_preview: true,
          }),
        }
      );
      const data = await res.json();
      if (data && data.ok) return { ok: true };
      lastErr = (data && data.description) || `http_${res.status}`;
    } catch (e) {
      lastErr = String(e && e.message ? e.message : e);
    }
    if (attempt < maxRetries) {
      await sleep(300 * (attempt + 1)); // 300ms, 600ms
    }
  }
  return { ok: false, error: lastErr };
}

function sanitize(v, maxLen) {
  if (typeof v !== "string") return "";
  return v
    .replace(/<[^>]*>/g, "") // HTML/스크립트 태그 제거
    .replace(/[\x00-\x1f\x7f]/g, " ") // 컨트롤 문자 → 공백
    .replace(/\s+/g, " ") // 연속 공백 합치기
    .trim()
    .slice(0, maxLen);
}

function formatKST(d) {
  const fmt = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Seoul",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
  const parts = {};
  for (const p of fmt.formatToParts(d)) {
    if (p.type !== "literal") parts[p.type] = p.value;
  }
  return `${parts.year}-${parts.month}-${parts.day} ${parts.hour}:${parts.minute} KST`;
}

function json(obj, status) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
    },
  });
}

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}
