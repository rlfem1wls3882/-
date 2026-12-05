"""python3 -m pytest jarvis/tests  (또는 python3 jarvis/tests/test_compliance.py)"""
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "jarvis" / "scripts"))
from compliance_check import check  # noqa: E402

SCRIPT = ROOT / "jarvis" / "scripts" / "compliance_check.py"


def levels(text):
    return {h["level"] for h in check(text)}


def test_safe_caption_passes():
    ok = ("MRI에 디스크가 보인다고 그것이 곧 통증의 원인이라고 단정할 수는 없습니다. "
          "증상과 진찰을 함께 보는 것이 중요하다고 보고되고 있습니다. "
          "다음 화에서는 신경의 길을 따라 살펴봅니다.")
    assert check(ok) == []


def test_block_examples():
    for bad in ["네이버 톡톡으로 무료 상담을 신청해보세요", "통증+교정 맛집으로 오세요",
                "수술 없이 되찾는 일상", "면역력 향상에도 긍정적인 영향", "게시물을 저장해두고",
                "체형교정 운동 가이드", "허리디스크 완치",
                "지금 바로 무료 통증 원인 분석 상담을 예약해보세요", "슬개대퇴 증후군 해결법"]:
        assert "BLOCK" in levels(bad), bad


def test_warn_examples():
    assert "WARN" in levels("정밀한 진단 후에 설계됩니다")
    assert "WARN" in levels("방치하면 큰일 납니다")


def run_hook(content):
    payload = {"tool_name": "mcp__mirr__post_create", "tool_input": {"content": content}}
    return subprocess.run([sys.executable, str(SCRIPT), "--hook"], input=json.dumps(payload),
                          text=True, capture_output=True)


def test_hook_blocks_and_allows():
    assert run_hook("지금 바로 예약하세요! 수술 없이 완치").returncode == 2
    assert run_hook("허리를 숙일 때 찌릿하다면 세 가지를 확인해 보세요.").returncode == 0


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)
