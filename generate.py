#!/usr/bin/env python3
"""
부산달리기 정적 사이트 생성기.

사용법:
    python3 generate.py

data/districts.json을 읽어 메인 페이지 + 16개 구/군 허브 + 모든 동 상세
페이지를 만든다. 각 동 페이지는 랜드마크·소요시간·인근 숙소를 활용해
중복 콘텐츠 패널티를 피하도록 문구를 변형해 생성한다.
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from datetime import date

ROOT = Path(__file__).parent.resolve()
DATA_PATH = ROOT / "data" / "districts.json"
# 정적 사이트 산출물은 /public/에만 작성한다.
# /admin/, /firebase/는 추후 관리자/백엔드용으로 별도 분리되어 빌드 대상이 아니다.
OUT = ROOT / "public"
ASSETS_SRC = ROOT / "assets"

with DATA_PATH.open(encoding="utf-8") as f:
    DATA = json.load(f)

BRAND = DATA["brand"]
REGIONS = DATA["regions"]

SITE_URL = "https://busandalligi.example.com"  # 배포 시 실제 도메인으로 교체

NAV_ITEMS = [
    {"label": "홈", "href": "{root}index.html"},
    {"label": "업체소개", "href": "{root}about.html"},
    {"label": "서비스 안내", "href": "{root}services.html"},
    {"label": "요금 안내", "href": "{root}pricing.html"},
    {
        "label": "지역 안내",
        "href": "{root}area/busan/index.html",
        "sub_regions": True,
    },
    {"label": "이용 후기", "href": "{root}reviews.html"},
    {"label": "예약/문의", "href": "{root}booking.html"},
    {"label": "공지/FAQ", "href": "{root}faq.html"},
]

COURSES = [
    {"name": "스웨디시", "desc": "오일 마사지로 전신 혈액순환과 근육 이완에 집중합니다.",
     "p60": "90,000원", "p90": "120,000원", "p120": "150,000원"},
    {"name": "타이", "desc": "스트레칭과 지압을 결합한 전통 타이식 마사지로 피로 해소에 효과적입니다.",
     "p60": "90,000원", "p90": "120,000원", "p120": "150,000원"},
    {"name": "아로마", "desc": "고급 에센셜 오일로 향기와 촉감을 동시에 만족시키는 힐링 코스.",
     "p60": "100,000원", "p90": "130,000원", "p120": "160,000원"},
    {"name": "스포츠", "desc": "운동 후 뭉친 근육과 관절을 집중 케어하는 강도 높은 코스.",
     "p60": "100,000원", "p90": "130,000원", "p120": "160,000원"},
    {"name": "림프", "desc": "노폐물 배출과 부기 완화에 특화된 림프 순환 마사지.",
     "p60": "110,000원", "p90": "140,000원", "p120": "170,000원"},
]


def rel_root(depth: int) -> str:
    """현재 페이지 깊이에서 사이트 루트까지의 상대 경로."""
    if depth == 0:
        return "./"
    return "../" * depth


def write(out_path: Path, html: str) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")


def copy_assets() -> None:
    """assets/를 public/assets/로 미러링."""
    dst = OUT / "assets"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(ASSETS_SRC, dst)


def copy_runtime_data() -> None:
    """런타임에 클라이언트 JS가 fetch해야 하는 데이터 파일을 public/data/로 복사.

    districts.json은 빌드 시점에만 쓰므로 복사하지 않는다.
    ads.json만 복사 — ad-loader가 매 페이지 로드 때 fetch한다.
    """
    src = ROOT / "data" / "ads.json"
    dst_dir = OUT / "data"
    dst_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst_dir / "ads.json")


def head(title: str, description: str, depth: int, canonical_path: str) -> str:
    root = rel_root(depth)
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{title} | {BRAND['name']}</title>
<meta name="description" content="{description}" />
<meta name="robots" content="index,follow" />
<link rel="canonical" href="{SITE_URL}{canonical_path}" />
<meta property="og:title" content="{title} | {BRAND['name']}" />
<meta property="og:description" content="{description}" />
<meta property="og:type" content="website" />
<meta property="og:url" content="{SITE_URL}{canonical_path}" />
<meta property="og:site_name" content="{BRAND['name']}" />
<meta name="ads-data-url" content="{root}data/ads.json" />
<link rel="stylesheet" href="{root}assets/css/style.css" />
<script>window.CONTACT_API_URL = "/contact";</script>
</head>
<body>
<div class="topbar">
  24시간 전화 상담 ·
  <a href="tel:{BRAND['phone_tel']}">{BRAND['phone_display']}</a> ·
  텔레그램 <a href="{BRAND['telegram_url']}" target="_blank" rel="noopener">{BRAND['telegram_handle']}</a>
</div>
"""


def header_nav(depth: int, active: str = "") -> str:
    root = rel_root(depth)
    items_html = []
    for item in NAV_ITEMS:
        href = item["href"].format(root=root)
        cls = "gnb-link"
        if item.get("sub_regions"):
            sub_items = []
            for r in REGIONS:
                sub_items.append(
                    f'<li><a href="{root}area/busan/{r["slug"]}/index.html">{r["name"]}</a></li>'
                )
            items_html.append(
                f'<li class="has-sub">'
                f'<a class="{cls}" href="{href}">{item["label"]}</a>'
                f'<ul class="submenu">{"".join(sub_items)}</ul>'
                f'</li>'
            )
        else:
            items_html.append(f'<li><a class="{cls}" href="{href}">{item["label"]}</a></li>')

    return f"""
<header class="site-header">
  <div class="container">
    <a class="brand" href="{root}index.html">{BRAND['name'].replace('부산','부산')}<span>.</span></a>
    <button class="mobile-toggle" aria-label="메뉴 열기">☰</button>
    <nav>
      <ul class="gnb">
        {''.join(items_html)}
        <li><a class="cta" href="tel:{BRAND['phone_tel']}">📞 {BRAND['phone_display']}</a></li>
      </ul>
    </nav>
  </div>
</header>
"""


