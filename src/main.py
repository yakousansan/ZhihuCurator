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
    """抓取阶段，返回 (new_posts, summary)"""
    print_step("开始抓取知乎收藏夹")

    if config.collection_id:
        collection_id = config.collection_id
        print(f"\n使用配置的收藏夹 ID：{collection_id}")
    else:
        print(f"\n正在查找收藏夹：{config.collection_name}")
        collection_id = scraper.get_collection_id(config.collection_name)
        print(f"  收藏夹 ID：{collection_id}")

    print("\n正在获取帖子列表...")
    items = scraper.fetch_collection_items(collection_id)
    total_in_collection = len(items)
    print(f"  收藏夹共 {total_in_collection} 篇帖子")

    # 按类型统计收藏夹内容
    type_counts = {}
    for item in items:
        t = item["type"]
        type_counts[t] = type_counts.get(t, 0) + 1

    processed_ids = state.get_processed_ids()

    # 同时检查 raw 目录中已有的文件，避免重复抓取
    existing_raw_ids = set()
    if os.path.exists(config.raw_dir):
        existing_raw_ids = {
            f.replace(".json", "")
            for f in os.listdir(config.raw_dir)
            if f.endswith(".json")
        }
    failed_ids = state.get_failed_ids()
    known_ids = processed_ids | existing_raw_ids | failed_ids

    new_items = [item for item in items if item["id"] not in known_ids]
    already_fetched = len(existing_raw_ids - processed_ids)
    already_processed = len(processed_ids & {item["id"] for item in items})
    skipped = already_processed + already_fetched
    print(f"  已整理：{already_processed} 篇")
    print(f"  已抓取未整理：{already_fetched} 篇")
    print(f"  新帖子：{len(new_items)} 篇")

    if not new_items:
        summary = {
            "total_in_collection": total_in_collection,
            "new_fetched": 0,
            "skipped": 0,
            "failed": 0,
            "already_processed": already_processed,
            "already_fetched": already_fetched,
            "type_counts": type_counts,
            "total_processed": len(processed_ids),
            "total_in_raw": len(existing_raw_ids),
            "errors": [],
        }
        print("\n没有新帖子需要处理。")
        return [], summary

    print(f"\n正在抓取 {len(new_items)} 篇帖子详情...")
    new_posts = []
    failed = []
    for i, item in enumerate(new_items, 1):
        print(f"  [{i}/{len(new_items)}] {item['title'][:50]}...")
        try:
            detail = scraper.fetch_post_detail(item["id"], item["type"])
            detail["collected_at"] = item.get("updated_at", "")
            scraper.save_raw(detail, config.raw_dir)
            new_posts.append(detail)
        except ScraperError as e:
            failed.append({"id": item["id"], "title": item["title"], "error": str(e)})
            if "404" in str(e):
                state.add_failed_id(item["id"])
            print(f"    跳过：{e}")

    # 新抓取内容的类型统计
    new_type_counts = {}
    for post in new_posts:
        t = post["type"]
        new_type_counts[t] = new_type_counts.get(t, 0) + 1

    total_processed = len(processed_ids) + len(new_posts)
    total_in_raw = len(existing_raw_ids) + len(new_posts)
    summary = {
        "total_in_collection": total_in_collection,
        "new_fetched": len(new_posts),
        "skipped": len(failed),
        "failed": len(failed),
        "already_processed": already_processed,
        "already_fetched": already_fetched,
        "type_counts": type_counts,
        "new_type_counts": new_type_counts,
        "total_processed": total_processed,
        "total_in_raw": total_in_raw,
        "errors": failed,
    }

    # 保存失败 ID（确保 --scrape-only 模式下也能持久化）
    if failed:
        state.save()

    # 打印汇总报告
    print_scrape_summary(summary)

    return new_posts, summary


def print_scrape_summary(summary):
    """打印抓取汇总报告"""
    print_step("抓取汇总报告")
    s = summary
    print(f"""
  收藏夹总帖子数：    {s['total_in_collection']}
  本次新抓取：        {s['new_fetched']} 篇
  跳过/失败：         {s['skipped']} 篇
  已抓取未整理：      {s.get('already_fetched', 0)} 篇
  已整理：            {s['already_processed']} 篇
  raw 目录总计：      {s.get('total_in_raw', 0)} 篇

  收藏夹内容构成：""")
    for type_name, count in s["type_counts"].items():
        label = "回答" if type_name == "answer" else "文章"
        print(f"    {label}：{count} 篇")

    if s.get("new_type_counts"):
        print("\n  本次新抓取构成：")
        for type_name, count in s["new_type_counts"].items():
            label = "回答" if type_name == "answer" else "文章"
            print(f"    {label}：{count} 篇")

    if s["errors"]:
        print(f"\n  失败详情（{len(s['errors'])} 篇）：")
        for err in s["errors"]:
            print(f"    - [{err['id']}] {err['title'][:40]}...")
            print(f"      原因：{err['error']}")


CATEGORIES_FILE = "categories.json"


