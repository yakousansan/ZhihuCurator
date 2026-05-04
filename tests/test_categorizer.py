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