def footer(depth: int) -> str:
    root = rel_root(depth)
    region_links = "".join(
        f'<li><a href="{root}area/busan/{r["slug"]}/index.html">{r["name"]}</a></li>'
        for r in REGIONS
    )
    region_options = "".join(
        f'<option value="{r["name"]}">{r["name"]}</option>'
        for r in REGIONS
    )
    return f"""
<footer class="site-footer">
  <div class="container">
    <div class="grid cols-4">
      <div>
        <h4>{BRAND['name']}</h4>
        <p>{BRAND['tagline']}</p>
        <p style="margin-top:10px;">전화 <a href="tel:{BRAND['phone_tel']}">{BRAND['phone_display']}</a><br/>
        텔레그램 <a href="{BRAND['telegram_url']}" target="_blank" rel="noopener">{BRAND['telegram_handle']}</a></p>
      </div>
      <div>
        <h4>주요 메뉴</h4>
        <ul style="list-style:none;padding:0;margin:0;line-height:1.9;">
          <li><a href="{root}about.html">업체소개</a></li>
          <li><a href="{root}services.html">서비스 안내</a></li>
          <li><a href="{root}pricing.html">요금 안내</a></li>
          <li><a href="{root}reviews.html">이용 후기</a></li>
          <li><a href="{root}booking.html">예약/문의</a></li>
          <li><a href="{root}faq.html">공지/FAQ</a></li>
        </ul>
      </div>
      <div>
        <h4>지역 안내</h4>
        <ul style="list-style:none;padding:0;margin:0;line-height:1.9;">
          {region_links}
        </ul>
      </div>
      <div>
        <h4>사업자 정보</h4>
        <p>
          상호: {BRAND['name']}<br/>
          대표자: {BRAND['ceo']}<br/>
          사업자등록번호: {BRAND['business_no']}<br/>
          주소: {BRAND['address']}
        </p>
        <p style="margin-top:8px;">
          <a href="{root}privacy.html">개인정보처리방침</a> ·
          <a href="{root}terms.html">이용약관</a> ·
          <a href="{root}ad-policy.html">광고 정책</a>
        </p>
      </div>
    </div>
    <div class="legal">
      <span>© {date.today().year} {BRAND['name']}. All rights reserved.</span>
      <span>본 사이트는 합법적 출장 마사지 서비스의 정보 제공을 목적으로 합니다.</span>
    </div>
  </div>
</footer>

<div class="sticky-cta">
  <a class="tel" href="tel:{BRAND['phone_tel']}">📞 전화 {BRAND['phone_display']}</a>
  <a class="telegram" href="{BRAND['telegram_url']}" target="_blank" rel="noopener">✈ 텔레그램 상담</a>
</div>

<button type="button" class="floating-cta" id="open-ad-inquiry"
        aria-haspopup="dialog" aria-controls="ad-inquiry-modal">
  <span aria-hidden="true">📢</span><span>광고 문의</span>
</button>

<div class="modal-overlay" id="ad-inquiry-modal" role="dialog"
     aria-modal="true" aria-labelledby="ad-inquiry-title" hidden>
  <div class="modal-container" role="document">
    <button type="button" class="modal-close" aria-label="닫기">×</button>
    <h2 id="ad-inquiry-title">📢 광고 문의</h2>
    <p class="modal-desc">광고 게재 관련 문의를 남겨주시면 사장님이 직접 텔레그램으로 연락드립니다.</p>

    <form id="ad-inquiry-form" novalidate>
      <input type="text" name="website" class="honeypot"
             tabindex="-1" autocomplete="off" aria-hidden="true" />

      <label class="field">
        <span class="field-label">희망 지역 <em>*</em></span>
        <select name="region" required>
          <option value="">선택해주세요</option>
          {region_options}
        </select>
      </label>

      <label class="field">
        <span class="field-label">상호명 <em>*</em></span>
        <input type="text" name="company" required
               minlength="2" maxlength="50"
               placeholder="예: 센텀스파" autocomplete="organization" />
      </label>

      <label class="field">
        <span class="field-label">전화번호 <em>*</em></span>
        <input type="tel" name="phone" required
               placeholder="010-1234-5678" autocomplete="tel"
               inputmode="tel" />
      </label>

      <label class="field">
        <span class="field-label">문의내용 <small>(선택)</small></span>
        <textarea name="message" rows="3" maxlength="500"
                  placeholder="원하시는 슬롯·기간 등 자유롭게 작성해주세요"></textarea>
      </label>

      <label class="field-check">
        <input type="checkbox" name="agree_policy" required />
        <a href="{root}ad-policy.html" target="_blank" rel="noopener">광고 정책</a>에 동의합니다 <em>*</em>
      </label>

      <label class="field-check">
        <input type="checkbox" name="agree_privacy" required />
        <a href="{root}privacy.html" target="_blank" rel="noopener">개인정보 수집·이용</a>에 동의합니다 <em>*</em>
      </label>

      <div class="form-error" role="alert" hidden></div>

      <button type="submit" class="btn primary form-submit">문의 보내기</button>
    </form>

    <div class="modal-success" hidden>
      <div class="modal-success-icon">✓</div>
      <strong>접수 완료</strong>
      <p>곧 연락드리겠습니다.</p>
    </div>
  </div>
</div>

<script src="{root}assets/js/main.js" defer></script>
</body>
</html>
"""


def page(title: str, description: str, depth: int, canonical_path: str, body_html: str) -> str:
    return head(title, description, depth, canonical_path) + header_nav(depth) + body_html + footer(depth)


def ad_slot(slot: str, region: str, capacity: int = 1, wrap: bool = True) -> str:
    """광고 슬롯 자리. 실제 콘텐츠는 클라이언트 JS(ad-loader)가 채운다.

    slot:     hero | mid | strip  — 시각적 크기/스타일
    region:   main | <gu-slug> | <gu>/<dong>  — 노출 필터
    capacity: 슬롯에 들어갈 최대 광고 수 (기본 1, 메인 mid는 3)
    wrap:     True면 <section><container>로 감싼다(섹션 사이 삽입용).
              False면 div만 반환(이미 컨테이너 안에 삽입할 때).
    """
    div = (
        f'<div class="ad-slot ad-slot--{slot}" '
        f'data-slot="{slot}" data-region="{region}" '
        f'data-capacity="{capacity}" aria-label="광고 영역"></div>'
    )
    if not wrap:
        return div
    return f'<section class="ad-section"><div class="container">{div}</div></section>'


# ---------- 페이지 빌더 ----------

