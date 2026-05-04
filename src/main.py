import json
import os
import sys

from anthropic import Anthropic

from src.config import load_config, ConfigError
from src.state import StateManager
from src.scraper import ZhihuScraper, ScraperError
from src.processor import process_post
from src.categorizer import Categorizer
from src.generator import ArticleGenerator


def print_step(msg: str):
    print(f"\n{'='*60}")
    print(f"  {msg}")
    print(f"{'='*60}")


def run_scrape(config, state, scraper):
    """抓取阶段"""
    print_step("开始抓取知乎收藏夹")

    print(f"\n正在查找收藏夹：{config.collection_name}")
    collection_id = scraper.get_collection_id(config.collection_name)
    print(f"  收藏夹 ID：{collection_id}")

    print("\n正在获取帖子列表...")
    items = scraper.fetch_collection_items(collection_id)
    print(f"  共 {len(items)} 篇帖子")

    processed_ids = state.get_processed_ids()
    new_items = [item for item in items if item["id"] not in processed_ids]
    print(f"  其中 {len(new_items)} 篇为新帖子")

    if not new_items:
        print("\n没有新帖子需要处理。")
        return []

    print(f"\n正在抓取 {len(new_items)} 篇帖子详情...")
    new_posts = []
    for i, item in enumerate(new_items, 1):
        print(f"  [{i}/{len(new_items)}] {item['title'][:40]}...")
        try:
            detail = scraper.fetch_post_detail(item["id"], item["type"])
            detail["collected_at"] = item.get("updated_at", "")
            scraper.save_raw(detail, config.raw_dir)
            new_posts.append(detail)
        except ScraperError as e:
            print(f"    跳过：{e}")

    print(f"\n成功抓取 {len(new_posts)} 篇帖子。")
    return new_posts


def run_organize(config, state, raw_posts):
    """整理阶段"""
    print_step("开始整理内容")

    client_kwargs = {"api_key": config.api_key}
    if config.api_base_url:
        client_kwargs["base_url"] = config.api_base_url
    client = Anthropic(**client_kwargs)
    categorizer = Categorizer(client, model=config.model)
    generator = ArticleGenerator(client, model=config.model)

    print("\n正在转换帖子格式...")
    processed_posts = []
    for post in raw_posts:
        try:
            processed = process_post(post)
            processed_posts.append(processed)
        except Exception as e:
            print(f"  跳过帖子 {post.get('id', '?')}: {e}")

    if not processed_posts:
        print("没有可处理的帖子。")
        return

    topic_map = state.get_topic_map()
    if not topic_map:
        print("\n首次运行，正在生成分类体系...")
        all_raw = []
        for f in os.listdir(config.raw_dir):
            if f.endswith(".json"):
                with open(os.path.join(config.raw_dir, f), "r", encoding="utf-8") as fp:
                    all_raw.append(json.load(fp))

        categories = categorizer.generate_categories(all_raw)
        print("\n生成的分类：")
        for cat in categories:
            print(f"  - {cat['name']}: {cat.get('description', '')}")

        print("\n请检查以上分类是否合适。如需调整，请编辑 config.json 后重新运行。")
    else:
        categories = [{"name": name} for name in topic_map.keys()]

    print("\n正在分类新帖子...")
    for post in processed_posts:
        topic, reason = categorizer.classify_post(post, categories)
        print(f"  {post['title'][:30]}... → {topic} ({reason})")
        state.mark_processed(post["id"], topic, post["title"])

    state.save()

    print("\n正在生成/更新文章...")
    new_topic_map = state.get_topic_map()
    for topic_name, article_names in new_topic_map.items():
        topic_dir = os.path.join(config.topics_dir, topic_name)

        topic_posts = []
        for pid, entry in state._data["processed"].items():
            if entry["topic"] == topic_name:
                raw_path = os.path.join(config.raw_dir, f"{pid}.json")
                if os.path.exists(raw_path):
                    with open(raw_path, "r", encoding="utf-8") as f:
                        raw = json.load(f)
                    topic_posts.append(process_post(raw))

        if not topic_posts:
            continue

        index_path = os.path.join(topic_dir, "_index.md")
        if os.path.exists(index_path):
            print(f"  更新主题：{topic_name}")
            for article_name in article_names:
                article_path = os.path.join(topic_dir, article_name)
                if os.path.exists(article_path):
                    with open(article_path, "r", encoding="utf-8") as f:
                        existing = f.read()
                    new_posts_for_article = [
                        p for p in topic_posts
                        if state.get_post_assignment(p["id"]) == (topic_name, article_name)
                    ]
                    if new_posts_for_article:
                        updated = generator.update_article(topic_name, existing, new_posts_for_article)
                        generator.save_article(topic_dir, article_name, updated)
                        print(f"    更新：{article_name}")
        else:
            print(f"  创建主题：{topic_name}")
            os.makedirs(topic_dir, exist_ok=True)

            article_content = generator.generate_article(topic_name, topic_posts)
            article_filename = f"{topic_name}.md"
            generator.save_article(topic_dir, article_filename, article_content)
            print(f"    创建：{article_filename}")

            summary = generator.extract_summary(article_content)
            articles_list = [{"name": article_filename, "summary": summary}]
            index_content = generator.generate_index(topic_name, f"关于{topic_name}的知识整理", articles_list)
            generator.save_article(topic_dir, "_index.md", index_content)
            print(f"    创建：_index.md")

    pending = state.get_pending_errata()
    if pending:
        print_step("待确认的勘误")
        for errata in pending:
            print(f"\n  [{errata['id']}] 主题：{errata['topic']}")
            print(f"  帖子：{errata['post_id']}")
            print(f"  内容：{errata['description']}")
        print("\n请使用以下命令确认或忽略勘误：")
        print("  python3 src/main.py --resolve-errata <errata_id> [confirm|ignore]")


