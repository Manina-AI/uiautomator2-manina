# Test report: selectors vs Manina on a real phone

English | [简体中文](test-report.zh-CN.md)

Date 2026-12-06. Device: Redmi Note 11 5G, Android 13 (HyperOS 1.0), 1080 x 2400, portrait. uiautomator2 3.9, adb over LAN, calls from Asia to the Singapore API. Script: [`examples/benefit_check.py`](../examples/benefit_check.py). Personal data in the screenshots is blacked out.

## The problem

uiautomator2 finds elements through the view hierarchy. When a target is not a node of its own, there is nothing to select. Its issue tracker keeps asking about this:

| Topic | Issues | Examples |
|---|---|---|
| WebView / H5 content not visible | 15 mention WebView, 12 mini programs | [#979 Webview can't inspect](https://github.com/openatx/uiautomator2/issues/979), [#868 小程序或 h5 页面检测不到组件](https://github.com/openatx/uiautomator2/issues/868) |
| Obfuscated or unlabeled controls | | [#1099 微信控件混淆导致无法识别节点 text](https://github.com/openatx/uiautomator2/issues/1099) |
| Flutter pages | 3 | [#739 支持纯 flutter 页面吗](https://github.com/openatx/uiautomator2/issues/739) |
| Image matching as a fallback | 10 on image match, 9 on OCR | [#902 image.match returns 0.9+ similarity when the image is not on screen](https://github.com/openatx/uiautomator2/issues/902) |

(Counts are GitHub issue search hits in openatx/uiautomator2 on 2026-12-06.)

## Method

For every target: write the best selector we can from `d.dump_hierarchy()` and tap it; reset; tap the same target with `m.click("<description>")`. Both results are checked on the next screen (which page opened, which tooltip appeared), not by the tap coordinates.

## Results

16 targets. Manina tapped the right thing on **16 of 16**. A selector was usable and right on 4, **wrong on 2** (it tapped, but the wrong thing) and impossible on 10.

| # | Target | Screen type | Selector | Manina |
|---|---|---|---|---|
| 1 | Mi Wallet first launch: 《User Agreement》 link inside a sentence | native text span | **wrong**: the sentence is one TextView; the tap opened the Privacy Policy (see `wallet-selector-after.png`) | right: opened the User Agreement |
| 2 | Mi Finance first launch: the same link | native text span | impossible: checkbox and sentence are one node | right |
| 3 | Wallet movie page: "chart" link in a section header | WebView (H5) | **wrong**: link merged into the header node, the tap hit the middle | right: opened the chart |
| 4 | Wallet movie page: back arrow | WebView (H5) | impossible: no label | right |
| 5 | ECharts pie on echarts.apache.org: largest slice | WebView canvas | impossible: the page is one WebView node | right: tooltip "Search Engine" |
| 6 | ECharts pie: Email slice | WebView canvas | impossible: one WebView node | right: tooltip "Email" |
| 7 | Canvas game page: purple fruit | canvas (our test page) | impossible: one Image node | right |
| 8 | Canvas game page: green fruit | canvas (our test page) | impossible: one Image node | right |
| 9 | LocalSend: history icon | Flutter | impossible: icon-only, no semantics label | right |
| 10 | LocalSend: info icon | Flutter | impossible: icon-only, no semantics label | right |
| 11 | Mi Wallet: close x on the ID card float | Flutter | impossible: no label | right (the app asked to confirm) |
| 12 | Settings > My device: back arrow | native | impossible: no text, desc or id | right |
| 13 | LocalSend: Send tab | Flutter | right | right |
| 14 | LocalSend: Settings tab | Flutter | right | right |
| 15 | Mi Wallet: Movies icon | Flutter | right | right |
| 16 | Mi Wallet: Rewards icon | Flutter | right | right |

Speed: median 0.8 s per tap (screenshot about 0.3 s, locate round trip about 0.5 s, of which the model about 0.1 s). The first call of a run takes 2 to 3 s.

## Where it does not help

We report these so you know when not to use it:

- **Flutter is not a black box.** Both Flutter apps we tested (LocalSend, Mi Wallet) expose labelled nodes for text and tabs, and selectors work there (#13 to #16). Selectors only fail on icon-only buttons without a semantics label.
- **Well-labelled native screens.** On system apps (Settings, Calculator, Weather, Notes, Douyin), 27 of 28 targets we located were reachable by a selector, weather charts included. There Manina only adds "describe it by how it looks", at 0.8 s and a small cost per call.
- **Left out:** Taobao Lite's UC WebView exposed its button only some of the time and tapping it had no visible effect, so no conclusion.
- The canvas game (#7, #8) is a page we wrote to stand in for games; the ECharts chart (#5, #6) is a real public site.

**In short:** keep selectors where they work. Use Manina for icon-only buttons, links inside a sentence, merged WebView nodes, and canvases and charts.

## Every case

### 1. Mi Wallet first launch: 《User Agreement》 link inside a sentence

| Before (red box = Manina's answer) | After |
|---|---|
| <img src="benefit/wallet-agreement-link-before.png" width="240"> | <img src="benefit/wallet-agreement-link-after.png" width="240"> |

### 2. Mi Finance first launch: the same link

| Before (red box = Manina's answer) | After |
|---|---|
| <img src="benefit/finance-agreement-link-before.png" width="240"> | <img src="benefit/finance-agreement-link-after.png" width="240"> |

### 3. Wallet movie page: "chart" link in a section header

| Before (red box = Manina's answer) | After |
|---|---|
| <img src="benefit/movies-chart-link-before.png" width="240"> | <img src="benefit/movies-chart-link-after.png" width="240"> |

### 4. Wallet movie page: back arrow

| Before (red box = Manina's answer) | After |
|---|---|
| <img src="benefit/movies-back-arrow-before.png" width="240"> | <img src="benefit/movies-back-arrow-after.png" width="240"> |

### 5. ECharts pie on echarts.apache.org: largest slice

| Before (red box = Manina's answer) | After |
|---|---|
| <img src="benefit/echarts-search-slice-before.png" width="240"> | <img src="benefit/echarts-search-slice-after.png" width="240"> |

### 6. ECharts pie: Email slice

| Before (red box = Manina's answer) | After |
|---|---|
| <img src="benefit/echarts-email-slice-before.png" width="240"> | <img src="benefit/echarts-email-slice-after.png" width="240"> |

### 7. Canvas game page: purple fruit

| Before (red box = Manina's answer) | After |
|---|---|
| <img src="benefit/canvas-purple-fruit-before.png" width="240"> | <img src="benefit/canvas-purple-fruit-after.png" width="240"> |

### 8. Canvas game page: green fruit

| Before (red box = Manina's answer) | After |
|---|---|
| <img src="benefit/canvas-green-fruit-before.png" width="240"> | <img src="benefit/canvas-green-fruit-after.png" width="240"> |

### 9. LocalSend: history icon

| Before (red box = Manina's answer) | After |
|---|---|
| <img src="benefit/localsend-history-before.png" width="240"> | <img src="benefit/localsend-history-after.png" width="240"> |

### 10. LocalSend: info icon

| Before (red box = Manina's answer) | After |
|---|---|
| <img src="benefit/localsend-info-before.png" width="240"> | <img src="benefit/localsend-info-after.png" width="240"> |

### 11. Mi Wallet: close x on the ID card float

| Before (red box = Manina's answer) | After |
|---|---|
| <img src="benefit/wallet-card-close-before.png" width="240"> | <img src="benefit/wallet-card-close-after.png" width="240"> |

### 12. Settings > My device: back arrow

| Before (red box = Manina's answer) | After |
|---|---|
| <img src="benefit/mydevice-back-arrow-before.png" width="240"> | <img src="benefit/mydevice-back-arrow-after.png" width="240"> |

### 13. LocalSend: Send tab

| Before (red box = Manina's answer) | After |
|---|---|
| <img src="benefit/localsend-send-tab-before.png" width="240"> | <img src="benefit/localsend-send-tab-after.png" width="240"> |

### 14. LocalSend: Settings tab

| Before (red box = Manina's answer) | After |
|---|---|
| <img src="benefit/localsend-settings-tab-before.png" width="240"> | <img src="benefit/localsend-settings-tab-after.png" width="240"> |

### 15. Mi Wallet: Movies icon

| Before (red box = Manina's answer) | After |
|---|---|
| <img src="benefit/wallet-movies-before.png" width="240"> | <img src="benefit/wallet-movies-after.png" width="240"> |

### 16. Mi Wallet: Rewards icon

| Before (red box = Manina's answer) | After |
|---|---|
| <img src="benefit/wallet-welfare-before.png" width="240"> | <img src="benefit/wallet-welfare-after.png" width="240"> |

## Reproduce

```sh
pip install uiautomator2-manina
export MANINA_API_KEY=...   # manina.ai/account/api-keys
python examples/device_check.py      # speed + end-to-end taps
python examples/benefit_check.py     # selector vs description
```
