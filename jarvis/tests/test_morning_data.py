"""네트워크 없이 날씨·블로그 해석 로직만 시험한다. python3 jarvis/tests/test_morning_data.py"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "jarvis" / "scripts"))
import morning_data as m  # noqa: E402

W = {"current": {"temperature_2m": -1.4, "weather_code": 3},
     "daily": {"temperature_2m_max": [4.6], "temperature_2m_min": [-3.2],
               "precipitation_probability_max": [60], "weather_code": [61]}}
A = {"current": {"pm10": 95.0, "pm2_5": 40.0}}
RSS = """<?xml version="1.0" encoding="UTF-8"?><rss><channel>
<item><title>허리디스크, 누워만 있으면 나아질까?</title><link>https://blog.naver.com/x/1?fromRss=true</link><pubDate>Thu, 04 Dec 2026 10:00:00 +0900</pubDate></item>
<item><title>거북목 자가 체크</title><link>https://blog.naver.com/x/2</link><pubDate>Mon, 01 Dec 2026 09:00:00 +0900</pubDate></item>
</channel></rss>""".encode("utf-8")


def test_weather():
    w = m.parse_weather(W, A)
    assert w["지금기온"] == -1 and w["하늘"] == "흐림" and w["오늘하늘"] == "비"
    assert w["먼지등급"] == "나쁨"
    assert "우산" in w["한마디"] and "영하" in w["한마디"] and "미세먼지" in w["한마디"]


def test_blog():
    b = m.parse_blog(RSS)
    assert len(b) == 2 and b[0]["링크"] == "https://blog.naver.com/x/1"


def test_render_survives_errors():
    out = m.render({"기준시각": "t", "날씨": {"오류": "확인 못 함"}, "블로그최근글": {"오류": "확인 못 함"}})
    assert "확인 못 함" in out


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("PASS", k)
