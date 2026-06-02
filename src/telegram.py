"""Telegram 通知模块"""

import json
import subprocess
from typing import Optional

from src.config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID


def send_message(text: str, parse_mode: str = 'HTML') -> Optional[dict]:
    """发送 Telegram 消息

    Args:
        text: 消息内容
        parse_mode: 解析模式 ('HTML' 或 'Markdown')

    Returns:
        API 响应字典，失败返回 None
    """
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("[ERROR] Telegram 配置不完整，无法发送消息")
        return None

    try:
        url = f'https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage'
        payload = json.dumps({
            'chat_id': TELEGRAM_CHAT_ID,
            'text': text,
            'parse_mode': parse_mode
        })

        result = subprocess.run(
            ['curl', '-s', '-X', 'POST', url,
             '-H', 'Content-Type: application/json',
             '-d', payload],
            capture_output=True,
            text=True,
            timeout=15
        )

        if result.returncode != 0:
            print(f"[ERROR] curl 失败: {result.stderr}")
            return None

        return json.loads(result.stdout) if result.stdout else None

    except Exception as e:
        print(f"[ERROR] Telegram 发送失败: {e}")
        return None


def send_alert(symbol: str, base_price: float, current_price: float,
               change_pct: float, timestamp: str) -> Optional[dict]:
    """发送价格预警通知

    Args:
        symbol: 股票代码
        base_price: 基准价格
        current_price: 当前价格
        change_pct: 变化百分比
        timestamp: 时间戳字符串

    Returns:
        API 响应字典
    """
    direction = "涨" if change_pct > 0 else "跌"
    emoji = "🚀" if change_pct > 0 else "🔻"
    abs_pct = abs(change_pct) * 100

    message = (
        f"{emoji} <b>Robinhood 持仓预警</b> {emoji}\n\n"
        f"<b>股票:</b> {symbol}\n"
        f"<b>基准价:</b> ${base_price:,.2f}\n"
        f"<b>当前价:</b> ${current_price:,.2f}\n"
        f"<b>变化:</b> {direction} {abs_pct:.2f}%\n\n"
        f"⏰ {timestamp}"
    )

    return send_message(message)


def send_startup_notification(holdings_count: int, symbols: list) -> Optional[dict]:
    """发送监控启动通知"""
    message = (
        f"🚀 <b>Robinhood 监控已启动！</b>\n\n"
        f"基准价已记录，共 {holdings_count} 只持仓。\n"
        f"当任何股票涨跌超过 ±{(PRICE_CHANGE_THRESHOLD * 100):.0f}% 时，"
        f"你将立即收到通知。\n\n"
        f"股票列表: {', '.join(sorted(symbols))}"
    )
    return send_message(message)


def send_reset_notification(holdings_count: int) -> Optional[dict]:
    """发送基准价重置通知"""
    message = (
        f"🔄 <b>基准价已重置</b>\n\n"
        f"共 {holdings_count} 只持仓的基准价已更新为当前价格。\n"
        f"涨跌计算将从现在开始。"
    )
    return send_message(message)


def send_stop_notification() -> Optional[dict]:
    """发送监控停止通知"""
    return send_message("⏹️ <b>Robinhood 监控已停止</b>")


# 导入 PRICE_CHANGE_THRESHOLD 用于格式化
from src.config import PRICE_CHANGE_THRESHOLD
