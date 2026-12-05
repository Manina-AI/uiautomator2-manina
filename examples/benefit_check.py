"""Benefit check on a real phone: Flutter, WebView, canvas and native targets, selector vs Manina.

    MANINA_API_KEY=... python examples/benefit_check.py [serial] [case-name-prefix ...]

For each case: open the screen, look at d.dump_hierarchy(), try the selector a tester would write (if any),
reset, then tap by description and verify from the next screen. Saves docs/benefit/<case>-before.png
(Manina's box in red) and -after.png. Harmless screens only: no logins, purchases, loans or messages.
Written for a Redmi Note 11 (HyperOS, zh-CN) with LocalSend, Mi Wallet, Mi Finance and Taobao Lite.
"""
import os
import re
import sys
import time

import uiautomator2 as u2
from PIL import ImageChops, ImageDraw, ImageStat

from selector_probe import reach
from uiautomator2_manina import Manina

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "benefit")
os.makedirs(OUT, exist_ok=True)
d = u2.connect(sys.argv[1] if len(sys.argv) > 1 else None)
m = Manina(d)
ONLY = sys.argv[2:]
rows = []
state = {}


# -- screens ---------------------------------------------------------------------------------------

def start(pkg, wait=5):
    d.press("home")
    d.app_start(pkg, stop=True)
    time.sleep(wait)


def localsend():
    start("org.localsend.localsend_app")


def wallet():
    start("com.mipay.wallet", 6)


def wallet_movies():
    wallet()
    d(description="电影专区").click()
    time.sleep(6)


def finance_consent():
    start("com.xiaomi.jr")  # first-launch agreement screen (shown again when not accepted)


def taobao_lite():
    start("com.taobao.litetao", 8)  # this old build shows an "update required" page in a UC WebView


def browser(url):
    def setup():
        d.press("home")
        d.app_stop("com.android.browser")
        d.shell(["am", "start", "-a", "android.intent.action.VIEW", "-p", "com.android.browser", "-d", url])
        time.sleep(12)
    return setup


def canvas_game():
    """examples/assets/canvas_game.html in the stock browser, by MediaStore URI (file:// is blocked)."""
    dst = "/sdcard/Download/u2m_canvas_game.html"
    d.push(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "canvas_game.html"), dst)
    d.shell("am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d file://" + dst)
    time.sleep(2)
    row = d.shell("content query --uri content://media/external/file --projection _id "
                  "--where \"_display_name='u2m_canvas_game.html'\"").output
    d.press("home")
    d.app_stop("com.android.browser")
    d.shell(["am", "start", "-a", "android.intent.action.VIEW", "-t", "text/html", "--grant-read-uri-permission",
             "-p", "com.android.browser", "-d", "content://media/external/file/" + re.search(r"_id=(\d+)", row).group(1)])
    time.sleep(6)


def my_device():
    start("com.android.settings", 2)
    d(text="我的设备").click()
    time.sleep(2)


# -- checks ----------------------------------------------------------------------------------------

def shows(*words):
    def verify():
        xml = d.dump_hierarchy()
        got = [w for w in words if w in xml]
        return bool(got), "shows %s" % (got or "none of %s" % (words,))
    return verify


def left(pkg):
    def verify():
        cur = d.app_current()["package"]
        return cur != pkg, "foreground %s" % cur
    return verify


def opened(activity, *words):
    def verify():
        cur = d.app_current()["activity"]
        xml = d.dump_hierarchy()
        got = [w for w in words if w in xml]
        return activity in cur and (not words or bool(got)), "%s %s" % (cur.split(".")[-1], got)
    return verify


def changed():
    """Something new was drawn near the tap (a chart tooltip): the WebView doesn't expose it, so compare pixels."""
    def verify():
        l, t, r, b = m.last.box
        area = (max(0, l - 250), max(0, t - 250), r + 250, b + 250)
        now = d.screenshot().convert("L").crop(area)
        diff = ImageStat.Stat(ImageChops.difference(state["before"].convert("L").crop(area), now)).mean[0]
        return diff > 3, "pixels changed near tap (mean diff %.1f)" % diff
    return verify


def ringed():
    """The canvas draws a white ring around the picked fruit."""
    def verify():
        l, t, r, b = m.last.box
        pad = (r - l) // 4
        img = d.screenshot().convert("L").crop((l - pad, t - pad, r + pad, b + pad))
        white = sum(img.histogram()[231:])
        return white > 200, "%d white ring px" % white
    return verify


# -- cases: (name, kind, setup, description, selector or None, verify) --------------------------------
# selector: what a tester would write from the dump; None when the dump has nothing usable for the target.

