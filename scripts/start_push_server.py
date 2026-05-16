#!/usr/bin/env python3
"""
Start Push Server - WebSocket 推送服务器启动脚本

Usage:
    python start_push_server.py [--host HOST] [--port PORT] [--auth-token TOKEN]
"""

import asyncio
import argparse
import logging
import sys
import os

# 添加项目根目录到 path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.python.push_server import PushServer

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description="启动 WebSocket 推送服务器")
    parser.add_argument(
        "--host",
        default="localhost",
        help="服务器主机地址 (默认: localhost)"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8765,
        help="服务器端口 (默认: 8765)"
    )
    parser.add_argument(
        "--auth-token",
        default=None,
        help="认证令牌 (可选)"
    )
    return parser.parse_args()


async def main():
    """主函数"""
    args = parse_args()

    logger.info(f"=" * 50)
    logger.info("医疗设备心情指数监控系统 - WebSocket 推送服务器")
    logger.info(f"=" * 50)
    logger.info(f"主机: {args.host}")
    logger.info(f"端口: {args.port}")
    logger.info(f"认证: {'启用' if args.auth_token else '禁用'}")
    logger.info(f"=" * 50)

    # 创建并启动服务器
    server = PushServer(
        host=args.host,
        port=args.port,
        auth_token=args.auth_token
    )

    try:
        await server.start()
        logger.info(f"服务器已启动: ws://{args.host}:{args.port}")
        logger.info("按 Ctrl+C 停止服务器")

        # 保持运行
        await server.run_forever()

    except KeyboardInterrupt:
        logger.info("收到停止信号")
    except Exception as e:
        logger.error(f"服务器错误: {e}")
    finally:
        await server.stop()
        logger.info("服务器已停止")


if __name__ == "__main__":
    asyncio.run(main())