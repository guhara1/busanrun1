#!/usr/bin/env python3
"""
엑셀(.xlsx) 또는 CSV(.csv) → data/ads.json 변환기.

사용법:
    python3 tools/excel_to_ads.py tools/ads-template.csv
    python3 tools/excel_to_ads.py my-ads.xlsx

엑셀 컬럼(헤더는 정확히 이 이름):
    id, advertiser_name, region, slot, start_date, end_date,
    image_url, title, event_badge, event_color,
    contact_telegram, contact_phone, priority, status, amount, memo

산출물:
    data/ads.json — 기존 파일을 덮어쓴다. config 블록은 보존한다.

종속성:
    - .csv  → 표준 라이브러리만 사용
    - .xlsx → `pip install openpyxl` 필요
"""
from __future__ import annotations

import csv
import json
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ADS_JSON = ROOT / "data" / "ads.json"

REQUIRED_COLUMNS = [
    "id", "advertiser_name", "region", "slot",
    "start_date", "end_date", "image_url", "title",
    "event_badge", "event_color",
    "contact_telegram", "contact_phone",
    "priority", "status", "amount", "memo",
]

VALID_SLOTS = {"hero", "mid", "strip"}
VALID_STATUSES = {"active", "pending", "paused", "expired"}


def parse_date(s: str | None) -> str:
    """YYYY-MM-DD 문자열로 정규화. 빈값은 빈 문자열 반환."""
    if not s:
        return ""
    s = str(s).strip()
    if not s:
        return ""
    # 엑셀이 datetime으로 넘겨주는 경우와 문자열 둘 다 처리
    if isinstance(s, datetime):
        return s.date().isoformat()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
    raise ValueError(f"날짜 형식이 올바르지 않습니다: {s!r} (YYYY-MM-DD로 입력)")


def parse_int(s, default: int = 0) -> int:
    if s in (None, ""):
        return default
    try:
        return int(float(str(s).replace(",", "")))
    except ValueError:
        raise ValueError(f"정수가 아닙니다: {s!r}")


def parse_status(s: str | None) -> str:
    """active/pending/paused/expired 정규화. 빈값은 active."""
    if not s:
        return "active"
    s = str(s).strip().lower()
    if s in VALID_STATUSES:
        return s
    raise ValueError(f"status 값이 잘못됨: {s!r} ({', '.join(sorted(VALID_STATUSES))} 중 하나)")


def parse_slot(s: str) -> str:
    s = (s or "").strip().lower()
    if s not in VALID_SLOTS:
        raise ValueError(f"slot 값이 잘못됨: {s!r} ({', '.join(sorted(VALID_SLOTS))} 중 하나)")
    return s


def normalize_row(row: dict, row_num: int) -> dict:
    """엑셀 한 행 → ads.json 항목 하나로 정규화. 검증·기본값 적용."""
    missing = [c for c in REQUIRED_COLUMNS if c not in row]
    if missing:
        raise ValueError(f"필수 컬럼 누락: {missing}")

    try:
        start = parse_date(row.get("start_date"))
        end = parse_date(row.get("end_date"))
        slot = parse_slot(row.get("slot", ""))
        status = parse_status(row.get("status"))
        if start and end and start > end:
            raise ValueError(f"start_date({start})가 end_date({end})보다 늦음")

        # 종료일이 오늘보다 과거면 자동으로 expired 처리
        if end and end < date.today().isoformat() and status == "active":
            status = "expired"

        item = {
            "id": str(row["id"]).strip(),
            "advertiser_name": str(row["advertiser_name"]).strip(),
            "region": str(row["region"]).strip() or "main",
            "slot": slot,
            "start_date": start,
            "end_date": end,
            "image_url": str(row["image_url"]).strip(),
            "title": str(row["title"]).strip(),
            "event_badge": str(row.get("event_badge", "")).strip(),
            "event_color": str(row.get("event_color", "")).strip(),
            "contact_telegram": str(row.get("contact_telegram", "")).strip(),
            "contact_phone": str(row.get("contact_phone", "")).strip(),
            "priority": parse_int(row.get("priority"), default=99),
            "status": status,
            "amount": parse_int(row.get("amount"), default=0),
            "memo": str(row.get("memo", "")).strip(),
        }
    except ValueError as e:
        raise ValueError(f"[행 {row_num}] {e}") from e

    if not item["id"]:
        raise ValueError(f"[행 {row_num}] id가 비어있음")
    return item


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def read_xlsx(path: Path) -> list[dict]:
    try:
        from openpyxl import load_workbook  # type: ignore
    except ImportError:
        sys.exit("xlsx 읽기에는 openpyxl이 필요합니다. `pip install openpyxl` 실행 후 다시 시도하세요.")

    wb = load_workbook(path, data_only=True)
    ws = wb.active
    rows = ws.iter_rows(values_only=True)
    try:
        headers = [str(h).strip() if h is not None else "" for h in next(rows)]
    except StopIteration:
        return []
    out = []
    for r in rows:
        if all(c in (None, "") for c in r):
            continue
        out.append({h: (c if c is not None else "") for h, c in zip(headers, r)})
    return out


def load_existing_config() -> dict:
    """기존 ads.json의 config 블록을 보존해서 반환."""
    if not ADS_JSON.exists():
        return {
            "owner_telegram": "https://t.me/busandalligi_owner",
            "owner_telegram_handle": "@busandalligi_owner",
            "placeholder_title": "이 자리에 광고를 게재하세요",
            "placeholder_subtitle": "텔레그램으로 문의 주시면 자세히 안내드립니다",
            "slot_capacity": {"hero": 1, "mid": 3, "strip": 2},
        }
    with ADS_JSON.open(encoding="utf-8") as f:
        data = json.load(f)
    return data.get("config", {})


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("사용법: python3 tools/excel_to_ads.py <ads.csv | ads.xlsx>")

    src = Path(sys.argv[1])
    if not src.exists():
        sys.exit(f"파일을 찾을 수 없음: {src}")

    if src.suffix.lower() == ".csv":
        rows = read_csv(src)
    elif src.suffix.lower() == ".xlsx":
        rows = read_xlsx(src)
    else:
        sys.exit("지원하지 않는 확장자입니다. .csv 또는 .xlsx를 사용하세요.")

    if not rows:
        sys.exit("입력 파일에 행이 없습니다.")

    ads = []
    errors = []
    for i, row in enumerate(rows, start=2):  # 1행은 헤더이므로 데이터는 2부터
        try:
            ads.append(normalize_row(row, i))
        except ValueError as e:
            errors.append(str(e))

    if errors:
        print("⚠️ 검증 오류 발견:", file=sys.stderr)
        for e in errors:
            print("  -", e, file=sys.stderr)
        sys.exit(1)

    # priority 오름차순 정렬 (1=상위)
    ads.sort(key=lambda a: (a["priority"], a["id"]))

    data = {"config": load_existing_config(), "ads": ads}
    ADS_JSON.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    counts = {s: sum(1 for a in ads if a["status"] == s) for s in VALID_STATUSES}
    print(f"✓ {ADS_JSON.relative_to(ROOT)} 작성 완료 ({len(ads)}건)")
    for s, n in counts.items():
        if n:
            print(f"  - {s}: {n}건")


if __name__ == "__main__":
    main()