def _load_all_raw_posts(config):
    """加载 raw 目录中所有帖子"""
    all_raw = []
    raw_dir = config.raw_dir
    if not os.path.exists(raw_dir):
        return all_raw
    for f in os.listdir(raw_dir):
        if f.endswith(".json"):
            with open(os.path.join(raw_dir, f), "r", encoding="utf-8") as fp:
                all_raw.append(json.load(fp))
    return all_raw


def _save_categories(categories):
    """保存分类到文件供用户确认"""
    with open(CATEGORIES_FILE, "w", encoding="utf-8") as f:
        json.dump(categories, f, ensure_ascii=False, indent=2)


def _load_categories():
    """从文件加载已确认的分类"""
    if not os.path.exists(CATEGORIES_FILE):
        return None
    with open(CATEGORIES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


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

    # === 分类阶段 ===
    topic_map = state.get_topic_map()
    saved_categories = _load_categories()

    if not topic_map and not saved_categories:
        # 首次运行，生成分类并要求用户确认
        print("\n首次运行，正在生成分类体系...")
        all_raw = _load_all_raw_posts(config)
        categories = categorizer.generate_categories(all_raw)

        _save_categories(categories)
        print(f"\n分类已保存到 {CATEGORIES_FILE}，内容如下：")
        for i, cat in enumerate(categories, 1):
            print(f"  {i}. {cat['name']}: {cat.get('description', '')}")

        print(f"\n{'='*60}")
        print("  请检查分类是否合适。")
        print(f"  - 如需调整：编辑 {CATEGORIES_FILE} 后重新运行")
        print(f"  - 确认无误：重新运行即可继续")
        print(f"{'='*60}")
        return

    if saved_categories:
        categories = saved_categories
        print(f"\n使用已确认的分类（{len(categories)} 个）：")
        for cat in categories:
            print(f"  - {cat['name']}")
    else:
        categories = [{"name": name} for name in topic_map.keys()]

    # === 分类帖子（batch 模式）===
    # 找出尚未分类的帖子
    unclassified = [p for p in processed_posts if p["id"] not in state.get_processed_ids()]

    if unclassified:
        BATCH_SIZE = 20
        needs_new = False
        changed_topics = set()
        print(f"\n正在分类 {len(unclassified)} 篇帖子（每批 {BATCH_SIZE} 篇）...")
        for batch_start in range(0, len(unclassified), BATCH_SIZE):
            batch = unclassified[batch_start:batch_start + BATCH_SIZE]
            batch_num = batch_start // BATCH_SIZE + 1
            total_batches = (len(unclassified) + BATCH_SIZE - 1) // BATCH_SIZE
            print(f"  批次 {batch_num}/{total_batches}（{len(batch)} 篇）...")

            results = categorizer.classify_batch(batch, categories)
            for post, (topic, reason, flag) in zip(batch, results):
                print(f"    {post['title'][:35]}... → {topic}")
                if flag:
                    needs_new = True
                changed_topics.add(topic)

            # 仅当不需要新分类时才保存状态，避免下次无法重新分类
            if not needs_new:
                for post, (topic, reason, flag) in zip(batch, results):
                    state.mark_processed(post["id"], topic, f"{topic}.md")
        if not needs_new:
            state.save()

        # 检查是否有帖子需要新分类
        if needs_new and not saved_categories:
            print(f"\n{'='*60}")
            print("  发现有帖子不适合任何现有分类，正在生成新分类建议...")
            unclassified_posts = [p for p in unclassified if p["id"] not in state.get_processed_ids()]
            new_cats = categorizer.suggest_new_categories(unclassified_posts, categories)
            merged = categories + new_cats
            _save_categories(merged)
            print(f"\n新分类建议已保存到 {CATEGORIES_FILE}，内容如下：")
            for i, cat in enumerate(merged, 1):
                marker = " ← 新增" if i > len(categories) else ""
                print(f"  {i}. {cat['name']}: {cat.get('description', '')}{marker}")
            print(f"\n{'='*60}")
            print("  请检查新分类是否合适。")
            print(f"  - 如需调整：编辑 {CATEGORIES_FILE} 后重新运行")
            print(f"  - 确认无误：重新运行即可继续（帖子将重新分类）")
            print(f"{'='*60}")
            return
    else:
        print("\n所有帖子已分类。")
        changed_topics = set()

    # === 生成文章 ===
    # 只更新有新帖子的主题
    new_topic_map = state.get_topic_map()
    topics_to_update = {t for t in changed_topics if t in new_topic_map}
    if not topics_to_update:
        print("\n没有需要更新的文章。")
    else:
        print(f"\n正在生成/更新文章（{len(topics_to_update)} 个主题）...")
    for topic_name in topics_to_update:
        topic_dir = os.path.join(config.topics_dir, topic_name)
        article_names = new_topic_map[topic_name]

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
            print(f"  更新主题：{topic_name}（{len(topic_posts)} 篇）")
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
            print(f"  创建主题：{topic_name}（{len(topic_posts)} 篇）")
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

    # === 清理已使用的分类文件 ===
    if os.path.exists(CATEGORIES_FILE):
        os.remove(CATEGORIES_FILE)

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
        new_posts, scrape_summary = run_scrape(config, state, scraper)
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
