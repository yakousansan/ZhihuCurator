import os
from datetime import datetime


GENERATE_SYSTEM_PROMPT = """你是一个知识整理专家。你的任务是将多篇关于同一主题的知乎帖子整合成一篇系统化的学习文章。

要求：
1. 文章结构根据内容灵活组织，典型结构包括：
   - 概述（这个主题是什么、为什么重要）
   - 核心概念与原理
   - 实践与应用
   - 进阶内容（如有）
   - 常见误区与勘误（如有争议或错误内容）
   - 参考资料汇总
2. 内容按从基础到进阶的顺序组织
3. 严谨有逻辑，条理清楚
4. 忠于原文，对可疑内容标记 [待确认]
5. 每个知识点标注来源帖子的链接
6. 如果某个章节暂无相关内容，省略该章节（不要写"暂无相关内容"）
7. 勘误章节：发现原帖可能有误的地方，标记为"- [待确认] 描述可疑之处。请确认。"

文章格式：Markdown，使用 ## 作为章节标题，每个章节末尾用"来源：[标题](链接)"标注引用。"""


UPDATE_SYSTEM_PROMPT = """你是一个知识整理专家。你的任务是将新收藏的帖子内容补充到已有的文章中。

要求：
1. 保持已有文章的结构和风格
2. 将新内容插入到合适的章节中
3. 不要删除已有内容，只做补充
4. 新增内容标注来源链接
5. 如果新内容与已有内容矛盾，在"常见误区与勘误"中记录
6. 保持从基础到进阶的学习路径"""

# 每篇帖子在 prompt 中的最大字符数
POST_CHARS_LIMIT = 2000
# 单次生成时所有帖子内容的总字符上限
TOTAL_CONTENT_LIMIT = 60000


class ArticleGenerator:
    def __init__(self, client, model="claude-sonnet-4-20250514"):
        self.client = client
        self.model = model

    def _format_posts(self, posts: list[dict], label: str = "帖子") -> str:
        """格式化帖子列表为 prompt 文本"""
        parts = []
        for i, post in enumerate(posts, 1):
            content = post.get("content_md", "")[:POST_CHARS_LIMIT]
            parts.append(f"""---
{label} {i}:
标题：{post['title']}
作者：{post['author']}
链接：{post['url']}
内容：
{content}
---""")
        return "\n".join(parts)

    def _call_ai(self, system: str, user_prompt: str, max_tokens: int = 16384) -> str:
        """调用 AI API"""
        response = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return response.content[0].text

    def generate_article(self, topic: str, posts: list[dict]) -> str:
        """从多篇帖子生成一篇主题文章"""
        # 如果帖子内容总量太大，分批处理
        total_chars = sum(len(p.get("content_md", "")) for p in posts)

        if total_chars <= TOTAL_CONTENT_LIMIT:
            return self._generate_single(topic, posts)
        else:
            return self._generate_in_batches(topic, posts)

    def _generate_single(self, topic: str, posts: list[dict]) -> str:
        """单次生成（帖子总量不大时）"""
        posts_text = self._format_posts(posts)

        user_prompt = f"""主题：{topic}

以下是该主题下的所有帖子内容：

{posts_text}

请将这些内容整合成一篇系统化的学习文章。"""

        return self._call_ai(GENERATE_SYSTEM_PROMPT, user_prompt)

    def _generate_in_batches(self, topic: str, posts: list[dict]) -> str:
        """分批生成（帖子总量太大时）"""
        # 按内容大小分批
        batches = []
        current_batch = []
        current_chars = 0

        for post in posts:
            post_chars = len(post.get("content_md", ""))
            if current_chars + post_chars > TOTAL_CONTENT_LIMIT and current_batch:
                batches.append(current_batch)
                current_batch = []
                current_chars = 0
            current_batch.append(post)
            current_chars += post_chars

        if current_batch:
            batches.append(current_batch)

        # 先生成第一批（基础内容）
        print(f"    内容较多，分 {len(batches)} 批生成...")
        first_posts_text = self._format_posts(batches[0])
        user_prompt = f"""主题：{topic}

以下是该主题下的帖子内容（第 1/{len(batches)} 批）：

{first_posts_text}

请将这些内容整合成一篇系统化的学习文章。后续还会有更多内容补充。先写好框架和基础内容。"""
        article = self._call_ai(GENERATE_SYSTEM_PROMPT, user_prompt)

        # 后续批次补充内容
        for batch_idx, batch in enumerate(batches[1:], 2):
            print(f"    生成第 {batch_idx}/{len(batches)} 批...")
            new_posts_text = self._format_posts(batch)
            user_prompt = f"""主题：{topic}

现有文章：
{article}

新增帖子（第 {batch_idx}/{len(batches)} 批）：
{new_posts_text}

请将新增内容补充到现有文章中，保持原有结构和风格。"""
            article = self._call_ai(UPDATE_SYSTEM_PROMPT, user_prompt)

        return article

    def update_article(self, topic: str, existing_article: str, new_posts: list[dict]) -> str:
        """将新帖子内容补充到已有文章中"""
        new_posts_text = self._format_posts(new_posts, label="新帖子")

        user_prompt = f"""主题：{topic}

现有文章：
{existing_article}

新增帖子：
{new_posts_text}

请将新增内容补充到现有文章中，保持原有结构和风格。"""

        return self._call_ai(UPDATE_SYSTEM_PROMPT, user_prompt)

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
