"""Robinhood 页面解析模块"""

import re
from typing import List, Dict


# 正则表达式：匹配 Robinhood 持仓行
# 格式: "股票名 代码 股数 当前价格 平均成本 总收益 权益"
HOLDING_PATTERN = re.compile(
    r'^(.*?)\s+'           # 股票名称
    r'([A-Z]{1,5})\s+'     # 股票代码
    r'([0-9.]+)\s+'        # 股数
    r'\$([0-9,]+\.?[0-9]*)\s+'   # 当前价格
    r'\$([0-9,]+\.?[0-9]*)\s+'   # 平均成本
    r'\$?([0-9,\-.]+)\s+'        # 总收益
    r'\$([0-9,]+\.?[0-9]*)'       # 权益
    r'$'
)


def extract_holdings(tree) -> List[Dict]:
    """从 snapshot tree 中提取持仓数据

    Args:
        tree: WebBridge snapshot 返回的树结构

    Returns:
        持仓列表，每个元素包含 symbol, name, shares, price 等字段
    """
    holdings = []

    def traverse(node):
        if isinstance(node, dict):
            name = node.get('name', '')
            if name:
                match = HOLDING_PATTERN.match(name)
                if match:
                    holdings.append({
                        'name': match.group(1).strip(),
                        'symbol': match.group(2),
                        'shares': float(match.group(3)),
                        'price': float(match.group(4).replace(',', '')),
                        'avg_cost': float(match.group(5).replace(',', '')),
                        'total_return': float(match.group(6).replace(',', '')),
                        'equity': float(match.group(7).replace(',', ''))
                    })
            # 递归遍历子节点
            for key, value in node.items():
                if key != 'name':
                    traverse(value)

        elif isinstance(node, list):
            for item in node:
                traverse(item)

    traverse(tree)
    return holdings


def extract_prices(tree) -> Dict[str, float]:
    """从 snapshot tree 中提取股票价格

    Args:
        tree: WebBridge snapshot 返回的树结构

    Returns:
        字典 {symbol: price}
    """
    holdings = extract_holdings(tree)
    return {h['symbol']: h['price'] for h in holdings}
