# 知乎收藏知识库

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue?logo=python" alt="Python">
  <img src="https://img.shields.io/badge/License-MIT-green" alt="License">
</p>

<p align="center">
  <b>简体中文</b> | <a href="README.md">English</a>
</p>

---

### 项目简介

一个 Python CLI 工具，自动抓取知乎收藏夹内容，使用 AI 按主题分类帖子，并生成结构化的 Markdown 知识文章。将碎片化的收藏转化为系统化、可检索的知识库，内容从基础到进阶有序组织。

### 目录

- [项目简介](#项目简介)
- [系统架构](#系统架构)
- [功能特性](#功能特性)
- [依赖说明](#依赖说明)
- [环境配置](#环境配置)
- [安装步骤](#安装步骤)
- [使用方法](#使用方法)
- [项目结构](#项目结构)
- [配置说明](#配置说明)
- [运行测试](#运行测试)

---

### 系统架构

```
知乎收藏夹 ──→ 抓取器 ──→ 处理器 ──→ 分类器 ──→ 生成器 ──→ Markdown 文章
  (cookie)     (API+HTML)  (HTML→MD)  (AI 分类)   (AI 生成)     (topics/)
```

流水线包含四个阶段：

1. **抓取** — 从知乎 API 获取收藏列表和帖子详情（403 时自动回退到 HTML 解析）
2. **处理** — 将原始 HTML 内容转换为干净的 Markdown
3. **分类** — 使用 AI 将帖子归类到主题分类（批量模式，每次 API 调用处理 20 篇）
4. **生成** — 使用 AI 将同一主题的多篇帖子整合为结构化学习文章

### 功能特性

- **智能抓取** — 双重认证（API + HTML 回退）、限速、去重检测、404 跟踪
- **AI 分类** — 自动生成分类体系、批量分类、当帖子不适合现有分类时建议新分类
- **文章生成** — 从基础到进阶的结构化文章、大内容集分批处理、新帖子增量更新
- **内容完整性** — 可疑内容标记为 `[待确认]` 供用户审查、勘误跟踪系统
- **增量更新** — 仅处理新收藏、仅重新生成有新帖子的主题文章
- **用户确认** — 分类方案保存到 `categories.json` 供审查后再继续

### 依赖说明

| 包名 | 用途 |
|------|------|
| `requests` | 知乎 API HTTP 客户端 |
| `html2text` | HTML 转 Markdown |
| `anthropic` | AI 模型 API 客户端（Anthropic 兼容） |
| `beautifulsoup4` | HTML 解析，用于收藏夹发现 |

### 环境配置

需要 Python 3.10+ 和 conda 或 venv 环境。

```bash
# 使用 conda
conda create -n zhihu python=3.10
conda activate zhihu

# 或使用 venv
python3 -m venv venv
source venv/bin/activate
```

### 安装步骤

```bash
git clone <repo-url>
cd zhihu
pip install -r requirements.txt
```

### 使用方法

**完整流水线**（抓取 + 整理）：

```bash
python3 src/main.py
```

**仅抓取**（获取新帖子，不整理）：

```bash
python3 src/main.py --scrape-only
```

**仅整理**（对已抓取的数据进行分类和生成）：

```bash
python3 src/main.py --organize-only
```

**处理勘误**（确认或忽略标记的内容问题）：

```bash
python3 src/main.py --resolve-errata <errata_id> confirm
python3 src/main.py --resolve-errata <errata_id> ignore
```

### 项目结构

```
zhihu/
├── src/
│   ├── main.py           # CLI 入口
│   ├── scraper.py        # 知乎 API 抓取器（含 HTML 回退）
│   ├── processor.py      # HTML 转 Markdown
│   ├── categorizer.py    # AI 主题分类
│   ├── generator.py      # AI 文章生成
│   ├── state.py          # 状态持久化（已处理 ID、勘误）
│   └── config.py         # 配置加载与校验
├── tests/                # 测试套件（pytest）
├── templates/            # 文章和索引模板
├── raw/                  # 抓取的帖子数据（已 gitignore）
├── topics/               # 生成的文章（按主题组织）
├── config.json           # 运行时配置（已 gitignore）
├── state.json            # 处理状态（已 gitignore）
└── requirements.txt      # Python 依赖
```

### 配置说明

在项目根目录创建 `config.json`：

```json
{
  "zhihu_cookie": "从浏览器 DevTools 复制的知乎 cookie",
  "api_key": "你的 API 密钥",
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

| 字段 | 说明 |
|------|------|
| `zhihu_cookie` | 知乎浏览器 cookie（从 DevTools 复制） |
| `api_key` | AI 模型服务的 API 密钥 |
| `api_base_url` | 自定义 API 端点（留空使用 Anthropic 默认） |
| `model` | 模型标识符 |
| `collection_name` | 要抓取的知乎收藏夹名称 |
| `collection_id` | 直接指定收藏夹 ID（跳过收藏夹发现） |
| `request_delay_min/max` | 请求间随机延迟范围（秒） |

### 运行测试

```bash
PYTHONPATH=. python3 -m pytest tests/ -v
```
