# 🚀 BigModel GLM Coding Plan 自动抢购程序

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue)](https://www.python.org/)
[![Playwright](https://img.shields.io/badge/playwright-v1.40%2B-green)](https://playwright.dev/)

本程序是专为智谱 BigModel 平台推出的 **GLM Coding Plan 限量订阅（Lite / Pro / Max）** 打造的自动抢购脚本。支持微信扫码登录态持久化、NTP 毫秒级时间同步、高频点击绕过以及自动化余额支付结算，助力用户在每日限量放额时顺利订阅。

> [!WARNING]
> 本项目仅供学习和研究网页自动化技术（Playwright）使用，请勿用于非法或恶意竞争目的。由于使用本脚本导致的账号风控、资金损失等后果均由使用者自行承担。

---

## 📋 目录
- [⚡ 功能特性](#-功能特性)
- [🛠️ 工作原理与核心流程](#%EF%B8%8F-工作原理与核心流程)
- [📦 环境搭建与配置](#-环境搭建与配置)
- [⚙️ 配置参数详解（.env）](#%EF%B8%8F-配置参数详解env)
- [🚀 核心运行指南](#-核心运行指南)
- [📂 项目目录结构](#-项目目录结构)
- [❓ 常见问题排查（Troubleshooting）](#-常见问题排查troubleshooting)
- [⚖️ 免责声明](#%EF%B8%8F-免责声明)
- [📄 开源协议](#-开源协议)

---

## ⚡ 功能特性

- 🔐 **微信扫码登录与会话持久化**：首次运行手动扫码后，自动保存会话状态（Cookies + LocalStorage）到本地，后续抢购自动复用登录态，免去重复扫码烦恼。
- ⏱️ **NTP 毫秒级时间同步**：支持对接国内主流 NTP 时间服务器（阿里、腾讯等），自动计算本机与标准北京时间的偏差，实现超高精度的定时启动。
- 🚀 **智能高频抢购点击**：
  - **精确定位**：支持基于 DOM 和 Text 多重定位策略，自适应 Lite、Pro、Max 等级按钮。
  - **JS 注入绕过**：当按钮处于前端 `disabled` 状态（如提示“抢购人数过多”）时，通过注入 JavaScript 强行移除禁用属性并触发原生点击，突破限制。
- 💰 **自动余额支付结算**：点击订阅后自动识别 Element UI 支付弹窗，选择“余额支付”并自动完成确认及二次确认支付。
- 📸 **全流程截图存证**：从登录、等待、点击、弹窗到支付结果，全流程关键节点自动截图保存，方便事后分析。
- 📝 **结构化详细日志**：集成 `loguru`，提供色彩鲜明的控制台实时状态输出与按天归档的详细文件日志。

---

## 🛠️ 工作原理与核心流程

```mermaid
graph TD
    Start([开始]) --> CheckAuth{"是否存在登录态 (state.json)?"}
    CheckAuth -- 否 --> RunLogin["运行 login.py<br>扫码登录并保存状态"]
    RunLogin --> RunRush
    CheckAuth -- 是 --> RunRush["运行 rush.py"]
    
    RunRush --> NTP["NTP 时间同步并计算偏差"]
    NTP --> CalcTime{"是否距离抢购时间有剩余?"}
    
    CalcTime -- 是 --> Wait["双重精准等待<br>(粗略 Sleep + 精准 Busy Wait)"]
    Wait --> TargetTime["到达目标抢购时间"]
    TargetTime --> LaunchBrowser["启动 Playwright 浏览器"]
    
    CalcTime -- 否/小于预设提前量 --> LaunchBrowser
    
    LaunchBrowser --> OpenPage["打开 /glm-coding 订阅页面"]
    OpenPage --> SelectPeriod["自动切换订阅周期标签<br>(如: 连续包季)"]
    SelectPeriod --> LocateBtn["精确定位对应等级订阅按钮<br>(Lite / Pro / Max)"]
    
    LocateBtn --> RushLoop["高频抢购点击循环<br>(最大重试次数 RUSH_RETRY)"]
    RushLoop --> CheckStatus{"按钮当前状态?"}
    
    CheckStatus -- "正常 (可点击)" --> NormalClick["调用 Playwright 原生 click() 触发"]
    CheckStatus -- "禁用 (如人数过多)" --> JSForce["JS 注入强行移除 disabled 并触发点击"]
    CheckStatus -- "普通售罄/加载中" --> JSForce
    
    NormalClick --> DetectDialog{"检测支付弹窗是否显示?"}
    JSForce --> DetectDialog
    
    DetectDialog -- 否 --> RushLoop
    DetectDialog -- 是 --> PayFlow["余额支付流程"]
    
    PayFlow --> BalancePay["选择余额支付 -> 确认支付 -> 二次确认"]
    BalancePay --> ResultCheck{"是否支付成功?"}
    
    ResultCheck -- 是 --> Success["保存 success 截图<br>抢购成功并保持浏览器确认"]
    ResultCheck -- 否/异常 --> RushLoop
```

---

## 📦 环境搭建与配置

### 1. 克隆仓库与创建虚拟环境
推荐使用 Python 虚拟环境，以避免与其他依赖库冲突。

```bash
# 克隆仓库
git clone https://github.com/your-username/buy_glm.git
cd buy_glm

# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境 (macOS/Linux)
source .venv/bin/activate

# 激活虚拟环境 (Windows CMD)
# .venv\Scripts\activate.bat

# 激活虚拟环境 (Windows PowerShell)
# .venv\Scripts\Activate.ps1
```

### 2. 安装依赖包与浏览器驱动
安装运行程序所需的第三方库，并拉取 Playwright 专用的 Chromium 浏览器包。

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 安装 Playwright 浏览器驱动
playwright install chromium
```

---

## ⚙️ 配置参数详解（.env）

在项目根目录下复制并创建 `.env` 文件：

```bash
cp .env.example .env
```

打开并按需修改以下参数：

| 参数名称 | 默认值 | 可选值 | 说明 | 调优建议 |
| :--- | :--- | :--- | :--- | :--- |
| `TARGET_TIER` | `pro` | `lite` / `pro` / `max` | 抢购的目标订阅等级 | 按需填写，默认为中档的 Pro |
| `TARGET_PERIOD` | `quarterly` | `monthly` / `quarterly` / `yearly` | 订阅周期（包月/包季/包年） | 默认为连续包季 |
| `RUSH_START_OFFSET_SEC`| `5` | 正整数 | 距离北京时间 10:00 前多少秒启动浏览器 | 建议 `5` 到 `8` 秒。太早容易引起页面检测，太晚由于页面渲染耗时可能错过时机。 |
| `CLICK_INTERVAL_MS` | `80` | 正整数 | 点击重试的循环间隔时间（毫秒） | 默认 `80`。如果带宽/机器性能较强可设为 `50`。过低（如小于 20）可能导致请求被平台频控拦截。 |
| `MAX_RETRY` | `200` | 正整数 | 最大点击尝试次数 | 默认 `200` 次。在每次抢购中会持续尝试，建议不要设置太低。 |
| `BROWSER_MODE` | `headed` | `headed` / `headless` | 浏览器模式：`headed` 有头，`headless` 无头 | **首次登录/调试必须设为 `headed`**；生产部署或追求极致速度时，可考虑设为 `headless`。 |

---

## 🚀 核心运行指南

项目的推荐使用流程为：**扫码登录（首次） -> 页面监控分析（可选） -> 启动抢购（日常）**。

### 1. 首次登录（微信扫码）
运行以下命令打开带有界面的浏览器，请用微信扫码完成登录：

```bash
python login.py
```
*扫码成功后，登录状态会自动存入 `auth_state/state.json` 中，程序在验证成功后会自动关闭。*

### 2. 分析页面结构（可选）
如果您对平台的按钮定位、API 有疑问，或者官方页面发生了微调，可运行监控工具：

```bash
python monitor.py
```
*该工具会抓取订阅页面内的所有按钮 class、结构并提取 API 请求。*

### 3. 运行自动抢购
在每天 10:00 抢购开始前提前运行（通常在 09:50 左右启动程序即可）：

```bash
python rush.py
```
*程序启动后，会自动执行 NTP 时间同步，计算偏差，进入倒计时高频精细等待。等到 10:00 前数秒自动打开浏览器、切换标签页、锁定按钮。10:00 整准时开启高频点击及自动扣款支付。*

---

## 📂 项目目录结构

```
buy_glm/
├── auth_state/          # 存放微信登录态 Session (state.json，请勿泄露)
├── docs/                # 文档目录，存放需求分析等
│   └── requirements.md  # 项目需求分析文档
├── logs/                # 抢购日志归档目录（以日期命名）
├── screenshots/         # 抢购关键流程自动截图目录
├── utils/               # 核心工具类
│   ├── __init__.py
│   ├── logger.py        # 日志模块封装 (loguru)
│   └── time_sync.py     # NTP 高精度时间对齐服务
├── .env                 # 您的本地个性化抢购配置
├── .env.example         # 配置文件模板
├── .gitignore           # Git 忽略配置
├── config.py            # 全局配置解析类
├── login.py             # 登录模块脚本
├── monitor.py           # DOM选择器与接口分析脚本
├── requirements.txt     # Python 依赖列表
├── rush.py              # 抢购主执行脚本
└── README.md            # 项目说明文档
```

---

## ❓ 常见问题排查（Troubleshooting）

#### Q1: 运行 `rush.py` 提示 "登录状态已过期，请重新运行: python login.py"
* **原因**：智谱平台的会话 Token 存在有效期限制，或者您在其他地方执行了退出登录。
* **解决**：只需重新执行 `python login.py` 重新扫码即可刷新状态。

#### Q2: 提示 "NTP 服务器连接失败 / NTP Offset 获取失败"
* **原因**：本地网络可能对 UDP 123 端口进行了限制，导致无法连接 NTP 服务器。
* **解决**：程序会自动切换多个备用 NTP 服务器。如果均不通，程序将使用本机系统时间。建议检查系统代理、VPN，并确保本机时间已与标准时间自动对齐。

#### Q3: 为什么没有跳转到余额支付页面？
* **原因**：可能余额不足，或者官方支付弹窗 DOM 结构发生了变更，亦或是抢购人数太多未能成功点击。
* **解决**：可以查看 `screenshots/` 目录下的实时截图，确认停留在哪一步。若是官方 DOM 结构变化，可配合 `monitor.py` 重新锁定选择器并更新 `rush.py` 的 `handle_payment` 定位符。

#### Q4: 高频点击会封号吗？
* **原因**：过高的点击频率（如 `CLICK_INTERVAL_MS` 小于 30ms）极易触发云盾或 WAF 防护。
* **建议**：建议保持点击间隔在 `50ms - 100ms` 之间。同时建议仅在抢购前 5 分钟内启动，不要长时间挂机挂载请求。

---

## ⚖️ 免责声明

1. 本程序**仅用于学术交流与个人技术研究**，作者不以任何形式提供任何抢购结果保证，亦不承担任何法律责任。
2. 使用本程序可能违反智谱大模型服务平台的相关服务条款（如禁止自动化脚本刷接口等规定）。由此产生的**账号被封禁、拉黑、余额扣减或清空**等风险需自行承担。
3. 请在合理、合规的前提下测试或运行该程序。如果由于本脚本导致智谱服务器过载或产生其他恶劣社会影响，使用者需独自承担全部责任。

---

## 📄 开源协议

本项目基于 **[MIT License](LICENSE)** 许可开源。
