"""Find and tap Android elements in uiautomator2 by describing them in plain language.

    import uiautomator2 as u2
    from uiautomator2_manina import Manina

    d = u2.connect()
    m = Manina(d)
    m.click("blue Login button")

Each call takes a screenshot with ``d.screenshot()``, asks the Manina locate API where the element is,
and maps the answer back to device pixels for ``d.click(x, y)``.
"""
import base64
import io
import logging
import os
import time
from typing import Optional, Tuple

import requests

__version__ = "0.1.2"
__all__ = ["Manina", "Hit", "LocateError", "ElementNotFoundError", "SignedOutError"]

UA = "uiautomator2-manina/" + __version__
# The server resizes to 540 px wide anyway, and a full-size PNG is most of the round trip
# (measured 2.4 s full PNG vs 0.9 s 540 px JPEG from Asia to the Singapore API).
WIDTH = 540
JPEG_QUALITY = 85

log = logging.getLogger("uiautomator2_manina")


class SignedOutError(Exception):
    def __init__(self):
        super().__init__(
            "Manina: no API key. Set MANINA_API_KEY or pass Manina(d, api_key=...). "
            "Get one at https://manina.ai/account/api-keys (prepaid credit, top-ups from $10; "
            "an eligible account's $0.10 signup credit is spent first)"
        )


class LocateError(Exception):
    WHY = {
        401: "not signed in or the key is invalid",
        402: "out of credit: top up at https://manina.ai/account",
        400: "the request was refused",
        413: "the screenshot is too large",
        503: "Manina is busy, try again",
    }

    def __init__(self, status, detail=""):
        why = self.WHY.get(status)
        super().__init__(
            "Manina locate failed ({}{}){}".format(status, ": " + why if why else "", " " + detail if detail else "")
        )
        self.status = status


class ElementNotFoundError(Exception):
    pass


class Hit(object):
    """One locate result, in device pixels (the coordinates ``d.click`` takes)."""

    def __init__(self, description, out, scale, device=None, ms=None):
        s = lambda v: int(round(v * scale))  # noqa: E731
        p = out.get("point") or {}
        box = out.get("box")
        if not isinstance(box, (list, tuple)) or len(box) != 4:
            box = [p.get("x", 0), p.get("y", 0), p.get("x", 0) + 1, p.get("y", 0) + 1]
        self.description = description
        self.on_screen = bool(out.get("on_screen"))
        self.present_prob = out.get("present_prob")
        self.confidence = out.get("confidence")
        self.center = (s(p.get("x", 0)), s(p.get("y", 0)))  # type: Tuple[int, int]
        self.box = (s(box[0]), s(box[1]), s(box[2]), s(box[3]))  # type: Tuple[int, int, int, int]
        self.id = out.get("id")
        self.ms = ms or {}
        self._device = device

    @property
    def bounds(self):
        """Same as ``box``: (left, top, right, bottom), like uiautomator2's ``info['bounds']``."""
        return self.box

    def click(self):
        """Tap the element's center."""
        self._device.click(*self.center)

    def __repr__(self):
        return "<Hit {!r} on_screen={} center={} box={} present={}>".format(
            self.description, self.on_screen, self.center, self.box, self.present_prob
        )


