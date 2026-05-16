/**
 * Cloudflare Pages — Advanced Mode (_worker.js)
 *
 * 일반 functions/* 자동 라우팅이 이 프로젝트에서 동작하지 않아서,
 * 모든 요청을 단일 worker에서 직접 라우팅한다.
 *
 * 라우팅:
 *   - GET  /ping     → 함수 상태 진단 (JSON pong)
 *   - POST /contact  → 광고 문의 → 두 사장님 텔레그램 알림
 *   - 그 외          → 정적 자산 (env.ASSETS.fetch)
 *
 * Secrets (Cloudflare Pages → 설정 → 변수 및 암호, 모두 "암호" 유형):
 *   - TELEGRAM_BOT_TOKEN_1, TELEGRAM_CHAT_ID_1  (봇1 → 사장1)
 *   - TELEGRAM_BOT_TOKEN_2, TELEGRAM_CHAT_ID_2  (봇2 → 사장2)
 */

const COOLDOWN_MS = 60 * 1000;
const MAX_RETRIES = 2;
const MAX_LEN = { region: 20, company: 50, phone: 20, message: 500 };
const PHONE_REGEX = /^0\d{1,2}-?\d{3,4}-?\d{4}$/;

const rateLimitCache = new Map();

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);

    // ── 진단 엔드포인트 ──
    if (url.pathname === "/ping") {
      return json(
        { ok: true, message: "pong", method: request.method, time: new Date().toISOString() },
        200
      );
    }

    // ── 광고 문의 엔드포인트 ──
    if (url.pathname === "/contact") {
      if (request.method === "OPTIONS") return handleOptions(request);
      if (request.method !== "POST") {
        return json({ ok: false, error: "method_not_allowed" }, 405);
      }
      return handleContact(request, env);
    }

    // ── 그 외: 정적 자산 ──
    return env.ASSETS.fetch(request);
  },
};

/* ──────────── 광고 문의 처리 ──────────── */

async function handleContact(request, env) {
  // ① Origin 검증
  const originErr = checkOrigin(request);
  if (originErr) return json({ ok: false, error: originErr }, 403);

  // ② JSON 파싱
  let body;
  try {
    body = await request.json();
  } catch {
    return json({ ok: false, error: "invalid_json" }, 400);
  }

  // ③ 허니팟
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

  // ⑥ 환경변수 확인
  const bots = [
    { label: "bot1", token: env.TELEGRAM_BOT_TOKEN_1, chatId: env.TELEGRAM_CHAT_ID_1 },
    { label: "bot2", token: env.TELEGRAM_BOT_TOKEN_2, chatId: env.TELEGRAM_CHAT_ID_2 },
  ];
  const usable = bots.filter((b) => b.token && b.chatId);
  if (usable.length === 0) {
    return json(
      {
        ok: false,
        error: "config_missing",
        hint: "Cloudflare Pages → 설정 → 변수 및 암호에 TELEGRAM_BOT_TOKEN_1/2 + TELEGRAM_CHAT_ID_1/2 4개를 모두 '암호' 유형으로 등록.",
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
    rateLimitCache.set(ip, now);
    return json({ ok: true, sent: summary }, 200);
  }

  console.error("contact: 모든 텔레그램 전송 실패", JSON.stringify(summary));
  return json({ ok: false, error: "telegram_failed", sent: summary }, 502);
}

/* ──────────── 헬퍼 ──────────── */

function handleOptions(request) {
  const origin = request.headers.get("Origin") || "";
  const host = new URL(request.url).host;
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

function checkOrigin(request) {
  const origin = request.headers.get("Origin");
  if (!origin) return null;
  const reqHost = new URL(request.url).host;
  const originHost = tryHost(origin);
  if (!originHost) return "invalid_origin";
  if (originHost === reqHost) return null;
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
      await sleep(300 * (attempt + 1));
    }
  }
  return { ok: false, error: lastErr };
}

function sanitize(v, maxLen) {
  if (typeof v !== "string") return "";
  return v
    .replace(/<[^>]*>/g, "")
    .replace(/[\x00-\x1f\x7f]/g, " ")
    .replace(/\s+/g, " ")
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
