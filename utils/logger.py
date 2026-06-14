"""
日志工具

使用 loguru 提供结构化日志，同时输出到终端和日志文件。
"""
import os
import sys
from loguru import logger

# 移除默认的 handler
logger.remove()

# 控制台输出（带颜色）
logger.add(
    sys.stdout,
    format="<green>{time:HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | <cyan>{message}</cyan>",
    level="DEBUG",
    colorize=True,
)

# 文件输出
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
os.makedirs(LOG_DIR, exist_ok=True)

logger.add(
    os.path.join(LOG_DIR, "rush_{time:YYYY-MM-DD}.log"),
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {message}",
    level="DEBUG",
    rotation="1 day",
    retention="30 days",
    encoding="utf-8",
)

__all__ = ["logger"]