def build_index() -> None:
    region_cards = []
    for r in REGIONS:
        region_cards.append(
            f'<a class="card" href="area/busan/{r["slug"]}/index.html">'
            f'<span class="tag">{r["group"]}</span>'
            f'<h3>{r["name"]} 출장 마사지</h3>'
            f'<p>{r["blurb"]}</p>'
            f'</a>'
        )
    course_cards = []
    for c in COURSES:
        course_cards.append(
            f'<div class="card"><h3>{c["name"]}</h3><p>{c["desc"]}</p>'
            f'<p style="margin-top:10px;color:var(--color-accent);font-weight:700;">'
            f'60분 {c["p60"]} · 90분 {c["p90"]} · 120분 {c["p120"]}</p></div>'
        )
    body = f"""
<section class="hero">
  <div class="container">
    <h1>부산 전 지역 <span>24시간 출장 마사지</span><br/>{BRAND['name']}</h1>
    <p class="lead">{BRAND['tagline']}<br/>해운대·서면·광안리·기장까지 평균 30분 내 도착. 자격을 갖춘 관리사가 직접 방문합니다.</p>
    <div class="hero-actions">
      <a class="btn primary" href="tel:{BRAND['phone_tel']}">📞 {BRAND['phone_display']}</a>
      <a class="btn telegram" href="{BRAND['telegram_url']}" target="_blank" rel="noopener">✈ 텔레그램 상담</a>
      <a class="btn" href="area/busan/index.html">지역 선택하기</a>
    </div>
  </div>
</section>

{ad_slot("hero", "main", 1)}

<section>
  <div class="container">
    <h2>인기 코스 안내 <small>5종 풀코스, 60·90·120분 선택 가능</small></h2>
    <div class="grid cols-3">{''.join(course_cards)}</div>
  </div>
</section>

<section style="background:var(--color-surface);">
  <div class="container">
    <h2>지역 안내 <small>부산 16개 구·군 전체 출장 가능</small></h2>
    <div class="grid cols-3">{''.join(region_cards)}</div>
  </div>
</section>

{ad_slot("mid", "main", 3)}

<section>
  <div class="container">
    <h2>왜 {BRAND['name']}인가요? <small>EEAT 기반의 신뢰</small></h2>
    <div class="grid cols-3">
      <div class="card"><h3>실명 관리사</h3><p>모든 관리사는 국가공인 마사지 또는 스파테라피스트 자격을 보유하며, 경력연수와 닉네임을 명확히 공개합니다.</p></div>
      <div class="card"><h3>투명한 요금</h3><p>홈페이지에 표시된 금액 외 추가 청구가 없습니다. 결제 전 코스·시간·금액을 다시 한 번 안내드립니다.</p></div>
      <div class="card"><h3>안심 예약</h3><p>실제 후기와 사업자등록정보, 개인정보처리방침을 공개합니다. 텔레그램·전화 모두 24시간 응대합니다.</p></div>
    </div>
  </div>
</section>
"""
    write(OUT / "index.html",
          page("부산 출장마사지 24시간 — 스웨디시·타이·아로마",
               f"{BRAND['name']}은(는) 부산 전 지역 24시간 출장 마사지 서비스입니다. 해운대·서면·광안리·기장까지 평균 30분 도착, 자격 보유 관리사가 방문합니다.",
               0, "/index.html", body))


def build_about() -> None:
    body = f"""
<section>
  <div class="container">
    <p class="crumbs"><a href="index.html">홈</a> &raquo; 업체소개</p>
    <h1>업체소개</h1>
    <div class="prose">
      <p>{BRAND['name']}은(는) 부산 전 지역을 24시간 책임지는 출장 마사지 전문 업체입니다.
      국가공인 또는 민간 인증 자격을 보유한 관리사만 채용하며, 모든 상담과 결제 과정을 투명하게 운영합니다.</p>

      <h3>대표 인사말</h3>
      <p>안녕하세요. {BRAND['name']} 대표 {BRAND['ceo']}입니다. 저희는 “단순히 사람을 보내는 출장”이 아니라,
      <b>안전·위생·전문성</b>을 갖춘 서비스로 부산 시민과 관광객의 휴식을 돕는 것을 목표로 합니다.
      해운대·서면·광안리·기장까지 부산 16개 구·군 어디든 평균 30분 내 도착을 약속합니다.</p>

      <h3>사업자 정보</h3>
      <div class="info-grid">
        <div class="item"><b>상호</b><span>{BRAND['name']}</span></div>
        <div class="item"><b>대표자</b><span>{BRAND['ceo']}</span></div>
        <div class="item"><b>사업자등록번호</b><span>{BRAND['business_no']}</span></div>
        <div class="item"><b>주소</b><span>{BRAND['address']}</span></div>
        <div class="item"><b>대표 전화</b><span><a href="tel:{BRAND['phone_tel']}">{BRAND['phone_display']}</a></span></div>
        <div class="item"><b>텔레그램</b><span><a href="{BRAND['telegram_url']}" target="_blank" rel="noopener">{BRAND['telegram_handle']}</a></span></div>
      </div>

      <h3>관리사 채용 기준</h3>
      <ul>
        <li>국가공인 또는 민간 자격증(스파테라피, 아로마, 림프 등) 보유</li>
        <li>경력 2년 이상, 실명 또는 활동 닉네임 공개</li>
        <li>위생 교육 이수 및 개인 위생용품 지참</li>
        <li>고객 응대 평가 정기 시행 · 불친절 시 즉시 교체</li>
      </ul>

      <h3>운영 원칙</h3>
      <ul>
        <li>표시 가격 외 추가 비용 없음 — 예약 시 코스·시간·금액을 재확인</li>
        <li>예약 후 도착 시간 텔레그램으로 실시간 안내</li>
        <li>고객 정보는 「개인정보처리방침」에 따라 암호화 보관, 1개월 후 자동 파기</li>
      </ul>
    </div>
  </div>
</section>
"""
    write(OUT / "about.html",
          page("업체소개",
               f"{BRAND['name']} 사업자 정보, 대표 인사말, 관리사 채용 기준과 운영 원칙을 안내합니다.",
               0, "/about.html", body))


def build_services() -> None:
    course_cards = "".join(
        f'<div class="card"><h3>{c["name"]} 마사지</h3><p>{c["desc"]}</p></div>'
        for c in COURSES
    )
    body = f"""
<section>
  <div class="container">
    <p class="crumbs"><a href="index.html">홈</a> &raquo; 서비스 안내</p>
    <h1>서비스 안내</h1>
    <div class="prose">
      <p>{BRAND['name']}은(는) 5종의 검증된 코스를 부산 전 지역에 출장으로 제공합니다.
      모든 코스는 60·90·120분으로 선택 가능하며, 첫 30분 안에 관리사가 도착합니다.</p>
    </div>
    <div class="grid cols-3" style="margin-top:24px;">{course_cards}</div>
    <div class="prose" style="margin-top:32px;">
      <h3>이용 흐름</h3>
      <ol>
        <li><b>상담</b> — 전화 또는 텔레그램으로 코스·시간·지역을 알려주세요.</li>
        <li><b>매칭</b> — 가까운 관리사를 배정해 도착 예정시간을 안내합니다.</li>
        <li><b>도착·서비스</b> — 평균 30분 내 호텔/오피스텔/펜션 방문.</li>
        <li><b>결제</b> — 서비스 종료 후 현금 또는 계좌이체로 결제.</li>
      </ol>
      <h3>준비물</h3>
      <ul>
        <li>고객은 따로 준비할 것이 없습니다. 오일·수건·일회용 가운 모두 관리사가 지참합니다.</li>
        <li>샤워 가능 공간이 있으면 더 쾌적합니다(없어도 가능).</li>
      </ul>
    </div>
  </div>
</section>
"""
    write(OUT / "services.html",
          page("서비스 안내",
               "스웨디시·타이·아로마·스포츠·림프 5종 코스. 60·90·120분 시간 선택, 부산 전 지역 평균 30분 도착.",
               0, "/services.html", body))


