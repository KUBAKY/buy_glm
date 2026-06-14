"""
登录模块 - 微信扫码登录

流程：
1. 打开浏览器，导航到智谱登录页面
2. 等待用户手动扫码登录
3. 检测登录成功后保存浏览器状态（cookies + localStorage）
4. 后续运行直接加载已保存的状态，无需重复登录
"""
import asyncio
import os
import sys

from playwright.async_api import async_playwright

from config import (
    AUTH_STATE_FILE,
    AUTH_STATE_DIR,
    BASE_URL,
    GLM_CODING_URL,
    LOGIN_URL,
    SCREENSHOTS_DIR,
)
from utils.logger import logger


async def is_logged_in(page) -> bool:
    """
    检测当前页面是否已登录。
    通过检查页面右上角是否存在用户头像/账户元素来判断。
    """
    try:
        # 等待页面加载完成
        await page.wait_for_load_state("domcontentloaded", timeout=10000)
        await asyncio.sleep(3)  # SPA 渲染需要额外时间

        # 检查多种可能的登录状态标识
        # 1. 用户头像
        avatar = page.locator('.user-avatar, .avatar, .header-avatar, [class*="avatar"]').first
        if await avatar.is_visible(timeout=3000):
            return True
    except Exception:
        pass

    try:
        # 2. 检查是否存在登录按钮（如果存在则未登录）
        login_btn = page.locator('text="登录"').first
        if await login_btn.is_visible(timeout=2000):
            return False
    except Exception:
        pass

    try:
        # 3. 检查控制台入口（登录后才有）
        console_link = page.locator('text="控制台"').first
        if await console_link.is_visible(timeout=2000):
            return True
    except Exception:
        pass

    return False


async def login_with_saved_state() -> bool:
    """
    尝试使用已保存的状态登录。
    
    Returns:
        bool: 是否成功使用已保存状态登录
    """
    if not os.path.exists(AUTH_STATE_FILE):
        logger.info("未找到已保存的登录状态")
        return False

    logger.info("尝试使用已保存的登录状态...")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(storage_state=AUTH_STATE_FILE)
        page = await context.new_page()

        try:
            await page.goto(GLM_CODING_URL, wait_until="domcontentloaded", timeout=60000)
            await asyncio.sleep(5)  # 等待 Vue SPA 渲染
            
            if await is_logged_in(page):
                logger.info("✅ 已保存的登录状态有效！")
                # 更新保存的状态
                await context.storage_state(path=AUTH_STATE_FILE)
                return True
            else:
                logger.warning("⚠️ 已保存的登录状态已过期")
                return False
        except Exception as e:
            logger.error(f"加载已保存状态失败: {e}")
            return False
        finally:
            await browser.close()


async def interactive_login():
    """
    交互式微信扫码登录。
    
    打开浏览器让用户手动扫码，完成后自动保存状态。
    """
    logger.info("=" * 50)
    logger.info("  开始微信扫码登录")
    logger.info("=" * 50)

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=False,
            args=["--start-maximized"],
        )
        context = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        )
        page = await context.new_page()

        try:
            # 导航到登录页
            logger.info(f"正在打开登录页面: {LOGIN_URL}")
            await page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=60000)
            await asyncio.sleep(5)  # 等待 Vue SPA 渲染完成

            # 截图记录初始页面
            await page.screenshot(
                path=os.path.join(SCREENSHOTS_DIR, "login_page.png"),
                full_page=True,
            )
            logger.info("📸 登录页面截图已保存")

            # 等待用户扫码
            logger.info("")
            logger.info("🔔 请在浏览器中完成微信扫码登录！")
            logger.info("   程序将自动检测登录状态...")
            logger.info("")

            # 轮询检测登录状态（最长等待 5 分钟）
            max_wait = 300  # 秒
            check_interval = 2  # 秒
            waited = 0

            while waited < max_wait:
                await asyncio.sleep(check_interval)
                waited += check_interval

                # 检查 URL 变化（登录成功通常会跳转）
                current_url = page.url
                if "/login" not in current_url and current_url != LOGIN_URL:
                    logger.info(f"检测到页面跳转: {current_url}")
                    # 等待跳转后页面加载完成
                    await page.wait_for_load_state("domcontentloaded", timeout=15000)
                    await asyncio.sleep(3)
                    break

                # 直接检查登录状态
                if await is_logged_in(page):
                    break

                if waited % 10 == 0:
                    logger.info(f"等待扫码中... ({waited}s/{max_wait}s)")

            # 最终验证
            # 导航到目标页面确认登录
            await page.goto(GLM_CODING_URL, wait_until="domcontentloaded", timeout=60000)
            await asyncio.sleep(2)

            if await is_logged_in(page):
                # 保存登录状态
                await context.storage_state(path=AUTH_STATE_FILE)
                logger.info("✅ 登录成功！浏览器状态已保存")

                # 截图记录登录后页面
                await page.screenshot(
                    path=os.path.join(SCREENSHOTS_DIR, "logged_in.png"),
                    full_page=True,
                )
                logger.info("📸 登录后页面截图已保存")
                
                # 给用户看一下成功状态
                await asyncio.sleep(3)
                return True
            else:
                logger.error("❌ 登录超时或失败，请重试")
                await page.screenshot(
                    path=os.path.join(SCREENSHOTS_DIR, "login_failed.png"),
                    full_page=True,
                )
                return False

        except Exception as e:
            logger.error(f"登录过程出错: {e}")
            await page.screenshot(
                path=os.path.join(SCREENSHOTS_DIR, "login_error.png"),
                full_page=True,
            )
            return False
        finally:
            await browser.close()


async def ensure_login() -> bool:
    """
    确保登录状态有效。
    
    优先使用已保存的状态，如果无效则进行交互式登录。
    
    Returns:
        bool: 是否成功登录
    """
    # 先尝试已保存的状态
    if os.path.exists(AUTH_STATE_FILE):
        if await login_with_saved_state():
            return True
        logger.info("已保存状态无效，需要重新登录")

    # 交互式登录
    return await interactive_login()


async def main():
    """独立运行：执行登录并保存状态"""
    logger.info("GLM Coding 抢购程序 - 登录模块")
    logger.info(f"登录状态保存路径: {AUTH_STATE_FILE}")

    success = await ensure_login()

    if success:
        logger.info("🎉 登录完成！可以运行 rush.py 进行抢购")
    else:
        logger.error("💔 登录失败，请重试")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
