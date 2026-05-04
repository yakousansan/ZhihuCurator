# 知乎收藏知识库整理系统 - 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个自动抓取知乎收藏夹、分类整理、生成系统化 Markdown 学习资料的工具

**Architecture:** Python 脚本通过知乎 API 抓取收藏内容，使用 Claude API 进行智能分类和文章生成，输出为按主题组织的 Markdown 文件

**Tech Stack:** Python 3.10+, requests, html2text, anthropic SDK

---

## 文件结构

```
/home/p/zhihu/
├── config.json              # 用户配置
├── state.json               # 运行状态
├── requirements.txt         # Python 依赖
├── src/
│   ├── __init__.py
│   ├── config.py            # 配置加载
│   ├── state.py             # 状态管理
│   ├── scraper.py           # 知乎 API 抓取
│   ├── processor.py         # 内容处理（HTML→MD）
│   ├── categorizer.py       # Claude 分类
│   ├── generator.py         # 文章生成
│   └── main.py              # CLI 入口
├── tests/
│   ├── __init__.py
│   ├── test_config.py
│   ├── test_state.py
│   ├── test_processor.py
│   ├── test_categorizer.py
│   └── test_generator.py
├── templates/
│   ├── article.md           # 文章模板
│   └── index.md             # 索引模板
├── raw/
├── topics/
└── docs/
```

---

## Task 1: 项目初始化

**Files:**
- Create: `requirements.txt`
- Create: `src/__init__.py`
- Create: `tests/__init__.py`
- Create: `templates/article.md`
- Create: `templates/index.md`
- Create: `config.json`

- [ ] **Step 1: 创建 requirements.txt**

```
requests>=2.31.0
html2text>=2024.2.26
anthropic>=0.34.0
pytest>=8.0.0
pytest-mock>=3.12.0
```

- [ ] **Step 2: 创建目录和 __init__.py**

```bash
mkdir -p src tests templates raw topics
touch src/__init__.py tests/__init__.py
```

- [ ] **Step 3: 创建 config.json 模板**

```json
{
  "zhihu_cookie": "YOUR_ZHIHU_COOKIE_HERE",
  "claude_api_key": "YOUR_CLAUDE_API_KEY_HERE",
  "collection_name": "学习",
  "request_delay_min": 2,
  "request_delay_max": 5,
  "topics_dir": "topics",
  "raw_dir": "raw"
}
```

- [ ] **Step 4: 创建文章模板 templates/article.md**

```markdown
# {title}

## 概述
> {overview}

## 基础概念
{basics}

## 核心原理与推导
{principles}

## 实践与应用
{practice}

## 进阶内容
{advanced}

## 常见误区与勘误
{errata}

## 参考资料汇总
{references}
```

- [ ] **Step 5: 创建索引模板 templates/index.md**

```markdown
# {topic_name}

> {topic_description}

## 文章列表

{articles_list}

## 最近更新

- {date}: {update_summary}
```

- [ ] **Step 6: 安装依赖并验证**

```bash
cd /home/p/zhihu
pip install -r requirements.txt
```

- [ ] **Step 7: 提交**

```bash
git add requirements.txt src/__init__.py tests/__init__.py templates/ config.json
git commit -m "feat: project scaffolding with templates and config"
```

---

## Task 2: 配置模块

**Files:**
- Create: `src/config.py`
- Create: `tests/test_config.py`

- [ ] **Step 1: 编写配置模块测试**

```python
# tests/test_config.py
import json
import pytest
from src.config import load_config, ConfigError


def test_load_config_valid(tmp_path):
    config_data = {
        "zhihu_cookie": "test_cookie",
        "claude_api_key": "test_key",
        "collection_name": "学习",
        "request_delay_min": 2,
        "request_delay_max": 5,
        "topics_dir": "topics",
        "raw_dir": "raw",
    }
    config_file = tmp_path / "config.json"
    config_file.write_text(json.dumps(config_data, ensure_ascii=False))

    config = load_config(str(config_file))
    assert config.zhihu_cookie == "test_cookie"
    assert config.claude_api_key == "test_key"
    assert config.collection_name == "学习"


def test_load_config_missing_file():
    with pytest.raises(ConfigError, match="配置文件不存在"):
        load_config("/nonexistent/config.json")


def test_load_config_missing_required_field(tmp_path):
    config_data = {"zhihu_cookie": "test_cookie"}
    config_file = tmp_path / "config.json"
    config_file.write_text(json.dumps(config_data))

    with pytest.raises(ConfigError, match="缺少必填配置"):
        load_config(str(config_file))


def test_load_config_invalid_json(tmp_path):
    config_file = tmp_path / "config.json"
    config_file.write_text("not valid json{")

    with pytest.raises(ConfigError, match="JSON 解析失败"):
        load_config(str(config_file))
```

- [ ] **Step 2: 运行测试确认失败**

```bash
cd /home/p/zhihu
python -m pytest tests/test_config.py -v
```

预期：FAIL — `ModuleNotFoundError: No module named 'src.config'`

- [ ] **Step 3: 实现配置模块**

```python
# src/config.py
import json
import os
from dataclasses import dataclass


class ConfigError(Exception):
    pass


@dataclass
class Config:
    zhihu_cookie: str
    claude_api_key: str
    collection_name: str
    request_delay_min: int
    request_delay_max: int
    topics_dir: str
    raw_dir: str


REQUIRED_FIELDS = [
    "zhihu_cookie",
    "claude_api_key",
    "collection_name",
]

DEFAULTS = {
    "request_delay_min": 2,
    "request_delay_max": 5,
    "topics_dir": "topics",
    "raw_dir": "raw",
}


def load_config(path: str = "config.json") -> Config:
    if not os.path.exists(path):
        raise ConfigError(f"配置文件不存在: {path}")

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError:
        raise ConfigError(f"JSON 解析失败: {path}")

    missing = [f for f in REQUIRED_FIELDS if f not in data]
    if missing:
        raise ConfigError(f"缺少必填配置: {', '.join(missing)}")

    for key, default in DEFAULTS.items():
        data.setdefault(key, default)

    return Config(**data)
```