def build_pricing() -> None:
    rows = "".join(
        f'<tr><td>{c["name"]}</td><td class="price">{c["p60"]}</td>'
        f'<td class="price">{c["p90"]}</td><td class="price">{c["p120"]}</td>'
        f'<td>{c["desc"]}</td></tr>' for c in COURSES
    )
    body = f"""
<section>
  <div class="container">
    <p class="crumbs"><a href="index.html">홈</a> &raquo; 요금 안내</p>
    <h1>요금 안내</h1>
    <div class="prose">
      <p>표시된 금액 외 <b>추가 비용은 없습니다</b>. 예약 시 코스·시간·금액을 다시 안내드리며,
      서비스 종료 후 결제합니다(현금/계좌이체).</p>
    </div>

    <table class="price-table" style="margin-top:20px;">
      <thead>
        <tr><th>코스</th><th>60분</th><th>90분</th><th>120분</th><th>설명</th></tr>
      </thead>
      <tbody>{rows}</tbody>
    </table>

    <div class="prose">
      <h3>결제 방법</h3>
      <ul>
        <li>현금 결제 (영수증 가능)</li>
        <li>계좌이체 — 상담 시 계좌 안내</li>
        <li>카드 결제는 일부 코스에 한해 사전 협의 가능</li>
      </ul>
      <h3>지역별 추가요금</h3>
      <p>부산 16개 구·군 내에서는 <b>출장비 무료</b>입니다. 기장군 일부 외곽(장안읍·철마면),
      강서구 가덕도동의 경우 도착 시간이 더 걸릴 수 있어 사전 안내드립니다.</p>
    </div>
  </div>
</section>
"""
    write(OUT / "pricing.html",
          page("요금 안내",
               "코스별·시간별 정찰 요금표. 부산 16개 구·군 출장비 무료, 표시 금액 외 추가 비용 없음.",
               0, "/pricing.html", body))


def build_reviews() -> None:
    reviews = [
        ("2026-04-28", "해운대구 우동", "스웨디시 90분", 5,
         "엘시티 호텔 출장 부탁드렸는데 35분 만에 오셨어요. 오일 향도 너무 좋고 어깨 뭉친 게 풀려서 다음 출장 때 또 부탁드릴게요."),
        ("2026-04-21", "수영구 광안동", "아로마 120분", 5,
         "광안리 호텔에서 친구랑 둘이 받았는데 두 분 다 친절하시고 마사지 강도도 맞춰주셔서 좋았습니다."),
        ("2026-04-15", "부산진구 부전동", "타이 90분", 4,
         "서면 오피스텔에서 받았어요. 스트레칭이 시원했고 가격도 합리적이라 만족합니다."),
        ("2026-04-08", "남구 대연동", "스포츠 120분", 5,
         "마라톤 끝나고 뭉친 종아리를 정말 잘 풀어주셨어요. 강도 조절도 좋았습니다."),
        ("2026-03-30", "기장군 기장읍", "림프 90분", 5,
         "아난티 코브 펜션 출장. 부기가 정말 빠지더라구요. 카톡 응대도 빨라서 편했습니다."),
        ("2026-03-22", "동래구 온천동", "스웨디시 60분", 4,
         "호텔 농심에서 받았고 오일이 부담스럽지 않은 향이라 좋았어요."),
    ]
    items = []
    for d, loc, course, stars, body_text in reviews:
        items.append(
            f'<div class="review">'
            f'<div class="meta">{d} · {loc} · {course}</div>'
            f'<div><span class="stars">{"★" * stars}{"☆" * (5 - stars)}</span></div>'
            f'<p>{body_text}</p>'
            f'</div>'
        )
    body = f"""
<section>
  <div class="container">
    <p class="crumbs"><a href="index.html">홈</a> &raquo; 이용 후기</p>
    <h1>이용 후기</h1>
    <div class="prose">
      <p>실제 고객님이 남겨주신 후기입니다. 개인 정보 보호를 위해 닉네임은 비공개로 처리하며,
      지역·코스·날짜를 명시해 EEAT(Experience) 기준에 맞춰 운영합니다.</p>
    </div>
    <div class="grid cols-2" style="margin-top:20px;">
      {''.join(items)}
    </div>
  </div>
</section>
"""
    write(OUT / "reviews.html",
          page("이용 후기",
               "부산 출장 마사지 실제 이용 후기 모음. 지역·코스·날짜를 공개합니다.",
               0, "/reviews.html", body))


def build_booking() -> None:
    body = f"""
<section>
  <div class="container">
    <p class="crumbs"><a href="index.html">홈</a> &raquo; 예약/문의</p>
    <h1>예약 / 문의</h1>
    <div class="prose">
      <p>전화 또는 텔레그램으로 24시간 상담 가능합니다. 출장 가능 지역과 도착 예정시간을 즉시 안내드립니다.</p>
    </div>

    <div class="grid cols-2" style="margin-top:20px;">
      <a class="card" href="tel:{BRAND['phone_tel']}">
        <h3>📞 전화 상담</h3>
        <p style="font-size:22px;color:var(--color-accent);font-weight:800;margin-top:6px;">{BRAND['phone_display']}</p>
        <p>24시간 대기 · 평균 응답 10초</p>
      </a>
      <a class="card" href="{BRAND['telegram_url']}" target="_blank" rel="noopener">
        <h3>✈ 텔레그램</h3>
        <p style="font-size:22px;color:var(--color-accent-2);font-weight:800;margin-top:6px;">{BRAND['telegram_handle']}</p>
        <p>메시지 주시면 빠른 견적과 도착 예정시간을 안내드립니다.</p>
      </a>
    </div>

    <div class="prose" style="margin-top:32px;">
      <h3>예약 시 알려주세요</h3>
      <ul>
        <li>희망 코스 (스웨디시 / 타이 / 아로마 / 스포츠 / 림프)</li>
        <li>시간 (60 / 90 / 120분)</li>
        <li>방문 주소 — 호텔·오피스텔·자택 어디든 가능합니다</li>
        <li>희망 도착 시간</li>
      </ul>
      <h3>예약 취소 / 변경</h3>
      <p>도착 30분 전까지 무료 변경 가능합니다. 출발 후에는 출장비 일부를 청구할 수 있으니 가급적 미리 알려주세요.</p>
    </div>
  </div>
</section>
"""
    write(OUT / "booking.html",
          page("예약/문의",
               f"전화 {BRAND['phone_display']} 또는 텔레그램 {BRAND['telegram_handle']}으로 24시간 예약. 부산 전 지역 평균 30분 도착.",
               0, "/booking.html", body))


