# 知乎收藏知识库

自动抓取知乎收藏夹内容，分类整理成系统化的 Markdown 学习资料。

## 快速开始

1. 安装依赖：
```bash
pip install -r requirements.txt
```

2. 配置 `config.json`：
   - `zhihu_cookie`: 从浏览器开发者工具获取知乎 cookie
   - `claude_api_key`: Anthropic API key
   - `collection_name`: 收藏夹名称（默认"学习"）

3. 运行：
```bash
python3 src/main.py
```

## 使用模式

- 完整流程：`python3 src/main.py`
- 只抓取：`python3 src/main.py --scrape-only`
- 只整理：`python3 src/main.py --organize-only`
- 确认勘误：`python3 src/main.py --resolve-errata <id> confirm`

## 输出结构

```
topics/
├── 学习方法/
│   ├── _index.md        # 主题索引
│   └── 费曼学习法.md    # 总结文章
├── 认知思维/
│   ├── _index.md
│   └── 批判性思维.md
└── _uncategorized/
```

## 测试

```bash
python3 -m pytest tests/test_config.py tests/test_state.py tests/test_processor.py tests/test_categorizer.py tests/test_generator.py tests/test_integration.py -v
```
