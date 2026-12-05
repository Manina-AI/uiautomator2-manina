import base64
import io

import pytest
from PIL import Image

import uiautomator2_manina as um
from uiautomator2_manina import ElementNotFoundError, LocateError, Manina, SignedOutError


class FakeDevice(object):
    def __init__(self, size=(1080, 2400)):
        self.size = size
        self.clicks = []

    def screenshot(self):
        return Image.new("RGB", self.size, (255, 255, 255))

    def click(self, x, y):
        self.clicks.append((x, y))


class FakeResponse(object):
    def __init__(self, status, body=None, text=""):
        self.status_code = status
        self.ok = 200 <= status < 300
        self._body = body
        self.text = text

    def json(self):
        return self._body


class FakeSession(object):
    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def post(self, url, json=None, headers=None, timeout=None):
        self.calls.append({"url": url, "json": json, "headers": headers})
        return self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]


FOUND = {"point": {"x": 270, "y": 600}, "box": [200, 550, 340, 650], "on_screen": True,
         "present_prob": 0.97, "confidence": 0.9, "id": "loc_1", "latency_ms": 95}
ABSENT = {"point": {"x": 10, "y": 10}, "on_screen": False, "present_prob": 0.05}


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(um.time, "sleep", lambda s: None)
    monkeypatch.delenv("MANINA_LLM", raising=False)
    monkeypatch.delenv("MANINA_MIN_PRESENT", raising=False)


def make(*responses, **kw):
    d = FakeDevice(kw.pop("size", (1080, 2400)))
    s = FakeSession(*responses)
    return Manina(d, api_key="k_test", session=s, **kw), d, s


def test_request_shape_and_downscale():
    m, d, s = make(FakeResponse(200, FOUND))
    m.locate("blue Login button")
    call = s.calls[0]
    assert call["url"] == "https://llm.manina.ai/v1/locate"
    assert call["headers"]["Authorization"] == "Bearer k_test"
    assert call["headers"]["User-Agent"].startswith("uiautomator2-manina/")
    assert call["json"]["text"] == "blue Login button"
    assert call["json"]["min_present"] == 0.5
    sent = Image.open(io.BytesIO(base64.b64decode(call["json"]["image"])))
    assert sent.format == "JPEG" and sent.size == (540, 1200)


def test_box_scaled_back_to_device_pixels():
    m, d, s = make(FakeResponse(200, FOUND))
    hit = m.locate("x")
    assert hit.center == (540, 1200)  # 1080 / 540 = 2x
    assert hit.box == (400, 1100, 680, 1300)
    assert hit.present_prob == 0.97 and hit.id == "loc_1"


def test_small_screen_not_resized():
    m, d, s = make(FakeResponse(200, FOUND), size=(480, 800))
    hit = m.locate("x")
    sent = Image.open(io.BytesIO(base64.b64decode(s.calls[0]["json"]["image"])))
    assert sent.size == (480, 800)
    assert hit.center == (270, 600)


def test_click_taps_center():
    m, d, s = make(FakeResponse(200, FOUND))
    m.click("Login")
    assert d.clicks == [(540, 1200)]
    assert m.tap == m.click or m.tap.__func__ is m.click.__func__


def test_absent_returns_none_and_click_raises():
    m, d, s = make(FakeResponse(200, ABSENT))
    assert m.locate("ghost") is None
    assert m.last.on_screen is False
    assert m.exists("ghost") is False
    with pytest.raises(ElementNotFoundError):
        m.click("ghost")
    assert d.clicks == []


def test_wait_polls_until_found():
    m, d, s = make(FakeResponse(200, ABSENT), FakeResponse(200, ABSENT), FakeResponse(200, FOUND))
    assert m.exists("late", timeout=60)
    assert len(s.calls) == 3


def test_retries_503_then_succeeds():
    m, d, s = make(FakeResponse(503, text="busy"), FakeResponse(200, FOUND))
    assert m.locate("x") is not None
    assert len(s.calls) == 2


def test_errors_explained():
    m, d, s = make(FakeResponse(402, text="no credit"))
    with pytest.raises(LocateError) as e:
        m.locate("x")
    assert e.value.status == 402 and "top up" in str(e.value)


def test_min_present_override_and_env(monkeypatch):
    monkeypatch.setenv("MANINA_MIN_PRESENT", "0.7")
    monkeypatch.setenv("MANINA_LLM", "http://localhost:9000/")
    m, d, s = make(FakeResponse(200, FOUND))
    m.locate("x")
    m.locate("x", min_present=0.2)
    assert s.calls[0]["url"] == "http://localhost:9000/v1/locate"
    assert [c["json"]["min_present"] for c in s.calls] == [0.7, 0.2]


def test_point_only_response():
    m, d, s = make(FakeResponse(200, {"point": {"x": 100, "y": 50}, "on_screen": True}))
    hit = m.locate("x")
    assert hit.center == (200, 100) and hit.box == (200, 100, 202, 102)


def test_missing_key(monkeypatch):
    monkeypatch.delenv("MANINA_API_KEY", raising=False)
    with pytest.raises(SignedOutError):
        Manina(FakeDevice())


def test_landscape_screenshot_maps_to_display_pixels():
    # d.screenshot() follows the display rotation and d.click takes display coordinates,
    # so the factor comes from the screenshot's own width in either orientation.
    m, d, s = make(FakeResponse(200, FOUND), size=(2400, 1080))
    m.click("x")
    sent = Image.open(io.BytesIO(base64.b64decode(s.calls[0]["json"]["image"])))
    assert sent.size == (540, 243)
    assert d.clicks == [(1200, 2667)]  # 270 and 600 times 2400 / 540
