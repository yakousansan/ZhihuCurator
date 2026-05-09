import json
import re


CATEGORIZE_SYSTEM_PROMPT = """你是一个知识分类专家。你的任务是分析知乎帖子内容，将其归类到合适的话题分类中。

要求：
1. 分类要具体有意义，不要太宽泛（如"其他"）
2. 分类数量控制在 8-15 个（根据内容领域灵活调整）
3. 每个分类要有明确的描述和关键词
4. 分类之间要有清晰的界限，不要重叠
5. 分类名称简短（2-6个字），方便文件命名

请以 JSON 数组格式返回分类列表，每个分类包含：
- name: 分类名称
- description: 分类描述
- keywords: 关键词列表

只返回 JSON，不要有其他内容。"""


CLASSIFY_BATCH_SYSTEM_PROMPT = """你是一个知识分类专家。根据给定的帖子内容和已有分类列表，将每篇帖子归类到最合适的分类中。

要求：
1. 为每篇帖子选择最匹配的分类
2. 简要说明分类理由
3. 如果帖子内容跨多个分类，选择最主要的主题
4. 如果某篇帖子不适合任何已有分类，设置 needs_new_category 为 true

请以 JSON 数组格式返回，每个元素包含：
- id: 帖子序号（与输入一致）
- topic: 分类名称（即使 needs_new_category 为 true，也请选择最接近的分类）
- reason: 分类理由
- needs_new_category: 是否需要新建分类（true/false）

只返回 JSON 数组，不要有其他内容。"""


SUGGEST_CATEGORIES_SYSTEM_PROMPT = """你是一个知识分类专家。根据给定的帖子内容，建议 1-3 个新分类。

要求：
1. 分类要具体有意义，不要太宽泛（如"其他"）
2. 分类名称简短（2-6个字），方便文件命名
3. 每个分类要有明确的描述和关键词

请以 JSON 数组格式返回，每个分类包含：
- name: 分类名称
- description: 分类描述
- keywords: 关键词列表

只返回 JSON，不要有其他内容。"""


class Categorizer:
    def __init__(self, client, model="claude-sonnet-4-20250514"):
        self.client = client
        self.model = model

    def _extract_text(self, post: dict, max_len: int = 300) -> str:
        """从帖子中提取文本摘要，优先用 excerpt，其次用 content_md"""
        excerpt = post.get("excerpt", "")
        if excerpt:
            return excerpt[:max_len]

        content = post.get("content_md", "")
        if content:
            return content[:max_len]

        title = post.get("title", "")
        return title

    def generate_categories(self, posts: list[dict]) -> list[dict]:
        """根据帖子列表生成分类体系"""
        summaries = []
        # 均匀采样 50 篇，而非只取前 50 篇
        step = max(1, len(posts) // 50)
        sampled = posts[::step][:50]

        for post in sampled:
            title = post.get("title", "")
            text = self._extract_text(post, 200)
            summaries.append(f"- {title}: {text}")

        user_prompt = "以下是知乎收藏的帖子标题和摘要：\n\n" + "\n".join(summaries)

        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=CATEGORIZE_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )

        text = response.content[0].text.strip()
        return self._parse_json(text)

    def classify_batch(self, posts: list[dict], categories: list[dict]) -> list[tuple[str, str]]:
        """批量分类帖子，一次 API 调用处理多篇"""
        category_desc = "\n".join(
            f"- {c['name']}: {c.get('description', '')}" for c in categories
        )

        posts_text = []
        for i, post in enumerate(posts, 1):
            title = post.get("title", "")
            text = self._extract_text(post, 300)
            posts_text.append(f"{i}. 标题：{title}\n   摘要：{text}")

        user_prompt = f"""已有分类：
{category_desc}

待分类帖子：
{chr(10).join(posts_text)}

请将每篇帖子归类。"""

        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=CLASSIFY_BATCH_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )

        text = response.content[0].text.strip()
        results = self._parse_json(text)

        # 将结果映射回帖子
        classified = []
        result_map = {r["id"]: r for r in results}
        for i in range(1, len(posts) + 1):
            r = result_map.get(i, {})
            topic = r.get("topic", categories[0]["name"])
            reason = r.get("reason", "自动分类")
            needs_new = r.get("needs_new_category", False)
            classified.append((topic, reason, needs_new))

        return classified

    def suggest_new_categories(self, posts: list[dict], existing_categories: list[dict]) -> list[dict]:
        """根据不适合现有分类的帖子，建议新分类"""
        existing_names = ", ".join(c["name"] for c in existing_categories)

        summaries = []
        for post in posts[:30]:
            title = post.get("title", "")
            text = self._extract_text(post, 200)
            summaries.append(f"- {title}: {text}")

        user_prompt = f"""现有分类：{existing_names}

以下帖子不适合任何现有分类：

{chr(10).join(summaries)}

请为这些帖子建议新的分类。"""

        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=SUGGEST_CATEGORIES_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )

        text = response.content[0].text.strip()
        return self._parse_json(text)

    def classify_post(self, post: dict, categories: list[dict]) -> tuple[str, str]:
        """将单篇帖子分类（单篇模式，用于补分类）"""
        category_desc = "\n".join(
            f"- {c['name']}: {c.get('description', '')}" for c in categories
        )

        title = post.get("title", "")
        text = self._extract_text(post, 500)

        user_prompt = f"""已有分类：
{category_desc}

帖子信息：
标题：{title}
摘要：{text}

请将此帖子归类到最合适的分类中。
请以 JSON 格式返回：{{"topic": "分类名称", "reason": "分类理由"}}"""

        response = self.client.messages.create(
            model=self.model,
            max_tokens=1024,
            messages=[{"role": "user", "content": user_prompt}],
        )

        text = response.content[0].text.strip()
        result = self._parse_json(text)
        return result.get("topic", categories[0]["name"]), result.get("reason", "自动分类")

    @staticmethod
    def _parse_json(text: str):
        """容错解析 JSON，支持 markdown 代码块包裹"""
        # 去掉 markdown 代码块
        text = text.strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*\n?", "", text)
            text = re.sub(r"\n?```\s*$", "", text)
            text = text.strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # 尝试提取 JSON 数组或对象
            match = re.search(r"[\[{].*[\]}]", text, re.DOTALL)
            if match:
                return json.loads(match.group())
            raise
