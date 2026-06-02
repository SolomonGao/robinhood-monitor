"""配置管理 - 从环境变量加载配置"""

import os
from pathlib import Path
from dotenv import load_dotenv

# 加载 .env 文件
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

# 项目根目录
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / 'data'

# 数据文件路径
BASELINE_FILE = DATA_DIR / 'baseline.json'
ALERTED_FILE = DATA_DIR / 'alerted.json'

# 确保数据目录存在
DATA_DIR.mkdir(exist_ok=True)

# Telegram 配置
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', '')

# Kimi WebBridge 配置
WEBBRIDGE_URL = os.getenv('WEBBRIDGE_URL', 'http://127.0.0.1:10086/command')
WEBBRIDGE_SESSION = os.getenv('WEBBRIDGE_SESSION', 'robinhood-monitor')

# 监控配置
PRICE_CHANGE_THRESHOLD = float(os.getenv('PRICE_CHANGE_THRESHOLD', '0.03'))
CHECK_INTERVAL_SECONDS = int(os.getenv('CHECK_INTERVAL_SECONDS', '60'))
VOLUME_CHANGE_THRESHOLD = float(os.getenv('VOLUME_CHANGE_THRESHOLD', '0.0'))

# 额外监控指标
extra_metrics_env = os.getenv('EXTRA_METRICS', 'none').lower()
if extra_metrics_env == 'all':
    EXTRA_METRICS = ['volume', 'high', 'low', 'open']
elif extra_metrics_env == 'none':
    EXTRA_METRICS = []
else:
    EXTRA_METRICS = [m.strip() for m in extra_metrics_env.split(',')]

# Robinhood URL
ROBINHOOD_HOLDINGS_URL = os.getenv(
    'ROBINHOOD_HOLDINGS_URL',
    'https://robinhood.com/account/investing'
)


def validate_config():
    """验证必要配置是否已设置"""
    errors = []
    if not TELEGRAM_BOT_TOKEN:
        errors.append("TELEGRAM_BOT_TOKEN 未设置")
    if not TELEGRAM_CHAT_ID:
        errors.append("TELEGRAM_CHAT_ID 未设置")
    if not WEBBRIDGE_URL:
        errors.append("WEBBRIDGE_URL 未设置")

    if errors:
        raise ValueError("配置错误:\n" + "\n".join(f"  - {e}" for e in errors))
