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
