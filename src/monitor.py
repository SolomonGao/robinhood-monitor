"""Robinhood 持仓监控主程序"""

import json
import sys
import time
import atexit
from datetime import datetime, timedelta
from typing import Dict, Any

from src.config import (
    BASELINE_FILE, ALERTED_FILE,
    PRICE_CHANGE_THRESHOLD, CHECK_INTERVAL_SECONDS,
    VOLUME_CHANGE_THRESHOLD, EXTRA_METRICS,
    ROBINHOOD_HOLDINGS_URL,
    validate_config
)
from src.telegram import (
    send_message, send_startup_notification,
    send_stop_notification
)
from src.webbridge import navigate, get_snapshot
from src.parser import extract_prices
from src.stock_api import get_multiple_stocks_info


# ============ Windows 编码修复 ============
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')


# ============ 退出通知 ============
def on_exit():
    """程序退出时发送通知"""
    try:
        send_stop_notification()
    except Exception:
        pass


# Windows: 捕获关闭窗口事件
if sys.platform == 'win32':
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    HandlerRoutine = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.DWORD)

    def console_handler(event):
        if event in (0, 2, 6):
            on_exit()
            return True
        return False

    handler = HandlerRoutine(console_handler)
    kernel32.SetConsoleCtrlHandler(handler, True)

atexit.register(on_exit)


def log(msg: str) -> None:
    """打印日志"""
    print(msg, flush=True)


def load_json(filepath, default=None):
    """加载 JSON 文件"""
    if default is None:
        default = {}
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(filepath, data) -> None:
    """保存 JSON 文件"""
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_current_prices() -> Dict[str, float]:
    """从 Robinhood 页面获取持仓价格"""
    log("[INFO] 正在刷新 Robinhood 页面...")

    if not navigate(ROBINHOOD_HOLDINGS_URL):
        log("[ERROR] 页面导航失败")
        return {}

    time.sleep(5)

    log("[INFO] 获取页面数据...")
    snapshot = get_snapshot()
    if not snapshot or 'tree' not in snapshot:
        log("[ERROR] 无法获取页面数据")
        return {}

    prices = extract_prices(snapshot.get('tree', []))
    if not prices:
        log("[WARN] 未找到持仓数据")
        return {}

    log(f"[INFO] 成功获取 {len(prices)} 只持仓价格")
    return prices


def get_current_data(symbols: list) -> Dict[str, Dict]:
    """获取当前完整数据（价格 + 额外指标）"""
    # 1. 从 Robinhood 获取价格
    prices = get_current_prices()
    if not prices:
        return {}

    data = {}
    for symbol, price in prices.items():
        data[symbol] = {'price': price}

    # 2. 从 API 获取额外指标
    if EXTRA_METRICS:
        log(f"[INFO] 获取额外指标: {', '.join(EXTRA_METRICS)}...")
        api_data = get_multiple_stocks_info(list(prices.keys()))

        for symbol, info in api_data.items():
            if symbol in data:
                for metric in EXTRA_METRICS:
                    if metric in info and info[metric] is not None:
                        data[symbol][metric] = info[metric]

    return data


def format_value(value, metric='price'):
    """格式化数值显示"""
    if value is None:
        return 'N/A'
    if metric == 'volume':
        if value >= 1_000_000_000:
            return f"{value/1_000_000_000:.2f}B"
        elif value >= 1_000_000:
            return f"{value/1_000_000:.2f}M"
        elif value >= 1_000:
            return f"{value/1_000:.1f}K"
        return str(int(value))
    elif metric == 'price':
        return f"${value:,.2f}"
    else:
        return f"{value:,.2f}"


