"""
NTP 时间同步工具

使用 NTP 服务器获取精确的北京时间，确保抢购时机精准。
"""
import time
import ntplib
from datetime import datetime, timezone, timedelta
from utils.logger import logger

# 北京时间 UTC+8
BEIJING_TZ = timezone(timedelta(hours=8))

# 国内 NTP 服务器列表（按优先级）
NTP_SERVERS = [
    "ntp.aliyun.com",
    "ntp.tencent.com",
    "cn.ntp.org.cn",
    "ntp1.aliyun.com",
    "time.windows.com",
    "pool.ntp.org",
]


def get_ntp_offset() -> float:
    """
    获取本机时间与 NTP 服务器的偏移量（秒）。
    
    Returns:
        float: 偏移量（秒），正值表示本机时间快于 NTP，负值表示慢于 NTP
    """
    for server in NTP_SERVERS:
        try:
            client = ntplib.NTPClient()
            response = client.request(server, version=3, timeout=3)
            offset = response.offset
            logger.info(f"NTP 同步成功 [{server}] 偏移量: {offset:.4f}秒")
            return offset
        except Exception as e:
            logger.warning(f"NTP 服务器 {server} 连接失败: {e}")
            continue
    
    logger.error("所有 NTP 服务器均不可用，使用本机时间（可能不准确）")
    return 0.0


def get_accurate_beijing_time(offset: float = None) -> datetime:
    """
    获取精确的北京时间。
    
    Args:
        offset: NTP 偏移量，如果为 None 则重新获取
    
    Returns:
        datetime: 当前北京时间
    """
    if offset is None:
        offset = get_ntp_offset()
    
    # 用偏移量修正本机时间
    now = time.time() + offset
    return datetime.fromtimestamp(now, tz=BEIJING_TZ)


def wait_until_beijing_time(
    hour: int,
    minute: int,
    second: int,
    offset: float = None,
    pre_seconds: int = 0,
) -> float:
    """
    精确等待到指定的北京时间。
    
    Args:
        hour: 目标小时
        minute: 目标分钟
        second: 目标秒
        offset: NTP 偏移量
        pre_seconds: 提前秒数（正值表示提前）
    
    Returns:
        float: 实际等待的秒数
    """
    if offset is None:
        offset = get_ntp_offset()
    
    now = get_accurate_beijing_time(offset)
    
    # 构建目标时间（今天）
    target = now.replace(hour=hour, minute=minute, second=second, microsecond=0)
    
    # 如果目标时间已过，设为明天
    if target <= now:
        target += timedelta(days=1)
    
    # 应用提前量
    actual_target = target - timedelta(seconds=pre_seconds)
    
    wait_seconds = (actual_target - now).total_seconds()
    
    if wait_seconds <= 0:
        logger.info(f"目标时间已到或已过，无需等待")
        return 0.0
    
    logger.info(f"当前北京时间: {now.strftime('%H:%M:%S.%f')}")
    logger.info(f"目标时间: {target.strftime('%H:%M:%S')} (提前 {pre_seconds}s)")
    logger.info(f"需等待: {wait_seconds:.2f} 秒 ({wait_seconds/60:.1f} 分钟)")
    
    # 分段等待：先粗等，后精等
    if wait_seconds > 10:
        # 粗等待：每秒检查一次，到最后 5 秒时进入精等待
        coarse_wait = wait_seconds - 5
        logger.info(f"粗等待 {coarse_wait:.1f} 秒...")
        time.sleep(coarse_wait)
    
    # 精等待：忙等待实现毫秒级精度
    logger.info("进入精确等待模式...")
    while True:
        current = get_accurate_beijing_time(offset)
        remaining = (actual_target - current).total_seconds()
        if remaining <= 0:
            break
        if remaining > 0.1:
            time.sleep(0.01)  # 100ms 以上用 sleep
        # 100ms 以内用忙等待（CPU 密集但精确）
    
    final_time = get_accurate_beijing_time(offset)
    logger.info(f"等待完成！当前北京时间: {final_time.strftime('%H:%M:%S.%f')}")
    return wait_seconds


def get_seconds_until_target(hour: int, minute: int, second: int, offset: float = None) -> float:
    """
    获取距离目标时间的秒数。
    
    Returns:
        float: 距离目标的秒数，负值表示已过
    """
    if offset is None:
        offset = get_ntp_offset()
    
    now = get_accurate_beijing_time(offset)
    target = now.replace(hour=hour, minute=minute, second=second, microsecond=0)
    
    return (target - now).total_seconds()
