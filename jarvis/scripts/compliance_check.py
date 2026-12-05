#!/usr/bin/env python3
"""자비스 '안전 검사관' — 게시 전 캡션·대본에서 위험 표현을 찾아 바꿀 말을 알려 준다.

사용법
  python3 jarvis/scripts/compliance_check.py "검사할 문장"
  python3 jarvis/scripts/compliance_check.py --file 캡션.txt
  python3 jarvis/scripts/compliance_check.py --posts posts.json   # [{"id","when","content"}, ...]
  python3 jarvis/scripts/compliance_check.py --hook               # Claude Code PreToolUse 훅 모드 (stdin JSON)

등급
  BLOCK : 의료광고·효과 보장·CTA 등 그대로 올리면 안 되는 표현 → 훅 모드에서 게시를 멈춘다
  WARN  : 맥락에 따라 괜찮을 수 있지만 사람이 한 번 보고 결정할 표현
"""
import json
import re
import sys

# (정규식, 등급, 왜 문제인지, 대신 쓸 말)
RULES = [
    # 1) 치료·완치·보장 — 의료법 제56조(비의료기관 의료광고 금지)
    (r"완치|낫습니다|나아집니다|100\s*%|반드시\s*(낫|좋아)", "BLOCK", "결과 보장 표현", "개인차가 있습니다 / ~로 보고됩니다"),
    (r"(통증|디스크|측만증|거북목|목디스크|허리디스크|증후군|협착증|파열|오십견)\s*(치료|해결법|해결)", "BLOCK", "질환 치료 표현", "진단 후 운동 관리 / 움직임 개선"),
    (r"(?<!병원\s)(?<!의료진\s)치료(?!를\s*받아도)", "WARN", "'치료'는 센터가 쓰면 의료행위로 읽힘", "운동 관리 / 회복 운동"),
    (r"체형\s*교정|측만증\s*교정|거북목\s*교정|자세\s*교정|교정\s*맛집", "BLOCK", "교정 효과 표현(대법원 2025도3072 참고)", "자세 관리 운동 / 좌우 균형 운동"),
    (r"수술\s*없이", "BLOCK", "수술 대체 암시", "의료진 판단과 함께 하는 운동 관리"),
    (r"재발\s*(방지|예방|없)", "BLOCK", "재발 방지 보장", "다시 다치지 않도록 준비하는 운동"),
    (r"면역력\s*(향상|증진|강화)|디스크\s*(회복|재생)", "BLOCK", "근거 없는 기기·효과 주장", "운동과 휴식 사이 회복 관리를 돕는 프로그램"),
    (r"진단(?!\s*(을|를)?\s*받|\s*아님)", "WARN", "센터의 '진단'은 의료행위로 읽힘", "움직임·자세 습관 확인 / 운동 상담"),
    (r"원인\s*분석|정확한\s*원인", "WARN", "원인 단정", "움직임 점검"),
    (r"최첨단|과학적인\s*회복|기술적\s*우월", "WARN", "근거 없는 우월성", "장비의 목적과 한계를 함께 설명"),
    # 2) CTA·연락 유도 — 시리즈 금지 규칙
    (r"톡톡|무료[^.\n]{0,15}상담|상담[을를]?\s*(신청|예약)|(예약|신청|문의)해\s*보세요|플레이스\s*예약|문의\s*(주세요|하세요|바랍니다)|예약\s*(하세요|주세요)|방문\s*(하세요|주세요)|오세요", "BLOCK", "상담·예약·방문 유도 CTA", "(삭제) 정보 전달로 마무리"),
    (r"0\d{1,2}-\d{3,4}-\d{4}", "BLOCK", "전화번호", "(삭제)"),
    (r"저장\s*(해|하)|공유\s*(해|하)|팔로우", "BLOCK", "저장·공유·팔로우 유도", "(삭제) 다음 화 예고로 마무리"),
    (r"지금\s*(바로|당장)\s*(등록|신청|확인)", "BLOCK", "광고성 재촉", "(삭제)"),
    # 3) 공포 마케팅·근거 없는 수치
    (r"방치하면|마비|큰일|끊어질\s*듯|공포", "WARN", "공포 조장 가능", "이런 신호가 있으면 의료진 평가를 먼저 권합니다"),
    (r"\d{1,3}\s*%의?\s*(환자|사람|회원)", "WARN", "출처 없는 통계일 수 있음", "출처(저자, 연도)가 있는 문장만"),
    (r"\d{3,}\s*회\s*이상|\d{3,}\s*명\s*이상", "WARN", "실적 수치 — 증빙 필요", "증빙 가능할 때만"),
    # 4) 후기·비포애프터
    (r"후기|비포|애프터|전후\s*사진", "WARN", "후기·전후 비교는 동의·동일 조건 자료만", "실제 자료·동의 확인 후 사용"),
]