def check_alerts(baseline: Dict, current: Dict, alerted: Dict) -> int:
    """检查所有指标变化并发送警报"""
    alerts_sent = 0
    now = datetime.now()
    timestamp = now.strftime('%H:%M:%S')

    for symbol, base_data in baseline.items():
        if symbol not in current:
            continue

        curr_data = current[symbol]
        alerts_for_symbol = []

        # 1. 检查价格变化
        base_price = base_data.get('price', 0)
        curr_price = curr_data.get('price', 0)
        if base_price and curr_price:
            change_pct = (curr_price - base_price) / base_price
            if abs(change_pct) >= PRICE_CHANGE_THRESHOLD:
                alert_key = f"{symbol}_price_{now.strftime('%Y%m%d%H')}"
                if alert_key not in alerted:
                    direction = "涨" if change_pct > 0 else "跌"
                    alerts_for_symbol.append(
                        f"<b>价格:</b> {direction} {abs(change_pct)*100:.2f}% "
                        f"(${base_price:,.2f} → ${curr_price:,.2f})"
                    )
                    alerted[alert_key] = {'time': timestamp, 'type': 'price'}

        # 2. 检查成交量变化
        if VOLUME_CHANGE_THRESHOLD > 0 and 'volume' in base_data and 'volume' in curr_data:
            base_vol = base_data['volume']
            curr_vol = curr_data['volume']
            if base_vol and curr_vol and base_vol > 0:
                vol_change = (curr_vol - base_vol) / base_vol
                if abs(vol_change) >= VOLUME_CHANGE_THRESHOLD:
                    alert_key = f"{symbol}_volume_{now.strftime('%Y%m%d%H')}"
                    if alert_key not in alerted:
                        direction = "放大" if vol_change > 0 else "缩小"
                        alerts_for_symbol.append(
                            f"<b>成交量:</b> {direction} {abs(vol_change)*100:.1f}% "
                            f"({format_value(base_vol, 'volume')} → {format_value(curr_vol, 'volume')})"
                        )
                        alerted[alert_key] = {'time': timestamp, 'type': 'volume'}

        # 发送合并警报
        if alerts_for_symbol:
            emoji = "🚀" if any("涨" in a or "放大" in a for a in alerts_for_symbol) else "🔻"
            message = (
                f"{emoji} <b>Robinhood 持仓预警 - {symbol}</b> {emoji}\n\n"
                + "\n".join(alerts_for_symbol)
                + f"\n\n⏰ {timestamp}"
            )
            send_message(message)
            alerts_sent += 1

            for alert in alerts_for_symbol:
                log(f"[ALERT] {symbol}: {alert}")

    return alerts_sent


def normalize_baseline(data: Dict) -> Dict:
    """将旧格式 baseline 转换为新格式（向后兼容）"""
    normalized = {}
    for symbol, value in data.items():
        if isinstance(value, dict):
            normalized[symbol] = value
        else:
            # 旧格式: {"NVDA": 224.75} -> 新格式: {"NVDA": {"price": 224.75}}
            normalized[symbol] = {'price': value}
    return normalized


def print_status(baseline: Dict, current: Dict) -> None:
    """打印当前状态表格"""
    # 价格列
    log(f"\n{'股票':<8} {'基准价':>12} {'当前价':>12} {'变化%':>10} {'状态':>8}")
    log("-" * 60)
    for symbol in sorted(baseline.keys()):
        if symbol in current:
            base_price = baseline[symbol].get('price', 0)
            curr_price = current[symbol].get('price', 0)
            if base_price and curr_price:
                change = (curr_price - base_price) / base_price * 100
                status = "[!] 超阈值" if abs(change) >= PRICE_CHANGE_THRESHOLD * 100 else ""
                log(f"{symbol:<8} ${base_price:>10,.2f} ${curr_price:>10,.2f} {change:>+9.2f}% {status}")

    # 额外指标列
    if EXTRA_METRICS:
        for metric in EXTRA_METRICS:
            metric_names = {'volume': '成交量', 'high': '最高', 'low': '最低', 'open': '开盘'}
            name = metric_names.get(metric, metric)
            log(f"\n{name}对比:")
            log(f"{'股票':<8} {'基准':>15} {'当前':>15} {'变化':>10}")
            log("-" * 55)
            for symbol in sorted(baseline.keys()):
                if symbol in current:
                    base_val = baseline[symbol].get(metric)
                    curr_val = current[symbol].get(metric)
                    if base_val and curr_val:
                        change = (curr_val - base_val) / base_val * 100
                        log(f"{symbol:<8} {format_value(base_val, metric):>15} "
                            f"{format_value(curr_val, metric):>15} {change:>+9.1f}%")