- [ ] **Step 4: 运行测试确认通过**

```bash
python -m pytest tests/test_config.py -v
```

预期：4 个测试全部 PASS

- [ ] **Step 5: 提交**

```bash
git add src/config.py tests/test_config.py
git commit -m "feat: config module with validation"
```

---

## Task 3: 状态管理模块

**Files:**
- Create: `src/state.py`
- Create: `tests/test_state.py`

- [ ] **Step 1: 编写状态管理测试**

```python
# tests/test_state.py
import json
import pytest
from src.state import StateManager


def test_load_empty_state(tmp_path):
    state_file = tmp_path / "state.json"
    mgr = StateManager(str(state_file))
    assert mgr.get_processed_ids() == set()
    assert mgr.get_topic_map() == {}
    assert mgr.get_pending_errata() == []


def test_mark_processed(tmp_path):
    state_file = tmp_path / "state.json"
    mgr = StateManager(str(state_file))

    mgr.mark_processed("12345", "学习方法", "费曼学习法")
    mgr.save()

    mgr2 = StateManager(str(state_file))
    assert "12345" in mgr2.get_processed_ids()
    topic, article = mgr2.get_post_assignment("12345")
    assert topic == "学习方法"
    assert article == "费曼学习法"


def test_add_pending_errata(tmp_path):
    state_file = tmp_path / "state.json"
    mgr = StateManager(str(state_file))

    mgr.add_pending_errata("12345", "学习方法", "原文说X是Y，但实际应该是Z")
    mgr.save()

    mgr2 = StateManager(str(state_file))
    errata = mgr2.get_pending_errata()
    assert len(errata) == 1
    assert errata[0]["post_id"] == "12345"
    assert errata[0]["topic"] == "学习方法"


def test_resolve_errata(tmp_path):
    state_file = tmp_path / "state.json"
    mgr = StateManager(str(state_file))

    mgr.add_pending_errata("12345", "学习方法", "勘误内容")
    errata_id = mgr.get_pending_errata()[0]["id"]
    mgr.resolve_errata(errata_id, confirmed=True)
    mgr.save()

    mgr2 = StateManager(str(state_file))
    assert len(mgr2.get_pending_errata()) == 0


def test_get_topic_map(tmp_path):
    state_file = tmp_path / "state.json"
    mgr = StateManager(str(state_file))

    mgr.mark_processed("111", "学习方法", "文章A")
    mgr.mark_processed("222", "学习方法", "文章B")
    mgr.mark_processed("333", "认知思维", "文章C")

    topic_map = mgr.get_topic_map()
    assert len(topic_map["学习方法"]) == 2
    assert len(topic_map["认知思维"]) == 1
```

- [ ] **Step 2: 运行测试确认失败**

```bash
python -m pytest tests/test_state.py -v
```

预期：FAIL — `ModuleNotFoundError`

- [ ] **Step 3: 实现状态管理模块**

```python
# src/state.py
import json
import os
import uuid
from datetime import datetime
from typing import Optional


class StateManager:
    def __init__(self, path: str = "state.json"):
        self.path = path
        self._data = self._load()

    def _load(self) -> dict:
        if not os.path.exists(self.path):
            return {
                "processed": {},
                "pending_errata": [],
            }
        with open(self.path, "r", encoding="utf-8") as f:
            return json.load(f)

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    def get_processed_ids(self) -> set:
        return set(self._data["processed"].keys())

    def mark_processed(self, post_id: str, topic: str, article: str):
        self._data["processed"][post_id] = {
            "topic": topic,
            "article": article,
            "processed_at": datetime.now().isoformat(),
        }

    def get_post_assignment(self, post_id: str) -> tuple[Optional[str], Optional[str]]:
        entry = self._data["processed"].get(post_id)
        if entry:
            return entry["topic"], entry["article"]
        return None, None

    def get_topic_map(self) -> dict[str, list[str]]:
        result = {}
        for post_id, entry in self._data["processed"].items():
            topic = entry["topic"]
            article = entry["article"]
            if topic not in result:
                result[topic] = []
            if article not in result[topic]:
                result[topic].append(article)
        return result

    def add_pending_errata(self, post_id: str, topic: str, description: str):
        self._data["pending_errata"].append({
            "id": str(uuid.uuid4())[:8],
            "post_id": post_id,
            "topic": topic,
            "description": description,
            "created_at": datetime.now().isoformat(),
        })

    def get_pending_errata(self) -> list[dict]:
        return self._data["pending_errata"]

    def resolve_errata(self, errata_id: str, confirmed: bool):
        self._data["pending_errata"] = [
            e for e in self._data["pending_errata"] if e["id"] != errata_id
        ]
```

- [ ] **Step 4: 运行测试确认通过**

```bash
python -m pytest tests/test_state.py -v
```

预期：5 个测试全部 PASS

- [ ] **Step 5: 提交**

```bash
git add src/state.py tests/test_state.py
git commit -m "feat: state management module"
```

---

## Task 4: 内容处理模块

**Files:**
- Create: `src/processor.py`
- Create: `tests/test_processor.py`
- Create: `tests/fixtures/sample_answer.html`
- Create: `tests/fixtures/sample_article.html`

- [ ] **Step 1: 创建测试 fixtures**

```html
<!-- tests/fixtures/sample_answer.html -->
<div class="RichContent-inner">
    <span class="RichText ztext Post-RichText">
        <p>费曼学习法的核心是<strong>用简单的语言解释复杂的概念</strong>。</p>
        <p>具体步骤：</p>
        <ol>
            <li>选择一个概念</li>
            <li>用简单的语言解释它</li>
            <li>发现知识盲点</li>
            <li>回顾和简化</li>
        </ol>
        <p>来源：理查德·费曼的笔记</p>
    </span>
</div>
```

