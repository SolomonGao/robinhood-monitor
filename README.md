# 📈 Robinhood 持仓监控

通过 Kimi WebBridge 实时监控 Robinhood 持仓价格，当涨跌幅超过设定阈值时自动发送 Telegram 通知。

## ✨ 功能

- 🔍 **自动抓取** - 通过浏览器自动化读取 Robinhood 持仓页面
- 📱 **Telegram 通知** - 涨跌超阈值时即时推送
- 📊 **成交量监控** - 同时监控成交量异常变化
- 🔄 **动态基准价** - 支持随时重置基准价，自动适应持仓变化
- 🪟 **优雅退出** - 关闭窗口或按 Ctrl+C 时自动发送停止通知
- 🔒 **环境变量** - 敏感信息通过 `.env` 文件管理
- 📈 **多指标支持** - 支持监控成交量、最高价、最低价、开盘价

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制示例文件并填写你的配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
# Telegram（必需）
TELEGRAM_BOT_TOKEN=你的BotToken
TELEGRAM_CHAT_ID=你的ChatID

# Kimi WebBridge（默认即可）
WEBBRIDGE_URL=http://127.0.0.1:10086/command

# 监控参数
PRICE_CHANGE_THRESHOLD=0.03       # 价格涨跌阈值（0.03 = 3%）
CHECK_INTERVAL_SECONDS=60         # 检查间隔（秒）

# 成交量监控（可选）
VOLUME_CHANGE_THRESHOLD=0.5       # 成交量变化倍数（0.5 = 50%）
EXTRA_METRICS=volume              # 额外监控的指标
```

**获取 Telegram 配置：**
- **Bot Token**: 在 Telegram 搜索 [@BotFather](https://t.me/BotFather)，创建 bot 后获取
- **Chat ID**: 搜索 [@userinfobot](https://t.me/userinfobot)，发送 `/start` 获取

### 3. 安装 Kimi WebBridge

在 PowerShell 中运行：

```powershell
irm https://cdn.kimi.com/webbridge/install.ps1 | iex
```

然后在浏览器中安装 [Kimi WebBridge 扩展](https://kimi.com/features/webbridge) 并连接。

### 4. 登录 Robinhood

在浏览器中登录 [Robinhood](https://robinhood.com/login)。

### 5. 启动监控

```bash
python -m src.monitor
```

## 📋 使用说明

### 启动监控

```bash
python -m src.monitor
```

监控会在独立窗口运行，每 60 秒检查一次持仓价格。

### 重置基准价

当你买入/卖出股票后，或想重新设定价格基准时：

```bash
python -m src.reset_baseline
```

这将：
- 重新读取当前持仓
- 更新所有股票的价格基准为当前价格
- 清空历史警报记录
- 自动向 Telegram 发送确认消息

### 关闭监控

- **按 `Ctrl+C`** - 优雅退出，自动发送停止通知
- **关闭窗口** - 同样会发送停止通知到 Telegram

## 📁 项目结构

```
robinhood-monitor/
├── .env                    # 环境变量（敏感信息，不提交到 Git）
├── .env.example            # 环境变量示例
├── .gitignore              # Git 忽略文件
├── README.md               # 项目说明
├── requirements.txt        # Python 依赖
├── data/
│   ├── baseline.json       # 价格基准（自动创建）
│   └── alerted.json        # 警报记录（自动创建）
└── src/
    ├── __init__.py
    ├── config.py           # 配置管理
    ├── telegram.py         # Telegram 通知
    ├── webbridge.py        # Kimi WebBridge API
    ├── parser.py           # Robinhood 页面解析
    ├── stock_api.py        # Yahoo Finance 数据接口
    ├── monitor.py          # 主监控程序
    └── reset_baseline.py   # 重置基准价
```

## ⚙️ 配置说明

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `TELEGRAM_BOT_TOKEN` | Telegram Bot Token | 必填 |
| `TELEGRAM_CHAT_ID` | 你的 Telegram Chat ID | 必填 |
| `WEBBRIDGE_URL` | Kimi WebBridge 地址 | `http://127.0.0.1:10086/command` |
| `WEBBRIDGE_SESSION` | WebBridge 会话名称 | `robinhood-monitor` |
| `PRICE_CHANGE_THRESHOLD` | 价格涨跌阈值（小数） | `0.03` (3%) |
| `CHECK_INTERVAL_SECONDS` | 检查间隔（秒） | `60` |
| `VOLUME_CHANGE_THRESHOLD` | 成交量变化倍数阈值（0=禁用） | `0.0` |
| `EXTRA_METRICS` | 额外指标（volume/high/low/open/all/none） | `none` |
| `ROBINHOOD_HOLDINGS_URL` | Robinhood 持仓页面 | `https://robinhood.com/account/investing` |

## 🔒 安全提示

- `.env` 文件已添加到 `.gitignore`，不会被推送到 GitHub
- 不要在代码中硬编码 Token 等敏感信息
- `data/` 目录下的 JSON 文件可以选择是否跟踪（默认跟踪，方便查看历史）

## 🛠️ 技术栈

- Python 3.8+
- [Kimi WebBridge](https://kimi.com/features/webbridge) - 浏览器自动化
- Telegram Bot API - 消息推送
- python-dotenv - 环境变量管理

## 📄 许可

MIT License