def cleanup_old_alerts(alerted: Dict) -> None:
    """清理超过2小时的警报记录"""
    now = datetime.now()
    keys_to_remove = []

    for key in list(alerted.keys()):
        try:
            time_str = key.split('_')[-1] if '_' in key else ''
            if len(time_str) >= 10:
                alert_time = datetime.strptime(time_str[:10], '%Y%m%d%H')
                if now - alert_time > timedelta(hours=2):
                    keys_to_remove.append(key)
        except (IndexError, ValueError):
            pass

    for key in keys_to_remove:
        del alerted[key]


def run_monitor_cycle(alerted: Dict) -> Dict:
    """运行一次监控循环"""
    log(f"\n{'='*60}")
    log(f"[INFO] 监控检查 @ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log(f"{'='*60}")

    # 加载最新基准（向后兼容旧格式）
    raw_baseline = load_json(BASELINE_FILE)
    baseline = normalize_baseline(raw_baseline)
    if not baseline:
        log("[ERROR] 无法加载基准价格，跳过本次检查")
        return alerted

    # 获取当前数据
    current = get_current_data(list(baseline.keys()))
    if not current:
        log("[ERROR] 无法获取当前数据，跳过本次检查")
        return alerted

    # 打印状态
    print_status(baseline, current)

    # 检查并发送警报
    alerts = check_alerts(baseline, current, alerted)
    if alerts > 0:
        log(f"[INFO] 发送了 {alerts} 条预警")

    # 清理过期警报
    cleanup_old_alerts(alerted)

    return alerted


def main():
    """主函数"""
    log("=" * 60)
    log("  Robinhood 持仓监控")
    log(f"  价格阈值: ±{PRICE_CHANGE_THRESHOLD*100:.0f}% | 检查间隔: {CHECK_INTERVAL_SECONDS}秒")
    if EXTRA_METRICS:
        metrics_str = ", ".join(EXTRA_METRICS)
        log(f"  额外指标: {metrics_str}")
    if VOLUME_CHANGE_THRESHOLD > 0:
        log(f"  成交量阈值: ±{VOLUME_CHANGE_THRESHOLD*100:.0f}%")
    log("=" * 60)

    # 验证配置
    try:
        validate_config()
    except ValueError as e:
        log(f"[ERROR] {e}")
        return

    # 加载或初始化基准（向后兼容旧格式）
    raw_baseline = load_json(BASELINE_FILE)
    baseline = normalize_baseline(raw_baseline)

    if not baseline:
        log("[INFO] 首次运行，获取基准数据...")
        baseline = get_current_data([])

        if baseline:
            save_json(BASELINE_FILE, baseline)
            symbols = list(baseline.keys())
            log(f"[INFO] 已保存 {len(baseline)} 只持仓的基准数据")
            send_startup_notification(len(baseline), symbols)
        else:
            log("[ERROR] 无法获取基准数据，请确保已登录 Robinhood")
            return

    # 加载已发送的警报
    alerted = load_json(ALERTED_FILE)

    log(f"[INFO] 开始监控...按 Ctrl+C 停止\n")

    try:
        while True:
            alerted = run_monitor_cycle(alerted)
            save_json(ALERTED_FILE, alerted)

            log(f"[INFO] 等待 {CHECK_INTERVAL_SECONDS} 秒后下次检查...")
            time.sleep(CHECK_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        log("\n[INFO] 收到 Ctrl+C，监控正在停止...")


if __name__ == '__main__':
    main()
