import json


CATEGORIZE_SYSTEM_PROMPT = """你是一个知识分类专家。你的任务是分析知乎帖子内容，将其归类到合适的话题分类中。

要求：
1. 分类要具体有意义，不要太宽泛（如"其他"）
2. 分类数量控制在 5-10 个
3. 每个分类要有明确的描述和关键词
4. 分类之间要有清晰的界限，不要重叠

请以 JSON 数组格式返回分类列表，每个分类包含：
- name: 分类名称
- description: 分类描述
- keywords: 关键词列表

只返回 JSON，不要有其他内容。"""


CLASSIFY_SYSTEM_PROMPT = """你是一个知识分类专家。根据给定的帖子内容和已有分类列表，将帖子归类到最合适的分类中。

要求：
1. 选择最匹配的分类
2. 简要说明分类理由

请以 JSON 格式返回：
- topic: 分类名称
- reason: 分类理由

只返回 JSON，不要有其他内容。"""


class Categorizer:
    def __init__(self, client, model="claude-sonnet-4-20250514"):
        self.client = client
        self.model = model

    def generate_categories(self, posts: list[dict]) -> list[dict]:
        """根据帖子列表生成分类体系"""
        summaries = []
        for post in posts[:50]:  # 最多取前50篇用于分析
            title = post.get("title", "")
            excerpt = post.get("excerpt", "")[:200]
            summaries.append(f"- {title}: {excerpt}")

        user_prompt = "以下是知乎收藏的帖子标题和摘要：\n\n" + "\n".join(summaries)

        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=CATEGORIZE_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )

        text = response.content[0].text
        # 尝试提取 JSON
        text = text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            text = text.rsplit("```", 1)[0]

        return json.loads(text)

    def classify_post(self, post: dict, categories: list[dict]) -> tuple[str, str]:
        """将单篇帖子分类"""
        category_names = [c["name"] for c in categories]
        category_desc = "\n".join(f"- {c['name']}: {c.get('description', '')}" for c in categories)

        title = post.get("title", "")
        excerpt = post.get("excerpt", "")[:300]
        content = post.get("content_md", "")[:500]

        user_prompt = f"""已有分类：
{category_desc}

帖子信息：
标题：{title}
摘要：{excerpt}
内容片段：{content}

请将此帖子归类到最合适的分类中。"""

        response = self.client.messages.create(
            model=self.model,
            max_tokens=1024,
            system=CLASSIFY_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )

        text = response.content[0].text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            text = text.rsplit("```", 1)[0]

        result = json.loads(text)
        return result["topic"], result["reason"]
