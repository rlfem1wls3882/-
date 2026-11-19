---
description: 예약된 미르 게시물 전체 안전 검사 + 고칠 문장 제안
---
1. mirr `post_list`(status=scheduled, scheduledAfter=지금, limit 50).
2. 결과를 JSON(`[{"id","when","content"}]`)으로 저장 후 `python3 jarvis/scripts/compliance_check.py --posts <파일>`.
3. BLOCK이 있는 게시물마다: 날짜 / 계정 / 문제 표현 / **바꿀 문장 예시**(원래 뜻은 살리고 의료광고·CTA만 뺀 버전).
4. 결과를 `jarvis/reports/check-YYYY-MM-DD.md`로 저장 (전화번호 등은 ***).
5. 실제 수정(`post_update`)은 사용자가 "고쳐줘"라고 한 게시물만, 한 개씩 보여 주고 승인받아 한다.
