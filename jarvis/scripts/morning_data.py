#!/usr/bin/env python3
"""자비스 아침 재료 모으기 — 오늘 날씨(부천 상동)·미세먼지·네이버 블로그 최근 글.

키(API key) 없이 쓰는 공개 서비스만 사용한다.
  - 날씨·미세먼지: Open-Meteo (api.open-meteo.com, air-quality-api.open-meteo.com)
  - 블로그: 네이버 블로그 RSS (rss.blog.naver.com/<아이디>.xml) — 조회수는 RSS에 없음
실패해도 멈추지 않고 "확인 못 함"으로 적는다.

사용: python3 jarvis/scripts/morning_data.py            # 사람이 읽는 요약
      python3 jarvis/scripts/morning_data.py --json     # 자비스가 읽는 JSON
"""
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

LAT, LON = 37.5035, 126.7660          # 부천 상동
BLOG_ID = "rlfem1wls"                 # blog.naver.com/rlfem1wls
KST = timezone(timedelta(hours=9))

WMO = {0: "맑음", 1: "대체로 맑음", 2: "구름 조금", 3: "흐림", 45: "안개", 48: "안개",
       51: "이슬비", 53: "이슬비", 55: "이슬비", 61: "비", 63: "비", 65: "강한 비",
       66: "어는 비", 67: "어는 비", 71: "눈", 73: "눈", 75: "많은 눈", 77: "싸락눈",
       80: "소나기", 81: "소나기", 82: "강한 소나기", 85: "눈 소나기", 86: "눈 소나기",
       95: "뇌우", 96: "뇌우·우박", 99: "뇌우·우박"}


def get(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": "jarvis-morning/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def pm_grade(pm10, pm25):
    # 환경부 기준: PM10 0-30 좋음, 31-80 보통, 81-150 나쁨, 151+ 매우나쁨 / PM2.5 0-15, 16-35, 36-75, 76+
    def g(v, cuts):
        if v is None:
            return None
        for i, c in enumerate(cuts):
            if v <= c:
                return i
        return 3
    grades = [x for x in (g(pm10, (30, 80, 150)), g(pm25, (15, 35, 75))) if x is not None]
    return ["좋음", "보통", "나쁨", "매우나쁨"][max(grades)] if grades else None


def parse_weather(w, a=None):
    d = w["daily"]
    out = {
        "지금기온": round(w["current"]["temperature_2m"]),
        "하늘": WMO.get(w["current"]["weather_code"], "알 수 없음"),
        "최고": round(d["temperature_2m_max"][0]),
        "최저": round(d["temperature_2m_min"][0]),
        "비올확률": d["precipitation_probability_max"][0],
        "오늘하늘": WMO.get(d["weather_code"][0], "알 수 없음"),
    }
    if a:
        pm10, pm25 = a["current"].get("pm10"), a["current"].get("pm2_5")
        out.update({"미세먼지": pm10, "초미세먼지": pm25, "먼지등급": pm_grade(pm10, pm25)})
    tips = []
    if (out["비올확률"] or 0) >= 50:
        tips.append("우산 챙기세요")
    if out["최저"] <= 0:
        tips.append("영하 — 아침 회원님들 관절 워밍업 시간을 넉넉히")
    if out.get("먼지등급") in ("나쁨", "매우나쁨"):
        tips.append("미세먼지 나쁨 — 야외 걷기 대신 실내 운동 안내")
    out["한마디"] = " / ".join(tips) or "운동하기 좋은 날"
    return out


def weather():
    base = ("https://api.open-meteo.com/v1/forecast?latitude={}&longitude={}"
            "&current=temperature_2m,weather_code"
            "&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code"
            "&timezone=Asia%2FSeoul&forecast_days=1").format(LAT, LON)
    w = json.loads(get(base))
    try:
        a = json.loads(get("https://air-quality-api.open-meteo.com/v1/air-quality?latitude={}&longitude={}"
                           "&current=pm10,pm2_5&timezone=Asia%2FSeoul".format(LAT, LON)))
    except Exception:
        a = None
    return parse_weather(w, a)


def parse_blog(xml_bytes, n=5):
    root = ET.fromstring(xml_bytes)
    items = []
    for it in root.iter("item"):
        items.append({"제목": (it.findtext("title") or "").strip(),
                      "날짜": (it.findtext("pubDate") or "").strip(),
                      "링크": (it.findtext("link") or "").split("?")[0]})
        if len(items) >= n:
            break
    return items


def blog():
    return parse_blog(get(f"https://rss.blog.naver.com/{BLOG_ID}.xml"))


def collect():
    data = {"기준시각": datetime.now(KST).strftime("%Y-%m-%d %H:%M (KST)")}
    for key, fn in (("날씨", weather), ("블로그최근글", blog)):
        try:
            data[key] = fn()
        except Exception as e:  # 네트워크가 없어도 브리핑은 계속
            data[key] = {"오류": f"확인 못 함 ({type(e).__name__})"}
    return data


def render(d):
    lines = [f"🕘 {d['기준시각']}"]
    w = d["날씨"]
    if "오류" in w:
        lines.append(f"🌤 날씨: {w['오류']}")
    else:
        dust = f", 미세먼지 {w['먼지등급']}" if w.get("먼지등급") else ""
        lines.append(f"🌤 부천 상동: 지금 {w['지금기온']}° {w['하늘']} / 최고 {w['최고']}° 최저 {w['최저']}° / "
                     f"비 올 확률 {w['비올확률']}%{dust} → {w['한마디']}")
    b = d["블로그최근글"]
    if isinstance(b, dict):
        lines.append(f"📝 블로그: {b['오류']}")
    else:
        lines.append("📝 네이버 블로그 최근 글 (조회수는 블로그 통계 화면에서만 확인 가능):")
        lines += [f"   - {x['제목']} ({x['날짜'][:16]})" for x in b]
    return "\n".join(lines)


if __name__ == "__main__":
    d = collect()
    print(json.dumps(d, ensure_ascii=False, indent=1) if "--json" in sys.argv else render(d))
