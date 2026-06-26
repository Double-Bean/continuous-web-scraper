# 连续网页采集 Skill 使用说明

## 简介

这个 Skill 基于项目里的 `web_scraper.py` 重构而来，用于连续采集网页中的文本内容并保存为 Markdown。新版去掉了原脚本中已经写死的业务快捷键和 XPath，默认配置里的 `shortcuts` 为空，用户需要按自己的网页结构配置快捷键后再使用快捷采集。

## 文件结构

| 文件 | 说明 |
| --- | --- |
| `SKILL.md` | Skill 触发说明和给 Codex 使用的操作指引 |
| `scripts/continuous_web_scraper.py` | 优化后的命令行采集脚本 |
| `references/config.example.json` | 空快捷键配置模板 |
| `agents/openai.yaml` | Skill 在界面中的名称和默认提示 |
| `README.md` | 当前中文说明文件 |

## 环境准备

需要安装 Microsoft Edge 或 Chrome，以及 Python 依赖：

```bash
pip install selenium beautifulsoup4
```

Selenium 4 通常可以自动管理浏览器驱动。如果本机驱动不可用，请先升级 Selenium 或安装对应浏览器驱动。

## 初始化配置

在 Skill 目录下执行：

```bash
python scripts/continuous_web_scraper.py --init-config scraper_config.json
```

生成的配置默认不包含任何快捷键：

```json
{
  "browser": "edge",
  "start_url": "",
  "output_file": "scraped_content.md",
  "wait_timeout": 10,
  "auto_switch_new_window": true,
  "markdown_heading_level": 3,
  "shortcuts": {}
}
```

## 配置快捷键

在 `shortcuts` 中添加自己的快捷键。示例：

```json
{
  "shortcuts": {
    "1": {
      "name": "标题和正文",
      "steps": [
        {
          "xpath": "//*[@id='title']",
          "save_as": "title"
        },
        {
          "xpath": "//*[@id='content']",
          "save_as": "content"
        }
      ]
    },
    "2": {
      "name": "正文和提示文本",
      "steps": [
        {
          "xpath": "//*[@id='content']",
          "save_as": "content"
        },
        {
          "tooltips": true,
          "save_as": "content"
        }
      ]
    }
  }
}
```

字段说明：

| 字段 | 说明 |
| --- | --- |
| `xpath` | 要提取的元素 XPath，脚本会取第一个匹配元素的文本 |
| `tooltips` | 设为 `true` 时提取页面中所有 `role="tooltip"` 的文本 |
| `save_as` | `title` 表示写入 Markdown 标题，`content` 表示追加正文 |
| `wait` | 可选，是否等待元素出现，默认 `true` |
| `timeout` | 可选，单个步骤等待秒数 |

## 运行采集

```bash
python scripts/continuous_web_scraper.py --config scraper_config.json
```

启动后会打开浏览器。如果配置了 `start_url`，会自动打开该页面；也可以留空后在浏览器里手动登录和跳转。

主菜单包含：

| 菜单 | 功能 |
| --- | --- |
| `1` | 连续采集：逐条输入标题和 XPath，适合批量采集 |
| `2` | 快捷采集：执行用户在配置中定义的快捷键 |
| `3` | 测试 XPath：检查语法、匹配数量和文本预览 |
| `4` | 页面信息：查看 URL、标题、iframe、正文预览 |
| `5` | 等待页面加载 |
| `6` | 刷新页面 |
| `7` | 窗口管理 |
| `8` | 退出 |

## 获取 XPath

1. 在浏览器中打开目标页面。
2. 按 `F12` 打开开发者工具。
3. 点击元素选择器，选中目标内容。
4. 在元素面板中右键目标节点，选择 `Copy` -> `Copy XPath`。
5. 先用菜单 `3` 测试 XPath，再写入配置或用于连续采集。

## 输出格式

默认保存为 Markdown：

```markdown
### 标题
* 正文内容
```

没有标题时，脚本会自动生成 `条目 1`、`条目 2` 等标题。可通过配置里的 `output_file` 和 `markdown_heading_level` 调整输出文件和标题层级。

## 注意事项

- 默认没有任何预设快捷键；快捷键必须由用户自己配置。
- 遇到动态渲染页面时，先等待页面加载或使用 XPath 测试确认元素存在。
- 如果页面打开了新标签页，脚本会根据 `auto_switch_new_window` 自动切换到最新窗口。
- 如果目标内容在 iframe 里，页面信息会列出 iframe，但脚本不会自动猜测要进入哪个 iframe；需要先确认页面结构后再处理。
