"""重置 Robinhood 监控基准价到当前价格"""

import sys

from src.config import BASELINE_FILE, ALERTED_FILE, EXTRA_METRICS
from src.telegram import send_reset_notification
from src.monitor import get_current_data, log, save_json


def main():
    """重置基准价"""
    log("=" * 60)
    log("  重置 Robinhood 监控基准价")
    log("=" * 60)

    # 获取当前完整数据
    data = get_current_data([])
    if not data:
        log("[ERROR] 无法获取当前数据，重置失败")
        return 1

    # 保存新基准
    save_json(BASELINE_FILE, data)
    save_json(ALERTED_FILE, {})

    log(f"[OK] 基准价已重置！共 {len(data)} 只持仓")
    log("")
    for symbol, metrics in sorted(data.items()):
        price = metrics.get('price', 0)
        extra = []
        for m in EXTRA_METRICS:
            if m in metrics:
                if m == 'volume':
                    v = metrics[m]
                    if v >= 1_000_000:
                        extra.append(f"vol={v/1_000_000:.1f}M")
                    else:
                        extra.append(f"vol={v:,.0f}")
                else:
                    extra.append(f"{m}={metrics[m]:.2f}")
        extra_str = f" ({', '.join(extra)})" if extra else ""
        log(f"  {symbol:<8} ${price:>10,.2f}{extra_str}")
    log("")

    send_reset_notification(len(data))
    log("[INFO] 如果监控正在运行，下次检查将自动使用新基准")
    return 0


if __name__ == '__main__':
    sys.exit(main())
