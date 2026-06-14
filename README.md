# GLM Coding 自动抢购程序

智谱 BigModel GLM Coding Plan 限量订阅自动抢购工具。

## 功能

- 🔐 微信扫码登录 + 会话持久化
- ⏱️ NTP 精确时间同步（毫秒级精度）
- 🚀 高频自动点击抢购
- 💰 自动完成余额支付
- 📸 全流程截图记录
- 📝 详细日志输出

## 快速开始

### 1. 安装依赖

```bash
cd buy_glm
pip install -r requirements.txt
playwright install chromium
```

### 2. 配置目标（.env 文件）

```bash
TARGET_TIER=pro          # lite / pro / max
TARGET_PERIOD=monthly    # monthly / quarterly / yearly
```

### 3. 首次登录（微信扫码）

```bash
python login.py
```
浏览器会自动打开，请用微信扫码完成登录。登录状态会保存到本地。

### 4. （可选）页面结构分析

```bash
python monitor.py
```
首次使用建议运行此工具，分析页面 DOM 结构和 API 端点。

### 5. 运行抢购

```bash
python rush.py
```
程序会自动等待到北京时间 10:00，然后开始高频抢购。

## 使用流程

```
第一次使用:  login.py → monitor.py → rush.py
后续使用:    rush.py（自动复用登录状态）
登录过期:    login.py → rush.py
```

## 文件说明

| 文件 | 说明 |
|------|------|
| `login.py` | 微信扫码登录，保存会话 |
| `monitor.py` | 页面分析，发现选择器和API |
| `rush.py` | 核心抢购脚本 |
| `config.py` | 配置管理 |
| `utils/time_sync.py` | NTP 时间同步 |
| `utils/logger.py` | 日志工具 |

## 注意事项

- 建议首次运行使用 `BROWSER_MODE=headed`（有头模式）确认流程
- 登录状态保存在 `auth_state/` 目录，请勿泄露
- 截图保存在 `screenshots/` 目录
- 日志保存在 `logs/` 目录
