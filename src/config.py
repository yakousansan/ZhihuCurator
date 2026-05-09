class ConfigError(Exception):
    pass


class Config:
    def __init__(self, data):
        self.zhihu_cookie = data.get("zhihu_cookie", "")
        self.api_key = data.get("api_key", "")
        self.api_base_url = data.get("api_base_url", "")
        self.model = data.get("model", "claude-sonnet-4-20250514")
        self.collection_name = data.get("collection_name", "")
        self.collection_id = data.get("collection_id", "")
        self.request_delay_min = data.get("request_delay_min", 2)
        self.request_delay_max = data.get("request_delay_max", 5)
        self.topics_dir = data.get("topics_dir", "topics")
        self.raw_dir = data.get("raw_dir", "raw")


def load_config(path: str) -> Config:
    import json
    import os

    if not os.path.exists(path):
        raise ConfigError("配置文件不存在")

    with open(path, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            raise ConfigError("JSON 解析失败")

    required = ["zhihu_cookie", "api_key", "collection_name"]
    missing = [k for k in required if k not in data]
    if missing:
        raise ConfigError(f"缺少必填配置: {', '.join(missing)}")

    return Config(data)
