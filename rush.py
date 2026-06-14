"""
GLM Coding 自动抢购脚本

核心流程：
1. 加载已保存的登录态
2. 导航到 /glm-coding 页面
3. 选择目标周期（连续包月）
4. NTP 精确等待到 10:00
5. 高频点击抢购按钮
6. 自动完成余额支付
"""
import asyncio
import os
import sys
import time

from playwright.async_api import async_playwright, Page, BrowserContext

from config import (
    AUTH_STATE_FILE,
    GLM_CODING_URL,
    SCREENSHOTS_DIR,
    TARGET_TIER,
    TARGET_PERIOD,
    TIER_CARD_INDEX,
    TIER_DISPLAY_NAMES,
    PERIOD_TAB_SELECTORS,
    RUSH_HOUR,
    RUSH_MINUTE,
    RUSH_SECOND,
    RUSH_START_OFFSET_SEC,
    CLICK_INTERVAL_MS,
    MAX_RETRY,
    HEADLESS,
    print_config,
)
from utils.time_sync import (
    get_ntp_offset,
    get_accurate_beijing_time,
    wait_until_beijing_time,
    get_seconds_until_target,
)
from utils.logger import logger


async def select_period_tab(page: Page) -> bool:
    """选择目标周期标签"""
    selector = PERIOD_TAB_SELECTORS.get(TARGET_PERIOD)
    if not selector:
        logger.error(f"未知周期: {TARGET_PERIOD}")
        return False

    try:
        tab = page.locator(selector).first
        if await tab.is_visible(timeout=5000):
            await tab.click()
            await asyncio.sleep(0.5)
            logger.info(f"✅ 已选择周期: {TARGET_PERIOD}")
            return True
        else:
            logger.warning(f"周期标签不可见: {selector}")
            return False
    except Exception as e:
        logger.error(f"选择周期失败: {e}")
        return False


async def find_target_button(page: Page):
    """
    定位目标等级的订阅按钮。
    
    基于 monitor.py 发现的精确选择器：
    - 按钮 class: button.buy-btn
    - 容器: div.package-card-btn-box
    - 顺序: Lite=0, Pro=1, Max=2
    """
    tier_index = TIER_CARD_INDEX.get(TARGET_TIER, 1)
    tier_name = TIER_DISPLAY_NAMES.get(TARGET_TIER, "Pro")

    # 策略1（精确）: 使用 monitor.py 发现的精确选择器
    try:
        buy_buttons = page.locator("button.buy-btn")
        count = await buy_buttons.count()
        if count >= tier_index + 1:
            btn = buy_buttons.nth(tier_index)
            text = (await btn.text_content() or "").strip()
            logger.info(f"✅ 精确定位成功: '{tier_name}' (第{tier_index+1}个 buy-btn) 文本='{text}'")
            return btn
        else:
            logger.warning(f"buy-btn 数量={count}, 需要>={tier_index+1}")
    except Exception as e:
        logger.debug(f"策略1失败: {e}")

    # 策略2（备用）: 通过 package-card-btn-box 内的按钮定位
    try:
        card_buttons = page.locator(".package-card-btn-box button")
        count = await card_buttons.count()
        if count >= tier_index + 1:
            btn = card_buttons.nth(tier_index)
            text = (await btn.text_content() or "").strip()
            logger.info(f"✅ 备用定位成功: '{tier_name}' 文本='{text}'")
            return btn
    except Exception as e:
        logger.debug(f"策略2失败: {e}")

    # 策略3（兜底）: 按文本搜索所有售罄/订阅按钮
    try:
        all_buttons = await page.locator("button:visible").all()
        subscribe_buttons = []
        for btn in all_buttons:
            text = (await btn.text_content() or "").strip()
            if any(kw in text for kw in ["售罄", "订阅", "购买", "开通", "补货"]):
                subscribe_buttons.append(btn)
        if len(subscribe_buttons) >= tier_index + 1:
            btn = subscribe_buttons[tier_index]
            text = await btn.text_content()
            logger.info(f"✅ 兜底定位成功: 第{tier_index+1}个按钮 文本='{text}'")
            return btn
    except Exception as e:
        logger.debug(f"策略3失败: {e}")

    logger.error("❌ 无法定位目标按钮！")
    return None


