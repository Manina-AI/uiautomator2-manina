# uiautomator2-manina

English | [简体中文](https://github.com/Manina-AI/uiautomator2-manina/blob/main/README.zh-CN.md)

**[Try Manina-4B in browser → manina.ai/llm](https://manina.ai/llm?utm_source=github&utm_medium=readme&utm_content=uiautomator2-manina)**

Find and tap Android elements in [uiautomator2](https://github.com/openatx/uiautomator2) by describing them in plain language:

```python
from uiautomator2_manina import Manina

m = Manina(d)
m.click("blue Login button")
```

The plugin takes a screenshot with `d.screenshot()`, asks the [Manina](https://manina.ai/llm?ref=gh-uiautomator2) phone-use model where the element is, and taps it with `d.click(x, y)`.

<p align="center"><img src="https://raw.githubusercontent.com/Manina-AI/uiautomator2-manina/main/docs/demo.gif" width="270" alt="Settings and Calculator driven by description"></p>

**Try the model in your browser:** [Manina Playground](https://manina.ai/llm?ref=gh-uiautomator2), no install needed.

## Quickstart: locate an element in 5 lines

Get an API key at [manina.ai/llm](https://manina.ai/llm?utm_source=github&utm_medium=readme&utm_content=uiautomator2-manina), then send a screenshot and a plain-language target to `POST /v1/locate`:

```python
import base64, requests
img = base64.b64encode(open("screenshot.png", "rb").read()).decode()
r = requests.post("https://llm.manina.ai/v1/locate", json={"image": img, "text": "blue Login button"},
                  headers={"Authorization": "Bearer hsk_live_..."}).json()
print(r["point"] if r["on_screen"] else "not on screen")  # {'x': 1203, 'y': 330}
```

`point` is the tap point in the pixels of the screenshot you sent; don't tap when `on_screen` is `false`. $0.0003 per answered call, errors free, $0.10 signup credit. Full reference: [Locate API](https://manina.ai/docs/api-locate).

## Why

uiautomator2 selectors (`text`, `resourceId`, `description`, XPath) only reach what the app exposes in its view hierarchy. Its issue tracker keeps running into targets that are not there ([#979](https://github.com/openatx/uiautomator2/issues/979) WebView, [#868](https://github.com/openatx/uiautomator2/issues/868) mini programs and H5, [#1099](https://github.com/openatx/uiautomator2/issues/1099) obfuscated controls, [#902](https://github.com/openatx/uiautomator2/issues/902) image matching false positives). On a real phone we found four kinds:

- **Icon-only buttons** with no text, content-desc, resource-id or Flutter semantics label.
- **Links inside a sentence** ("I agree to the 《User Agreement》 and 《Privacy Policy》"): one TextView, so a selector taps its middle and can open the wrong page.
- **Merged WebView nodes**: a link and its header become one node.
- **Canvases and charts**: the whole chart or game is one node.

Describe what you see instead. Where a selector already works, keep using it: it is faster and free.

## Quick start

1. Install

   ```sh
   pip install uiautomator2-manina
   ```

2. Get an API key at [manina.ai/account/api-keys](https://manina.ai/account/api-keys) (API keys use prepaid credit, top-ups from $10; new accounts get $0.50 of free credit in the web Playground) and set it

   ```sh
   export MANINA_API_KEY=...
   ```

3. Use it

   ```python
   import uiautomator2 as u2
   from uiautomator2_manina import Manina

   d = u2.connect()
   m = Manina(d)

   m.click("Settings app icon")
   m.click("About phone", timeout=5)          # wait up to 5 s for it to appear
   if m.exists("Allow button in the permission dialog"):
       m.click("Allow button in the permission dialog")

   hit = m.locate("search field at the top")  # Hit or None
   print(hit.center, hit.box, hit.present_prob)
   ```

## API

| Call | Returns | Meaning |
| --- | --- | --- |
| `Manina(d, api_key=None, min_present=None, llm=None)` | | Wraps a uiautomator2 device. |
| `m.locate(description, min_present=None)` | `Hit` or `None` | Look once. |
| `m.wait(description, timeout=10)` | `Hit` or `None` | Look until it shows up or `timeout` seconds pass. |
| `m.exists(description, timeout=0)` | `bool` | Is it on screen (optionally waiting). |
| `m.click(description, timeout=0)` / `m.tap(...)` | `Hit` | Find and tap the center. Raises `ElementNotFoundError` if absent. |
| `m.last` | `Hit` | The last result, including `on_screen=False` ones, for debugging. |

A `Hit` has `center` `(x, y)`, `box` / `bounds` `(left, top, right, bottom)` in device pixels (the coordinates `d.click` takes), `on_screen`, `present_prob`, `confidence`, `id` (the locate call's id), `ms` (screenshot, locate and server time) and `click()`.

The screenshot is shrunk to a 540 px wide JPEG before upload and the box is scaled back, in portrait or landscape. API errors raise `LocateError` with the HTTP status and a plain reason (401 bad key, 402 out of credit, 503 busy; 503 is retried 3 times).

## Writing good descriptions

- Name what you see: `"blue Continue button"`, `"Settings gear icon top right"`.
- When two controls share a label, add a landmark: `"Home icon in the bottom navigation bar"`.
- Any language works: `"登录按钮"`.

## Settings

| Setting | Default | Meaning |
| --- | --- | --- |
| `MANINA_API_KEY` | unset | API key (or pass `api_key=`). |
| `MANINA_MIN_PRESENT` | `0.5` | Threshold for "on screen". Raise it (0.6 to 0.7) where a wrong tap is costly. |
| `MANINA_LLM` | `https://llm.manina.ai` | API base URL. |

## Measured on a real phone

Redmi Note 11 5G (Android 13), 2026-12-06. Full report with every screenshot: **[docs/test-report.md](https://github.com/Manina-AI/uiautomator2-manina/blob/main/docs/test-report.md)**.

- **16 targets, Manina right on 16.** A selector written from `d.dump_hierarchy()` was right on 4, **wrong on 2** and impossible on 10.
- The two wrong ones: a 《User Agreement》 link inside a sentence opened the Privacy Policy; a WebView link merged with its header was tapped in the middle.
- Speed: median 0.8 s per tap (screenshot 0.3 s, locate round trip 0.5 s, model 100~300 ms).
- Where it does not help: text and tabs in Flutter apps and well-labelled native screens (27 of 28 system-app targets were reachable by a selector). Use selectors there.

| Before | After |
| --- | --- |
| <img src="https://raw.githubusercontent.com/Manina-AI/uiautomator2-manina/main/docs/before.png" width="240"> | <img src="https://raw.githubusercontent.com/Manina-AI/uiautomator2-manina/main/docs/after.png" width="240"> |

## FAQ

### How do I tap an element that uiautomator2 can't find?

When `d(text=...)`, `resourceId` or XPath can't reach a target, describe it instead: `Manina(d).click("close icon top right")`. The plugin sends `d.screenshot()` to a vision model and taps the returned position with `d.click(x, y)`.

### Can uiautomator2 click inside a WebView, canvas or chart?

With this plugin, yes. In our test it tapped merged WebView links, an ECharts pie slice and canvas game pieces that a selector could not reach ([test report](https://github.com/Manina-AI/uiautomator2-manina/blob/main/docs/test-report.md)).

### Does it help with Flutter apps?

Partly. In the Flutter apps we tested, text and tabs are exposed and selectors work; icon-only buttons without a semantics label are not, and Manina taps those.

### How is it different from `d.image` / OpenCV template matching?

Template matching needs a reference image, breaks when size, theme or language change, and can report a high score for an image that is not on screen. Here you write a sentence, and the model reports whether the element is present.

### What does it cost, and what leaves the device?

$0.30 per 1,000 calls. API keys use prepaid credit (top-ups from $10; new accounts get $0.50 of free credit in the web Playground). Each call uploads one screenshot, shrunk to 540 px wide. Try the model in your browser first: [Manina Playground](https://manina.ai/llm?ref=gh-uiautomator2).

## Links

- Model, Playground and pricing: [manina.ai/llm](https://manina.ai/llm?ref=gh-uiautomator2)
- Locate API reference: [manina.ai/docs/api-locate](https://manina.ai/docs/api-locate)
- Appium version: [appium-manina-plugin](https://www.npmjs.com/package/appium-manina-plugin)

MIT License.
