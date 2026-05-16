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
