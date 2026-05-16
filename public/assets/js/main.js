/* 부산달리기 — 메인 클라이언트 JS
 *
 * 1) 모바일 GNB 토글
 * 2) 광고 로더 (ads.json → 슬롯 채우기)
 *    - 정책: 모든 활성 광고 100% 노출, 그룹 내 매번 셔플, drop 없음
 *    - 광고 > capacity → 모두 표시 + 페이지 하단 "만석 안내" 1회 삽입
 *    - 광고 < capacity → 빈 자리에 "광고 자리 모집 중" vacant 카드 채움
 */
(function () {
  setupMobileNav();
  loadAds();
})();

function setupMobileNav() {
  var toggle = document.querySelector(".mobile-toggle");
  var nav = document.querySelector(".gnb");
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      nav.classList.toggle("open");
    });
  }
}

/* ───────────────────── 유틸리티 ───────────────────── */

function escapeHtml(str) {
  return String(str == null ? "" : str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function todayISO() {
  var d = new Date();
  var m = String(d.getMonth() + 1).padStart(2, "0");
  var day = String(d.getDate()).padStart(2, "0");
  return d.getFullYear() + "-" + m + "-" + day;
}

function fisherYates(arr) {
  var a = arr.slice();
  for (var i = a.length - 1; i > 0; i--) {
    var j = Math.floor(Math.random() * (i + 1));
    var tmp = a[i];
    a[i] = a[j];
    a[j] = tmp;
  }
  return a;
}

/* priority 그룹별 셔플 — 그룹 순서는 유지, 그룹 내부만 매 페이지 로드마다 새로 섞음. */
function prioritySortedShuffle(ads) {
  var buckets = {};
  ads.forEach(function (ad) {
    var p = Number(ad.priority) || 99;
    if (!buckets[p]) buckets[p] = [];
    buckets[p].push(ad);
  });
  var keys = Object.keys(buckets).map(Number).sort(function (a, b) { return a - b; });
  var out = [];
  keys.forEach(function (p) {
    out = out.concat(fisherYates(buckets[p]));
  });
  return out;
}

function getAdsJsonUrl() {
  var meta = document.querySelector('meta[name="ads-data-url"]');
  return meta ? meta.getAttribute("content") : "/data/ads.json";
}

/* ───────────────────── 카드 렌더 ───────────────────── */

function adCard(ad, slotType) {
  var href = ad.contact_telegram ||
             (ad.contact_phone ? "tel:" + String(ad.contact_phone).replace(/[^0-9+]/g, "") : "#");

  var badge = "";
  if (ad.event_badge) {
    var color = ad.event_color || "#ff4f6d";
    badge = '<span class="ad-badge" style="background:' + escapeHtml(color) + '">' +
            escapeHtml(ad.event_badge) + "</span>";
  }

  return '<a class="ad-card ad-card--' + escapeHtml(slotType) + '" ' +
         'href="' + escapeHtml(href) + '" ' +
         'target="_blank" rel="noopener sponsored" ' +
         'data-ad-id="' + escapeHtml(ad.id) + '" ' +
         'onclick="trackAdClick(this.dataset.adId)">' +
         '<div class="ad-card-image">' +
            '<img src="' + escapeHtml(ad.image_url) + '" ' +
                 'alt="' + escapeHtml(ad.title) + '" ' +
                 'loading="lazy"/>' +
            badge +
         "</div>" +
         '<div class="ad-card-body">' +
            '<h4 class="ad-card-title">' + escapeHtml(ad.title) + "</h4>" +
            '<small class="ad-card-advertiser">' + escapeHtml(ad.advertiser_name) + "</small>" +
            '<span class="ad-card-cta">자세히 보기 →</span>' +
         "</div>" +
         "</a>";
}

function vacantCard(config, slotType) {
  var url = (config && config.owner_telegram) || "#";
  return '<a class="ad-card ad-card--vacant ad-card--vacant-' + escapeHtml(slotType) + '" ' +
         'href="' + escapeHtml(url) + '" ' +
         'target="_blank" rel="noopener">' +
         '<div class="ad-card-vacant-body">' +
            '<div class="ad-card-vacant-icon">📢</div>' +
            '<strong class="ad-card-vacant-title">광고 자리 모집 중</strong>' +
            '<p class="ad-card-vacant-desc">이 자리에 광고하세요</p>' +
            '<span class="ad-card-vacant-cta">텔레그램으로 문의 →</span>' +
         "</div>" +
         "</a>";
}

function renderSlot(slotEl, orderedAds, capacity, config) {
  var slotType = slotEl.dataset.slot;
  var cards = [];

  // Case 1: 실제 광고 카드 — 모두 렌더 (drop 없음)
  orderedAds.forEach(function (ad) {
    cards.push(adCard(ad, slotType));
  });

  // Case 2: capacity 미달 시 vacant 카드로 패딩
  while (cards.length < capacity) {
    cards.push(vacantCard(config, slotType));
  }

  slotEl.innerHTML =
    '<div class="ad-grid ad-grid--' + slotType + '">' + cards.join("") + "</div>";
  slotEl.dataset.filled = "true";
  slotEl.dataset.adCount = String(orderedAds.length);

  // overflow 여부 반환 (광고 > capacity인 경우)
  return orderedAds.length > capacity;
}

/* Case 3: 만석 안내 — 페이지에 한 번만 삽입 */
function injectFullyBookedNotice(config) {
  if (document.querySelector(".ads-fully-booked")) return;

  var url = (config && config.owner_telegram) || "#";
  var handle = (config && config.owner_telegram_handle) || "";

  var notice = document.createElement("div");
  notice.className = "ads-fully-booked";
  notice.setAttribute("role", "note");
  notice.innerHTML =
    '<div class="container">' +
      '<span class="ads-fb-icon" aria-hidden="true">⏳</span> ' +
      '<span>현재 일부 광고 슬롯이 마감되었습니다. 다음 달 광고 예약은 ' +
      '<a href="' + escapeHtml(url) + '" target="_blank" rel="noopener">' +
      '텔레그램 ' + escapeHtml(handle) + '</a>으로 문의해주세요.</span>' +
    "</div>";

  var footer = document.querySelector(".site-footer");
  if (footer && footer.parentNode) {
    footer.parentNode.insertBefore(notice, footer);
  } else {
    document.body.appendChild(notice);
  }
}

/* 클릭 추적 후크 — 향후 Plausible/GA로 교체 가능 */
function trackAdClick(adId) {
  if (typeof console !== "undefined" && console.log) {
    console.log("ad.click", adId, new Date().toISOString());
  }
}
window.trackAdClick = trackAdClick;

/* ───────────────────── 메인 로더 ───────────────────── */

async function loadAds() {
  var slots = document.querySelectorAll(".ad-slot");
  if (slots.length === 0) return;

  var data;
  try {
    var res = await fetch(getAdsJsonUrl(), { cache: "no-store" });
    if (!res.ok) throw new Error("HTTP " + res.status);
    data = await res.json();
  } catch (e) {
    if (console && console.warn) console.warn("ads.json fetch 실패:", e);
    data = { config: {}, ads: [] };
  }

  var config = data.config || {};
  var today = todayISO();

  var activeAds = (data.ads || []).filter(function (ad) {
    return ad.status === "active" &&
           ad.start_date <= today &&
           today <= ad.end_date;
  });

  var pageOverflow = false;

  slots.forEach(function (slotEl) {
    var slotType = slotEl.dataset.slot;
    var region = slotEl.dataset.region;
    var capacity = parseInt(slotEl.dataset.capacity, 10) || 1;

    var matching = activeAds.filter(function (ad) {
      return ad.slot === slotType && ad.region === region;
    });

    var ordered = prioritySortedShuffle(matching);
    var overflow = renderSlot(slotEl, ordered, capacity, config);
    if (overflow) pageOverflow = true;
  });

  if (pageOverflow) {
    injectFullyBookedNotice(config);
  }
}

/* ────────────────────────────────────────────────────────────
   광고 문의 모달
   ──────────────────────────────────────────────────────────── */

(function () {
  var openBtn = document.getElementById("open-ad-inquiry");
  var overlay = document.getElementById("ad-inquiry-modal");
  if (!openBtn || !overlay) return;

  var container   = overlay.querySelector(".modal-container");
  var closeBtn    = overlay.querySelector(".modal-close");
  var form        = overlay.querySelector("#ad-inquiry-form");
  var successView = overlay.querySelector(".modal-success");
  var errorBox    = overlay.querySelector(".form-error");
  var submitBtn   = form.querySelector(".form-submit");
  var lastFocused = null;
  var escHandler  = null;
  var trapHandler = null;
  var COOLDOWN_MS = 60 * 1000;
  var STORAGE_KEY = "ad_inquiry_last_submit";

  // 한국 전화번호: 02-XXX(X)-XXXX, 0XX-XXX(X)-XXXX (공백·하이픈 무관)
  var PHONE_REGEX = /^0\d{1,2}-?\d{3,4}-?\d{4}$/;

  openBtn.addEventListener("click", openModal);
  closeBtn.addEventListener("click", closeModal);
  overlay.addEventListener("click", function (e) {
    if (e.target === overlay) closeModal();
  });
  form.addEventListener("submit", handleSubmit);

  // 입력 시 invalid 표시 제거
  form.querySelectorAll("input, select, textarea").forEach(function (el) {
    el.addEventListener("input", function () {
      var field = el.closest(".field, .field-check");
      if (field) field.classList.remove("invalid");
    });
  });

  function openModal() {
    lastFocused = document.activeElement;
    overlay.hidden = false;
    document.documentElement.classList.add("modal-open");

    // 첫 입력에 focus
    var first = form.querySelector("select, input:not([type=hidden]):not(.honeypot), textarea");
    if (first) setTimeout(function () { first.focus(); }, 0);

    escHandler = function (e) { if (e.key === "Escape") closeModal(); };
    document.addEventListener("keydown", escHandler);

    trapHandler = function (e) {
      if (e.key !== "Tab") return;
      var focusables = container.querySelectorAll(
        'button, [href], input:not([type=hidden]):not(.honeypot), select, textarea, [tabindex]:not([tabindex="-1"])'
      );
      if (focusables.length === 0) return;
      var first = focusables[0];
      var last  = focusables[focusables.length - 1];
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault(); last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault(); first.focus();
      }
    };
    container.addEventListener("keydown", trapHandler);
  }

  function closeModal() {
    overlay.hidden = true;
    document.documentElement.classList.remove("modal-open");
    if (escHandler) document.removeEventListener("keydown", escHandler);
    if (trapHandler) container.removeEventListener("keydown", trapHandler);
    if (lastFocused && typeof lastFocused.focus === "function") lastFocused.focus();
    // 다음 열기 위해 리셋
    setTimeout(resetForm, 300);
  }

  function resetForm() {
    form.hidden = false;
    successView.hidden = true;
    errorBox.hidden = true;
    errorBox.textContent = "";
    form.reset();
    submitBtn.disabled = false;
    submitBtn.textContent = "문의 보내기";
    form.querySelectorAll(".invalid").forEach(function (el) { el.classList.remove("invalid"); });
  }

  function showError(msg) {
    errorBox.textContent = msg;
    errorBox.hidden = false;
  }

  function hideError() {
    errorBox.hidden = true;
    errorBox.textContent = "";
  }

  function markInvalid(name) {
    var input = form.querySelector('[name="' + name + '"]');
    if (!input) return;
    var field = input.closest(".field, .field-check");
    if (field) field.classList.add("invalid");
  }

  async function handleSubmit(e) {
    e.preventDefault();
    hideError();

    var fd = new FormData(form);

    // ① 허니팟 — 봇은 조용히 성공처럼 처리
    if (String(fd.get("website") || "").trim() !== "") {
      showSuccessUI();
      return;
    }

    // ② 쿨다운 (1분)
    var last = Number(localStorage.getItem(STORAGE_KEY) || 0);
    var elapsed = Date.now() - last;
    if (last && elapsed < COOLDOWN_MS) {
      var remaining = Math.ceil((COOLDOWN_MS - elapsed) / 1000);
      showError(remaining + "초 후 다시 시도해주세요.");
      return;
    }

    // ③ 필드 검증
    var region   = String(fd.get("region")  || "").trim();
    var company  = String(fd.get("company") || "").trim();
    var phoneRaw = String(fd.get("phone")   || "").trim();
    var phone    = phoneRaw.replace(/\s+/g, "");
    var message  = String(fd.get("message") || "").trim();
    var agreePol = form.elements["agree_policy"].checked;
    var agreePri = form.elements["agree_privacy"].checked;

    var errors = [];
    if (!region)                       { errors.push("지역");          markInvalid("region"); }
    if (company.length < 2)            { errors.push("상호명");        markInvalid("company"); }
    if (!PHONE_REGEX.test(phone))      { errors.push("전화번호 형식"); markInvalid("phone"); }
    if (!agreePol)                     { errors.push("광고 정책 동의"); markInvalid("agree_policy"); }
    if (!agreePri)                     { errors.push("개인정보 동의"); markInvalid("agree_privacy"); }

    if (errors.length > 0) {
      showError("다음 항목을 확인해주세요: " + errors.join(", "));
      return;
    }

    // ④ 전송
    submitBtn.disabled = true;
    submitBtn.textContent = "전송 중...";
    var payload = {
      region: region,
      company: company,
      phone: phoneRaw,
      message: message,
      page: location.pathname,
      referrer: document.referrer,
      ts: new Date().toISOString(),
    };

    try {
      await submitInquiry(payload);
      localStorage.setItem(STORAGE_KEY, String(Date.now()));
      showSuccessUI();
      setTimeout(closeModal, 3000);
    } catch (err) {
      if (console && console.warn) console.warn("inquiry.submit failed:", err);
      showError("전송 실패. 잠시 후 다시 시도해주세요.");
      submitBtn.disabled = false;
      submitBtn.textContent = "문의 보내기";
    }
  }

  function showSuccessUI() {
    form.hidden = true;
    successView.hidden = false;
  }

  async function submitInquiry(data) {
    // 5단계에서 Cloudflare Worker URL이 정해지면 window.CONTACT_API_URL을
    // 설정하는 인라인 <script>를 generate.py가 head에 주입하도록 교체.
    if (typeof window !== "undefined" && window.CONTACT_API_URL) {
      var res = await fetch(window.CONTACT_API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });
      if (!res.ok) throw new Error("HTTP " + res.status);
      return res.json();
    }
    // 임시: 콘솔에만 기록 + 800ms 시뮬레이션
    if (console && console.log) console.log("inquiry.submit (dry_run)", data);
    await new Promise(function (r) { setTimeout(r, 800); });
    return { ok: true, dry_run: true };
  }
})();
