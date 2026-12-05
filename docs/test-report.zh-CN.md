# 测试报告：真机上的选择器对比 Manina

[English](test-report.md) | 简体中文

测试日期 2026-12-06。设备：Redmi Note 11 5G，Android 13（HyperOS 1.0），1080 x 2400，竖屏。uiautomator2 3.9，adb 走局域网，从亚洲调用新加坡的 API。脚本：[`examples/benefit_check.py`](../examples/benefit_check.py)。截图里的个人信息已打码。

## 痛点

uiautomator2 靠控件树找元素。目标不是一个单独的节点时，选择器就无从下手。它的 issue 里反复有人问：

| 主题 | issue 数 | 例子 |
|---|---|---|
| WebView / H5 里的内容看不到 | 提到 WebView 的 15 个，小程序 12 个 | [#979 Webview can't inspect](https://github.com/openatx/uiautomator2/issues/979)、[#868 小程序或 h5 页面检测不到组件](https://github.com/openatx/uiautomator2/issues/868) |
| 控件被混淆或没有标签 | | [#1099 微信控件混淆导致无法识别节点 text](https://github.com/openatx/uiautomator2/issues/1099) |
| Flutter 页面 | 3 | [#739 支持纯 flutter 页面吗](https://github.com/openatx/uiautomator2/issues/739) |
| 图像匹配兜底不可靠 | image match 10 个，OCR 9 个 | [#902 图片不在屏幕上也返回 0.9 以上相似度](https://github.com/openatx/uiautomator2/issues/902) |

（数字是 2026-12-06 在 openatx/uiautomator2 里用 GitHub issue 搜索得到的结果。）

## 方法

每个目标先照 `d.dump_hierarchy()` 写出能写的最好的选择器去点；复位；再用 `m.click("<描述>")` 点同一个目标。两种结果都在下一屏核对（打开了哪一页、弹出了哪个提示框），不是只看点击坐标。

## 结果

16 个目标，Manina **16/16 点对**。选择器能用且点对 4 个，**点错 2 个**（点了，但点错了东西），无法定位 10 个。

| # | 目标 | 界面类型 | 选择器 | Manina |
|---|---|---|---|---|
| 1 | 钱包首次启动：句子里的《用户协议》链接 | 原生文字链接 | **错**：整句是一个 TextView，点开的是《隐私政策》（见 `wallet-selector-after.png`） | 对：打开《用户协议》 |
| 2 | 天星金融首次启动：同样的链接 | 原生文字链接 | 无法定位：勾选框和整句是一个节点 | 对 |
| 3 | 钱包电影页：标题栏里的「热映榜单」链接 | WebView（H5） | **错**：链接和标题合成一个节点，点到了中间 | 对：打开榜单 |
| 4 | 钱包电影页：返回箭头 | WebView（H5） | 无法定位：没有标签 | 对 |
| 5 | echarts.apache.org 的 ECharts 饼图：最大的一块 | WebView 画布 | 无法定位：整页只有一个 WebView 节点 | 对：弹出 Search Engine |
| 6 | ECharts 饼图：Email 那块 | WebView 画布 | 无法定位：只有一个 WebView 节点 | 对：弹出 Email |
| 7 | 画布小游戏页：紫色水果 | 画布（我们自己写的测试页） | 无法定位：只有一个 Image 节点 | 对 |
| 8 | 画布小游戏页：绿色水果 | 画布（我们自己写的测试页） | 无法定位：只有一个 Image 节点 | 对 |
| 9 | LocalSend：历史图标 | Flutter | 无法定位：纯图标，没有语义标签 | 对 |
| 10 | LocalSend：信息图标 | Flutter | 无法定位：纯图标，没有语义标签 | 对 |
| 11 | 钱包：出示证件浮窗的关闭 x | Flutter | 无法定位：没有标签 | 对（App 弹出确认框） |
| 12 | 设置 > 我的设备：返回箭头 | 原生 | 无法定位：没有文字、desc、id | 对 |
| 13 | LocalSend：发送标签 | Flutter | 对 | 对 |
| 14 | LocalSend：设置标签 | Flutter | 对 | 对 |
| 15 | 钱包：电影专区 | Flutter | 对 | 对 |
| 16 | 钱包：福利中心 | Flutter | 对 | 对 |

速度：每次点击中位数 0.8 秒（截图约 0.3 秒，定位往返约 0.5 秒，其中模型约 0.1 秒）。每轮第一次调用 2 到 3 秒。

## 帮不上忙的地方

如实写出来，方便判断什么时候不该用：

- **Flutter 不是黑盒。** 测的两个 Flutter App（LocalSend、钱包）的文字和标签栏都暴露了带标签的节点，选择器照样能用（第 13 到 16 条）。只有没加语义标签的纯图标按钮才找不到。
- **标注良好的原生页面。** 系统 App（设置、计算器、天气、便签、抖音）上，定位过的 28 个目标里 27 个选择器能直接找到，天气图表也一样。这些地方 Manina 只多了「按外观描述」，代价是每次 0.8 秒和一点费用。
- **没算进来的：** 淘特的 UC WebView 有时暴露按钮、有时不暴露，点了也没有可见变化，得不出结论。
- 画布小游戏（第 7、8 条）是我们自己写来代表游戏的页面；ECharts 图表（第 5、6 条）是真实的公开网站。

**一句话：** 选择器能用的地方继续用选择器。纯图标按钮、句子里的链接、WebView 里被合并的节点、画布和图表，交给 Manina。

## 每个案例

### 1. 钱包首次启动：句子里的《用户协议》链接

| 点击前（红框 = Manina 返回的位置） | 点击后 |
|---|---|
| <img src="benefit/wallet-agreement-link-before.png" width="240"> | <img src="benefit/wallet-agreement-link-after.png" width="240"> |

### 2. 天星金融首次启动：同样的链接

| 点击前（红框 = Manina 返回的位置） | 点击后 |
|---|---|
| <img src="benefit/finance-agreement-link-before.png" width="240"> | <img src="benefit/finance-agreement-link-after.png" width="240"> |

### 3. 钱包电影页：标题栏里的「热映榜单」链接

| 点击前（红框 = Manina 返回的位置） | 点击后 |
|---|---|
| <img src="benefit/movies-chart-link-before.png" width="240"> | <img src="benefit/movies-chart-link-after.png" width="240"> |

### 4. 钱包电影页：返回箭头

| 点击前（红框 = Manina 返回的位置） | 点击后 |
|---|---|
| <img src="benefit/movies-back-arrow-before.png" width="240"> | <img src="benefit/movies-back-arrow-after.png" width="240"> |

### 5. echarts.apache.org 的 ECharts 饼图：最大的一块

| 点击前（红框 = Manina 返回的位置） | 点击后 |
|---|---|
| <img src="benefit/echarts-search-slice-before.png" width="240"> | <img src="benefit/echarts-search-slice-after.png" width="240"> |

### 6. ECharts 饼图：Email 那块

| 点击前（红框 = Manina 返回的位置） | 点击后 |
|---|---|
| <img src="benefit/echarts-email-slice-before.png" width="240"> | <img src="benefit/echarts-email-slice-after.png" width="240"> |

### 7. 画布小游戏页：紫色水果

| 点击前（红框 = Manina 返回的位置） | 点击后 |
|---|---|
| <img src="benefit/canvas-purple-fruit-before.png" width="240"> | <img src="benefit/canvas-purple-fruit-after.png" width="240"> |

### 8. 画布小游戏页：绿色水果

| 点击前（红框 = Manina 返回的位置） | 点击后 |
|---|---|
| <img src="benefit/canvas-green-fruit-before.png" width="240"> | <img src="benefit/canvas-green-fruit-after.png" width="240"> |

### 9. LocalSend：历史图标

| 点击前（红框 = Manina 返回的位置） | 点击后 |
|---|---|
| <img src="benefit/localsend-history-before.png" width="240"> | <img src="benefit/localsend-history-after.png" width="240"> |

### 10. LocalSend：信息图标

| 点击前（红框 = Manina 返回的位置） | 点击后 |
|---|---|
| <img src="benefit/localsend-info-before.png" width="240"> | <img src="benefit/localsend-info-after.png" width="240"> |

### 11. 钱包：出示证件浮窗的关闭 x

| 点击前（红框 = Manina 返回的位置） | 点击后 |
|---|---|
| <img src="benefit/wallet-card-close-before.png" width="240"> | <img src="benefit/wallet-card-close-after.png" width="240"> |

### 12. 设置 > 我的设备：返回箭头

| 点击前（红框 = Manina 返回的位置） | 点击后 |
|---|---|
| <img src="benefit/mydevice-back-arrow-before.png" width="240"> | <img src="benefit/mydevice-back-arrow-after.png" width="240"> |

### 13. LocalSend：发送标签

| 点击前（红框 = Manina 返回的位置） | 点击后 |
|---|---|
| <img src="benefit/localsend-send-tab-before.png" width="240"> | <img src="benefit/localsend-send-tab-after.png" width="240"> |

### 14. LocalSend：设置标签

| 点击前（红框 = Manina 返回的位置） | 点击后 |
|---|---|
| <img src="benefit/localsend-settings-tab-before.png" width="240"> | <img src="benefit/localsend-settings-tab-after.png" width="240"> |

### 15. 钱包：电影专区

| 点击前（红框 = Manina 返回的位置） | 点击后 |
|---|---|
| <img src="benefit/wallet-movies-before.png" width="240"> | <img src="benefit/wallet-movies-after.png" width="240"> |

### 16. 钱包：福利中心

| 点击前（红框 = Manina 返回的位置） | 点击后 |
|---|---|
| <img src="benefit/wallet-welfare-before.png" width="240"> | <img src="benefit/wallet-welfare-after.png" width="240"> |

## 复现

```sh
pip install uiautomator2-manina
export MANINA_API_KEY=...   # manina.ai/account/api-keys
python examples/device_check.py      # 测速 + 端到端点击
python examples/benefit_check.py     # 选择器对比描述
```