```html
<!-- tests/fixtures/sample_article.html -->
<div class="Post-RichTextContainer">
    <p>强化学习是机器学习的一个分支，主要研究如何在环境中做出最优决策。</p>
    <p>核心概念包括：</p>
    <ul>
        <li>状态（State）</li>
        <li>动作（Action）</li>
        <li>奖励（Reward）</li>
    </ul>
    <p>数学表达：Q(s,a) = r + γ * max Q(s',a')</p>
</div>
```

- [ ] **Step 2: 编写内容处理测试**

```python
# tests/test_processor.py
import json
import pytest
from src.processor import process_post, ProcessError


def test_process_answer_post():
    post = {
        "id": "12345",
        "type": "answer",
        "title": "什么是费曼学习法？",
        "content": "<p>费曼学习法的核心是<strong>用简单的语言解释复杂的概念</strong>。</p>",
        "author": "张三",
        "url": "https://www.zhihu.com/question/123/answer/456",
        "created_at": "2024-01-01",
        "voteup_count": 100,
        "collected_at": "2024-06-01",
    }

    result = process_post(post)
    assert result["id"] == "12345"
    assert result["type"] == "answer"
    assert "费曼学习法" in result["title"]
    assert "**用简单的语言解释复杂的概念**" in result["content_md"]
    assert result["author"] == "张三"
    assert result["voteup_count"] == 100


def test_process_article_post():
    post = {
        "id": "67890",
        "type": "article",
        "title": "强化学习入门指南",
        "content": "<p>强化学习是机器学习的一个分支。</p>",
        "author": "李四",
        "url": "https://zhuanlan.zhihu.com/p/67890",
        "created_at": "2024-02-01",
        "voteup_count": 50,
        "collected_at": "2024-06-15",
    }

    result = process_post(post)
    assert result["id"] == "67890"
    assert result["type"] == "article"
    assert "强化学习" in result["content_md"]


def test_process_post_strips_scripts():
    post = {
        "id": "11111",
        "type": "answer",
        "title": "测试",
        "content": "<p>正文</p><script>alert('xss')</script><style>.x{color:red}</style>",
        "author": "测试",
        "url": "https://www.zhihu.com/question/1/answer/2",
        "created_at": "2024-01-01",
        "voteup_count": 10,
        "collected_at": "2024-06-01",
    }

    result = process_post(post)
    assert "<script>" not in result["content_md"]
    assert "<style>" not in result["content_md"]
    assert "正文" in result["content_md"]


def test_process_post_empty_content():
    post = {
        "id": "22222",
        "type": "answer",
        "title": "空内容",
        "content": "",
        "author": "测试",
        "url": "https://www.zhihu.com/question/1/answer/2",
        "created_at": "2024-01-01",
        "voteup_count": 0,
        "collected_at": "2024-06-01",
    }

    result = process_post(post)
    assert result["content_md"] == ""
```

- [ ] **Step 3: 运行测试确认失败**

```bash
python -m pytest tests/test_processor.py -v
```

预期：FAIL — `ModuleNotFoundError`

- [ ] **Step 4: 实现内容处理模块**

```python
# src/processor.py
import re
import html2text


class ProcessError(Exception):
    pass


def _html_to_markdown(html_content: str) -> str:
    if not html_content:
        return ""

    # 移除 script 和 style 标签
    cleaned = re.sub(r"<script[^>]*>.*?</script>", "", html_content, flags=re.DOTALL)
    cleaned = re.sub(r"<style[^>]*>.*?</style>", "", cleaned, flags=re.DOTALL)

    h = html2text.HTML2Text()
    h.body_width = 0  # 不自动换行
    h.ignore_images = False
    h.ignore_links = False
    h.protect_links = True
    h.unicode_snob = True

    md = h.handle(cleaned)
    # 清理多余空行
    md = re.sub(r"\n{3,}", "\n\n", md)
    return md.strip()


def process_post(post: dict) -> dict:
    required_fields = ["id", "type", "title", "content", "author", "url"]
    missing = [f for f in required_fields if f not in post]
    if missing:
        raise ProcessError(f"帖子缺少必填字段: {', '.join(missing)}")

    return {
        "id": post["id"],
        "type": post["type"],
        "title": post["title"],
        "content_md": _html_to_markdown(post["content"]),
        "author": post["author"],
        "url": post["url"],
        "created_at": post.get("created_at", ""),
        "voteup_count": post.get("voteup_count", 0),
        "collected_at": post.get("collected_at", ""),
    }
```

- [ ] **Step 5: 运行测试确认通过**

```bash
python -m pytest tests/test_processor.py -v
```

预期：4 个测试全部 PASS

- [ ] **Step 6: 提交**

```bash
git add src/processor.py tests/test_processor.py tests/fixtures/
git commit -m "feat: content processor with HTML to Markdown conversion"
```

---

## Task 5: 知乎抓取模块

**Files:**
- Create: `src/scraper.py`

- [ ] **Step 1: 实现抓取模块**

