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
        "api_key": "test_key",
        "api_base_url": "",
        "model": "test-model",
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
