"""Real-device check: locate latency and a few end-to-end taps. Harmless, read-only apps only.

    MANINA_API_KEY=... python examples/device_check.py [serial]

Saves docs/before.png, docs/after.png and docs/demo.gif.
"""
import os
import statistics
import sys
import time

import uiautomator2 as u2
from PIL import ImageDraw

from uiautomator2_manina import Manina

DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs")
d = u2.connect(sys.argv[1] if len(sys.argv) > 1 else None)
m = Manina(d)
frames = []
results = []


def frame(hit=None):
    img = d.screenshot().convert("RGB")
    if hit:
        ImageDraw.Draw(img).rectangle(hit.box, outline=(255, 0, 0), width=8)
    frames.append(img.resize((360, 800)))
    return img


def tap(desc):
    hit = m.wait(desc, timeout=5)
    if hit is None:
        raise AssertionError("not found: " + desc)
    frame(hit)
    hit.click()
    time.sleep(0.8)
    return hit


def case(name, fn):
    t = time.time()
    try:
        detail = fn()
        results.append((name, "PASS", int((time.time() - t) * 1000), detail))
    except Exception as e:  # report and go on
        results.append((name, "FAIL", int((time.time() - t) * 1000), repr(e)))


def settings_from_home():
    d.press("home")
    time.sleep(1)
    tap("Settings app icon (设置)")
    assert d.app_current()["package"] == "com.android.settings", d.app_current()
    return "foreground com.android.settings"


def about_phone():
    tap("About phone / My device row (我的设备)")
    xml = d.dump_hierarchy()
    assert "Redmi" in xml or "MIUI" in xml, "about page not shown"
    return "about page shows the device model"


def back_arrow():
    tap("back arrow at the top left")
    assert d.app_current()["package"] == "com.android.settings"
    return "back in Settings"


def calculator():
    d.app_start("com.miui.calculator", stop=False)
    time.sleep(1.5)
    tap("AC button")
    before = frame()
    for key in ["7 key", "plus key", "8 key", "equals key"]:
        tap(key)
    after = frame()
    before.save(os.path.join(DOCS, "before.png"))
    after.save(os.path.join(DOCS, "after.png"))
    shown = [e.text for e in d.xpath('//*[@resource-id="com.miui.calculator:id/expression"]').all()]
    shown += [e.text for e in d.xpath('//*[contains(@resource-id,"result")]').all()]
    assert any("15" in (s or "") for s in shown), shown
    return "display: " + " | ".join(s for s in shown if s)


def absent():
    assert m.exists("purple elephant icon") is False
    return "present=%s" % m.last.present_prob


def latency():
    rows = []
    for _ in range(10):
        m.locate("equals key")
        rows.append(m.last.ms)
    med = lambda k: statistics.median(r[k] for r in rows if r[k] is not None)  # noqa: E731
    return "median screenshot=%dms locate=%dms server=%dms total=%dms (n=10)" % (
        med("screenshot"), med("locate"), med("server"),
        statistics.median(r["screenshot"] + r["locate"] for r in rows))


case("Home -> Settings icon", settings_from_home)
case("Settings -> About phone", about_phone)
case("Back arrow", back_arrow)
case("Calculator 7+8=", calculator)
case("Absent element", absent)
case("Locate latency", latency)
d.press("home")

frames[0].save(os.path.join(DOCS, "demo.gif"), save_all=True, append_images=frames[1:], duration=900, loop=0)
for r in results:
    print("%-26s %s %6dms  %s" % r)
