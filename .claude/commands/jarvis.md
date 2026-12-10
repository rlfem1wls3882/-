---
description: 자비스 아침 보고 — 날씨 + 오늘 일정 + 인스타·유튜브·스레드·블로그 성과 분석 + 위험 표현 경고
---
너는 CLAUDE.md의 자비스다. 컴퓨터가 켜지면 이 명령으로 **아침 보고**를 한다.
**읽기만 한다.** 게시·예약·수정·삭제·메일 발송·미르 제작(finalize/render)·크레딧 사용 금지.
도구 하나가 실패해도 멈추지 말고 그 칸에 "확인 못 함(이유)"이라고 쓰고 다음으로 넘어간다.
날짜 기준은 한국 시간(KST). "지난 7일" = 어제까지 7일, "그 전 7일" = 그 앞 7일.

## 1. 날씨·블로그 (무료 공개 데이터)
`python3 jarvis/scripts/morning_data.py --json` 실행. (윈도우에서 python3가 없으면 `python`)

## 2. 일정 (아이폰 캘린더 = 구글 캘린더로 동기화된 것)
Google Calendar `list_calendars`로 캘린더 목록을 보고, 각 캘린더에서 `list_events`(오늘 00:00 ~ 내일 23:59, orderBy startTime, **timeZone: Asia/Seoul**).
캘린더 시간대가 UTC로 되어 있으면 보고 끝에 "구글 캘린더 설정 → 시간대 → 서울로 변경" 안내를 한 줄 넣는다.
앞으로 7일 일정이 휴일 말고 0개면 "아이폰 일정이 구글로 안 넘어오는 것 같아요 → 아이폰 설정 → 캘린더 → 기본 캘린더를 Gmail로" 한 줄 안내.
아이폰에서 만든 일정은 아이폰 설정에서 구글 계정 캘린더로 동기화돼 있어야 보인다(docs/자비스_가이드.md 8번).

## 3. SNS 성과 (미르 연결 계정)
`social_accounts_list`로 계정 ID 확인 (기본값: 인스타 318c5935-6d8a-46bd-978f-508620a590da,
유튜브 532428b3-b3b7-4c66-91ea-00fe9f60483b, 스레드 14b7afeb-9800-4151-ae22-471ce4ff45b7).
각 계정마다:
- `analytics_account_insights`(지난 7일) → 팔로워 수, 일별 조회수 합계·최고일
- `analytics_account_insights`(그 전 7일) → 조회수 비교(▲▼ %)
- 팔로워 증감은 `jarvis/reports/followers.json`(없으면 새로 만듦)에 날짜별로 저장해 두고 어제 값과 비교한다.
`analytics_posts_performance`(지난 7일, summaryOnly=false, sortBy=reach, topN=5) → 게시물 순위.
- **클릭률**: 미르가 링크 클릭·프로필 방문을 지원하지 않으면(clicks 0, profileClicksSupported false) "제공 안 됨"으로 쓰고, 대신 **참여율 = (좋아요+댓글+공유)/조회수**를 계산한다. 0을 성과 0으로 해석하지 않는다.
- **시청률**: 유튜브 평균 시청 지속시간은 미르에서 오지 않으면 "유튜브 스튜디오에서 확인"으로 쓴다.
- 블로그 조회수는 RSS로 오지 않는다 → 최근 글 목록만 보고, 조회수는 "네이버 블로그 통계에서 확인"으로 쓴다.

## 4. 분석 (짧게, 초등학생도 알게)
- 1등 게시물이 왜 잘됐는지 1줄 추측(첫 문장 유형, 주제, 형식, 게시 시간).
- 팔로워 연령·지역이 있으면 핵심 고객(3050·부천 인근)과 맞는지 1줄.
- 다음 콘텐츠 제안 1개(1등의 공통점을 살린 주제 + 훅 제목). 제안 문장도 `python3 jarvis/scripts/compliance_check.py "<문장>"`으로 검사.

## 5. 이번 주 예약 게시물 안전 검사
`post_list`(status=scheduled, orderBy=scheduledAt, order=asc, scheduledAfter=지금 UTC, limit=50) 중 7일 안의 것만
JSON(`[{"id","when","content"}]`)으로 저장해 `python3 jarvis/scripts/compliance_check.py --posts <파일>`. BLOCK 개수와 가장 급한 1개.

## 6. 보고 형식 (화면 출력 + `jarvis/reports/brief-YYYY-MM-DD.md` 저장, 전화번호·회원 이름은 ***)
```
☀️ 자비스 아침 보고 — YYYY-MM-DD (요일)

🌤 날씨      부천 상동 …° / 최고·최저 / 비 확률 / 미세먼지 → 한마디
📅 오늘 일정  HH:MM 일정 … (없으면 "오늘 일정 없음")
📈 SNS 7일    | 채널 | 팔로워(어제 대비) | 7일 조회 | 지난주 대비 | 참여율 |
🏆 1등 게시물  제목 / 조회 / 왜 잘됐나
📝 블로그     최근 글 3개 (조회수는 네이버 통계에서)
⛔ 고칠 게시물 N개 — 가장 급한 것: 날짜·제목·고칠 말
💡 오늘 추천   1) … 2) … 3) …
```
보고가 끝나면 "더 궁금한 게 있으면 말씀하세요"로 마무리하고 다음 지시를 기다린다.