def main():
    import argparse

    parser = argparse.ArgumentParser(description="知乎收藏知识库整理工具")
    parser.add_argument("--config", default="config.json", help="配置文件路径")
    parser.add_argument("--scrape-only", action="store_true", help="只抓取，不整理")
    parser.add_argument("--organize-only", action="store_true", help="只整理已抓取的内容")
    parser.add_argument("--resolve-errata", nargs=2, metavar=("ERRATA_ID", "ACTION"),
                        help="确认/忽略勘误 (confirm/ignore)")
    args = parser.parse_args()

    try:
        config = load_config(args.config)
    except ConfigError as e:
        print(f"配置错误：{e}")
        sys.exit(1)

    state = StateManager()

    if args.resolve_errata:
        errata_id, action = args.resolve_errata
        if action not in ("confirm", "ignore"):
            print("action 必须是 confirm 或 ignore")
            sys.exit(1)
        state.resolve_errata(errata_id, confirmed=(action == "confirm"))
        state.save()
        print(f"勘误 {errata_id} 已{'确认' if action == 'confirm' else '忽略'}。")
        return

    if not args.organize_only:
        scraper = ZhihuScraper(
            cookie=config.zhihu_cookie,
            delay_min=config.request_delay_min,
            delay_max=config.request_delay_max,
        )
        new_posts = run_scrape(config, state, scraper)
    else:
        new_posts = []
        processed_ids = state.get_processed_ids()
        for f in os.listdir(config.raw_dir):
            if f.endswith(".json"):
                post_id = f.replace(".json", "")
                if post_id not in processed_ids:
                    with open(os.path.join(config.raw_dir, f), "r", encoding="utf-8") as fp:
                        new_posts.append(json.load(fp))

    if not args.scrape_only and new_posts:
        run_organize(config, state, new_posts)

    print_step("完成！")


if __name__ == "__main__":
    main()
