# /tools/

운영용 유틸 스크립트와 템플릿 모음.

## `excel_to_ads.py` — 엑셀/CSV → ads.json 변환기

엑셀에서 광고 목록을 관리하고, 한 줄 명령으로 `data/ads.json`을 갱신합니다.

### 사용법

```bash
# CSV 사용 (가장 간단, 추가 설치 불필요)
python3 tools/excel_to_ads.py tools/ads-template.csv

# 엑셀 .xlsx 사용 (openpyxl 필요)
pip install openpyxl
python3 tools/excel_to_ads.py my-ads.xlsx
```

### 워크플로

1. `tools/ads-template.csv`를 엑셀로 열어 광고 행을 추가/수정
2. (선택) 별도 `.xlsx`로 저장해서 재무 시트와 함께 관리
3. 사이트에 반영할 때:
   ```bash
   python3 tools/excel_to_ads.py tools/ads-template.csv   # 또는 .xlsx
   git add data/ads.json
   git commit -m "ads: 5월 광고 업데이트"
   git push
   ```
4. GitHub Pages가 자동 배포 → 사이트에 즉시 반영

### 엑셀 컬럼 명세

| 컬럼 | 필수 | 설명 | 예시 |
|---|---|---|---|
| `id` | ✅ | 광고 고유 ID. 자유 형식 권장: `AD-YYYY-NNN` | `AD-2026-001` |
| `advertiser_name` | ✅ | 광고주 업소명 | `센텀스파` |
| `region` | ✅ | 노출 지역. `main` 또는 구 슬러그(`haeundae-gu`) 또는 `구/동`(`haeundae-gu/u-dong`) | `haeundae-gu` |
| `slot` | ✅ | `hero` / `mid` / `strip` 중 하나 | `hero` |
| `start_date` | ✅ | 게재 시작일 `YYYY-MM-DD` | `2026-05-01` |
| `end_date` | ✅ | 게재 종료일 `YYYY-MM-DD`. 지나면 자동 expired | `2026-06-30` |
| `image_url` | ✅ | 배너 이미지 경로. `/assets/img/ads/xxx.jpg` 형식 권장 | `/assets/img/ads/centum.jpg` |
| `title` | ✅ | 광고 메인 문구 (alt 텍스트로도 사용됨) | `센텀스파 24시간 출장` |
| `event_badge` | ⏳ | 강조 배지 텍스트 (선택) | `신규 30% 할인` |
| `event_color` | ⏳ | 배지 배경색 HEX (선택) | `#ff4f6d` |
| `contact_telegram` | ⏳ | 광고주 텔레그램 링크. 클릭 시 이쪽으로 이동 (선택) | `https://t.me/centumspa` |
| `contact_phone` | ⏳ | 광고주 전화번호 (선택) | `051-123-4567` |
| `priority` | ✅ | 같은 슬롯 내 우선순위. 1이 최상위 | `1` |
| `status` | ✅ | `active` / `pending` / `paused` / `expired` | `active` |
| `amount` | ⏳ | 광고 금액 (사이트 노출 X, 매출 관리용) | `800000` |
| `memo` | ⏳ | 사장님 메모 (사이트 노출 X) | `5/25 연장 확인` |

### 자동 처리되는 규칙

- **종료일이 오늘보다 과거**이고 status가 `active`면 → 자동으로 `expired`로 저장
- **start_date > end_date**면 변환 실패 (오류 메시지 출력 후 중단)
- **slot/status 값이 오타**면 변환 실패
- **`config` 블록은 보존됨** — 변환기는 `ads` 배열만 갱신, 텔레그램 주소·placeholder 설정은 유지

### 추가 광고 등록 절차

1. `tools/ads-template.csv`에 새 행 추가
2. 이미지가 있으면 `assets/img/ads/`에 업로드 (없으면 placeholder가 자동 표시)
3. `python3 tools/excel_to_ads.py tools/ads-template.csv` 실행
4. `git add data/ads.json` 후 commit & push

### 광고 일시 중단 / 영구 만료

- **일시 중단**: status를 `paused`로 → 사이트에서 즉시 비활성화. 다시 `active`로 바꾸면 복귀.
- **영구 만료**: status를 `expired`로 또는 end_date를 과거로 → 자동 expired.

`expired` 행도 엑셀에는 그대로 두는 게 좋습니다 (매출 이력 보존).