```python
# src/scraper.py
import json
import os
import random
import re
import time
from typing import Optional

import requests


class ScraperError(Exception):
    pass


class ZhihuScraper:
    BASE_URL = "https://www.zhihu.com/api/v4"
    COLLECTION_URL = "https://www.zhihu.com/api/v4/collections"

    def __init__(self, cookie: str, delay_min: int = 2, delay_max: int = 5):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36",
            "Cookie": cookie,
            "Referer": "https://www.zhihu.com/",
            "X-Requested-With": "fetch",
        })
        self.delay_min = delay_min
        self.delay_max = delay_max

    def _request(self, url: str, params: dict = None) -> dict:
        delay = random.uniform(self.delay_min, self.delay_max)
        time.sleep(delay)

        resp = self.session.get(url, params=params)

        if resp.status_code == 401:
            raise ScraperError("Cookie 已失效，请更新 config.json 中的 zhihu_cookie")
        if resp.status_code == 429:
            wait = int(resp.headers.get("Retry-After", 60))
            print(f"  限流，等待 {wait} 秒后重试...")
            time.sleep(wait)
            return self._request(url, params)
        if resp.status_code != 200:
            raise ScraperError(f"请求失败: HTTP {resp.status_code}")

        return resp.json()

    def get_collection_id(self, name: str) -> Optional[str]:
        """通过收藏夹名称获取收藏夹 ID"""
        url = f"{self.BASE_URL}/people/me/collections"
        params = {"offset": 0, "limit": 20}
        data = self._request(url, params)

        for collection in data.get("data", []):
            if collection.get("title") == name:
                return str(collection["id"])

        raise ScraperError(f"未找到名为 '{name}' 的收藏夹")

    def fetch_collection_items(self, collection_id: str) -> list[dict]:
        """获取收藏夹中所有帖子的基本信息"""
        items = []
        url = f"{self.COLLECTION_URL}/{collection_id}/items"
        params = {"offset": 0, "limit": 20}

        while True:
            data = self._request(url, params)
            for item in data.get("data", []):
                content = item.get("content", {})
                post_type = "article" if "zhuanlan.zhihu.com" in content.get("url", "") else "answer"
                items.append({
                    "id": str(content.get("id", "")),
                    "type": post_type,
                    "title": content.get("title", "") or content.get("question", {}).get("title", ""),
                    "url": content.get("url", ""),
                    "excerpt": content.get("excerpt", ""),
                    "author": content.get("author", {}).get("name", ""),
                    "voteup_count": content.get("voteup_count", 0),
                    "created_at": content.get("created_time", ""),
                    "updated_at": content.get("updated_time", ""),
                })

            paging = data.get("paging", {})
            if paging.get("is_end", True):
                break
            params["offset"] += params["limit"]

        return items

    def fetch_post_detail(self, post_id: str, post_type: str) -> dict:
        """获取单篇帖子的详细内容"""
        if post_type == "article":
            url = f"{self.BASE_URL}/articles/{post_id}"
        else:
            url = f"{self.BASE_URL}/answers/{post_id}"

        data = self._request(url)
        return {
            "id": post_id,
            "type": post_type,
            "title": data.get("title", "") or data.get("question", {}).get("title", ""),
            "content": data.get("content", ""),
            "author": data.get("author", {}).get("name", ""),
            "url": data.get("url", ""),
            "created_at": data.get("created_time", ""),
            "voteup_count": data.get("voteup_count", 0),
        }

    def save_raw(self, post: dict, raw_dir: str):
        """保存原始帖子数据到 raw/ 目录"""
        os.makedirs(raw_dir, exist_ok=True)
        filepath = os.path.join(raw_dir, f"{post['id']}.json")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(post, f, ensure_ascii=False, indent=2)
```

- [ ] **Step 2: 提交**

```bash
git add src/scraper.py
git commit -m "feat: Zhihu scraper with rate limiting and retry"
```

---

## Task 6: Claude 分类模块

**Files:**
- Create: `src/categorizer.py`
- Create: `tests/test_categorizer.py`

- [ ] **Step 1: 编写分类模块测试**

```python
# tests/test_categorizer.py
import json
import pytest
from unittest.mock import patch, MagicMock
from src.categorizer import Categorizer


MOCK_CATEGORIES = [
    {
        "name": "学习方法",
        "description": "关于学习技巧、记忆方法、知识管理的内容",
        "keywords": ["费曼", "刻意练习", "记忆", "复习"]
    },
    {
        "name": "认知思维",
        "description": "关于思维方式、决策、逻辑推理的内容",
        "keywords": ["批判性思维", "逻辑", "决策", "认知偏差"]
    },
]


def test_generate_categories():
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text=json.dumps(MOCK_CATEGORIES, ensure_ascii=False))]
    mock_client.messages.create.return_value = mock_response

    categorizer = Categorizer(mock_client)
    posts = [
        {"id": "1", "title": "费曼学习法", "excerpt": "用简单语言解释复杂概念"},
        {"id": "2", "title": "批判性思维入门", "excerpt": "如何理性思考"},
    ]

    categories = categorizer.generate_categories(posts)
    assert len(categories) == 2
    assert categories[0]["name"] == "学习方法"
    assert categories[1]["name"] == "认知思维"


def test_classify_post():
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text=json.dumps({
        "topic": "学习方法",
        "reason": "讨论费曼学习法",
    }, ensure_ascii=False))]
    mock_client.messages.create.return_value = mock_response

    categorizer = Categorizer(mock_client)
    post = {"id": "1", "title": "费曼学习法详解", "excerpt": "核心是用简单语言解释"}
    categories = [{"name": "学习方法"}, {"name": "认知思维"}]

    topic, reason = categorizer.classify_post(post, categories)
    assert topic == "学习方法"
    assert "费曼" in reason


def test_classify_post_with_content():
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text=json.dumps({
        "topic": "强化学习",
        "reason": "讨论强化学习数学推导",
    }, ensure_ascii=False))]
    mock_client.messages.create.return_value = mock_response

    categorizer = Categorizer(mock_client)
    post = {
        "id": "2",
        "title": "Q-learning 公式推导",
        "excerpt": "强化学习基础",
        "content_md": "Q(s,a) = r + γ * max Q(s',a')",
    }
    categories = [{"name": "强化学习"}, {"name": "学习方法"}]

    topic, reason = categorizer.classify_post(post, categories)
    assert topic == "强化学习"
```

- [ ] **Step 2: 运行测试确认失败**

```bash
python -m pytest tests/test_categorizer.py -v
```

预期：FAIL — `ModuleNotFoundError`

- [ ] **Step 3: 实现分类模块**

