# uiautomator2-manina

[English](README.md) | 简体中文

**[浏览器在线试玩 Manina-4B → manina.ai/llm](https://manina.ai/llm?utm_source=github&utm_medium=readme&utm_content=uiautomator2-manina)**

在 [uiautomator2](https://github.com/openatx/uiautomator2) 里用一句话描述来找并点击安卓元素：

```python
from uiautomator2_manina import Manina

m = Manina(d)
m.click("蓝色的登录按钮")
```

插件用 `d.screenshot()` 截一张图，让 [Manina](https://manina.ai/llm?ref=gh-uiautomator2) 手机操作模型找出元素位置，再用 `d.click(x, y)` 点击。

<p align="center"><img src="docs/demo.gif" width="270" alt="用描述操作设置和计算器"></p>

**先在浏览器里试模型：** [Manina Playground](https://manina.ai/llm?ref=gh-uiautomator2)，不用安装。

## 快速上手：5 行代码定位一个元素

先在 [manina.ai/llm](https://manina.ai/llm?utm_source=github&utm_medium=readme&utm_content=uiautomator2-manina) 拿一个 API key，再把截图和一句话描述的目标发给 `POST /v1/locate`：

```python
import base64, requests
img = base64.b64encode(open("screenshot.png", "rb").read()).decode()
r = requests.post("https://llm.manina.ai/v1/locate", json={"image": img, "text": "蓝色的登录按钮"},
                  headers={"Authorization": "Bearer hsk_live_..."}).json()
print(r["point"] if r["on_screen"] else "不在屏幕上")  # {'x': 1203, 'y': 330}
```

`point` 是点击位置，单位是你发送的截图的像素；`on_screen` 为 `false` 时不要点。每次成功应答 $0.0003，出错不收费，注册送 $0.10 额度。完整说明：[Locate API](https://manina.ai/zh/docs/api-locate)。

## 为什么

uiautomator2 的选择器（`text`、`resourceId`、`description`、XPath）只能找到 App 在控件树里暴露出来的东西。它的 issue 里反复碰到不在树里的目标（[#979](https://github.com/openatx/uiautomator2/issues/979) WebView、[#868](https://github.com/openatx/uiautomator2/issues/868) 小程序和 H5、[#1099](https://github.com/openatx/uiautomator2/issues/1099) 控件混淆、[#902](https://github.com/openatx/uiautomator2/issues/902) 图像匹配误报）。我们在真机上找到四类：

- **纯图标按钮**：没有文字、content-desc、resource-id，也没有 Flutter 语义标签。
- **句子里的链接**（「请阅读并同意《用户协议》和《隐私政策》」）：整句是一个 TextView，选择器只能点它的中间，可能打开错的页面。
- **WebView 里被合并的节点**：链接和它所在的标题合成一个节点。
- **画布和图表**：整张图表或整个游戏只有一个节点。

改成描述你看到的东西就行。选择器已经能用的地方继续用选择器，它更快也不花钱。

## 快速上手

1. 安装

   ```sh
   pip install uiautomator2-manina
   ```

2. 在 [manina.ai/account/api-keys](https://manina.ai/account/api-keys) 创建 API key（API key 用预充值额度，$10 起充；网页 Playground 新账户送 $0.50 免费额度），设置好

   ```sh
   export MANINA_API_KEY=...
   ```

3. 使用

   ```python
   import uiautomator2 as u2
   from uiautomator2_manina import Manina

   d = u2.connect()
   m = Manina(d)

   m.click("设置应用图标")
   m.click("关于手机", timeout=5)          # 最多等 5 秒让它出现
   if m.exists("权限弹窗里的允许按钮"):
       m.click("权限弹窗里的允许按钮")

   hit = m.locate("顶部的搜索框")          # Hit 或 None
   print(hit.center, hit.box, hit.present_prob)
   ```

## API

| 调用 | 返回 | 含义 |
| --- | --- | --- |
| `Manina(d, api_key=None, min_present=None, llm=None)` | | 包装一个 uiautomator2 设备。 |
| `m.locate(description, min_present=None)` | `Hit` 或 `None` | 看一次。 |
| `m.wait(description, timeout=10)` | `Hit` 或 `None` | 一直看，直到出现或过了 `timeout` 秒。 |
| `m.exists(description, timeout=0)` | `bool` | 是否在屏幕上（可选等待）。 |
| `m.click(description, timeout=0)` / `m.tap(...)` | `Hit` | 找到并点中心。不在屏幕上时抛 `ElementNotFoundError`。 |
| `m.last` | `Hit` | 上一次的结果，包括 `on_screen=False` 的，方便调试。 |

`Hit` 包含 `center` `(x, y)`、`box` / `bounds` `(left, top, right, bottom)`（设备像素，就是 `d.click` 用的坐标）、`on_screen`、`present_prob`、`confidence`、`id`（这次定位调用的 id）、`ms`（截图、定位和服务端耗时）和 `click()`。

截图在上传前缩成 540 像素宽的 JPEG，返回的框再换算回来，竖屏横屏都对。API 出错时抛 `LocateError`，带 HTTP 状态码和原因（401 key 无效，402 额度用完，503 繁忙；503 会重试 3 次）。

## 怎么写描述

- 写你看到的：`"蓝色的继续按钮"`、`"右上角的齿轮设置图标"`。
- 两个控件文字相同时，加一个参照物：`"底部导航栏里的首页图标"`。
- 中文英文都可以：`"Login button"`。

## 设置

| 设置 | 默认值 | 含义 |
| --- | --- | --- |
| `MANINA_API_KEY` | 未设置 | API key（也可以传 `api_key=`）。 |
| `MANINA_MIN_PRESENT` | `0.5` | 判定「在屏幕上」的阈值。点错代价高的地方调高到 0.6 到 0.7。 |
| `MANINA_LLM` | `https://llm.manina.ai` | API 地址。 |

## 真机实测

Redmi Note 11 5G（Android 13），2026-12-06。完整报告和每张截图：**[docs/test-report.zh-CN.md](docs/test-report.zh-CN.md)**。

- **16 个目标，Manina 全部点对。** 照 `d.dump_hierarchy()` 写的选择器点对 4 个，**点错 2 个**，无法定位 10 个。
- 点错的两个：句子里的《用户协议》链接打开了《隐私政策》；WebView 里和标题合并的链接被点到了中间。
- 速度：每次点击中位数 0.8 秒（截图 0.3 秒，定位往返 0.5 秒，模型 100~300 ms）。
- 帮不上忙的地方：Flutter App 里的文字和标签栏、标注良好的原生页面（系统 App 的 28 个目标里 27 个选择器能直接找到）。这些地方用选择器。

| 点击前 | 点击后 |
| --- | --- |
| <img src="docs/before.png" width="240"> | <img src="docs/after.png" width="240"> |

## 常见问题

### uiautomator2 找不到的元素，怎么点？

`d(text=...)`、`resourceId`、XPath 都够不到时，改成描述它：`Manina(d).click("右上角的关闭图标")`。插件把 `d.screenshot()` 发给视觉模型，再用 `d.click(x, y)` 点返回的位置。

### uiautomator2 能点 WebView、画布、图表里的东西吗？

用这个插件可以。我们实测点中了 WebView 里被合并的链接、ECharts 饼图的扇区、画布小游戏里的元素，这些选择器都够不到（[测试报告](https://github.com/Manina-AI/uiautomator2-manina/blob/main/docs/test-report.zh-CN.md)）。

### 对 Flutter App 有用吗？

部分有用。测过的 Flutter App 里文字和标签栏都暴露了节点，选择器能用；没加语义标签的纯图标按钮找不到，这些交给 Manina。

### 和 `d.image`、OpenCV 模板匹配有什么区别？

模板匹配要准备参考图，尺寸、主题、语言一变就失效，图片不在屏幕上时也可能报出高分。这里写一句话就行，模型还会告诉你元素在不在屏幕上。

### 多少钱？什么数据会离开手机？

每 1,000 次调用 $0.30。API key 用预充值额度（$10 起充；网页 Playground 新账户送 $0.50 免费额度）。每次调用上传一张截图，缩到 540 像素宽。可以先在浏览器里试模型：[Manina Playground](https://manina.ai/llm?ref=gh-uiautomator2)。

## 链接

- 模型、Playground 和价格：[manina.ai/llm](https://manina.ai/llm?ref=gh-uiautomator2)
- 定位 API 文档：[manina.ai/docs/api-locate](https://manina.ai/docs/api-locate)
- Appium 版：[appium-manina-plugin](https://www.npmjs.com/package/appium-manina-plugin)

MIT 许可证。
