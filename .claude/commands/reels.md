---
description: 릴스 1편 기획→미르 초안→견적 (제작·게시는 승인 후)
argument-hint: <케이스 코드(M1~M12, D1~D8) 또는 주제>
---
스킬 `healingtouch-mirr-reels`를 불러서 그 워크플로를 따른다. 주제: $ARGUMENTS

- 1~5단계(주제 확정 → 재료 → video_create_draft → 초안 점검 → 견적)까지 자동으로 진행한다.
- 내레이션·화면 문구·캡션은 만들 때마다 `python3 jarvis/scripts/compliance_check.py "<문장>"`으로 검사하고 BLOCK은 고친다.
- 견적(totalCredits, remainingCredits)과 장면 요약을 보여 주고 **AskUserQuestion으로 승인**을 받은 뒤에만 finalize·render 한다.
- 예약은 사용자가 시간을 말했을 때만. 한국 시간 → UTC 변환을 표로 보여 준다.
