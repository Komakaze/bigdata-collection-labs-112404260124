"""课堂检查用演示脚本：打开浏览器 → 手动扫码登录 → 自动爬邮件列表 → 自动爬一封正文。

对应检查要求第 2 条：
  可运行的代码，能够自动运行打开浏览器、手动登陆、自动爬取邮件列表、自动爬取一封邮件正文内容

运行方式（JupyterLab 里开一个 Terminal，工作目录在本文件所在处）：
    python demo_one_mail.py

画面：浏览器会出现在可视化桌面（http://127.0.0.1:16080/vnc.html?autoconnect=1&resize=scale）
"""
import asyncio
import sys
from pathlib import Path

from playwright.async_api import async_playwright

# ---- 选择器：与 notebook 完全一致，来自实测 ----
ROW_CSS = ".mail-list-page-item"      # 每行邮件；唯一 ID 在 data-mailid 属性上
SENDER_CSS = ".cmp-account-nick"      # 发件人昵称（也是悬停取邮箱的区域）
AD_CSS = ".gg-unread-count"           # 广告聚合入口，命中即跳过
SUBJECT_CSS = ".mail-subject"
TIME_CSS = ".mail-time"
EMAIL_CSS = ".cmp-email-address"      # 悬停后浮层里的邮箱
BODY_CSS = ".xmail-html-render-content"   # 详情页正文（异步渲染，必须等 visible）
SCROLL_CSS = ".mail-list-page .ui-float-scroll-body"
BACK_TEXT = "Back"                    # 账号是英文界面，返回按钮是 Back


def load_course_visual():
    """把浏览器画面接到课程的可视化桌面（noVNC）上，否则本机看不见窗口。"""
    workspace = Path(__file__).resolve().parent
    while not (workspace / "L07_L08_visual").is_dir():
        workspace = workspace.parent
        if workspace.parent == workspace:
            raise RuntimeError("没找到 L07_L08_visual，请确认脚本在本课程工作区内")
    sys.path.insert(0, str(workspace / "L07_L08_visual"))
    import course_visual
    course_visual.prepare()          # 设置 DISPLAY / XAUTHORITY，仅作用于本进程
    return course_visual


async def main():
    load_course_visual()

    async with async_playwright() as p:
        print("① 启动浏览器…", flush=True)
        browser = await p.chromium.launch(
            headless=False, args=["--disable-dev-shm-usage"]
        )
        # 视口 1000×760：虚拟列表一屏渲染 10 行；620 高只有 8 行
        context = await browser.new_context(
            viewport={"width": 1000, "height": 760}, accept_downloads=True
        )
        page = await context.new_page()
        page.set_default_timeout(20000)
        print("   Chromium", browser.version, flush=True)

        print("② 打开邮箱，请在画面里扫码登录…", flush=True)
        await page.goto("https://mail.qq.com/", wait_until="domcontentloaded")
        # 判断登录不靠 sleep，靠等登录后才会出现的元素；容器限定左侧导航，避免命中正文里的文字
        inbox = page.locator(".sidebar-menus").get_by_text("Inbox", exact=True)
        await inbox.wait_for(timeout=600000)      # 最长 10 分钟，出现即继续
        print("   登录成功：", page.url.split("?")[0], flush=True)
        await inbox.click()
        await page.locator(ROW_CSS).first.wait_for()

        print("③ 爬取邮件列表…", flush=True)
        ids = await page.locator(ROW_CSS).evaluate_all(
            "rows => rows.map(r => r.getAttribute('data-mailid'))"
        )
        print(f"   当前屏渲染 {len(ids)} 行，逐行读取字段：", flush=True)
        records = []
        for n, mail_id in enumerate(ids[:10], 1):
            row = page.locator(f'{ROW_CSS}[data-mailid="{mail_id}"]')
            if await row.locator(AD_CSS).count():
                continue                            # 广告聚合入口跳过
            sender = await row.locator(SENDER_CSS).inner_text()
            subject = await row.locator(SUBJECT_CSS).inner_text()
            time_text = await row.locator(TIME_CSS).inner_text()
            # 邮箱不在行文本里：先移开鼠标让旧名片消失，再悬停本行发件人，等名片浮出
            await row.locator(TIME_CSS).hover()
            await page.locator(EMAIL_CSS).wait_for(state="hidden")
            await row.locator(SENDER_CSS).hover()
            try:
                await page.locator(EMAIL_CSS).wait_for(state="visible", timeout=8000)
                email = await page.locator(EMAIL_CSS).inner_text()
            except Exception:
                email = ""                          # 个别发件人无名片，留空不中断
            records.append({"邮件ID": mail_id, "发件人": sender,
                            "邮箱": email, "主题": subject, "时间": time_text})
            print(f"   {n:2d}. {sender[:18]:<18} | {subject[:26]:<26} | {time_text}",
                  flush=True)

        print(f"   列表共取得 {len(records)} 条，字段：{list(records[0].keys())}", flush=True)

        print("④ 爬取一封邮件的正文…", flush=True)
        first = records[0]
        top = await page.locator(SCROLL_CSS).evaluate("box => box.scrollTop")
        row = page.locator(f'{ROW_CSS}[data-mailid="{first["邮件ID"]}"]')
        await row.locator(SUBJECT_CSS).click()          # 点主题进详情
        body_node = page.locator(BODY_CSS)
        await body_node.wait_for(state="visible", timeout=30000)   # 异步渲染，必须等
        body = (await body_node.inner_text()).strip()
        print(f"   主题：{first['主题']}", flush=True)
        print(f"   正文长度：{len(body)} 字符", flush=True)
        print("   正文开头：" + body[:120].replace("\n", " "), flush=True)

        # 返回列表：虚拟列表会回收行节点，所以不保存元素，用 ID 重新定位
        await page.get_by_text(BACK_TEXT, exact=True).click()
        await page.locator(SCROLL_CSS).wait_for()
        await page.locator(SCROLL_CSS).evaluate("(box, v) => box.scrollTop = v", top)
        await page.locator(f'{ROW_CSS}[data-mailid="{first["邮件ID"]}"]').wait_for(state="attached")
        print("   已返回列表，滚动位置已恢复", flush=True)

        print("⑤ 演示完成，关闭浏览器（Ctrl+C 可提前中断）", flush=True)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
