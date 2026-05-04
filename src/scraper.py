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