```python
# src/categorizer.py
import json


CATEGORIZE_SYSTEM_PROMPT = """你是一个知识分类专家。你的任务是分析知乎帖子内容，将其归类到合适的话题分类中。

要求：
1. 分类要具体有意义，不要太宽泛（如"其他"）
2. 分类数量控制在 5-10 个
3. 每个分类要有明确的描述和关键词
4. 分类之间要有清晰的界限，不要重叠

请以 JSON 数组格式返回分类列表，每个分类包含：
- name: 分类名称
- description: 分类描述
- keywords: 关键词列表

只返回 JSON，不要有其他内容。"""


CLASSIFY_SYSTEM_PROMPT = """你是一个知识分类专家。根据给定的帖子内容和已有分类列表，将帖子归类到最合适的分类中。

要求：
1. 选择最匹配的分类
2. 简要说明分类理由

请以 JSON 格式返回：
- topic: 分类名称
- reason: 分类理由

只返回 JSON，不要有其他内容。"""


class Categorizer:
    def __init__(self, client):
        self.client = client

    def generate_categories(self, posts: list[dict]) -> list[dict]:
        """根据帖子列表生成分类体系"""
        summaries = []
        for post in posts[:50]:  # 最多取前50篇用于分析
            title = post.get("title", "")
            excerpt = post.get("excerpt", "")[:200]
            summaries.append(f"- {title}: {excerpt}")

        user_prompt = "以下是知乎收藏的帖子标题和摘要：\n\n" + "\n".join(summaries)

        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            system=CATEGORIZE_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )

        text = response.content[0].text
        # 尝试提取 JSON
        text = text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            text = text.rsplit("```", 1)[0]

        return json.loads(text)

    def classify_post(self, post: dict, categories: list[dict]) -> tuple[str, str]:
        """将单篇帖子分类"""
        category_names = [c["name"] for c in categories]
        category_desc = "\n".join(f"- {c['name']}: {c.get('description', '')}" for c in categories)

        title = post.get("title", "")
        excerpt = post.get("excerpt", "")[:300]
        content = post.get("content_md", "")[:500]

        user_prompt = f"""已有分类：
{category_desc}

帖子信息：
标题：{title}
摘要：{excerpt}
内容片段：{content}

请将此帖子归类到最合适的分类中。"""

        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            system=CLASSIFY_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )

        text = response.content[0].text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            text = text.rsplit("```", 1)[0]

        result = json.loads(text)
        return result["topic"], result["reason"]
```

- [ ] **Step 4: 运行测试确认通过**

```bash
python -m pytest tests/test_categorizer.py -v
```

预期：3 个测试全部 PASS

- [ ] **Step 5: 提交**

```bash
git add src/categorizer.py tests/test_categorizer.py
git commit -m "feat: Claude-powered categorization module"
```

---

## Task 7: 文章生成模块

**Files:**
- Create: `src/generator.py`
- Create: `tests/test_generator.py`

- [ ] **Step 1: 编写文章生成测试**

```python
# tests/test_generator.py
import pytest
from unittest.mock import patch, MagicMock
from src.generator import ArticleGenerator


MOCK_ARTICLE = """# 费曼学习法

## 概述
> 费曼学习法是一种通过简化表达来加深理解的学习方法，由诺贝尔物理学奖得主理查德·费曼提出。

## 基础概念
- 核心理念：用简单的语言解释复杂的概念
- 四个步骤：选择概念、教授他人、发现盲点、回顾简化
- 来源：[什么是费曼学习法？](https://www.zhihu.com/question/123/answer/456)

## 核心原理与推导
（暂无相关内容）

## 实践与应用
- 可以用在任何学科的学习中
- 建议找一个完全不懂的人来解释
- 来源：[费曼学习法实践指南](https://www.zhihu.com/question/789/answer/012)

## 进阶内容
（暂无相关内容）

## 常见误区与勘误
（暂无待确认内容）

## 参考资料汇总
- [什么是费曼学习法？](https://www.zhihu.com/question/123/answer/456) - 张三
- [费曼学习法实践指南](https://www.zhihu.com/question/789/answer/012) - 李四"""


def test_generate_article():
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text=MOCK_ARTICLE)]
    mock_client.messages.create.return_value = mock_response

    generator = ArticleGenerator(mock_client)
    posts = [
        {
            "id": "1",
            "title": "什么是费曼学习法？",
            "content_md": "费曼学习法的核心是用简单的语言解释复杂的概念。",
            "author": "张三",
            "url": "https://www.zhihu.com/question/123/answer/456",
        },
        {
            "id": "2",
            "title": "费曼学习法实践指南",
            "content_md": "实践中，建议找一个完全不懂的人来解释概念。",
            "author": "李四",
            "url": "https://www.zhihu.com/question/789/answer/012",
        },
    ]

    result = generator.generate_article("学习方法", posts)
    assert "# 费曼学习法" in result
    assert "概述" in result
    assert "基础概念" in result
    assert "参考资料汇总" in result


def test_generate_article_with_errata():
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text=MOCK_ARTICLE.replace(
        "（暂无待确认内容）",
        "- [待确认] 原帖提到费曼学习法只有三个步骤，但常见表述为四个步骤。请确认。"
    ))]
    mock_client.messages.create.return_value = mock_response

    generator = ArticleGenerator(mock_client)
    posts = [
        {
            "id": "1",
            "title": "什么是费曼学习法？",
            "content_md": "费曼学习法只有三个步骤。",
            "author": "张三",
            "url": "https://www.zhihu.com/question/123/answer/456",
        },
    ]

    result = generator.generate_article("学习方法", posts)
    assert "待确认" in result
    assert "四个步骤" in result


def test_update_article():
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text=MOCK_ARTICLE)]
    mock_client.messages.create.return_value = mock_response

    generator = ArticleGenerator(mock_client)
    existing_article = "# 费曼学习法\n\n## 概述\n> 简介\n\n## 基础概念\n（暂无相关内容）"
    new_posts = [
        {
            "id": "3",
            "title": "费曼学习法新发现",
            "content_md": "最新研究表明费曼学习法对长期记忆有显著帮助。",
            "author": "王五",
            "url": "https://www.zhihu.com/question/111/answer/222",
        },
    ]

    result = generator.update_article("学习方法", existing_article, new_posts)
    assert len(result) > len(existing_article)