CASES = [
    # Flutter: LocalSend 1.19 (open source, libflutter.so verified)
    ("localsend-history", "Flutter", localsend, "history clock icon at the top right", None, shows("历史")),
    ("localsend-info", "Flutter", localsend, "info (i) icon at the top right", None, shows("设备名称", "端口")),
    ("localsend-send-tab", "Flutter", localsend, "发送 tab in the bottom bar",
     lambda: d(descriptionStartsWith="发送"), shows("选择", "文件")),
    ("localsend-settings-tab", "Flutter", localsend, "设置 gear tab in the bottom bar",
     lambda: d(descriptionStartsWith="设置"), shows("主题", "常规")),
    # Flutter: Mi Wallet home (flutter_container)
    ("wallet-card-close", "Flutter", wallet, "small close x under the 出示证件 floating card", None, shows("是否要关闭")),
    ("wallet-movies", "Flutter", wallet, "电影专区 icon", lambda: d(description="电影专区"), shows("正在热映", "推荐")),
    ("wallet-welfare", "Flutter", wallet, "福利中心 icon", lambda: d(descriptionContains="福利中心"), shows("福利", "任务", "签到")),
    # WebView: Mi Wallet movie page (H5)
    ("movies-chart-link", "WebView", wallet_movies, "热映榜单 link at the right of the 正在热映 header",
     lambda: d(textContains="热映榜单"), shows("票房")),
    ("movies-back-arrow", "WebView", wallet_movies, "back arrow to the left of 推荐", None, shows("电影专区")),
    # WebView: Taobao Lite's UC WebView exposes no nodes at all
    ("taobaolite-ok-button", "WebView", taobao_lite, "orange 我知道了 button", lambda: d(text="我知道了"),
     left("com.taobao.litetao")),
    # WebView: a real chart page (ECharts pie, canvas) in the stock browser
    ("echarts-search-slice", "WebView canvas", browser("https://echarts.apache.org/examples/zh/editor.html?c=pie-simple"),
     "the largest pie slice", None, changed()),
    ("echarts-email-slice", "WebView canvas", browser("https://echarts.apache.org/examples/zh/editor.html?c=pie-simple"),
     "the Email pie slice", None, changed()),
    # canvas game page (synthetic, stands in for games / Unity / Cocos)
    ("canvas-purple-fruit", "canvas", canvas_game, "the purple circle", None, ringed()),
    ("canvas-green-fruit", "canvas", lambda: None, "the green circle in the bottom row", None, ringed()),
    # native
    # (Mi Wallet's first-launch agreement had the same link case; measured before the agreement was accepted.)
    ("finance-agreement-link", "native span", finance_consent, "the 《用户协议》 link in the agreement line",
     None, opened("BrowserActivity", "服务协议")),
    ("mydevice-back-arrow", "native", my_device, "back arrow at the top left", None, shows("WLAN")),
]


def run(name, kind, setup, description, selector, verify):
    sel = "none"
    if selector is not None:
        setup()
        obj = selector()
        if obj.exists:
            obj.click()
            time.sleep(2.5)
            ok, detail = verify()
            sel = ("right" if ok else "WRONG") + " (" + detail + ")"
        else:
            sel = "not found"
    setup()
    xml = d.dump_hierarchy()
    shot = d.screenshot().convert("RGB")
    state["before"] = shot.copy()
    hit = m.locate(description)
    if hit is None:
        shot.save("/tmp/u2m-miss-%s.png" % name)
        rows.append((name, kind, sel, "MISS (not found, present %s)" % m.last.present_prob, m.last.ms, ""))
        return
    reachable, why = reach(d, hit, xml)
    ImageDraw.Draw(shot).rectangle(hit.box, outline=(255, 0, 0), width=8)
    shot.resize((540, 1200)).save(os.path.join(OUT, name + "-before.png"))
    hit.click()
    time.sleep(2.5)
    d.screenshot().convert("RGB").resize((540, 1200)).save(os.path.join(OUT, name + "-after.png"))
    ok, detail = verify()
    rows.append((name, kind, sel, ("right" if ok else "WRONG") + " (" + detail + ")", hit.ms, why))


for case in CASES:
    if ONLY and not any(case[0].startswith(p) for p in ONLY):
        continue
    try:
        run(*case)
    except Exception as e:  # keep going, report it
        rows.append((case[0], case[1], "?", "ERROR %r" % e, {}, ""))
d.press("home")

for name, kind, sel, man, ms, why in rows:
    total = (ms.get("screenshot") or 0) + (ms.get("locate") or 0)
    print("%-24s %-15s selector=%-40s manina=%s %dms | %s" % (name, kind, sel[:40], man, total, why))