def build_faq() -> None:
    qa = [
        ("결제는 언제 하나요?", "서비스가 끝난 뒤 현금 또는 계좌이체로 결제합니다. 일부 코스는 카드 결제도 가능하니 상담 시 문의 주세요."),
        ("출장비가 따로 있나요?", "부산 16개 구·군 안에서는 출장비가 무료입니다. 기장군 외곽과 가덕도동은 도착 시간이 더 걸릴 수 있어 사전 안내드립니다."),
        ("호텔이 아닌 자택도 가능한가요?", "네, 호텔·모텔·오피스텔·자택·펜션 모두 가능합니다. 정확한 주소를 알려주시면 평균 30분 내 도착합니다."),
        ("관리사 지정이 가능한가요?", "후기 등에 등장한 닉네임을 알려주시면 가능한 한 우선 배정합니다. 단, 일정 사정에 따라 변경될 수 있습니다."),
        ("위생 관리는 어떻게 하나요?", "관리사는 오일·수건·일회용 가운을 매번 새것으로 지참하며, 매 방문 후 손 세정과 도구 소독을 시행합니다."),
        ("심야에도 가능한가요?", "네, 24시간 운영합니다. 다만 02:00 이후에는 도착 시간이 평소보다 10분 정도 더 걸릴 수 있습니다."),
        ("개인정보는 안전한가요?", "예약에 사용된 번호와 주소는 암호화해 1개월 후 자동 폐기합니다. 자세한 내용은 개인정보처리방침을 참고해 주세요."),
    ]
    items = "".join(
        f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in qa
    )
    body = f"""
<section class="faq">
  <div class="container">
    <p class="crumbs"><a href="index.html">홈</a> &raquo; 공지/FAQ</p>
    <h1>공지 / 자주 묻는 질문</h1>
    <div class="prose">
      <p>가장 많이 들어오는 질문을 정리했습니다. 답을 찾지 못하셨다면 <a href="booking.html">예약/문의</a> 페이지에서 24시간 상담을 이용해 주세요.</p>
    </div>
    <div style="margin-top:24px;">{items}</div>
  </div>
</section>
"""
    write(OUT / "faq.html",
          page("공지 / FAQ",
               "결제·출장비·심야 운영·위생 관리 등 자주 묻는 질문 모음.",
               0, "/faq.html", body))


def build_legal_pages() -> None:
    privacy = """
<section>
  <div class="container">
    <p class="crumbs"><a href="index.html">홈</a> &raquo; 개인정보처리방침</p>
    <h1>개인정보처리방침</h1>
    <div class="prose">
      <h3>1. 수집 항목</h3>
      <p>예약을 위한 휴대전화번호, 방문 주소(또는 호텔명·객실번호), 텔레그램 ID.</p>
      <h3>2. 수집 목적</h3>
      <p>출장 예약 응대 및 관리사 안내, 서비스 품질 관리.</p>
      <h3>3. 보관 기간</h3>
      <p>수집일로부터 30일간 암호화 보관한 후 자동 파기합니다.</p>
      <h3>4. 제3자 제공</h3>
      <p>법적 의무를 제외하고는 어떠한 제3자에게도 제공하지 않습니다.</p>
      <h3>5. 이용자 권리</h3>
      <p>대표 전화 또는 텔레그램을 통해 즉시 삭제·열람·정정을 요청하실 수 있습니다.</p>
    </div>
  </div>
</section>
"""
    terms = """
<section>
  <div class="container">
    <p class="crumbs"><a href="index.html">홈</a> &raquo; 이용약관</p>
    <h1>이용약관</h1>
    <div class="prose">
      <h3>1. 서비스 정의</h3>
      <p>본 서비스는 합법적인 출장 마사지(스웨디시·타이·아로마·스포츠·림프) 예약 중개 및 운영을 의미합니다.</p>
      <h3>2. 예약 및 결제</h3>
      <p>홈페이지에 표시된 금액 외 추가 청구는 없으며, 결제는 서비스 종료 후 진행합니다.</p>
      <h3>3. 취소 및 환불</h3>
      <p>관리사 출발 전까지는 무료 취소 가능, 출발 후 취소 시 출장비 일부를 청구할 수 있습니다.</p>
      <h3>4. 금지 행위</h3>
      <p>관리사에 대한 폭언·성희롱·위협 행위 시 즉시 서비스가 중단되며 법적 조치를 취할 수 있습니다.</p>
    </div>
  </div>
</section>
"""
    write(OUT / "privacy.html",
          page("개인정보처리방침",
               f"{BRAND['name']} 개인정보 수집·이용·파기 안내.",
               0, "/privacy.html", privacy))
    write(OUT / "terms.html",
          page("이용약관",
               f"{BRAND['name']} 서비스 이용약관.",
               0, "/terms.html", terms))