async def handle_payment(page: Page) -> bool:
    """
    处理支付流程。
    
    点击订阅按钮后，预期出现支付弹窗/确认框，选择余额支付并确认。
    """
    logger.info("💰 处理支付流程...")

    # 等待弹窗/对话框出现
    await asyncio.sleep(1)

    # 截图记录当前状态
    await page.screenshot(path=os.path.join(SCREENSHOTS_DIR, "payment_dialog.png"))

    # 策略：尝试多种可能的支付确认方式
    payment_actions = [
        # Element UI 对话框中的确认按钮
        'button:has-text("确认")',
        'button:has-text("确定")',
        'button:has-text("支付")',
        'button:has-text("确认支付")',
        'button:has-text("立即支付")',
        'button:has-text("余额支付")',
        # 通用选择器
        '.el-dialog button.el-button--primary',
        '.el-message-box button.el-button--primary',
        '[class*="modal"] button[class*="primary"]',
        '[class*="dialog"] button[class*="primary"]',
    ]

    # 先检查是否有余额支付选项需要选择
    try:
        balance_option = page.locator('text=/余额/').first
        if await balance_option.is_visible(timeout=2000):
            await balance_option.click()
            logger.info("已选择余额支付")
            await asyncio.sleep(0.5)
    except Exception:
        pass

    # 点击确认按钮
    for selector in payment_actions:
        try:
            btn = page.locator(selector).first
            if await btn.is_visible(timeout=1000):
                text = (await btn.text_content() or "").strip()
                logger.info(f"找到支付按钮: '{text}'")
                await btn.click()
                await asyncio.sleep(1)
                
                # 截图
                await page.screenshot(
                    path=os.path.join(SCREENSHOTS_DIR, "after_payment_click.png")
                )

                # 检查是否还有二次确认
                for confirm_sel in payment_actions[:5]:
                    try:
                        confirm_btn = page.locator(confirm_sel).first
                        if await confirm_btn.is_visible(timeout=1500):
                            await confirm_btn.click()
                            logger.info("已点击二次确认")
                            await asyncio.sleep(1)
                            break
                    except Exception:
                        continue

                logger.info("✅ 支付流程完成")
                await page.screenshot(
                    path=os.path.join(SCREENSHOTS_DIR, "payment_complete.png")
                )
                return True
        except Exception:
            continue

    logger.warning("⚠️ 未找到明确的支付确认按钮，请检查截图手动完成")
    await page.screenshot(path=os.path.join(SCREENSHOTS_DIR, "payment_unclear.png"))
    return False


async def js_force_click_button(page: Page, tier_index: int) -> str:
    """
    通过 JavaScript 注入强制点击按钮。
    
    绕过 Vue/Element UI 的 disabled 前端检查：
    1. 移除 disabled 属性和 class
    2. 触发原生 click 事件
    3. 返回按钮文本
    """
    result = await page.evaluate(f"""() => {{
        const buttons = document.querySelectorAll('button.buy-btn');
        if (buttons.length <= {tier_index}) return 'NO_BUTTON';
        const btn = buttons[{tier_index}];
        const text = btn.textContent.trim();
        
        // 移除所有 disabled 状态
        btn.classList.remove('is-disabled', 'disabled');
        btn.removeAttribute('disabled');
        
        // 触发点击
        btn.click();
        
        // 也触发原生事件
        btn.dispatchEvent(new MouseEvent('click', {{
            bubbles: true,
            cancelable: true,
            view: window
        }}));
        
        return text;
    }}""")
    return result


