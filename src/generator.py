import os
from datetime import datetime


GENERATE_SYSTEM_PROMPT = """你是一个知识整理专家。你的任务是将多篇关于同一主题的知乎帖子整合成一篇系统化的学习文章。

要求：
1. 文章结构必须包含：概述、基础概念、核心原理与推导、实践与应用、进阶内容、常见误区与勘误、参考资料汇总
2. 内容按从基础到进阶的顺序组织
3. 严谨有逻辑，条理清楚
4. 忠于原文，但对可疑内容标记 [待确认]
5. 每个知识点标注来源帖子的链接
6. 如果某个章节暂无相关内容，写"（暂无相关内容）"
7. 勘误章节：发现原帖可能有误的地方，标记为"- [待确认] 描述可疑之处。请确认。"

文章格式：Markdown，使用 ## 作为章节标题，每个章节末尾用"来源：[标题](链接)"标注引用。"""


UPDATE_SYSTEM_PROMPT = """你是一个知识整理专家。你的任务是将新收藏的帖子内容补充到已有的文章中。

要求：
1. 保持已有文章的结构和风格
2. 将新内容插入到合适的章节中（基础/进阶/实践等）
3. 不要删除已有内容，只做补充
4. 新增内容标注来源链接
5. 如果新内容与已有内容矛盾，在"常见误区与勘误"中记录
6. 保持从基础到进阶的学习路径"""


class ArticleGenerator:
    def __init__(self, client, model="claude-sonnet-4-20250514"):
        self.client = client
        self.model = model

    def generate_article(self, topic: str, posts: list[dict]) -> str:
        """从多篇帖子生成一篇主题文章"""
        posts_text = []
        for i, post in enumerate(posts, 1):
            content = post.get("content_md", "")[:2000]
            posts_text.append(f"""---
帖子 {i}:
标题：{post['title']}
作者：{post['author']}
链接：{post['url']}
内容：
{content}
---""")

        user_prompt = f"""主题：{topic}

以下是该主题下的所有帖子内容：

{chr(10).join(posts_text)}

请将这些内容整合成一篇系统化的学习文章。"""

        response = self.client.messages.create(
            model=self.model,
            max_tokens=8192,
            system=GENERATE_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )

        return response.content[0].text

    def update_article(self, topic: str, existing_article: str, new_posts: list[dict]) -> str:
        """将新帖子内容补充到已有文章中"""
        new_posts_text = []
        for i, post in enumerate(new_posts, 1):
            content = post.get("content_md", "")[:2000]
            new_posts_text.append(f"""---
新帖子 {i}:
标题：{post['title']}
作者：{post['author']}
链接：{post['url']}
内容：
{content}
---""")

        user_prompt = f"""主题：{topic}

现有文章：
{existing_article}

新增帖子：
{chr(10).join(new_posts_text)}

请将新增内容补充到现有文章中，保持原有结构和风格。"""

        response = self.client.messages.create(
            model=self.model,
            max_tokens=8192,
            system=UPDATE_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )

        return response.content[0].text

    def generate_index(self, topic: str, description: str, articles: list[dict]) -> str:
        """生成主题索引文件"""
        articles_list = "\n".join(
            f"- [{a['name'].replace('.md', '')}]({a['name']}) — {a['summary']}"
            for a in articles
        )

        return f"""# {topic}

> {description}

## 文章列表

{articles_list}

## 最近更新

- {datetime.now().strftime('%Y-%m-%d')}: 初始化
"""

    def save_article(self, topic_dir: str, filename: str, content: str):
        """保存文章到文件"""
        os.makedirs(topic_dir, exist_ok=True)
        filepath = os.path.join(topic_dir, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

    def extract_summary(self, article_content: str) -> str:
        """从文章中提取一句话摘要"""
        for line in article_content.split("\n"):
            line = line.strip()
            if line.startswith(">") and len(line) > 5:
                return line.lstrip("> ").strip()
        return "暂无摘要"
