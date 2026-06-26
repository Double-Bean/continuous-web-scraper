---
name: continuous-web-scraper
description: Continuous Selenium-based webpage text collection into Markdown with user-configured XPath shortcuts, XPath testing, page diagnostics, and multi-window handling. Use when Codex needs to help users collect content from multiple webpages, initialize a reusable scraper config without built-in hotkeys, customize scraping shortcuts, or run/modify the bundled continuous_web_scraper.py command-line scraper.
---

# Continuous Web Scraper

## Overview

Use this skill to collect rendered webpage text repeatedly through Selenium and save it as Markdown. The bundled script has no business-specific XPath shortcuts; users define their own shortcut keys in a JSON config before using shortcut capture.

## Quick Start

1. Install runtime dependencies if needed:

```bash
pip install selenium beautifulsoup4
```

2. Create a user config from the empty template:

```bash
python scripts/continuous_web_scraper.py --init-config scraper_config.json
```

3. Edit `scraper_config.json`: set `output_file`, optional `start_url`, and any shortcut definitions under `shortcuts`.

4. Run the interactive collector:

```bash
python scripts/continuous_web_scraper.py --config scraper_config.json
```

## Workflow

- Use continuous capture when the user wants to move through many pages and manually enter a title plus XPath for each item.
- Use shortcut capture only after the user has configured shortcuts in JSON. Never reintroduce hard-coded XPath shortcuts into the script.
- Use XPath testing before capture when selectors are uncertain. The test reports syntax validity, match count, element text preview, and generated alternative XPath ideas.
- Use page diagnostics when pages are dynamic, iframe-heavy, or opened in a new tab/window.

## Configuration

The empty config template lives at `references/config.example.json`. Copy it or run `--init-config`.

Shortcut format:

```json
{
  "shortcuts": {
    "1": {
      "name": "页面标题和正文",
      "steps": [
        {"xpath": "//*[@id='title']", "save_as": "title"},
        {"xpath": "//*[@id='content']", "save_as": "content"}
      ]
    }
  }
}
```

Each shortcut step supports:

- `xpath`: Extract text from the first matching element.
- `tooltips`: Set to `true` to extract all `role="tooltip"` text from the rendered page.
- `save_as`: Use `title`, `content`, or omit it. The first title step starts a Markdown section; content steps append bullet items.
- `wait`: Override whether to wait for the XPath.
- `timeout`: Override wait seconds for the step.

## Bundled Resources

- `scripts/continuous_web_scraper.py`: Interactive Selenium scraper.
- `references/config.example.json`: Empty, user-owned configuration template.
- `README.md`: Chinese user-facing usage guide.

When modifying the script, keep the scraper generic and configuration-driven. Avoid adding site-specific XPath values, business-specific labels, or default hotkeys.
