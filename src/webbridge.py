"""Kimi WebBridge API 封装"""

import json
import subprocess
from typing import Optional, Any

from src.config import WEBBRIDGE_URL, WEBBRIDGE_SESSION


def send_command(action: str, args: Optional[dict] = None) -> Optional[Any]:
    """发送 WebBridge 命令

    Args:
        action: 命令类型 (navigate, snapshot, click, fill, evaluate 等)
        args: 命令参数

    Returns:
        API 响应数据，失败返回 None
    """
    if args is None:
        args = {}

    payload = json.dumps({
        'action': action,
        'args': args,
        'session': WEBBRIDGE_SESSION
    })

    try:
        result = subprocess.run(
            ['curl', '-s', '-X', 'POST', WEBBRIDGE_URL,
             '-H', 'Content-Type: application/json',
             '-d', payload],
            capture_output=True,
            text=True,
            timeout=45
        )

        if result.returncode != 0:
            print(f"[ERROR] curl 失败: {result.stderr}")
            return None

        data = json.loads(result.stdout)
        return data.get('data', data)

    except Exception as e:
        print(f"[ERROR] WebBridge 调用失败: {e}")
        return None


def navigate(url: str) -> bool:
    """导航到指定 URL"""
    result = send_command('navigate', {'url': url})
    return result is not None and result.get('success', False)


def get_snapshot() -> Optional[dict]:
    """获取页面 snapshot"""
    return send_command('snapshot', {})
