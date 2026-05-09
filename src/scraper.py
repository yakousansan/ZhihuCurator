import json
import os
import random
import re
import time
from typing import Optional

import requests
from bs4 import BeautifulSoup


class ScraperError(Exception):
    pass


class ZhihuScraper:
    BASE_URL = "https://www.zhihu.com/api/v4"
    COLLECTIONS_MINE_URL = "https://www.zhihu.com/collections/mine"

    def __init__(self, cookie: str, delay_min: int = 2, delay_max: int = 5):
        self.session = requests.Session()
        self.cookies_dict = self._parse_cookie(cookie)
        self.delay_min = delay_min
        self.delay_max = delay_max

        # 浏览器请求头（用于 HTML 页面请求）
        self.html_headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36 Edg/128.0.0.0",
            "Connection": "keep-alive",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,"
                      "image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
            "Accept-Encoding": "gzip, deflate, br, zstd",
            "Referer": "https://www.zhihu.com/",
            "sec-ch-ua": '"Chromium";v="128", "Not;A=Brand";v="24", "Microsoft Edge";v="128"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Linux"',
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "same-site",
            "Sec-Fetch-User": "?1",
            "Upgrade-Insecure-Requests": "1",
        }

        # API 请求头（用于 JSON API 请求）
        self.api_headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36 Edg/128.0.0.0",
            "Accept": "*/*",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Referer": "https://www.zhihu.com/",
            "x-requested-with": "fetch",
            "sec-ch-ua": '"Chromium";v="128", "Not;A=Brand";v="24", "Microsoft Edge";v="128"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Linux"',
        }

    @staticmethod
    def _parse_cookie(cookie: str) -> dict:
        """解析 cookie 字符串为字典"""
        cookies_dict = {}
        for part in cookie.split(";"):
            part = part.strip()
            if "=" in part:
                key, value = part.split("=", 1)
                cookies_dict[key.strip()] = value.strip()
        return cookies_dict

    def _delay(self):
        """随机延迟"""
        time.sleep(random.uniform(self.delay_min, self.delay_max))

    def get_collection_id(self, name: str) -> Optional[str]:
        """通过收藏夹名称获取收藏夹 ID（通过抓取 HTML 页面）"""
        page_num = 1
        while page_num <= 10:  # 最多查 10 页
            self._delay()
            url = f"{self.COLLECTIONS_MINE_URL}?page={page_num}"
            resp = self.session.get(
                url, headers=self.html_headers, cookies=self.cookies_dict
            )

            if resp.status_code == 401:
                raise ScraperError("Cookie 已失效，请更新 config.json 中的 zhihu_cookie")
            if resp.status_code == 403:
                raise ScraperError("请求被拒绝 (403)，请更新 cookie 后重试")
            if resp.status_code != 200:
                raise ScraperError(f"请求失败: HTTP {resp.status_code}")

            soup = BeautifulSoup(resp.text, "html.parser")
            items = soup.find_all(class_="SelfCollectionItem")

            if not items:
                break

            for item in items:
                title_elem = item.find(class_="SelfCollectionItem-title")
                if title_elem:
                    link = title_elem.find("a")
                    if link and link.get("href"):
                        collection_title = link.get_text(strip=True)
                        if collection_title == name:
                            # 从链接中提取 ID，格式如 /collection/12345
                            href = link["href"]
                            match = re.search(r"/collection/(\d+)", href)
                            if match:
                                return match.group(1)

            page_num += 1

        raise ScraperError(f"未找到名为 '{name}' 的收藏夹")

    def fetch_collection_items(self, collection_id: str) -> list[dict]:
        """获取收藏夹中所有帖子的基本信息"""
        items = []
        offset = 0
        limit = 20

        while True:
            self._delay()
            url = f"{self.BASE_URL}/collections/{collection_id}/items"
            params = {"offset": offset, "limit": limit}

            resp = self.session.get(
                url, params=params, headers=self.api_headers, cookies=self.cookies_dict
            )

            if resp.status_code == 401:
                raise ScraperError("Cookie 已失效，请更新 config.json 中的 zhihu_cookie")
            if resp.status_code == 403:
                raise ScraperError(
                    f"收藏夹列表请求被拒绝 (403)。URL: {resp.url}\n"
                    f"响应: {resp.text[:300]}"
                )
            if resp.status_code != 200:
                raise ScraperError(f"请求失败: HTTP {resp.status_code}")

            data = resp.json()

            for item in data.get("data", []):
                content = item.get("content", {})
                post_type = (
                    "article" if "zhuanlan.zhihu.com" in content.get("url", "") else "answer"
                )
                items.append(
                    {
                        "id": str(content.get("id", "")),
                        "type": post_type,
                        "title": content.get("title", "")
                        or content.get("question", {}).get("title", ""),
                        "url": content.get("url", ""),
                        "excerpt": content.get("excerpt", ""),
                        "author": content.get("author", {}).get("name", ""),
                        "voteup_count": content.get("voteup_count", 0),
                        "created_at": content.get("created_time", ""),
                        "updated_at": content.get("updated_time", ""),
                    }
                )

            paging = data.get("paging", {})
            if paging.get("is_end", True):
                break
            offset += limit

        return items

    def fetch_post_detail(self, post_id: str, post_type: str) -> dict:
        """获取单篇帖子的详细内容"""
        self._delay()

        if post_type == "article":
            return self._fetch_article(post_id)
        else:
            return self._fetch_answer(post_id)

    def _fetch_answer(self, post_id: str) -> dict:
        """获取回答详情"""
        url = f"{self.BASE_URL}/answers/{post_id}?include=content"
        resp = self.session.get(
            url, headers=self.api_headers, cookies=self.cookies_dict
        )

        if resp.status_code == 403:
            raise ScraperError(f"获取回答详情被拒绝 (403): {post_id}")
        if resp.status_code != 200:
            raise ScraperError(f"请求失败: HTTP {resp.status_code}")

        data = resp.json()
        return {
            "id": post_id,
            "type": "answer",
            "title": data.get("title", "") or data.get("question", {}).get("title", ""),
            "content": data.get("content", ""),
            "author": data.get("author", {}).get("name", ""),
            "url": data.get("url", ""),
            "created_at": data.get("created_time", ""),
            "voteup_count": data.get("voteup_count", 0),
        }

    def _fetch_article(self, post_id: str) -> dict:
        """获取文章详情，API 失败时回退到 HTML 页面抓取"""
        # 先尝试 API
        url = f"{self.BASE_URL}/articles/{post_id}"
        resp = self.session.get(
            url, headers=self.api_headers, cookies=self.cookies_dict
        )

        if resp.status_code == 200:
            data = resp.json()
            return {
                "id": post_id,
                "type": "article",
                "title": data.get("title", ""),
                "content": data.get("content", ""),
                "author": data.get("author", {}).get("name", ""),
                "url": data.get("url", ""),
                "created_at": data.get("created_time", ""),
                "voteup_count": data.get("voteup_count", 0),
            }

        # API 返回 403，回退到 HTML 页面抓取
        return self._fetch_article_from_html(post_id)

    def _fetch_article_from_html(self, post_id: str) -> dict:
        """从 HTML 页面抓取文章内容"""
        self._delay()
        url = f"https://zhuanlan.zhihu.com/p/{post_id}"

        # 使用简化的 headers（Sec-Fetch-* 头会导致知乎返回精简页面）
        simple_headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36 Edg/128.0.0.0",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": "https://www.zhihu.com/",
        }
        resp = self.session.get(
            url, headers=simple_headers, cookies=self.cookies_dict
        )

        if resp.status_code == 403:
            raise ScraperError(f"获取文章详情被拒绝 (403): {post_id}")
        if resp.status_code != 200:
            raise ScraperError(f"请求失败: HTTP {resp.status_code}")

        soup = BeautifulSoup(resp.text, "html.parser")

        # 提取标题
        title = ""
        title_elem = soup.find("h1", class_="Post-Title")
        if not title_elem:
            title_elem = soup.find("h1")
        if title_elem:
            title = title_elem.get_text(strip=True)

        # 提取作者
        author = ""
        author_elem = soup.find("a", class_="UserLink-link")
        if author_elem:
            author = author_elem.get_text(strip=True)

        # 提取正文内容
        content = ""
        content_elem = soup.find("div", class_="Post-RichTextContainer")
        if not content_elem:
            content_elem = soup.find("div", class_="RichText")
        if content_elem:
            content = str(content_elem)
        else:
            # 从初始数据 JSON 中提取
            import re
            match = re.search(
                r'<script id="js-initialData" type="text/json">(.*?)</script>',
                resp.text,
            )
            if match:
                try:
                    init_data = json.loads(match.group(1))
                    # 在 initialState 中查找文章内容
                    state = init_data.get("initialState", {})
                    entities = state.get("entities", {})
                    articles = entities.get("articles", {})
                    article_data = articles.get(post_id, {})
                    content = article_data.get("content", "")
                    if not title:
                        title = article_data.get("title", "")
                    if not author:
                        author = article_data.get("author", {}).get("name", "")
                except (json.JSONDecodeError, KeyError):
                    pass

        if not content:
            raise ScraperError(f"无法提取文章内容: {post_id}")

        return {
            "id": post_id,
            "type": "article",
            "title": title,
            "content": content,
            "author": author,
            "url": url,
            "created_at": "",
            "voteup_count": 0,
        }

    def save_raw(self, post: dict, raw_dir: str):
        """保存原始帖子数据到 raw/ 目录"""
        os.makedirs(raw_dir, exist_ok=True)
        filepath = os.path.join(raw_dir, f"{post['id']}.json")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(post, f, ensure_ascii=False, indent=2)