def build_ad_policy() -> None:
    """광고주 대상 정책 페이지. 가격 부분은 [TBD] placeholder로 비워둠."""
    body = f"""
<section>
  <div class="container">
    <p class="crumbs"><a href="index.html">홈</a> &raquo; 광고 정책</p>
    <h1>광고 정책</h1>
    <div class="prose">
      <p>{BRAND['name']}은(는) 부산 지역 사업자분들께 공정하고 투명한 광고 게재 환경을
      제공합니다. 본 페이지는 광고주분들과 사이트 방문자분들 모두를 위한 약속입니다.</p>

      <h3>1. 노출 정책</h3>
      <p><b>모든 광고는 100% 노출됩니다.</b> 본 사이트는 광고 노출 순서를 방문마다
      랜덤하게 변경합니다. 모든 광고는 공평한 노출 기회를 갖습니다.
      priority 등급별로 위치 그룹이 나뉘며, 같은 등급 내에서는 완전히 랜덤한
      순서로 표시됩니다.</p>
      <ul>
        <li>페이지 로드 시마다 동일 등급 광고 사이의 순서가 새로 섞입니다 (Fisher-Yates 셔플).</li>
        <li>특정 광고만 항상 상단에 노출되거나 하단으로 밀려나는 일은 발생하지 않습니다.</li>
        <li>같은 슬롯에 활성 광고가 자리수보다 많을 경우, 자리를 추가로 늘려 모든 광고를 표시합니다(드롭 없음).</li>
      </ul>

      <h3>2. 등급별 차이</h3>
      <p>광고는 3개 등급으로 운영됩니다. 등급은 노출 우선순위(<code>priority</code>)에 따라 결정되며,
      등급별 위치·가격이 차등 적용됩니다.</p>
      <table class="price-table">
        <thead>
          <tr><th>등급</th><th>priority</th><th>대상 슬롯</th><th>특징</th></tr>
        </thead>
        <tbody>
          <tr>
            <td><b style="color:var(--color-accent);">프리미엄</b></td>
            <td>1</td>
            <td>메인 hero, 메인 mid 우선, 구·동 mid·strip 상위</td>
            <td>가장 잘 보이는 위치 그룹에서 우선 배치 후 그룹 내 셔플</td>
          </tr>
          <tr>
            <td><b style="color:var(--color-accent-2);">일반</b></td>
            <td>2</td>
            <td>메인 mid 후순위, 구·동 mid·strip 중위</td>
            <td>프리미엄 다음 그룹에서 셔플 노출</td>
          </tr>
          <tr>
            <td><b>베이직</b></td>
            <td>3</td>
            <td>구·동 strip 위주</td>
            <td>가장 합리적 가격, 같은 등급 내 셔플 노출</td>
          </tr>
        </tbody>
      </table>

      <h3>3. 가격 안내</h3>
      <p>아래 표는 광고 슬롯별 기본 가격 안내입니다.
      <em>운영 시작 전 가격 정책 확정 시 업데이트 예정.</em></p>
      <table class="price-table">
        <thead>
          <tr><th>슬롯 위치</th><th>크기</th><th>등급</th><th>월 게재 가격</th></tr>
        </thead>
        <tbody>
          <tr><td>메인 hero (최상단 대형 배너)</td><td>1200×360</td><td>프리미엄</td><td class="price">[TBD]</td></tr>
          <tr><td>메인 mid (중단 카드 3구역)</td><td>600×360</td><td>프리미엄·일반</td><td class="price">[TBD]</td></tr>
          <tr><td>구·군 mid (구별 페이지 중단)</td><td>600×360</td><td>일반</td><td class="price">[TBD]</td></tr>
          <tr><td>구·군 strip (구별 페이지 하단 띠)</td><td>800×200</td><td>일반·베이직</td><td class="price">[TBD]</td></tr>
          <tr><td>동 strip (동별 페이지 띠)</td><td>800×200</td><td>베이직</td><td class="price">[TBD]</td></tr>
        </tbody>
      </table>
      <p><small>모든 가격은 부가세 별도 · 최소 게재 기간 1개월 · 분기/연간 결제 시 별도 협의.</small></p>

      <h3>4. 결제 / 환불 정책</h3>
      <ul>
        <li><b>결제</b>: 게재 시작 전 선결제(계좌이체). 결제 확인 후 다음 영업일 내 게재 시작.</li>
        <li><b>환불</b>: 게재 시작 전 100% 환불. 게재 시작 후 중도 해지 시 잔여일 기준 일할 환불 (단, 최소 1개월 게재료는 환불 대상 제외).</li>
        <li><b>증빙</b>: 모든 결제는 사업자 세금계산서 또는 현금영수증 발행 가능.</li>
        <li><b>노출 누락 보상</b>: 사이트 장애로 24시간 이상 노출이 불가했을 경우 동일 기간 무상 연장.</li>
      </ul>

      <h3>5. 광고 거부 사유</h3>
      <p>다음에 해당하는 광고는 사전 협의 없이 게재가 거부되거나 게재 중 중단될 수 있습니다.</p>
      <ul>
        <li>불법 영업장(미신고 마사지업소, 성매매 알선 등) 광고</li>
        <li>허위·과장·기만 표현이 명백한 광고 (예: 가격·자격증·후기 조작)</li>
        <li>경쟁 업체 비방·악의적 비교 광고</li>
        <li>의료법·표시광고법·풍속영업법 등 관련 법령 위반 우려가 있는 광고</li>
        <li>본 사이트 또는 다른 광고주의 평판을 훼손할 우려가 있는 광고</li>
        <li>이미지·문구가 미풍양속을 해치는 광고</li>
      </ul>

      <h3>6. 광고 게재 책임</h3>
      <p><b>광고 내용에 대한 책임은 전적으로 광고주에게 있습니다.</b></p>
      <ul>
        <li>광고에 표시된 가격·서비스·자격증·연락처의 정확성은 광고주가 보장합니다.</li>
        <li>광고로 인해 발생한 소비자 분쟁·민원은 광고주가 직접 해결합니다.</li>
        <li>{BRAND['name']}은(는) 광고 매개자로서 게재 거부·중단 권한만 행사하며, 광고 내용에 대한 법적 책임을 부담하지 않습니다.</li>
        <li>다만 명백한 허위·불법 광고를 인지했을 때는 즉시 게재를 중단합니다.</li>
      </ul>

      <h3>7. 신청 방법</h3>
      <p>아래 절차로 광고 게재를 신청하실 수 있습니다.</p>
      <ol>
        <li>텔레그램 <a href="{BRAND['telegram_url']}" target="_blank" rel="noopener"><b>{BRAND['telegram_handle']}</b></a>으로 문의 (또는 사이트 우측 "광고 문의" 버튼)</li>
        <li>희망 슬롯·기간·이미지 전달</li>
        <li>견적 안내 → 결제 → 다음 영업일 게재 시작</li>
      </ol>
      <p>이미지 권장 사이즈:</p>
      <ul>
        <li>hero: 1200 × 360 px (가로형 대형)</li>
        <li>mid: 600 × 360 px (정사각형에 가까운 카드)</li>
        <li>strip: 800 × 200 px (가로 띠)</li>
      </ul>
      <p>JPG · PNG · WebP 모두 지원. 파일 크기 1MB 이하 권장.</p>

      <h3>8. 분쟁 발생 시 처리 방안</h3>
      <ul>
        <li><b>1차 — 협의</b>: 광고주·{BRAND['name']} 간 텔레그램 또는 전화로 우선 협의.</li>
        <li><b>2차 — 서면 통지</b>: 협의 불가 시 양 당사자 간 서면(이메일 포함) 통지로 입장 정리.</li>
        <li><b>3차 — 조정·소송</b>: 「전자상거래법」「표시광고법」 등 관련 법령에 따른 분쟁조정위원회 조정 또는 부산지방법원을 관할 법원으로 한다.</li>
        <li>광고 게재 후 발생한 소비자 민원은 광고주에게 직접 전달되며, 본 사이트는 연락 중개 외 책임을 지지 않습니다.</li>
      </ul>

      <h3>문의</h3>
      <p>광고 게재·정책 문의: 텔레그램 <a href="{BRAND['telegram_url']}" target="_blank" rel="noopener"><b>{BRAND['telegram_handle']}</b></a> · 전화 <a href="tel:{BRAND['phone_tel']}">{BRAND['phone_display']}</a></p>
      <p><small>본 정책은 운영 상황에 따라 사전 통지 없이 변경될 수 있으며, 변경 시 본 페이지에 즉시 반영됩니다. 최종 갱신: {date.today().isoformat()}</small></p>
    </div>
  </div>
</section>
"""
    write(OUT / "ad-policy.html",
          page("광고 정책",
               f"{BRAND['name']} 광고 게재 정책 — 노출 정책, 등급별 차이, 가격 안내, 결제·환불, 거부 사유, 게재 책임, 신청 방법, 분쟁 처리.",
               0, "/ad-policy.html", body))