COMPILED = [(re.compile(p), lvl, why, alt) for p, lvl, why, alt in RULES]


PHONE = re.compile(r"0\d{1,2}-\d{2,4}(-\d{0,4})?|^\d{3,4}(?=\s)")


def mask(s: str) -> str:
    """보고서에 전화번호가 그대로 남지 않도록 가린다."""
    return PHONE.sub("0**-****-****", s)


def check(text: str):
    hits = []
    for rx, lvl, why, alt in COMPILED:
        for m in rx.finditer(text or ""):
            s = max(0, m.start() - 12)
            hits.append({
                "level": lvl,
                "word": mask(m.group(0)),
                "context": mask(text[s:m.end() + 12].replace("\n", " ")),
                "why": why,
                "instead": alt,
            })
    return hits


def render(hits, title=""):
    if not hits:
        return f"✅ {title} 문제 표현 없음"
    blocks = sum(h["level"] == "BLOCK" for h in hits)
    lines = [f"{'⛔' if blocks else '⚠️'} {title} BLOCK {blocks}개 / WARN {len(hits) - blocks}개"]
    for h in hits:
        lines.append(f"  [{h['level']}] '{h['word']}' — {h['why']} → 대신: {h['instead']}\n         …{h['context']}…")
    return "\n".join(lines)


def hook_mode():
    """PreToolUse 훅: Mirr 게시 도구에 들어가는 글을 검사. BLOCK이 있으면 exit 2로 멈춘다."""
    data = json.load(sys.stdin)
    ti = data.get("tool_input", {}) or {}
    text = "\n".join(str(ti.get(k, "")) for k in ("content", "description", "youtubeTitle", "title", "prompt"))
    hits = check(text)
    if any(h["level"] == "BLOCK" for h in hits):
        print(render(hits, "자비스 안전 검사:"), file=sys.stderr)
        print("위 표현을 고친 뒤 다시 시도하세요. (자비스 규칙: jarvis/scripts/compliance_check.py)", file=sys.stderr)
        sys.exit(2)
    sys.exit(0)


def main(argv):
    if not argv:
        print(__doc__)
        return 0
    if argv[0] == "--hook":
        hook_mode()
    if argv[0] == "--file":
        text = open(argv[1], encoding="utf-8").read()
        print(render(check(text), argv[1]))
        return 1 if any(h["level"] == "BLOCK" for h in check(text)) else 0
    if argv[0] == "--posts":
        posts = json.load(open(argv[1], encoding="utf-8"))
        bad = 0
        for p in posts:
            hits = check(p["content"])
            if hits:
                bad += any(h["level"] == "BLOCK" for h in hits)
                print(render(hits, f"[{p.get('when', '')[:16]}] {p['content'][:30].strip()}…"))
                print()
        print(f"총 {len(posts)}개 중 BLOCK 포함 {bad}개")
        return 0
    text = " ".join(argv)
    hits = check(text)
    print(render(hits))
    return 1 if any(h["level"] == "BLOCK" for h in hits) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
