"""
网络请求监控 - 发现页面 DOM 结构和 API 端点
"""
import asyncio
import json
import os
from playwright.async_api import async_playwright
from config import AUTH_STATE_FILE, GLM_CODING_URL, SCREENSHOTS_DIR, LOGS_DIR
from utils.logger import logger


async def monitor():
    if not os.path.exists(AUTH_STATE_FILE):
        logger.error("请先运行: python login.py")
        return

    logger.info("=" * 50)
    logger.info("  GLM Coding 页面监控模式")
    logger.info("=" * 50)
    api_requests = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(storage_state=AUTH_STATE_FILE, viewport={"width": 1280, "height": 900})
        page = await context.new_page()

        skip_patterns = [".js", ".css", ".png", ".jpg", ".svg", ".ico", ".woff", ".ttf", "alicdn", "baidu", "google"]

        async def on_response(response):
            url = response.url
            if any(p in url for p in skip_patterns):
                return
            logger.info(f"📥 {response.status} {url}")
            try:
                ct = response.headers.get("content-type", "")
                if "json" in ct:
                    body = await response.json()
                    api_requests.append({"url": url, "status": response.status, "body": body})
            except Exception:
                pass

        page.on("response", on_response)
        await page.goto(GLM_CODING_URL, wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(5)  # 等待 Vue SPA 渲染
        await page.screenshot(path=os.path.join(SCREENSHOTS_DIR, "monitor_initial.png"), full_page=True)

        # 分析按钮
        logger.info("\n--- 按钮分析 ---")
        buttons = await page.locator("button").all()
        for i, btn in enumerate(buttons):
            text = (await btn.text_content() or "").strip()
            vis = await btn.is_visible()
            if text and vis:
                cls = await btn.get_attribute("class") or ""
                logger.info(f"  Button {i}: '{text}' class='{cls}'")

        # 分析售罄/订阅文本
        logger.info("\n--- 关键文本 ---")
        for kw in ["售罄", "订阅", "购买", "补货", "开通"]:
            els = await page.locator(f"text=/{kw}/").all()
            for el in els:
                text = (await el.text_content() or "").strip()
                if await el.is_visible():
                    path = await el.evaluate("""e => {
                        let p=[], n=e; while(n&&n!==document.body){let s=n.tagName.toLowerCase();
                        if(n.id)s+='#'+n.id;else if(n.className&&typeof n.className==='string')
                        s+='.'+n.className.trim().split(/\\s+/).join('.');p.unshift(s);n=n.parentElement;}
                        return p.join(' > ');}""")
                    logger.info(f"  '{kw}': '{text}' => {path}")

        # 切换周期并截图
        for label in ["连续包月", "连续包季", "连续包年"]:
            try:
                await page.locator(f'text="{label}"').first.click()
                await asyncio.sleep(1)
                await page.screenshot(path=os.path.join(SCREENSHOTS_DIR, f"period_{label}.png"), full_page=True)
                logger.info(f"  ✅ '{label}' 截图完成")
            except Exception as e:
                logger.warning(f"  ⚠️ '{label}' 失败: {e}")

        # 保存结果
        with open(os.path.join(LOGS_DIR, "api_requests.json"), "w", encoding="utf-8") as f:
            json.dump(api_requests, f, ensure_ascii=False, indent=2)
        html = await page.content()
        with open(os.path.join(LOGS_DIR, "page_source.html"), "w", encoding="utf-8") as f:
            f.write(html)
        await context.storage_state(path=AUTH_STATE_FILE)

        logger.info("\n✅ 监控完成！按 Ctrl+C 关闭")
        try:
            await asyncio.sleep(300)
        except (KeyboardInterrupt, asyncio.CancelledError):
            pass
        await browser.close()


if __name__ == "__main__":
    asyncio.run(monitor())