def test_generate_index():
    generator = ArticleGenerator(MagicMock())
    articles = [
        {"name": "费曼学习法.md", "summary": "通过简化表达加深理解的学习方法"},
        {"name": "刻意练习.md", "summary": "有目的的重复练习，突破能力瓶颈"},
    ]

    result = generator.generate_index("学习方法", "关于学习技巧和方法的内容", articles)
    assert "# 学习方法" in result
    assert "费曼学习法" in result
    assert "刻意练习" in result
```

- [ ] **Step 2: 运行测试确认失败**

```bash
python -m pytest tests/test_generator.py -v
```

预期：FAIL — `ModuleNotFoundError`

- [ ] **Step 3: 实现文章生成模块**

```python
# src/generator.py
import os
from datetime import datetime


GENERATE_SYSTEM_PROMPT = """你是一个知识整理专家。你的任务是将多篇关于同一主题的知乎帖子整合成一篇系统化的学习文章。

要求：
1. 文章结构必须包含：概述、基础概念、核心原理与推导、实践与应用、进阶内容、常见误区与勘误、参考资料汇总
2. 内容按从基础到进阶的顺序组织
3. 严谨有逻辑，条理清楚
4. 忠于原文，但对可疑内容标记 [待确认]
5. 每个知识点标注来源帖子的链接
6. 如果某个章节暂无相关内容，写"（暂无相关内容）"
7. 勘误章节：发现原帖可能有误的地方，标记为"- [待确认] 描述可疑之处。请确认。"

文章格式：Markdown，使用 ## 作为章节标题，每个章节末尾用"来源：[标题](链接)"标注引用。"""


UPDATE_SYSTEM_PROMPT = """你是一个知识整理专家。你的任务是将新收藏的帖子内容补充到已有的文章中。

要求：
1. 保持已有文章的结构和风格
2. 将新内容插入到合适的章节中（基础/进阶/实践等）
3. 不要删除已有内容，只做补充
4. 新增内容标注来源链接
5. 如果新内容与已有内容矛盾，在"常见误区与勘误"中记录
6. 保持从基础到进阶的学习路径"""


