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


def test_generate_article_batch():
    """测试当内容总量超过限制时，分批生成"""
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text=MOCK_ARTICLE)]
    mock_client.messages.create.return_value = mock_response

    generator = ArticleGenerator(mock_client)

    # 创建大量帖子，使总内容超过 TOTAL_CONTENT_LIMIT
    posts = []
    for i in range(20):
        posts.append({
            "id": str(i),
            "title": f"帖子 {i}",
            "content_md": "A" * 4000,  # 每篇 4000 字符
            "author": "作者",
            "url": f"https://example.com/{i}",
        })

    result = generator.generate_article("测试主题", posts)
    assert len(result) > 0
    # 应该调用了多次 API（分批）
    assert mock_client.messages.create.call_count >= 2