def build_area_hub() -> None:
    groups = {}
    for r in REGIONS:
        groups.setdefault(r["group"], []).append(r)

    sections_html = []
    for group, regions in groups.items():
        cards = []
        for r in regions:
            cards.append(
                f'<a class="card" href="{r["slug"]}/index.html">'
                f'<h3>{r["name"]}</h3>'
                f'<p>{r["blurb"]}</p>'
                f'<p style="margin-top:8px;font-size:12px;color:var(--color-text-dim);">'
                f'{len(r["dongs"])}개 동 페이지</p>'
                f'</a>'
            )
        sections_html.append(
            f'<h2 style="margin-top:36px;">{group}</h2>'
            f'<div class="grid cols-3">{"".join(cards)}</div>'
        )

    body = f"""
<section>
  <div class="container">
    <p class="crumbs"><a href="../../index.html">홈</a> &raquo; 지역 안내</p>
    <h1>부산 지역별 출장 마사지 안내</h1>
    <div class="prose">
      <p>부산광역시 15개 구 + 1개 군, 총 <b>16개 구·군 / 약 100여 개 동</b>에서
      {BRAND['name']} 출장 마사지를 이용하실 수 있습니다. 원하는 지역을 선택해 주세요.</p>
    </div>
    {''.join(sections_html)}
  </div>
</section>
"""
    write(OUT / "area" / "busan" / "index.html",
          page("부산 지역 안내",
               "해운대구·서면(부산진구)·광안리(수영구)·기장군 등 부산 16개 구·군 전 지역 출장 마사지 안내.",
               2, "/area/busan/index.html", body))


def district_phrasing(district: dict, idx: int) -> tuple[str, str]:
    """구별 페이지에 변화를 주기 위한 도입/마무리 문구를 인덱스 기반으로 변형."""
    intros = [
        f"{district['name']}은(는) 부산 {district['group']}의 핵심 지역으로, {BRAND['name']}이(가) 24시간 출장 서비스를 제공하고 있습니다.",
        f"{BRAND['name']}은(는) {district['name']} 전역에 평균 30분 내 도착하는 출장 마사지를 운영합니다.",
        f"부산 {district['name']}에서 스웨디시·타이·아로마 등 5종 코스를 호텔·자택까지 출장해드립니다.",
        f"호텔, 오피스텔, 펜션 어디든 — {district['name']} 안에서는 {BRAND['name']}의 출장 응대 시간이 가장 빠릅니다.",
    ]
    outros = [
        f"{district['name']} 출장 예약은 24시간 전화 {BRAND['phone_display']} 또는 텔레그램 {BRAND['telegram_handle']}으로 가능합니다.",
        f"{district['name']} 내 어느 동이든 도착 시간을 사전에 안내드리니, 편하게 문의 주세요.",
        f"{district['name']} 모든 동에서 출장비는 무료입니다. 정찰 요금만 결제하시면 됩니다.",
    ]
    return intros[idx % len(intros)], outros[idx % len(outros)]


def build_district_pages() -> None:
    for idx, r in enumerate(REGIONS):
        intro, outro = district_phrasing(r, idx)
        dong_cards = []
        for d in r["dongs"]:
            landmarks = ", ".join(d["landmarks"][:3])
            dong_cards.append(
                f'<a class="card" href="{d["slug"]}/index.html">'
                f'<h3>{d["name"]} 출장 마사지</h3>'
                f'<p>{landmarks}</p>'
                f'<p style="margin-top:6px;font-size:12px;color:var(--color-text-dim);">'
                f'서면에서 약 {d["minutes_from_seomyeon"]}분</p>'
                f'</a>'
            )

        course_table_rows = "".join(
            f'<tr><td>{c["name"]}</td><td class="price">{c["p60"]}</td>'
            f'<td class="price">{c["p90"]}</td><td class="price">{c["p120"]}</td></tr>'
            for c in COURSES
        )

        body = f"""
<section>
  <div class="container">
    <p class="crumbs"><a href="../../../index.html">홈</a> &raquo;
       <a href="../index.html">지역 안내</a> &raquo; {r['name']}</p>
    <h1>{r['name']} 출장 마사지 — {BRAND['name']}</h1>
    <div class="prose">
      <p>{intro}</p>
      <p>{r['blurb']}</p>
    </div>

    {ad_slot("mid", r['slug'], 1, wrap=False)}

    <div class="prose">
      <h3>{r['name']} 동 선택</h3>
    </div>
    <div class="grid cols-3" style="margin-top:14px;">{''.join(dong_cards)}</div>

    <div class="prose" style="margin-top:32px;">
      <h3>{r['name']} 요금</h3>
    </div>
    <table class="price-table" style="margin-top:8px;">
      <thead><tr><th>코스</th><th>60분</th><th>90분</th><th>120분</th></tr></thead>
      <tbody>{course_table_rows}</tbody>
    </table>

    {ad_slot("strip", r['slug'], 1, wrap=False)}

    <div class="prose" style="margin-top:24px;">
      <p>{outro}</p>
      <p>
        <a class="btn primary" href="tel:{BRAND['phone_tel']}">📞 {BRAND['phone_display']}</a>
        <a class="btn telegram" href="../../../booking.html">💬 예약/문의</a>
      </p>
    </div>
  </div>
</section>
"""
        canonical = f"/area/busan/{r['slug']}/index.html"
        title = f"{r['name']} 출장 마사지 24시간"
        desc = f"부산 {r['name']} 전체 동에서 24시간 출장 마사지 가능. {r['blurb'][:80]}"
        write(OUT / "area" / "busan" / r["slug"] / "index.html",
              page(title, desc, 3, canonical, body))

        # Build dong pages
        for di, d in enumerate(r["dongs"]):
            build_dong_page(r, d, di)