async def rush_purchase(page: Page, ntp_offset: float) -> bool:
    """
    核心抢购循环。
    
    策略：
    1. 常规检测按钮状态
    2. 如果 disabled，用 JS 注入强制移除 disabled 并点击
    3. 如果显示"抢购人数过多"，积极刷新重试
    4. 持续 5 分钟（1500次 × 50ms间隔 + 刷新时间）
    """
    tier_index = TIER_CARD_INDEX.get(TARGET_TIER, 1)
    
    # 定位目标按钮
    target_btn = await find_target_button(page)
    if not target_btn:
        return False

    btn_text = (await target_btn.text_content() or "").strip()
    logger.info(f"🎯 目标按钮已定位: '{btn_text}'")
    
    # 如果目标时间还没到，精确等待；如果已过，直接开始
    remaining = get_seconds_until_target(
        RUSH_HOUR, RUSH_MINUTE, RUSH_SECOND, ntp_offset
    )
    if remaining > 0:
        logger.info(f"🕐 等待北京时间 {RUSH_HOUR:02d}:{RUSH_MINUTE:02d}...")
        wait_until_beijing_time(
            RUSH_HOUR, RUSH_MINUTE, RUSH_SECOND,
            offset=ntp_offset,
            pre_seconds=RUSH_START_OFFSET_SEC,
        )
    else:
        logger.info(f"⚡ 目标时间已过，跳过等待，直接抢购！")

    logger.info("🚀 开始抢购！！！")

    interval = CLICK_INTERVAL_MS / 1000
    success = False
    consecutive_crowd = 0  # 连续"人数过多"计数

    for attempt in range(1, MAX_RETRY + 1):
        try:
            # 刷新策略：
            # - 普通情况每 50 次刷新
            # - "抢购人数过多"时每 10 次刷新（更积极）
            should_reload = False
            if attempt > 1:
                if consecutive_crowd > 0 and attempt % 10 == 0:
                    should_reload = True
                elif attempt % 50 == 0:
                    should_reload = True
            
            if should_reload:
                logger.info(f"🔄 刷新页面 (第{attempt}次尝试)")
                await page.reload(wait_until="domcontentloaded", timeout=10000)
                await asyncio.sleep(1.5)
                await select_period_tab(page)
                await asyncio.sleep(0.3)
                target_btn = await find_target_button(page)
                if not target_btn:
                    continue
                consecutive_crowd = 0

            # === 策略A: 检查按钮状态 ===
            btn_info = await target_btn.evaluate("""btn => ({
                disabled: btn.classList.contains('is-disabled') || btn.disabled,
                text: btn.textContent.trim()
            })""")
            
            is_disabled = btn_info["disabled"]
            btn_text = btn_info["text"]

            if not is_disabled:
                # 按钮可用！正常点击
                logger.info(f"🎉 按钮可用！文本='{btn_text}' 第{attempt}次尝试")
                await target_btn.click()
                logger.info("✅ 已点击订阅按钮！")
                consecutive_crowd = 0

                await page.screenshot(
                    path=os.path.join(SCREENSHOTS_DIR, f"clicked_{attempt}.png")
                )
                success = await handle_payment(page)
                if success:
                    break
                else:
                    logger.warning("支付流程不确定，继续尝试...")
                    
            elif "抢购人数过多" in btn_text:
                # === 策略B: 人数过多状态 — JS 强制点击 ===
                consecutive_crowd += 1
                result = await js_force_click_button(page, tier_index)
                
                if attempt % 5 == 0:
                    logger.info(f"  ⚡ JS强制点击 [{result}] 连续{consecutive_crowd}次")
                
                # 检查是否出现了支付弹窗
                await asyncio.sleep(0.3)
                try:
                    dialog = page.locator('.el-dialog:visible, .el-message-box:visible, [class*="modal"]:visible').first
                    if await dialog.is_visible(timeout=500):
                        logger.info("🎉 检测到弹窗！可能是支付页面")
                        await page.screenshot(
                            path=os.path.join(SCREENSHOTS_DIR, f"dialog_{attempt}.png")
                        )
                        success = await handle_payment(page)
                        if success:
                            break
                except Exception:
                    pass
                    
            else:
                # === 策略C: 售罄状态 — 也用 JS 强制试试 ===
                consecutive_crowd = 0
                await js_force_click_button(page, tier_index)
                
                # 检查弹窗
                await asyncio.sleep(0.2)
                try:
                    dialog = page.locator('.el-dialog:visible, .el-message-box:visible').first
                    if await dialog.is_visible(timeout=300):
                        logger.info("🎉 售罄状态也出现弹窗！")
                        await page.screenshot(
                            path=os.path.join(SCREENSHOTS_DIR, f"surprise_{attempt}.png")
                        )
                        success = await handle_payment(page)
                        if success:
                            break
                except Exception:
                    pass

            await asyncio.sleep(interval)

            if attempt % 20 == 0:
                now = get_accurate_beijing_time(ntp_offset)
                logger.info(
                    f"  尝试 {attempt}/{MAX_RETRY} | "
                    f"{now.strftime('%H:%M:%S.%f')[:12]} | "
                    f"状态: {btn_text[:20]}"
                )

        except Exception as e:
            logger.warning(f"尝试 {attempt} 异常: {e}")
            await asyncio.sleep(interval)
            continue

    if not success:
        logger.error(f"❌ {MAX_RETRY} 次尝试后未能成功抢购")
        await page.screenshot(
            path=os.path.join(SCREENSHOTS_DIR, "rush_failed_final.png")
        )

    return success


