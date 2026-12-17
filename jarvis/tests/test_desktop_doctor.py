"""데스크탑 점검·수리 로직 시험 (네트워크·claude 없이). python3 jarvis/tests/test_desktop_doctor.py"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "jarvis" / "scripts"))
import desktop_doctor as d  # noqa: E402


def test_fix_settings_turns_connectors_back_on():
    s = {"disableClaudeAiConnectors": True, "disabledMcpServers": ["claude.ai Google Calendar", "claude.ai Slack"],
         "deniedMcpServers": [{"serverName": "claude.ai Google Calendar"}], "env": {"ENABLE_CLAUDEAI_MCP_SERVERS": "false"}}
    fixed, notes = d.fix_settings(s)
    assert "disableClaudeAiConnectors" not in s and s["disabledMcpServers"] == ["claude.ai Slack"]
    assert s["deniedMcpServers"] == [] and "ENABLE_CLAUDEAI_MCP_SERVERS" not in s["env"]
    assert len(fixed) == 4 and notes == []


def test_fix_settings_reports_api_key_without_touching():
    s = {"apiKeyHelper": "x.cmd", "env": {"ANTHROPIC_API_KEY": "secret"}}
    fixed, notes = d.fix_settings(s)
    assert fixed == [] and len(notes) == 2 and s["env"]["ANTHROPIC_API_KEY"] == "secret"
    assert all("secret" not in n for n in notes)


def test_fix_claude_json_projects():
    cj = {"disabledMcpServers": ["claude.ai Google Calendar"],
          "projects": {"C:/Users/a/Desktop/jarvis": {"disabledMcpServers": ["claude.ai Google_Calendar", "x"]},
                       "C:/other": {"allowedTools": []}}}
    assert len(d.fix_claude_json(cj)) == 2
    assert cj["disabledMcpServers"] == [] and cj["projects"]["C:/Users/a/Desktop/jarvis"]["disabledMcpServers"] == ["x"]
    assert d.fix_claude_json({"projects": {}}) == []


def test_env_problems():
    probs = d.env_problems({"현재 창": {"Anthropic_Api_Key": "k", "PATH": "x"},
                            "사용자": {"ENABLE_CLAUDEAI_MCP_SERVERS": "False", "CLAUDE_CODE_OAUTH_TOKEN": ""}})
    assert ("Anthropic_Api_Key", "현재 창", "API 키") in probs
    assert any(n == "ENABLE_CLAUDEAI_MCP_SERVERS" for n, _, _ in probs)
    assert not any(n == "CLAUDE_CODE_OAUTH_TOKEN" for n, _, _ in probs)  # 빈 값은 문제 아님


def test_parse_mcp_list():
    assert d.parse_mcp_list("claude.ai mirr: https://x - ✔ Connected\nclaude.ai Google Calendar: https://y - ✔ Connected")[0] == "ok"
    assert d.parse_mcp_list("claude.ai Google Calendar: https://y - ! Needs authentication")[0] == "auth"
    assert d.parse_mcp_list("claude.ai Google Calendar - ✘ Failed to connect")[0] == "failed"
    assert d.parse_mcp_list("claude.ai Google Calendar - session token rejected")[0] == "token"
    assert d.parse_mcp_list("claude.ai mirr - ✔ Connected")[0] == "absent"


def test_parse_probe_and_allow_rules():
    p = d.parse_probe("**CALENDAR_OK 4**\nTOOL mcp__claude_ai_Google_Calendar__list_calendars\nSERVERS claude.ai mirr, claude.ai Google Calendar")
    assert p["status"] == "ok" and p["detail"] == "4" and "mirr" in p["servers"]
    assert d.parse_probe("CALENDAR_MISSING\nTOOL none\nSERVERS claude.ai mirr")["tool"] == ""
    e = d.parse_probe("CALENDAR_ERROR permission denied\nTOOL mcp__claude_ai_Google_Calendar__list_calendars")
    rules = d.allow_rules_for(e["tool"])
    assert e["status"] == "error" and rules[1] == "mcp__claude_ai_Google_Calendar__list_events" and len(rules) == 4
    s = {"permissions": {"allow": [rules[0]]}}
    assert d.add_allow_rules(s, rules) == rules[1:] and d.allow_rules_for("Read") == []


def test_auth_kind_and_mask():
    assert d.auth_kind('{"loggedIn": true, "authMethod": "claude.ai", "subscriptionType": "max"}') == "subscription"
    assert d.auth_kind('{"loggedIn": true, "authMethod": "api_key"}') == "api"
    assert d.auth_kind('{"loggedIn": false}') == "logged_out"
    assert d.auth_kind("Login method: Claude Max account") == "subscription"
    assert d.auth_kind("weird") == "unknown"
    m = d.mask("a.b@gmail.com 010-1234-5678 sk-ant-abc_123")
    assert "@" not in m and "5678" not in m and "sk-ant" not in m


def test_probe_lenient_and_permission():
    p = d.parse_probe("CALENDAR_ERROR: permission not granted for list_calendars\nTOOL: `mcp__claude_ai_Google_Calendar__list_calendars`")
    assert p["status"] == "error" and p["permission"] and p["tool"] == "mcp__claude_ai_Google_Calendar__list_calendars"
    q = d.parse_probe("warning: this workspace has not been trusted\nCALENDAR_ERROR network timeout\nI used mcp__claude_ai_GCal_2__list_calendars")
    assert q["untrusted"] and not q["permission"] and q["tool"] == "mcp__claude_ai_GCal_2__list_calendars"


def test_trust_project():
    cj = {"projects": {"C:/Users/a/Desktop/AI 클로드 자비스 폴더/힐링터치_자비스": {"hasTrustDialogAccepted": False, "x": 1}}}
    assert d.trust_project(cj, r"C:\Users\a\Desktop\AI 클로드 자비스 폴더\힐링터치_자비스")
    proj = cj["projects"]["C:/Users/a/Desktop/AI 클로드 자비스 폴더/힐링터치_자비스"]
    assert proj == {"hasTrustDialogAccepted": True, "x": 1} and len(cj["projects"]) == 1
    assert not d.trust_project(cj, r"C:\Users\a\Desktop\AI 클로드 자비스 폴더\힐링터치_자비스")  # 이미 됨
    empty = {}
    assert d.trust_project(empty, r"C:\new\folder") and empty["projects"]["C:/new/folder"]["hasTrustDialogAccepted"]


def test_startup_target():
    assert d.startup_target('@chcp 65001 >nul\r\n@call "C:\\x\\start-jarvis-windows.bat"\r\n') == "C:\\x\\start-jarvis-windows.bat"
    assert d.startup_target("") is None


def test_login_expired_detected():
    shot = ("Failed to authenticate: OAuth session expired and could not be refreshed Permission allow rule "
            "(.claude\\settings.json): Write(jarvis/reports/**) is not matched by file permission checks")
    p = d.parse_probe(shot)
    assert p["status"] == "auth_expired" and d.auth_kind(shot) == "expired"
    assert d.parse_probe("CALENDAR_OK 4")["status"] == "ok"


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("PASS", k)