class Manina(object):
    """Plain-language element finding for a uiautomator2 device.

    api_key:     defaults to ``MANINA_API_KEY``.
    min_present: threshold for "on screen", defaults to ``MANINA_MIN_PRESENT`` or 0.5.
                 Raise it (0.6 to 0.7) where a wrong tap is costly.
    llm:         API base, defaults to ``MANINA_LLM`` or https://llm.manina.ai.
    """

    def __init__(self, d, api_key=None, min_present=None, llm=None, session=None):
        # type: (object, Optional[str], Optional[float], Optional[str], Optional[requests.Session]) -> None
        self.d = d
        self.api_key = api_key or os.environ.get("MANINA_API_KEY")
        if not self.api_key:
            raise SignedOutError()
        self.min_present = float(
            min_present if min_present is not None else os.environ.get("MANINA_MIN_PRESENT", 0.5)
        )
        self.llm = (llm or os.environ.get("MANINA_LLM") or "https://llm.manina.ai").rstrip("/")
        self.http = session or requests.Session()
        self.last = None  # type: Optional[Hit]

    # -- public API -------------------------------------------------------------------------------

    def locate(self, description, min_present=None):
        # type: (str, Optional[float]) -> Optional[Hit]
        """Look once. Returns a Hit (``.center``, ``.box``, scores) or None when it is not on screen."""
        t0 = time.time()
        shot = self.d.screenshot()
        t1 = time.time()
        image, scale = shrink(shot)
        out = self._post(
            {"image": image, "text": description,
             "min_present": self.min_present if min_present is None else min_present}
        )
        t2 = time.time()
        ms = {"screenshot": int((t1 - t0) * 1000), "locate": int((t2 - t1) * 1000), "server": out.get("latency_ms")}
        hit = Hit(description, out, scale, self.d, ms)
        self.last = hit
        log.info(
            "manina %r: on_screen=%s present=%s center=%s scale=%.3f screenshot=%sms locate=%sms server=%sms bytes=%d",
            description, hit.on_screen, hit.present_prob, hit.center, scale,
            ms["screenshot"], ms["locate"], ms["server"], len(image),
        )
        return hit if hit.on_screen else None

    def wait(self, description, timeout=10.0, min_present=None):
        # type: (str, float, Optional[float]) -> Optional[Hit]
        """Look until the element shows up or ``timeout`` seconds pass. Returns the Hit or None."""
        deadline = time.time() + timeout
        while True:
            hit = self.locate(description, min_present)
            if hit or time.time() >= deadline:
                return hit
            time.sleep(0.3)

    def exists(self, description, timeout=0.0, min_present=None):
        # type: (str, float, Optional[float]) -> bool
        """True if the element is on screen (waiting up to ``timeout`` seconds)."""
        return self.wait(description, timeout, min_present) is not None

    def click(self, description, timeout=0.0, min_present=None):
        # type: (str, float, Optional[float]) -> Hit
        """Find the element (waiting up to ``timeout`` seconds) and tap its center.
        Raises ElementNotFoundError if it is not on screen."""
        hit = self.wait(description, timeout, min_present)
        if hit is None:
            last = self.last
            raise ElementNotFoundError(
                'Manina did not find "{}" on screen (present {}, confidence {}).'.format(
                    description, last and last.present_prob, last and last.confidence
                )
            )
        hit.click()
        return hit

    tap = click

    def __call__(self, description, timeout=0.0, min_present=None):
        """``m("Settings icon")`` is ``m.locate`` with an optional wait."""
        return self.wait(description, timeout, min_present)

    # -- internals ---------------------------------------------------------------------------------

    def _post(self, body):
        headers = {"Authorization": "Bearer " + self.api_key, "User-Agent": UA}
        for attempt in range(4):
            res = self.http.post(self.llm + "/v1/locate", json=body, headers=headers, timeout=30)
            if res.status_code == 503 and attempt < 3:
                time.sleep(1)
                continue
            if not res.ok:
                raise LocateError(res.status_code, res.text[:200])
            return res.json()


def shrink(img):
    """(base64 JPEG at most WIDTH wide, factor from sent pixels back to screenshot pixels)."""
    img = img.convert("RGB")
    w, h = img.size
    scale = 1.0
    if w > WIDTH:
        scale = float(w) / WIDTH
        img = img.resize((WIDTH, int(round(h / scale))), _BOX)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=JPEG_QUALITY)
    return base64.b64encode(buf.getvalue()).decode("ascii"), scale


try:  # Pillow >= 9.1
    from PIL.Image import Resampling as _R
    _BOX = _R.BOX
except ImportError:  # older Pillow, e.g. on Python 3.8
    from PIL.Image import BOX as _BOX  # type: ignore
