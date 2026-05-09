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


def test_classify_post_uses_content_md_when_no_excerpt():
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text=json.dumps({
        "topic": "强化学习",
        "reason": "讨论强化学习",
    }, ensure_ascii=False))]
    mock_client.messages.create.return_value = mock_response

    categorizer = Categorizer(mock_client)
    post = {
        "id": "2",
        "title": "Q-learning 公式推导",
        "content_md": "Q(s,a) = r + γ * max Q(s',a') 这是强化学习的基础公式",
    }
    categories = [{"name": "强化学习"}, {"name": "学习方法"}]

    topic, reason = categorizer.classify_post(post, categories)
    assert topic == "强化学习"


def test_classify_batch():
    mock_client = MagicMock()
    batch_result = [
        {"id": 1, "topic": "学习方法", "reason": "讨论学习法", "needs_new_category": False},
        {"id": 2, "topic": "强化学习", "reason": "讨论RL", "needs_new_category": False},
    ]
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text=json.dumps(batch_result, ensure_ascii=False))]
    mock_client.messages.create.return_value = mock_response

    categorizer = Categorizer(mock_client)
    posts = [
        {"id": "1", "title": "费曼学习法", "excerpt": "用简单语言解释"},
        {"id": "2", "title": "Q-learning", "excerpt": "强化学习基础"},
    ]
    categories = [{"name": "学习方法"}, {"name": "强化学习"}]

    results = categorizer.classify_batch(posts, categories)
    assert len(results) == 2
    assert results[0][0] == "学习方法"
    assert results[0][2] is False
    assert results[1][0] == "强化学习"
    assert results[1][2] is False


def test_classify_batch_needs_new_category():
    mock_client = MagicMock()
    batch_result = [
        {"id": 1, "topic": "学习方法", "reason": "勉强归类", "needs_new_category": True},
        {"id": 2, "topic": "强化学习", "reason": "讨论RL", "needs_new_category": False},
    ]
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text=json.dumps(batch_result, ensure_ascii=False))]
    mock_client.messages.create.return_value = mock_response

    categorizer = Categorizer(mock_client)
    posts = [
        {"id": "1", "title": "量子计算入门", "excerpt": "量子比特和量子门"},
        {"id": "2", "title": "Q-learning", "excerpt": "强化学习基础"},
    ]
    categories = [{"name": "学习方法"}, {"name": "强化学习"}]

    results = categorizer.classify_batch(posts, categories)
    assert results[0][2] is True
    assert results[1][2] is False


def test_suggest_new_categories():
    mock_client = MagicMock()
    new_cats = [
        {"name": "量子计算", "description": "量子计算和量子信息相关内容", "keywords": ["量子比特", "量子门"]},
    ]
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text=json.dumps(new_cats, ensure_ascii=False))]
    mock_client.messages.create.return_value = mock_response

    categorizer = Categorizer(mock_client)
    posts = [{"id": "1", "title": "量子计算入门", "excerpt": "量子比特和量子门"}]
    existing = [{"name": "学习方法"}, {"name": "强化学习"}]

    result = categorizer.suggest_new_categories(posts, existing)
    assert len(result) == 1
    assert result[0]["name"] == "量子计算"


def test_parse_json_strips_markdown():
    text = '```json\n[{"name": "test"}]\n```'
    result = Categorizer._parse_json(text)
    assert result == [{"name": "test"}]


def test_parse_json_handles_raw():
    text = '[{"name": "test"}]'
    result = Categorizer._parse_json(text)
    assert result == [{"name": "test"}]