async def main():
    """主入口"""
    print_config()

    # 检查登录状态
    if not os.path.exists(AUTH_STATE_FILE):
        logger.error("❌ 未找到登录状态！请先运行: python login.py")
        sys.exit(1)

    # NTP 时间同步
    logger.info("🕐 正在进行 NTP 时间同步...")
    ntp_offset = get_ntp_offset()
    now = get_accurate_beijing_time(ntp_offset)
    logger.info(f"当前北京时间: {now.strftime('%Y-%m-%d %H:%M:%S.%f')}")

    # 检查距离目标时间
    remaining = get_seconds_until_target(RUSH_HOUR, RUSH_MINUTE, RUSH_SECOND, ntp_offset)
    if remaining < 0:
        elapsed_min = abs(remaining) / 60
        if elapsed_min <= 30:
            # 30 分钟内，直接开始抢购（可能还有名额）
            logger.info(f"⚡ 目标时间已过 {elapsed_min:.0f} 分钟，立即开始抢购！")
        else:
            # 超过 30 分钟，提示确认
            logger.warning(f"⚠️ 今天 {RUSH_HOUR:02d}:00 已过去 {elapsed_min:.0f} 分钟")
            ans = input("是否继续运行？[y/N]: ").strip().lower()
            if ans != "y":
                sys.exit(0)

    # 启动浏览器
    logger.info("🌐 启动浏览器...")

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=HEADLESS,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context = await browser.new_context(
            storage_state=AUTH_STATE_FILE,
            viewport={"width": 1280, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
        )
        page = await context.new_page()

        try:
            # 导航到订阅页面
            logger.info(f"正在打开: {GLM_CODING_URL}")
            await page.goto(GLM_CODING_URL, wait_until="domcontentloaded", timeout=60000)
            await asyncio.sleep(5)  # 等待 Vue SPA 渲染

            # 验证登录状态
            page_content = await page.content()
            if "登录" in page_content and "控制台" not in page_content:
                logger.error("❌ 登录状态已过期，请重新运行: python login.py")
                sys.exit(1)

            logger.info("✅ 登录状态有效")

            # 选择目标周期
            await select_period_tab(page)

            # 截图记录初始状态
            await page.screenshot(
                path=os.path.join(SCREENSHOTS_DIR, "rush_ready.png"),
                full_page=True,
            )
            logger.info("📸 抢购前截图已保存")

            # 开始抢购
            success = await rush_purchase(page, ntp_offset)

            if success:
                logger.info("🎉🎉🎉 抢购成功！！！")
                # 最终截图
                await page.screenshot(
                    path=os.path.join(SCREENSHOTS_DIR, "rush_success.png"),
                    full_page=True,
                )
                # 保持页面打开让用户确认
                logger.info("浏览器保持打开中，请确认订阅状态...")
                await asyncio.sleep(60)
            else:
                logger.error("💔 抢购失败，请查看截图和日志")

        except KeyboardInterrupt:
            logger.info("用户中断")
        except Exception as e:
            logger.error(f"运行出错: {e}")
            await page.screenshot(
                path=os.path.join(SCREENSHOTS_DIR, "rush_error.png")
            )
        finally:
            # 更新登录状态
            try:
                await context.storage_state(path=AUTH_STATE_FILE)
            except Exception:
                pass
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
