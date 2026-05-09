# Zhihu Knowledge Base Builder

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue?logo=python" alt="Python">
  <img src="https://img.shields.io/badge/License-MIT-green" alt="License">
</p>

<p align="center">
  <a href="README_zh-CN.md">简体中文</a> | <b>English</b>
</p>

---

### Overview

A Python CLI tool that automatically scrapes your Zhihu (知乎) favorites collection, classifies posts by topic using AI, and generates structured Markdown knowledge articles. It transforms fragmented bookmarks into a systematic, searchable knowledge base organized from fundamentals to advanced topics.

### Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Features](#features)
- [Dependencies](#dependencies)
- [Environment Setup](#environment-setup)
- [Installation](#installation)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [Configuration](#configuration)
- [Testing](#testing)

---

### Architecture

```
Zhihu Collection ──→ Scraper ──→ Processor ──→ Categorizer ──→ Generator ──→ Markdown Articles
     (cookie)        (API+HTML)   (HTML→MD)     (AI classify)   (AI generate)    (topics/)
```

The pipeline has four stages:

1. **Scrape** — Fetch collection items and post details from Zhihu API (with HTML fallback for 403 responses)
2. **Process** — Convert raw HTML content to clean Markdown
3. **Categorize** — Use AI to classify posts into topic categories (batch mode, 20 posts per API call)
4. **Generate** — Use AI to synthesize multiple posts per topic into structured learning articles

### Features

- **Smart scraping** — Dual authentication (API + HTML fallback), rate limiting, duplicate detection, 404 tracking
- **AI classification** — Automatic topic generation, batch classification, new category suggestions when posts don't fit existing categories
- **Article generation** — Structured articles from basics to advanced, batch processing for large content sets, incremental updates for new posts
- **Content integrity** — Suspicious content flagged as `[待确认]` for user review, errata tracking system
- **Incremental updates** — Only processes new bookmarks, only regenerates articles for topics with new content
- **User confirmation** — Category scheme saved to `categories.json` for review before proceeding

### Dependencies

| Package | Purpose |
|---------|---------|
| `requests` | HTTP client for Zhihu API |
| `html2text` | HTML to Markdown conversion |
| `anthropic` | AI model API client (Anthropic compatible) |
| `beautifulsoup4` | HTML parsing for collection discovery |

### Environment Setup

Requires Python 3.10+ and a conda or venv environment.

```bash
# Using conda
conda create -n zhihu python=3.10
conda activate zhihu

# Or using venv
python3 -m venv venv
source venv/bin/activate
```

### Installation

```bash
git clone <repo-url>
cd zhihu
pip install -r requirements.txt
```

### Usage

**Full pipeline** (scrape + organize):

```bash
python3 src/main.py
```

**Scrape only** (fetch new posts without organizing):

```bash
python3 src/main.py --scrape-only
```

**Organize only** (classify and generate from existing raw data):

```bash
python3 src/main.py --organize-only
```

**Resolve errata** (confirm or ignore flagged content):

```bash
python3 src/main.py --resolve-errata <errata_id> confirm
python3 src/main.py --resolve-errata <errata_id> ignore
```

### Project Structure

```
zhihu/
├── src/
│   ├── main.py           # CLI entry point
│   ├── scraper.py        # Zhihu API scraper with HTML fallback
│   ├── processor.py      # HTML to Markdown converter
│   ├── categorizer.py    # AI-powered topic classification
│   ├── generator.py      # AI-powered article generation
│   ├── state.py          # State persistence (processed IDs, errata)
│   └── config.py         # Configuration loader with validation
├── tests/                # Test suite (pytest)
├── templates/            # Article and index templates
├── raw/                  # Scraped post data (gitignored)
├── topics/               # Generated articles (organized by topic)
├── config.json           # Runtime configuration (gitignored)
├── state.json            # Processing state (gitignored)
└── requirements.txt      # Python dependencies
```

### Configuration

Create `config.json` in the project root:

```json
{
  "zhihu_cookie": "your browser cookie from zhihu.com",
  "api_key": "your API key",
  "api_base_url": "https://api.anthropic.com",
  "model": "claude-sonnet-4-20250514",
  "collection_name": "学习",
  "collection_id": "",
  "request_delay_min": 2,
  "request_delay_max": 5,
  "topics_dir": "topics",
  "raw_dir": "raw"
}
```

| Field | Description |
|-------|-------------|
| `zhihu_cookie` | Browser cookie for Zhihu authentication (copy from DevTools) |
| `api_key` | API key for the AI model service |
| `api_base_url` | Custom API endpoint (leave empty for Anthropic default) |
| `model` | Model identifier |
| `collection_name` | Name of your Zhihu collection to scrape |
| `collection_id` | Direct collection ID (skips collection discovery if set) |
| `request_delay_min/max` | Random delay range between requests (seconds) |

### Testing

```bash
PYTHONPATH=. python3 -m pytest tests/ -v
```
