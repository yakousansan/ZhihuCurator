import json
import pytest
from src.config import load_config, ConfigError


def test_load_config_valid(tmp_path):
    config_data = {
        "zhihu_cookie": "test_cookie",
        "api_key": "test_key",
        "api_base_url": "https://example.com/anthropic",
        "model": "test-model",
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
    assert config.api_key == "test_key"
    assert config.api_base_url == "https://example.com/anthropic"
    assert config.model == "test-model"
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
