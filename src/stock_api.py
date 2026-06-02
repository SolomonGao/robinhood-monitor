"""股票数据 API 模块 - 通过 Yahoo Finance 获取额外指标"""

import json
import urllib.request
from typing import Dict, Optional


def get_stock_info(symbol: str) -> Optional[Dict]:
    """从 Yahoo Finance 获取股票详细信息

    Args:
        symbol: 股票代码

    Returns:
        包含成交量、市值、PE 等数据的字典，失败返回 None
    """
    try:
        # Yahoo Finance API endpoint
        url = f'https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range=1d'

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        req = urllib.request.Request(url, headers=headers)
        resp = urllib.request.urlopen(req, timeout=10)
        data = json.loads(resp.read().decode())

        result = data.get('chart', {}).get('result', [{}])[0]
        meta = result.get('meta', {})

        # 获取最新数据
        timestamps = result.get('timestamp', [])
        volumes = result.get('indicators', {}).get('quote', [{}])[0].get('volume', [])

        info = {
            'symbol': symbol,
            'price': meta.get('regularMarketPrice'),
            'previous_close': meta.get('previousClose'),
            'open': meta.get('regularMarketOpen'),
            'high': meta.get('regularMarketDayHigh'),
            'low': meta.get('regularMarketDayLow'),
            'volume': volumes[-1] if volumes else None,
        }

        return info

    except Exception as e:
        print(f"[WARN] 获取 {symbol} 数据失败: {e}")
        return None


def get_multiple_stocks_info(symbols: list) -> Dict[str, Dict]:
    """批量获取多只股票信息

    Args:
        symbols: 股票代码列表

    Returns:
        字典 {symbol: info_dict}
    """
    results = {}
    for symbol in symbols:
        info = get_stock_info(symbol)
        if info:
            results[symbol] = info
    return results


if __name__ == '__main__':
    # 测试
    info = get_stock_info('NVDA')
    if info:
        print(f"NVDA 数据:")
        for k, v in info.items():
            print(f"  {k}: {v}")
