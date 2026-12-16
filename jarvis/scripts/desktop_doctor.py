#!/usr/bin/env python3
"""자비스 데스크탑 점검·수리 — "구글 캘린더 연결 안 됨"의 원인을 찾아 고칠 수 있는 건 고친다.

데스크탑(윈도우/맥)에서 실행한다. 클라우드에서는 쓸 일이 없다.
  윈도우: jarvis\\startup\\fix-calendar-windows.bat 더블클릭
  직접:   python jarvis/scripts/desktop_doctor.py

점검 순서
  1) 로그인 방식 — API 키·다른 회사 서버 설정이 있으면 claude.ai 커넥터(구글 캘린더·미르)가 안 불러와진다
  2) 설정 파일 — 커넥터 끄기(disableClaudeAiConnectors), /mcp에서 꺼 둔 Google Calendar, 차단 목록
  3) claude mcp list — 커넥터 상태(연결됨/인증 필요/실패)
  4) 실제 시험 — claude -p 로 캘린더 목록을 한 번 읽어 본다(일정·회원 정보는 읽지 않는다)
고친 파일은 같은 폴더에 .bak-jarvis-날짜 로 먼저 백업한다. 키 값·이메일·전화번호는 화면과 파일에 쓰지 않는다.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
from datetime import datetime

ROOT = pathlib.Path(__file__).resolve().parents[2]
REPORT = ROOT / "jarvis" / "reports" / "desktop-check.txt"
IS_WIN = os.name == "nt"

CAL_RE = re.compile(r"google[\s_\-]*calendar", re.I)

# 있으면 구독 로그인 대신 다른 인증을 써서 claude.ai 커넥터가 안 불러와지는 환경변수
AUTH_ENV = {
    "ANTHROPIC_API_KEY": "API 키",
    "ANTHROPIC_AUTH_TOKEN": "API 토큰",
    "CLAUDE_CODE_OAUTH_TOKEN": "setup-token 토큰",
    "CLAUDE_CODE_USE_BEDROCK": "아마존 Bedrock 사용 설정",
    "CLAUDE_CODE_USE_VERTEX": "구글 Vertex 사용 설정",
    "CLAUDE_CODE_USE_FOUNDRY": "Foundry 사용 설정",
}
OFF_VALUES = {"false", "0", "no", "off"}

PROBE_PROMPT = (
    "Diagnostic run for the JARVIS desktop check. Do not read or write files and do not run shell commands. "
    "Step 1: find an MCP tool whose name contains 'Google_Calendar' and ends with 'list_calendars'. "
    "If tools are deferred, use ToolSearch with the query 'Google Calendar list_calendars'; "
    "if the server is still connecting, wait for it. "
    "Step 2: if you found it, call it exactly once. Do not call any other calendar tool. "
    "Reply with exactly three lines and nothing else. "
    "Line 1: 'CALENDAR_OK <number of calendars>' if the call worked, "
    "'CALENDAR_ERROR <short error message in English>' if it failed or was not allowed, "
    "or 'CALENDAR_MISSING' if no such tool exists. "
    "Line 2: 'TOOL <exact tool name>' or 'TOOL none'. "
    "Line 3: 'SERVERS <comma-separated names of the MCP servers you can see>'."
)


# ---------- 순수 함수 (테스트 대상) ----------
def mask(text):
    """화면·파일에 남기면 안 되는 값 가리기: 이메일, 전화번호, 키."""
    text = re.sub(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", "[이메일]", text)
    text = re.sub(r"01[016789][-\s.]?\d{3,4}[-\s.]?\d{4}", "[전화번호]", text)
    text = re.sub(r"sk-ant-[\w-]+", "[키]", text)
    return text


def is_calendar(entry):
    if isinstance(entry, str):
        return bool(CAL_RE.search(entry))
    if isinstance(entry, dict):
        return any(isinstance(v, str) and CAL_RE.search(v) for v in entry.values())
    return False


def _drop_calendar(lst):
    keep = [e for e in lst if not is_calendar(e)]
    return keep, len(lst) - len(keep)


def fix_settings(obj):
    """settings.json 한 개를 고친다. (고친 내용 목록, 손대지 않고 알리기만 할 것 목록)"""
    fixed, notes = [], []
    if not isinstance(obj, dict):
        return fixed, notes
    if obj.get("disableClaudeAiConnectors") is True:
        del obj["disableClaudeAiConnectors"]
        fixed.append("claude.ai 커넥터 끄기(disableClaudeAiConnectors) 해제")
    for key in ("disabledMcpServers", "deniedMcpServers"):
        if isinstance(obj.get(key), list):
            obj[key], n = _drop_calendar(obj[key])
            if n:
                fixed.append(f"{key}에서 Google Calendar {n}개 빼기")
    env = obj.get("env")
    if isinstance(env, dict):
        for name in AUTH_ENV:
            if name in env:
                notes.append(f"설정 파일 env에 {name}({AUTH_ENV[name]}) 있음")
        v = env.get("ENABLE_CLAUDEAI_MCP_SERVERS")
        if isinstance(v, str) and v.strip().lower() in OFF_VALUES:
            del env["ENABLE_CLAUDEAI_MCP_SERVERS"]
            fixed.append("설정 파일 env의 ENABLE_CLAUDEAI_MCP_SERVERS=false 지우기")
    if obj.get("apiKeyHelper"):
        notes.append("apiKeyHelper 있음 (API 키 로그인을 씀)")
    return fixed, notes


def fix_claude_json(obj):
    """~/.claude.json: /mcp에서 꺼 둔 기록(전체·프로젝트별)에서 Google Calendar 빼기."""
    fixed = []
    if not isinstance(obj, dict):
        return fixed
    if isinstance(obj.get("disabledMcpServers"), list):
        obj["disabledMcpServers"], n = _drop_calendar(obj["disabledMcpServers"])
        if n:
            fixed.append("전체 설정에서 꺼 둔 Google Calendar 다시 켜기")
    projects = obj.get("projects")
    if isinstance(projects, dict):
        for proj in projects.values():
            if isinstance(proj, dict) and isinstance(proj.get("disabledMcpServers"), list):
                proj["disabledMcpServers"], n = _drop_calendar(proj["disabledMcpServers"])
                if n:
                    fixed.append("폴더별 설정에서 꺼 둔 Google Calendar 다시 켜기")
    return fixed


def env_problems(scopes):
    """scopes: {'현재 창': {...}, '사용자': {...}, '컴퓨터 전체': {...}} → [(이름, 범위, 설명)]"""
    found = []
    for scope, env in scopes.items():
        upper = {k.upper(): k for k in env}
        for name, what in AUTH_ENV.items():
            if name in upper and str(env[upper[name]]).strip():
                found.append((upper[name], scope, what))
        if "ENABLE_CLAUDEAI_MCP_SERVERS" in upper:
            v = str(env[upper["ENABLE_CLAUDEAI_MCP_SERVERS"]]).strip().lower()
            if v in OFF_VALUES:
                found.append((upper["ENABLE_CLAUDEAI_MCP_SERVERS"], scope, "커넥터 끄기 설정"))
    return found


def parse_mcp_list(text):
    """claude mcp list 결과에서 Google Calendar 줄 → ('ok'|'auth'|'token'|'failed'|'unknown'|'absent', 줄)"""
    for line in text.splitlines():
        if not CAL_RE.search(line):
            continue
        low = line.lower()
        if "token rejected" in low:
            return "token", line.strip()
        if "needs auth" in low or "authenticat" in low:
            return "auth", line.strip()
        if "failed" in low or "✘" in line or "✗" in line:
            return "failed", line.strip()
        if "✔" in line or "✓" in line or "connected" in low:
            return "ok", line.strip()
        return "unknown", line.strip()
    return "absent", ""


def parse_probe(text):
    """claude -p 시험 결과 → {'status': ok|error|missing|unknown, 'detail', 'tool', 'servers'}"""
    out = {"status": "unknown", "detail": "", "tool": "", "servers": ""}
    for raw in text.splitlines():
        line = raw.strip().strip("`*")
        if line.startswith("CALENDAR_OK"):
            out["status"], out["detail"] = "ok", line[len("CALENDAR_OK"):].strip()
        elif line.startswith("CALENDAR_ERROR"):
            out["status"], out["detail"] = "error", line[len("CALENDAR_ERROR"):].strip()
        elif line.startswith("CALENDAR_MISSING"):
            out["status"] = "missing"
        elif line.startswith("TOOL "):
            t = line[5:].strip()
            out["tool"] = "" if t.lower() == "none" else t
        elif line.startswith("SERVERS"):
            out["servers"] = line[len("SERVERS"):].strip()
    return out


def allow_rules_for(tool):
    """찾은 캘린더 도구 이름에서 읽기 전용 허용 규칙 4개를 만든다."""
    m = re.match(r"(mcp__.+__)list_calendars$", tool or "")
    if not m:
        return []
    return [m.group(1) + t for t in ("list_calendars", "list_events", "search_events", "get_event")]


def add_allow_rules(settings_obj, rules):
    allow = settings_obj.setdefault("permissions", {}).setdefault("allow", [])
    new = [r for r in rules if r not in allow]
    allow.extend(new)
    return new


def auth_kind(text):
    """claude auth status 결과 → 'subscription' | 'api' | 'logged_out' | 'unknown'"""
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        data = None
    if isinstance(data, dict):
        if data.get("loggedIn") is False:
            return "logged_out"
        method = str(data.get("authMethod", "")).lower()
        if "api" in method or "console" in method:
            return "api"
        if "claude" in method or data.get("subscriptionType"):
            return "subscription"
    low = (text or "").lower()
    if "not logged in" in low or "logged out" in low:
        return "logged_out"
    if "api key" in low or "api_key" in low or "console" in low:
        return "api"
    if any(w in low for w in ("claude.ai", "subscription", "claude max", "claude pro", "max plan", "pro plan")):
        return "subscription"
    return "unknown"


# ---------- 컴퓨터에서만 쓰는 부분 ----------
class Log:
    def __init__(self):
        self.lines = []

    def __call__(self, msg=""):
        msg = mask(str(msg))
        print(msg, flush=True)
        self.lines.append(msg)

    def save(self):
        try:
            REPORT.parent.mkdir(parents=True, exist_ok=True)
            REPORT.write_text("\n".join(self.lines) + "\n", encoding="utf-8")
            return True
        except OSError:
            return False


def find_claude():
    exe = shutil.which("claude")
    if exe:
        return exe
    for p in (pathlib.Path.home() / ".local" / "bin" / ("claude.exe" if IS_WIN else "claude"),):
        if p.exists():
            return str(p)
    return None


def run(cmd, timeout, env=None):
    try:
        r = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout, env=env)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        return -1, "시간 초과"
    except OSError as e:
        return -2, str(e)


def ask(question, auto_yes):
    if auto_yes:
        return True
    try:
        return input(f"{question} (Y/N) ").strip().lower() in ("y", "yes", "ㅛ", "예", "네")
    except EOFError:
        return False


def windows_env_scopes():
    scopes = {}
    try:
        import winreg
        for scope, root, path in (("사용자", winreg.HKEY_CURRENT_USER, "Environment"),
                                  ("컴퓨터 전체", winreg.HKEY_LOCAL_MACHINE,
                                   r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")):
            vals = {}
            try:
                with winreg.OpenKey(root, path) as k:
                    i = 0
                    while True:
                        try:
                            n, v, _ = winreg.EnumValue(k, i)
                        except OSError:
                            break
                        vals[n] = v
                        i += 1
            except OSError:
                pass
            scopes[scope] = vals
    except ImportError:
        pass
    return scopes


def delete_user_env(name):
    import ctypes
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_SET_VALUE) as k:
        winreg.DeleteValue(k, name)
    res = ctypes.c_ulong()
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "Environment", 0x2, 5000, ctypes.byref(res))


def claude_running():
    if not IS_WIN:
        return False
    code, out = run(["tasklist", "/FI", "IMAGENAME eq claude.exe", "/NH"], 20)
    return "claude.exe" in out.lower()


def load_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def save_json(path, obj):
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(path, path.with_name(path.name + f".bak-jarvis-{stamp}"))
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    auto_yes = "--yes" in sys.argv
    log = Log()
    log(f"=== 자비스 데스크탑 점검 {datetime.now():%Y-%m-%d %H:%M} ===")
    steps, changed = [], False

    claude = find_claude()
    if not claude:
        log("❌ Claude Code를 못 찾았어요 → jarvis\\startup\\setup-claude-windows.bat 먼저 실행")
        log.save()
        return 1
    log(f"Claude Code: {run([claude, '--version'], 60)[1].strip()}")

    if claude_running():
        log("⚠️ 다른 자비스(Claude Code) 창이 켜져 있어요. 그 창을 모두 닫고 Enter를 눌러 주세요.")
        if not auto_yes:
            try:
                input()
            except EOFError:
                pass

    # 1) 로그인 방식
    log("\n[1] 로그인 방식")
    code, out = run([claude, "auth", "status"], 60)
    kind = auth_kind(out) if code == 0 else "unknown"
    log({"subscription": "✅ claude.ai 구독 계정으로 로그인됨", "api": "❌ API 키(Console) 로그인 — 이 방식은 커넥터를 안 불러와요",
         "logged_out": "❌ 로그인 안 됨", "unknown": "ℹ️ 자동 확인 못 함 (아래 시험 결과로 판단)"}[kind])

    scopes = {"현재 창": dict(os.environ)}
    scopes.update(windows_env_scopes() if IS_WIN else {})
    probs = env_problems(scopes)
    elsewhere = {n.upper() for n, s, _ in probs if s != "현재 창"}
    probs = [p for p in probs if not (p[1] == "현재 창" and p[0].upper() in elsewhere)]
    for name, scope, what in probs:
        log(f"❌ 환경변수 {name} ({what}) — 범위: {scope}")
    for name in sorted({n for n, s, _ in probs if s == "사용자"}):
        if IS_WIN and ask(f"   → {name} 를 지울까요? 다른 프로그램에서 쓰는 게 아니면 지우세요", auto_yes=False):
            try:
                delete_user_env(name)
                os.environ.pop(name, None)
                log(f"   ✅ {name} 지움")
                changed = True
            except OSError as e:
                log(f"   ⚠️ 못 지움: {e}")
    if any(s == "컴퓨터 전체" for _, s, _ in probs):
        steps.append("'컴퓨터 전체' 환경변수는 관리자 권한이 필요해요: 시작 → '시스템 환경 변수 편집' → 환경 변수 → 아래 칸에서 해당 이름 삭제")
    if kind in ("api", "logged_out"):
        steps.append("claude 실행 → /login 입력 → 'Claude account with subscription'(1번) 선택 → 브라우저에서 구글 캘린더를 연결한 그 claude.ai 계정으로 로그인")

    # 2) 설정 파일
    log("\n[2] 설정 파일")
    home = pathlib.Path.home()
    for path in (home / ".claude" / "settings.json", ROOT / ".claude" / "settings.json",
                 ROOT / ".claude" / "settings.local.json"):
        obj = load_json(path) if path.exists() else None
        if obj is None:
            continue
        fixed, notes = fix_settings(obj)
        for n in notes:
            log(f"⚠️ {path.name}: {n}")
            steps.append(f"{path} 파일: {n} → 그 줄을 지우거나 이 화면을 자비스에게 보내기")
        if fixed:
            save_json(path, obj)
            changed = True
            for f in fixed:
                log(f"✅ {path.name}: {f}")
    cj = home / ".claude.json"
    obj = load_json(cj) if cj.exists() else None
    if obj is not None:
        fixed = fix_claude_json(obj)
        if fixed:
            save_json(cj, obj)
            changed = True
            for f in fixed:
                log(f"✅ .claude.json: {f}")
    for mp in (pathlib.Path(r"C:\Program Files\ClaudeCode\managed-settings.json"),
               pathlib.Path("/Library/Application Support/ClaudeCode/managed-settings.json")):
        m = load_json(mp) if mp.exists() else None
        if m and (m.get("disableClaudeAiConnectors") or any(is_calendar(e) for e in m.get("deniedMcpServers", []))):
            log("❌ 관리자 설정(managed-settings.json)이 커넥터를 막고 있어요")
            steps.append(f"{mp} 는 관리자 파일이에요. disableClaudeAiConnectors / deniedMcpServers 줄을 지워야 해요")
    if not changed:
        log("✅ 커넥터를 막는 설정 없음")

    # 3) 커넥터 목록
    log("\n[3] 커넥터 상태 (claude mcp list)")
    code, out = run([claude, "mcp", "list"], 180)
    st, line = parse_mcp_list(out)
    log({"ok": f"✅ {line}", "auth": f"❌ {line}", "token": f"❌ {line}", "failed": f"❌ {line}",
         "unknown": f"ℹ️ {line}", "absent": "ℹ️ 목록에 Google Calendar가 안 보여요 (claude.ai 커넥터는 안 보일 수도 있어요)"}[st])
    if st == "auth":
        steps.append("구글 캘린더는 컴퓨터에서 따로 인증하지 않아요 → claude.ai 웹 → 설정 → 커넥터 → Google Calendar '연결 해제' 후 다시 '연결' → 이 파일 다시 실행")
    if st == "token":
        steps.append("claude 실행 → /login 으로 다시 로그인 → /mcp 에서 claude.ai Google Calendar 다시 연결")

    # 4) 실제 시험
    log("\n[4] 실제 시험 — 캘린더 목록 한 번 읽기 (1~3분)")
    env = dict(os.environ, CLAUDE_CODE_MCP_STARTUP_WAIT_MS="60000")
    code, out = run([claude, "-p", PROBE_PROMPT], 420, env=env)
    probe = parse_probe(out)
    if probe["status"] == "unknown":
        log("ℹ️ 시험 응답을 못 읽었어요: " + " ".join(out.split())[:300])
    if probe["servers"]:
        log(f"보이는 커넥터: {probe['servers']}")
    if probe["tool"]:
        log(f"캘린더 도구 이름: {probe['tool']}")

    if probe["status"] == "error" and probe["tool"]:
        rules = allow_rules_for(probe["tool"])
        sp = ROOT / ".claude" / "settings.json"
        sobj = load_json(sp)
        if rules and sobj is not None:
            new = add_allow_rules(sobj, rules)
            if new:
                save_json(sp, sobj)
                log(f"✅ 이 컴퓨터의 캘린더 도구 이름({probe['tool'].rsplit('__', 1)[0]})을 읽기 허용 목록에 추가")
                code, out = run([claude, "-p", PROBE_PROMPT], 420, env=env)
                probe = parse_probe(out)

    log("\n=== 결과 ===")
    if probe["status"] == "ok":
        log(f"✅ 구글 캘린더 연결 정상 (캘린더 {probe['detail']}개 확인). 내일 아침 보고부터 오늘 일정이 나와요.")
        result = 0
    else:
        if probe["status"] == "error":
            log(f"❌ 캘린더 도구는 있는데 읽기가 실패했어요: {probe['detail']}")
            steps.append("claude.ai 웹 → 설정 → 커넥터 → Google Calendar '연결 해제' 후 다시 '연결' → 이 파일 다시 실행")
        elif probe["status"] == "missing":
            if probe["servers"] and "mirr" in probe["servers"].lower():
                log("❌ 미르는 보이는데 구글 캘린더만 안 보여요")
                steps.append("claude 실행 → /mcp → 'claude.ai Google Calendar'가 꺼져(disabled) 있으면 Enter로 켜기")
                steps.append("claude.ai 웹 → 설정 → 커넥터에서 Google Calendar가 '연결됨'인지 확인 (데스크탑과 같은 계정인지 /status 로 확인)")
            else:
                log("❌ claude.ai 커넥터(구글 캘린더·미르)가 하나도 안 불러와져요 → 로그인 방식 문제일 가능성이 커요")
                steps.append("claude 실행 → /status 로 로그인 방식 확인 → /login → 'Claude account with subscription'(1번) 선택")
        else:
            log("❌ 시험이 끝나지 않았어요 (인터넷 또는 로그인 문제)")
            steps.append("인터넷 연결 확인 후 이 파일 다시 실행. 그래도 같으면 claude 실행 → /login")
        log("\n👉 해야 할 일")
        for i, s in enumerate(dict.fromkeys(steps), 1):
            log(f"{i}. {s}")
        if changed:
            log("(고친 설정이 있어요. 위 일을 한 뒤 이 파일을 한 번 더 실행해 주세요.)")
        result = 1
    if log.save():
        log(f"\n이 내용은 {REPORT} 에도 저장했어요. 안 풀리면 이 화면을 사진으로 자비스에게 보내 주세요.")
    return result


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