def build_dong_page(district: dict, dong: dict, di: int) -> None:
    """동별 페이지. 랜드마크·소요시간·인근 숙소를 활용해 문구를 변형."""
    landmarks = dong["landmarks"]
    lodging = dong["lodging"]
    minutes = dong["minutes_from_seomyeon"]

    # 다양한 도입 문구 (인덱스 기반 4종)
    intros = [
        f"{dong['name']}은(는) {district['name']}에 속한 지역으로, {landmarks[0]}을(를) 중심으로 한 생활·관광 상권이 형성되어 있습니다.",
        f"부산 {district['name']} {dong['name']} 일대는 {landmarks[0]}·{landmarks[-1] if len(landmarks) > 1 else landmarks[0]}이(가) 자리한 곳으로, 호텔과 오피스텔이 함께 어우러져 출장 의뢰가 많습니다.",
        f"{dong['name']} 지역은 서면에서 차량으로 약 {minutes}분 거리에 위치해 {BRAND['name']} 관리사가 빠르게 이동할 수 있는 권역입니다.",
        f"{landmarks[0]}을(를) 비롯한 {dong['name']}의 주요 랜드마크 인근까지 {BRAND['name']} 24시간 출장 마사지가 가능합니다.",
    ]

    # 사용 시나리오 변형
    scenarios = [
        f"{lodging[0]} 같은 숙소에서 체크인 후 곧바로 마사지를 받고 싶을 때",
        f"{landmarks[0]} 관광을 마치고 숙소에 돌아와 피로를 풀고 싶을 때",
        f"{dong['name']} 오피스텔에 거주하시면서 정기적인 케어를 원하실 때",
        f"심야 비행기로 도착해 {dong['name']} 인근 호텔에서 쉬고 싶을 때",
    ]

    course_cards = "".join(
        f'<div class="card"><h3>{c["name"]}</h3><p>{c["desc"]}</p>'
        f'<p style="margin-top:8px;color:var(--color-accent);font-weight:700;">'
        f'60분 {c["p60"]} · 90분 {c["p90"]} · 120분 {c["p120"]}</p></div>'
        for c in COURSES
    )

    landmark_list = "".join(f"<li>{lm}</li>" for lm in landmarks)
    lodging_list = "".join(f"<li>{lo}</li>" for lo in lodging)

    intro = intros[di % len(intros)]
    scenario = scenarios[di % len(scenarios)]

    body = f"""
<section>
  <div class="container">
    <p class="crumbs">
      <a href="../../../../index.html">홈</a> &raquo;
      <a href="../../index.html">지역 안내</a> &raquo;
      <a href="../index.html">{district['name']}</a> &raquo; {dong['name']}
    </p>
    <h1>{dong['name']} 출장 마사지 — {BRAND['name']}</h1>
    <div class="prose">
      <p>{intro} {BRAND['name']}은(는) {dong['name']} 전 구역에 평균 30분 내 도착하여 스웨디시·타이·아로마·스포츠·림프 코스를 제공합니다.</p>

      <div class="info-grid">
        <div class="item"><b>위치</b><span>부산광역시 {district['name']} {dong['name']}</span></div>
        <div class="item"><b>서면에서 소요시간</b><span>차량 기준 약 {minutes}분</span></div>
        <div class="item"><b>대표 랜드마크</b><span>{', '.join(landmarks[:2])}</span></div>
        <div class="item"><b>인근 숙소</b><span>{', '.join(lodging[:2])}</span></div>
      </div>
    </div>

    {ad_slot("strip", f"{district['slug']}/{dong['slug']}", 1, wrap=False)}

    <div class="prose">
      <h3>{dong['name']} 추천 코스</h3>
    </div>
    <div class="grid cols-3" style="margin-top:12px;">{course_cards}</div>

    <div class="prose" style="margin-top:32px;">
      <h3>{dong['name']} 주변 정보</h3>
      <p><b>랜드마크</b></p>
      <ul>{landmark_list}</ul>
      <p><b>인근 호텔/숙소</b></p>
      <ul>{lodging_list}</ul>

      <h3>이런 분께 추천드립니다</h3>
      <ul>
        <li>{scenario}</li>
        <li>{dong['name']} 내 호텔 객실, 펜션, 오피스텔에서 편하게 받고 싶으신 분</li>
        <li>이동 시간을 아끼고 휴식에 집중하고 싶으신 분</li>
      </ul>

      <h3>{dong['name']} 출장 예약</h3>
      <p>전화 또는 텔레그램 모두 24시간 응대합니다. {dong['name']} 정확한 주소(호텔명/객실번호 또는 동·호수)를 알려주시면 도착 예정시간을 즉시 안내드립니다.</p>
      <p>
        <a class="btn primary" href="tel:{BRAND['phone_tel']}">📞 {BRAND['phone_display']}</a>
        <a class="btn telegram" href="../../../../booking.html">💬 예약/문의 페이지</a>
      </p>
    </div>
  </div>
</section>
"""
    canonical = f"/area/busan/{district['slug']}/{dong['slug']}/index.html"
    title = f"{dong['name']} 출장 마사지 24시간 — {district['name']}"
    desc = f"부산 {district['name']} {dong['name']} 출장 마사지. {', '.join(landmarks[:2])} 인근 호텔·오피스텔까지 평균 30분 도착, 스웨디시·타이·아로마 5종 코스."
    write(OUT / "area" / "busan" / district["slug"] / dong["slug"] / "index.html",
          page(title, desc, 4, canonical, body))


def build_sitemap() -> None:
    urls = [
        "/index.html", "/about.html", "/services.html", "/pricing.html",
        "/reviews.html", "/booking.html", "/faq.html",
        "/privacy.html", "/terms.html", "/ad-policy.html",
        "/area/busan/index.html",
    ]
    for r in REGIONS:
        urls.append(f"/area/busan/{r['slug']}/index.html")
        for d in r["dongs"]:
            urls.append(f"/area/busan/{r['slug']}/{d['slug']}/index.html")

    today = date.today().isoformat()
    body = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        body.append(f"  <url><loc>{SITE_URL}{u}</loc><lastmod>{today}</lastmod></url>")
    body.append("</urlset>")
    write(OUT / "sitemap.xml", "\n".join(body))

    robots = f"""User-agent: *
Allow: /
Sitemap: {SITE_URL}/sitemap.xml
"""
    write(OUT / "robots.txt", robots)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    copy_assets()
    copy_runtime_data()
    build_index()
    build_about()
    build_services()
    build_pricing()
    build_reviews()
    build_booking()
    build_faq()
    build_legal_pages()
    build_ad_policy()
    build_area_hub()
    build_district_pages()
    build_sitemap()

    # 통계 출력
    total_dongs = sum(len(r["dongs"]) for r in REGIONS)
    print("Build complete.")
    print(f"  - 메인 페이지: 10 (광고 정책 포함)")
    print(f"  - 지역 허브: 1")
    print(f"  - 구·군 페이지: {len(REGIONS)}")
    print(f"  - 동 페이지: {total_dongs}")
    print(f"  - 총 페이지: {9 + 1 + len(REGIONS) + total_dongs}")


if __name__ == "__main__":
    main()
