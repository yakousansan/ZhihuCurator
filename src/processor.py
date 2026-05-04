import re
import html2text


class ProcessError(Exception):
    pass


def _html_to_markdown(html_content: str) -> str:
    if not html_content:
        return ""

    # 移除 script 和 style 标签
    cleaned = re.sub(r"<script[^>]*>.*?</script>", "", html_content, flags=re.DOTALL)
    cleaned = re.sub(r"<style[^>]*>.*?</style>", "", cleaned, flags=re.DOTALL)

    h = html2text.HTML2Text()
    h.body_width = 0  # 不自动换行
    h.ignore_images = False
    h.ignore_links = False
    h.protect_links = True
    h.unicode_snob = True

    md = h.handle(cleaned)
    # 清理多余空行
    md = re.sub(r"\n{3,}", "\n\n", md)
    return md.strip()


def process_post(post: dict) -> dict:
    required_fields = ["id", "type", "title", "content", "author", "url"]
    missing = [f for f in required_fields if f not in post]
    if missing:
        raise ProcessError(f"帖子缺少必填字段: {', '.join(missing)}")

    return {
        "id": post["id"],
        "type": post["type"],
        "title": post["title"],
        "content_md": _html_to_markdown(post["content"]),
        "author": post["author"],
        "url": post["url"],
        "created_at": post.get("created_at", ""),
        "voteup_count": post.get("voteup_count", 0),
        "collected_at": post.get("collected_at", ""),
    }
