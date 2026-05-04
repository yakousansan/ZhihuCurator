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
