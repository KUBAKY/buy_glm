"""
GLM Coding 抢购程序 - 配置管理
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Tier:
    """订阅等级"""
    LITE = "lite"
    PRO = "pro"
    MAX = "max"


class Period:
    """订阅周期"""
    MONTHLY = "monthly"       # 连续包月
    QUARTERLY = "quarterly"   # 连续包季
    YEARLY = "yearly"         # 连续包年


# ============================================================
# 目标订阅配置
# ============================================================
TARGET_TIER = os.getenv("TARGET_TIER", Tier.PRO).lower()
TARGET_PERIOD = os.getenv("TARGET_PERIOD", Period.QUARTERLY).lower()

# ============================================================
# 抢购参数
# ============================================================
RUSH_START_OFFSET_SEC = int(os.getenv("RUSH_START_OFFSET_SEC", "5"))
CLICK_INTERVAL_MS = int(os.getenv("CLICK_INTERVAL_MS", "50"))
MAX_RETRY = int(os.getenv("MAX_RETRY", "1500"))

# ============================================================
# 浏览器配置
# ============================================================
BROWSER_MODE = os.getenv("BROWSER_MODE", "headed")  # headed / headless
HEADLESS = BROWSER_MODE == "headless"

# ============================================================
# 路径配置
# ============================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AUTH_STATE_DIR = os.path.join(BASE_DIR, "auth_state")
AUTH_STATE_FILE = os.path.join(AUTH_STATE_DIR, "state.json")
LOGS_DIR = os.path.join(BASE_DIR, "logs")
SCREENSHOTS_DIR = os.path.join(BASE_DIR, "screenshots")

# 确保目录存在
for d in [AUTH_STATE_DIR, LOGS_DIR, SCREENSHOTS_DIR]:
    os.makedirs(d, exist_ok=True)

# ============================================================
# 网站 URL
# ============================================================
BASE_URL = "https://bigmodel.cn"
GLM_CODING_URL = f"{BASE_URL}/glm-coding"
LOGIN_URL = f"{BASE_URL}/login"

# ============================================================
# 页面选择器
# ============================================================

# 周期标签选择器 - 基于页面结构中的文本内容定位
PERIOD_TAB_SELECTORS = {
    Period.MONTHLY: 'text="连续包月"',
    Period.QUARTERLY: 'text="连续包季"',
    Period.YEARLY: 'text="连续包年"',
}

# 等级卡片索引（从左到右：0=Lite, 1=Pro, 2=Max）
TIER_CARD_INDEX = {
    Tier.LITE: 0,
    Tier.PRO: 1,
    Tier.MAX: 2,
}

# 等级名称映射（用于页面定位）
TIER_DISPLAY_NAMES = {
    Tier.LITE: "Lite",
    Tier.PRO: "Pro",
    Tier.MAX: "Max",
}

# ============================================================
# 抢购目标时间（北京时间）
# ============================================================
RUSH_HOUR = 10    # 10:00 AM
RUSH_MINUTE = 0
RUSH_SECOND = 0

# ============================================================
# 显示当前配置
# ============================================================
def print_config():
    """打印当前配置"""
    print("=" * 50)
    print("  GLM Coding 抢购程序 - 当前配置")
    print("=" * 50)
    print(f"  目标等级:     {TIER_DISPLAY_NAMES.get(TARGET_TIER, TARGET_TIER)}")
    print(f"  目标周期:     {TARGET_PERIOD}")
    print(f"  浏览器模式:   {BROWSER_MODE}")
    print(f"  提前启动:     {RUSH_START_OFFSET_SEC} 秒")
    print(f"  点击间隔:     {CLICK_INTERVAL_MS} ms")
    print(f"  最大重试:     {MAX_RETRY} 次")
    print(f"  目标时间:     北京时间 {RUSH_HOUR:02d}:{RUSH_MINUTE:02d}:{RUSH_SECOND:02d}")
    print("=" * 50)