class ArticleGenerator:
    def __init__(self, client):
        self.client = client

    def generate_article(self, topic: str, posts: list[dict]) -> str:
        """从多篇帖子生成一篇主题文章"""
        posts_text = []
        for i, post in enumerate(posts, 1):
            content = post.get("content_md", "")[:2000]
            posts_text.append(f"""---
帖子 {i}:
标题：{post['title']}
作者：{post['author']}
链接：{post['url']}
内容：
{content}
---""")

        user_prompt = f"""主题：{topic}

以下是该主题下的所有帖子内容：

{chr(10).join(posts_text)}

请将这些内容整合成一篇系统化的学习文章。"""

        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=8192,
            system=GENERATE_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )

        return response.content[0].text

    def update_article(self, topic: str, existing_article: str, new_posts: list[dict]) -> str:
        """将新帖子内容补充到已有文章中"""
        new_posts_text = []
        for i, post in enumerate(new_posts, 1):
            content = post.get("content_md", "")[:2000]
            new_posts_text.append(f"""---
新帖子 {i}:
标题：{post['title']}
作者：{post['author']}
链接：{post['url']}
内容：
{content}
---""")

        user_prompt = f"""主题：{topic}

现有文章：
{existing_article}

新增帖子：
{chr(10).join(new_posts_text)}

请将新增内容补充到现有文章中，保持原有结构和风格。"""

        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=8192,
            system=UPDATE_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )

        return response.content[0].text

    def generate_index(self, topic: str, description: str, articles: list[dict]) -> str:
        """生成主题索引文件"""
        articles_list = "\n".join(
            f"- [{a['name'].replace('.md', '')}]({a['name']}) — {a['summary']}"
            for a in articles
        )

        return f"""# {topic}

> {description}

## 文章列表

{articles_list}

## 最近更新

- {datetime.now().strftime('%Y-%m-%d')}: 初始化
"""

    def save_article(self, topic_dir: str, filename: str, content: str):
        """保存文章到文件"""
        os.makedirs(topic_dir, exist_ok=True)
        filepath = os.path.join(topic_dir, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

    def extract_summary(self, article_content: str) -> str:
        """从文章中提取一句话摘要"""
        for line in article_content.split("\n"):
            line = line.strip()
            if line.startswith(">") and len(line) > 5:
                return line.lstrip("> ").strip()
        return "暂无摘要"
```

- [ ] **Step 4: 运行测试确认通过**

```bash
python -m pytest tests/test_generator.py -v
```

预期：4 个测试全部 PASS

- [ ] **Step 5: 提交**

```bash
git add src/generator.py tests/test_generator.py
git commit -m "feat: article generation with learning path structure"
```

---

## Task 8: 主程序入口

**Files:**
- Create: `src/main.py`

- [ ] **Step 1: 实现主程序**

```python
# src/main.py
import json
import os
import sys

from anthropic import Anthropic

from src.config import load_config, ConfigError
from src.state import StateManager
from src.scraper import ZhihuScraper, ScraperError
from src.processor import process_post
from src.categorizer import Categorizer
from src.generator import ArticleGenerator


def print_step(msg: str):
    print(f"\n{'='*60}")
    print(f"  {msg}")
    print(f"{'='*60}")


def run_scrape(config, state, scraper):
    """抓取阶段"""
    print_step("开始抓取知乎收藏夹")

    # 获取收藏夹 ID
    print(f"\n正在查找收藏夹：{config.collection_name}")
    collection_id = scraper.get_collection_id(config.collection_name)
    print(f"  收藏夹 ID：{collection_id}")

    # 获取帖子列表
    print("\n正在获取帖子列表...")
    items = scraper.fetch_collection_items(collection_id)
    print(f"  共 {len(items)} 篇帖子")

    # 过滤已处理的
    processed_ids = state.get_processed_ids()
    new_items = [item for item in items if item["id"] not in processed_ids]
    print(f"  其中 {len(new_items)} 篇为新帖子")

    if not new_items:
        print("\n没有新帖子需要处理。")
        return []

    # 抓取新帖子详情
    print(f"\n正在抓取 {len(new_items)} 篇帖子详情...")
    new_posts = []
    for i, item in enumerate(new_items, 1):
        print(f"  [{i}/{len(new_items)}] {item['title'][:40]}...")
        try:
            detail = scraper.fetch_post_detail(item["id"], item["type"])
            detail["collected_at"] = item.get("updated_at", "")
            scraper.save_raw(detail, config.raw_dir)
            new_posts.append(detail)
        except ScraperError as e:
            print(f"    跳过：{e}")

    print(f"\n成功抓取 {len(new_posts)} 篇帖子。")
    return new_posts


def run_organize(config, state, raw_posts):
    """整理阶段"""
    print_step("开始整理内容")

    client = Anthropic(api_key=config.claude_api_key)
    categorizer = Categorizer(client)
    generator = ArticleGenerator(client)

    # 处理帖子内容
    print("\n正在转换帖子格式...")
    processed_posts = []
    for post in raw_posts:
        try:
            processed = process_post(post)
            processed_posts.append(processed)
        except Exception as e:
            print(f"  跳过帖子 {post.get('id', '?')}: {e}")

    if not processed_posts:
        print("没有可处理的帖子。")
        return

    # 生成或加载分类
    topic_map = state.get_topic_map()
    if not topic_map:
        print("\n首次运行，正在生成分类体系...")
        all_raw = []
        for f in os.listdir(config.raw_dir):
            if f.endswith(".json"):
                with open(os.path.join(config.raw_dir, f), "r", encoding="utf-8") as fp:
                    all_raw.append(json.load(fp))

        categories = categorizer.generate_categories(all_raw)
        print("\n生成的分类：")
        for cat in categories:
            print(f"  - {cat['name']}: {cat.get('description', '')}")

        # 让用户确认分类
        print("\n请检查以上分类是否合适。如需调整，请编辑 config.json 后重新运行。")
    else:
        categories = [{"name": name} for name in topic_map.keys()]

    # 分类新帖子
    print("\n正在分类新帖子...")
    for post in processed_posts:
        topic, reason = categorizer.classify_post(post, categories)
        print(f"  {post['title'][:30]}... → {topic} ({reason})")
        state.mark_processed(post["id"], topic, post["title"])

    state.save()

    # 生成文章
    print("\n正在生成/更新文章...")
    new_topic_map = state.get_topic_map()
    for topic_name, article_names in new_topic_map.items():
        topic_dir = os.path.join(config.topics_dir, topic_name)

        # 获取该主题下所有帖子
        topic_posts = []
        for pid, entry in state._data["processed"].items():
            if entry["topic"] == topic_name:
                raw_path = os.path.join(config.raw_dir, f"{pid}.json")
                if os.path.exists(raw_path):
                    with open(raw_path, "r", encoding="utf-8") as f:
                        raw = json.load(f)
                    topic_posts.append(process_post(raw))

        if not topic_posts:
            continue

        # 检查是否已有文章
        index_path = os.path.join(topic_dir, "_index.md")
        if os.path.exists(index_path):
            print(f"  更新主题：{topic_name}")
            # 读取现有文章，补充新内容
            for article_name in article_names:
                article_path = os.path.join(topic_dir, article_name)
                if os.path.exists(article_path):
                    with open(article_path, "r", encoding="utf-8") as f:
                        existing = f.read()
                    # 找出新增的帖子
                    new_posts_for_article = [
                        p for p in topic_posts
                        if state.get_post_assignment(p["id"]) == (topic_name, article_name)
                    ]
                    if new_posts_for_article:
                        updated = generator.update_article(topic_name, existing, new_posts_for_article)
                        generator.save_article(topic_dir, article_name, updated)
                        print(f"    更新：{article_name}")
        else:
            print(f"  创建主题：{topic_name}")
            os.makedirs(topic_dir, exist_ok=True)

            # 生成主文章
            article_content = generator.generate_article(topic_name, topic_posts)
            article_filename = f"{topic_name}.md"
            generator.save_article(topic_dir, article_filename, article_content)
            print(f"    创建：{article_filename}")

            # 生成索引
            summary = generator.extract_summary(article_content)
            articles_list = [{"name": article_filename, "summary": summary}]
            index_content = generator.generate_index(topic_name, f"关于{topic_name}的知识整理", articles_list)
            generator.save_article(topic_dir, "_index.md", index_content)
            print(f"    创建：_index.md")

    # 处理勘误
    pending = state.get_pending_errata()
    if pending:
        print_step("待确认的勘误")
        for errata in pending:
            print(f"\n  [{errata['id']}] 主题：{errata['topic']}")
            print(f"  帖子：{errata['post_id']}")
            print(f"  内容：{errata['description']}")
        print("\n请使用以下命令确认或忽略勘误：")
        print("  python src/main.py --resolve-errata <errata_id> [confirm|ignore]")


def main():
    import argparse

    parser = argparse.ArgumentParser(description="知乎收藏知识库整理工具")
    parser.add_argument("--config", default="config.json", help="配置文件路径")
    parser.add_argument("--scrape-only", action="store_true", help="只抓取，不整理")
    parser.add_argument("--organize-only", action="store_true", help="只整理已抓取的内容")
    parser.add_argument("--resolve-errata", nargs=2, metavar=("ERRATA_ID", "ACTION"),
                        help="确认/忽略勘误 (confirm/ignore)")
    args = parser.parse_args()

    try:
        config = load_config(args.config)
    except ConfigError as e:
        print(f"配置错误：{e}")
        sys.exit(1)

    state = StateManager()

    if args.resolve_errata:
        errata_id, action = args.resolve_errata
        if action not in ("confirm", "ignore"):
            print("action 必须是 confirm 或 ignore")
            sys.exit(1)
        state.resolve_errata(errata_id, confirmed=(action == "confirm"))
        state.save()
        print(f"勘误 {errata_id} 已{'确认' if action == 'confirm' else '忽略'}。")
        return

    if not args.organize_only:
        scraper = ZhihuScraper(
            cookie=config.zhihu_cookie,
            delay_min=config.request_delay_min,
            delay_max=config.request_delay_max,
        )
        new_posts = run_scrape(config, state, scraper)
    else:
        # 加载 raw 目录中未处理的帖子
        new_posts = []
        processed_ids = state.get_processed_ids()
        for f in os.listdir(config.raw_dir):
            if f.endswith(".json"):
                post_id = f.replace(".json", "")
                if post_id not in processed_ids:
                    with open(os.path.join(config.raw_dir, f), "r", encoding="utf-8") as fp:
                        new_posts.append(json.load(fp))

    if not args.scrape_only and new_posts:
        run_organize(config, state, new_posts)

    print_step("完成！")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 验证主程序语法**

```bash
python -c "import src.main"
```

预期：无错误输出

- [ ] **Step 3: 提交**

```bash
git add src/main.py
git commit -m "feat: main CLI entry point with scrape and organize modes"
```

---

## Task 9: 集成测试

**Files:**
- Create: `tests/test_integration.py`

- [ ] **Step 1: 编写集成测试**

```python
# tests/test_integration.py
"""集成测试：验证各模块协同工作"""
import json
import os
import pytest
from unittest.mock import patch, MagicMock

from src.config import load_config
from src.state import StateManager
from src.processor import process_post


def test_full_pipeline_with_mocks(tmp_path):
    """测试完整流程：配置→状态→处理"""
    # 创建配置
    config_data = {
        "zhihu_cookie": "test_cookie",
        "claude_api_key": "test_key",
        "collection_name": "学习",
        "request_delay_min": 0,
        "request_delay_max": 1,
        "topics_dir": str(tmp_path / "topics"),
        "raw_dir": str(tmp_path / "raw"),
    }
    config_file = tmp_path / "config.json"
    config_file.write_text(json.dumps(config_data, ensure_ascii=False))

    config = load_config(str(config_file))
    assert config.collection_name == "学习"

    # 创建状态
    state_file = tmp_path / "state.json"
    state = StateManager(str(state_file))

    # 模拟帖子数据
    post = {
        "id": "12345",
        "type": "answer",
        "title": "什么是费曼学习法？",
        "content": "<p>费曼学习法的核心是<strong>用简单的语言解释复杂的概念</strong>。</p>",
        "author": "张三",
        "url": "https://www.zhihu.com/question/123/answer/456",
        "created_at": "2024-01-01",
        "voteup_count": 100,
    }

    # 处理帖子
    processed = process_post(post)
    assert "**用简单的语言解释复杂的概念**" in processed["content_md"]

    # 保存到 raw
    os.makedirs(config.raw_dir, exist_ok=True)
    raw_path = os.path.join(config.raw_dir, f"{post['id']}.json")
    with open(raw_path, "w", encoding="utf-8") as f:
        json.dump(post, f, ensure_ascii=False, indent=2)

    # 更新状态
    state.mark_processed(post["id"], "学习方法", "费曼学习法")
    state.save()

    # 验证状态持久化
    state2 = StateManager(str(state_file))
    assert "12345" in state2.get_processed_ids()
    topic, article = state2.get_post_assignment("12345")
    assert topic == "学习方法"
    assert article == "费曼学习法"


def test_state_errata_workflow(tmp_path):
    """测试勘误流程"""
    state_file = tmp_path / "state.json"
    state = StateManager(str(state_file))

    # 添加勘误
    state.add_pending_errata("12345", "学习方法", "原文说步骤有三个，实际应该是四个")
    assert len(state.get_pending_errata()) == 1

    # 确认勘误
    errata_id = state.get_pending_errata()[0]["id"]
    state.resolve_errata(errata_id, confirmed=True)
    state.save()

    # 验证
    state2 = StateManager(str(state_file))
    assert len(state2.get_pending_errata()) == 0
```

- [ ] **Step 2: 运行集成测试**

```bash
python -m pytest tests/test_integration.py -v
```

预期：2 个测试全部 PASS

- [ ] **Step 3: 运行所有测试**

```bash
python -m pytest tests/ -v
```

预期：所有测试全部 PASS

- [ ] **Step 4: 提交**

```bash
git add tests/test_integration.py
git commit -m "test: integration tests for full pipeline"
```

---

## Task 10: 最终验证与文档

**Files:**
- Create: `README.md`

- [ ] **Step 1: 创建 README**

```markdown
# 知乎收藏知识库

自动抓取知乎收藏夹内容，分类整理成系统化的 Markdown 学习资料。

## 快速开始

1. 安装依赖：
```bash
pip install -r requirements.txt
```

2. 配置 `config.json`：
   - `zhihu_cookie`: 从浏览器开发者工具获取知乎 cookie
   - `claude_api_key`: Anthropic API key
   - `collection_name`: 收藏夹名称（默认"学习"）

3. 运行：
```bash
python src/main.py
```

## 使用模式

- 完整流程：`python src/main.py`
- 只抓取：`python src/main.py --scrape-only`
- 只整理：`python src/main.py --organize-only`
- 确认勘误：`python src/main.py --resolve-errata <id> confirm`

## 输出结构

```
topics/
├── 学习方法/
│   ├── _index.md        # 主题索引
│   └── 费曼学习法.md    # 总结文章
├── 认知思维/
│   ├── _index.md
│   └── 批判性思维.md
└── _uncategorized/
```

## 测试

```bash
pytest tests/ -v
```
```

- [ ] **Step 2: 运行完整测试套件**

```bash
cd /home/p/zhihu
python -m pytest tests/ -v --tb=short
```

预期：所有测试通过

- [ ] **Step 3: 最终提交**

```bash
git add README.md
git commit -m "docs: add README with usage instructions"
```

---

## 完成

计划包含 10 个任务，覆盖从项目初始化到最终验证的完整流程。每个任务包含具体代码和验证步骤。
