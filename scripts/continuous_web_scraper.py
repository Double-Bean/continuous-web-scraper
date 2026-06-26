"""Interactive Selenium scraper for repeated webpage text collection.

The script is intentionally generic: no built-in shortcut keys or site-specific
XPath values are included. Users define shortcuts in a JSON config file.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


DEFAULT_CONFIG: dict[str, Any] = {
    "browser": "edge",
    "start_url": "",
    "output_file": "scraped_content.md",
    "wait_timeout": 10,
    "auto_switch_new_window": True,
    "markdown_heading_level": 3,
    "shortcuts": {},
}


@dataclass
class ScraperConfig:
    browser: str = "edge"
    start_url: str = ""
    output_file: Path = Path("scraped_content.md")
    wait_timeout: int = 10
    auto_switch_new_window: bool = True
    markdown_heading_level: int = 3
    shortcuts: dict[str, dict[str, Any]] = field(default_factory=dict)

    @classmethod
    def from_file(cls, path: Path | None) -> "ScraperConfig":
        data = DEFAULT_CONFIG.copy()
        if path and path.exists():
            loaded = json.loads(path.read_text(encoding="utf-8"))
            data.update(loaded)

        output_file = Path(data["output_file"]).expanduser()
        if path and not output_file.is_absolute():
            output_file = path.parent / output_file

        return cls(
            browser=str(data.get("browser", "edge")).lower(),
            start_url=str(data.get("start_url", "")),
            output_file=output_file,
            wait_timeout=int(data.get("wait_timeout", 10)),
            auto_switch_new_window=bool(data.get("auto_switch_new_window", True)),
            markdown_heading_level=max(1, min(6, int(data.get("markdown_heading_level", 3)))),
            shortcuts=dict(data.get("shortcuts") or {}),
        )


class ContinuousWebScraper:
    def __init__(self, config: ScraperConfig):
        self.config = config
        self.driver: Any = None
        self.item_count = 0
        self.current_title = ""

    def run(self) -> None:
        self.ensure_runtime_dependencies()
        self.start_browser()
        self.open_start_url()

        menu = {
            "1": self.continuous_capture,
            "2": self.shortcut_capture,
            "3": self.test_xpath_prompt,
            "4": self.show_page_debug,
            "5": self.wait_for_page,
            "6": self.refresh_page,
            "7": self.window_menu,
        }

        try:
            while True:
                self.auto_switch_window()
                self.print_current_page()
                self.print_main_menu()
                choice = input("请选择操作 (1-8): ").strip()
                if choice == "8":
                    break

                action = menu.get(choice)
                if action:
                    action()
                else:
                    print("无效选择，请重新输入。")
        finally:
            self.close()

    def start_browser(self) -> None:
        print("正在启动浏览器...")
        if self.config.browser == "chrome":
            options = webdriver.ChromeOptions()
            options.add_argument("--start-maximized")
            self.driver = webdriver.Chrome(options=options)
            return

        options = webdriver.EdgeOptions()
        options.add_argument("--start-maximized")
        self.driver = webdriver.Edge(options=options)

    @staticmethod
    def ensure_runtime_dependencies() -> None:
        global BeautifulSoup
        global By
        global EC
        global InvalidSelectorException
        global NoSuchElementException
        global TimeoutException
        global WebDriverWait
        global webdriver

        try:
            from bs4 import BeautifulSoup
            from selenium import webdriver
            from selenium.common.exceptions import InvalidSelectorException, NoSuchElementException, TimeoutException
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support import expected_conditions as EC
            from selenium.webdriver.support.ui import WebDriverWait
        except ImportError as exc:
            missing = exc.name or "selenium/beautifulsoup4"
            raise SystemExit(
                f"缺少运行依赖: {missing}\n请先执行: pip install selenium beautifulsoup4"
            ) from exc

    def open_start_url(self) -> None:
        if not self.driver:
            return
        if self.config.start_url:
            self.driver.get(self.config.start_url)
            print(f"已打开: {self.config.start_url}")
            time.sleep(2)
            return

        url = input("请输入要打开的 URL（直接回车跳过）: ").strip()
        if url:
            self.driver.get(url)
            print(f"已打开: {url}")
            time.sleep(2)

    def close(self) -> None:
        if self.driver:
            print("正在关闭浏览器...")
            self.driver.quit()
            self.driver = None
        print("程序已退出。")

    def print_main_menu(self) -> None:
        print("\n" + "-" * 60)
        print("1. 连续采集")
        print("2. 快捷采集（使用用户配置的快捷键）")
        print("3. 测试 XPath")
        print("4. 查看页面信息")
        print("5. 等待页面加载")
        print("6. 刷新页面")
        print("7. 窗口管理")
        print("8. 退出")

    def continuous_capture(self) -> None:
        print("\n=== 连续采集 ===")
        print("提示：标题可留空，XPath 输入 q 退出。")
        while True:
            self.auto_switch_window()
            title = input("\n标题（回车跳过，q 退出）: ").strip()
            if title.lower() == "q":
                return

            xpath = input("XPath（q 退出）: ").strip()
            if xpath.lower() == "q":
                return
            if not xpath:
                print("XPath 不能为空。")
                continue

            text = self.extract_text_by_xpath(xpath)
            if not text:
                print("未提取到文本，可先使用菜单 3 测试 XPath。")
                continue

            self.save_entry(title, text)

    def shortcut_capture(self) -> None:
        if not self.config.shortcuts:
            print("当前配置没有快捷键。请先在配置文件的 shortcuts 中添加自定义快捷键。")
            return

        print("\n=== 快捷采集 ===")
        for key, shortcut in sorted(self.config.shortcuts.items()):
            print(f"{key}. {shortcut.get('name', '未命名快捷键')}")
        print("q. 返回主菜单")

        key = input("请选择快捷键: ").strip()
        if key.lower() == "q":
            return

        shortcut = self.config.shortcuts.get(key)
        if not shortcut:
            print("未找到该快捷键。")
            return

        self.execute_shortcut(shortcut)

    def execute_shortcut(self, shortcut: dict[str, Any]) -> None:
        steps = shortcut.get("steps") or []
        if not isinstance(steps, list) or not steps:
            print("该快捷键没有 steps 配置。")
            return

        print(f"执行快捷键：{shortcut.get('name', '未命名快捷键')}")
        for index, step in enumerate(steps, start=1):
            if not isinstance(step, dict):
                print(f"步骤 {index} 配置无效，已跳过。")
                continue

            text = self.extract_step_text(step)
            if not text:
                print(f"步骤 {index} 未提取到文本。")
                continue

            save_as = str(step.get("save_as", "content")).lower()
            if save_as == "title":
                self.save_title(text)
            else:
                self.save_content(text)

    def extract_step_text(self, step: dict[str, Any]) -> str:
        if step.get("tooltips"):
            return self.extract_tooltips()

        xpath = str(step.get("xpath", "")).strip()
        if not xpath:
            return ""

        wait = bool(step.get("wait", True))
        timeout = int(step.get("timeout", self.config.wait_timeout))
        return self.extract_text_by_xpath(xpath, wait=wait, timeout=timeout)

    def extract_text_by_xpath(self, xpath: str, wait: bool = True, timeout: int | None = None) -> str:
        if not self.driver:
            return ""

        try:
            element = None
            if wait:
                element = WebDriverWait(self.driver, timeout or self.config.wait_timeout).until(
                    EC.presence_of_element_located((By.XPATH, xpath))
                )
            else:
                element = self.driver.find_element(By.XPATH, xpath)

            html_text = element.get_attribute("innerHTML") or ""
            candidates = [
                element.text,
                element.get_attribute("innerText"),
                element.get_attribute("textContent"),
                BeautifulSoup(html_text, "html.parser").get_text(" ", strip=True) if html_text else "",
            ]
            return self.clean_text(next((value for value in candidates if value and value.strip()), ""))
        except (InvalidSelectorException, TimeoutException, NoSuchElementException) as exc:
            print(f"提取失败: {exc.__class__.__name__}")
            return ""
        except Exception as exc:
            print(f"提取文本时出错: {exc}")
            return ""

    def extract_tooltips(self) -> str:
        if not self.driver:
            return ""

        soup = BeautifulSoup(self.driver.page_source, "html.parser")
        texts = [
            self.clean_text(node.get_text(" ", strip=True))
            for node in soup.find_all(attrs={"role": "tooltip"})
        ]
        return " | ".join(text for text in texts if text)

    @staticmethod
    def clean_text(text: str) -> str:
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text or "")
        return re.sub(r"\s+", " ", text).strip()

    def save_entry(self, title: str, content: str) -> None:
        heading = title or f"条目 {self.item_count + 1}"
        self.save_title(heading)
        self.save_content(content)

    def save_title(self, title: str) -> None:
        title = self.clean_text(title)
        if not title:
            return

        self.item_count += 1
        self.current_title = title
        marker = "#" * self.config.markdown_heading_level
        self.config.output_file.parent.mkdir(parents=True, exist_ok=True)
        with self.config.output_file.open("a", encoding="utf-8") as handle:
            handle.write(f"{marker} {title}\n")
        print(f"已保存标题: {title}")

    def save_content(self, content: str) -> None:
        content = self.clean_text(content)
        if not content:
            return

        if not self.current_title:
            self.save_title(f"条目 {self.item_count + 1}")

        with self.config.output_file.open("a", encoding="utf-8") as handle:
            handle.write(f"* {content}\n\n")
        print(f"已保存正文到: {self.config.output_file}")

    def test_xpath_prompt(self) -> None:
        xpath = input("请输入要测试的 XPath: ").strip()
        if xpath:
            self.test_xpath(xpath)

    def test_xpath(self, xpath: str) -> int:
        if not self.driver:
            print("浏览器未启动。")
            return 0

        print("\n=== XPath 测试 ===")
        print(f"XPath: {xpath}")
        try:
            elements = self.driver.find_elements(By.XPATH, xpath)
        except InvalidSelectorException as exc:
            print(f"语法错误: {exc}")
            return 0
        except Exception as exc:
            print(f"测试失败: {exc}")
            return 0

        print(f"匹配数量: {len(elements)}")
        for index, element in enumerate(elements[:5], start=1):
            text = self.clean_text(element.text or element.get_attribute("innerText") or "")
            print(f"{index}. <{element.tag_name}> {text[:100] or '(无文本)'}")
            if index == 1:
                self.print_alternative_selectors(element)
        return len(elements)

    def print_alternative_selectors(self, element: Any) -> None:
        selectors = []
        element_id = element.get_attribute("id")
        classes = (element.get_attribute("class") or "").split()

        if element_id:
            selectors.append(f"//*[@id='{element_id}']")
        selectors.extend(f"//*[contains(@class, '{class_name}')]" for class_name in classes[:2])
        selectors.append(f"//{element.tag_name}")

        print("替代 XPath 建议:")
        for selector in selectors:
            print(f"  - {selector}")

    def show_page_debug(self) -> None:
        if not self.driver:
            print("浏览器未启动。")
            return

        print("\n=== 页面信息 ===")
        print(f"URL: {self.driver.current_url}")
        print(f"标题: {self.driver.title}")
        self.print_iframes()

        try:
            body_text = self.clean_text(self.driver.find_element(By.TAG_NAME, "body").text)
            print(f"可见文本长度: {len(body_text)}")
            print(f"文本预览: {body_text[:300] or '(空)'}")
        except Exception as exc:
            print(f"读取页面正文失败: {exc}")

    def print_iframes(self) -> None:
        if not self.driver:
            return

        iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
        print(f"iframe 数量: {len(iframes)}")
        for index, iframe in enumerate(iframes, start=1):
            iframe_id = iframe.get_attribute("id") or "(无 id)"
            iframe_name = iframe.get_attribute("name") or "(无 name)"
            iframe_src = iframe.get_attribute("src") or "(无 src)"
            print(f"  {index}. id={iframe_id}, name={iframe_name}, src={iframe_src[:100]}")

    def wait_for_page(self) -> None:
        seconds_text = input("等待秒数（默认 5）: ").strip()
        seconds = int(seconds_text) if seconds_text.isdigit() else 5
        print(f"等待 {seconds} 秒...")
        time.sleep(seconds)
        self.auto_switch_window()

    def refresh_page(self) -> None:
        if self.driver:
            self.driver.refresh()
            print("页面已刷新。")
            time.sleep(2)

    def window_menu(self) -> None:
        actions = {
            "1": self.auto_switch_window,
            "2": self.list_windows,
            "3": self.switch_window_prompt,
        }

        while True:
            print("\n=== 窗口管理 ===")
            print("1. 切换到最新窗口")
            print("2. 列出窗口")
            print("3. 按编号切换")
            print("4. 返回主菜单")
            choice = input("请选择操作 (1-4): ").strip()
            if choice == "4":
                return
            action = actions.get(choice)
            if action:
                action()
            else:
                print("无效选择。")

    def auto_switch_window(self) -> bool:
        if not self.driver or not self.config.auto_switch_new_window:
            return False

        handles = self.driver.window_handles
        if len(handles) <= 1:
            return False

        self.driver.switch_to.window(handles[-1])
        print(f"已切换到最新窗口: {self.driver.title}")
        return True

    def list_windows(self) -> None:
        if not self.driver:
            return

        current = self.driver.current_window_handle
        for index, handle in enumerate(self.driver.window_handles, start=1):
            self.driver.switch_to.window(handle)
            marker = " [当前]" if handle == current else ""
            print(f"{index}. {self.driver.title}{marker}")
            print(f"   {self.driver.current_url}")
        self.driver.switch_to.window(current)

    def switch_window_prompt(self) -> None:
        if not self.driver:
            return

        self.list_windows()
        index_text = input("请输入窗口编号: ").strip()
        if not index_text.isdigit():
            print("请输入数字编号。")
            return

        index = int(index_text) - 1
        handles = self.driver.window_handles
        if 0 <= index < len(handles):
            self.driver.switch_to.window(handles[index])
            print(f"已切换到: {self.driver.title}")
        else:
            print("窗口编号超出范围。")

    def print_current_page(self) -> None:
        if not self.driver:
            return
        try:
            print(f"\n当前页面: {self.driver.title}")
            print(f"URL: {self.driver.current_url}")
        except Exception:
            pass


def init_config(path: Path) -> None:
    if path.exists():
        raise FileExistsError(f"配置文件已存在: {path}")
    path.write_text(json.dumps(DEFAULT_CONFIG, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"已生成配置文件: {path}")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="连续网页内容采集工具")
    parser.add_argument("--config", type=Path, help="JSON 配置文件路径")
    parser.add_argument("--init-config", type=Path, help="生成一个空快捷键配置模板")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])

    if args.init_config:
        init_config(args.init_config)
        return 0

    config = ScraperConfig.from_file(args.config)
    scraper = ContinuousWebScraper(config)
    scraper.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
