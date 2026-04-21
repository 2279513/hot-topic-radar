# 爆文热点选题雷达系统

## 项目简介

从热点到选题的转化引擎——输入全网热点信号，输出经过AI分级、过滤、角度建议的可执行选题。

## 功能特性

- 多垂直领域热点采集（科技/职场/情感）
- AI 智能分级（S/A/B/长尾）
- 领域匹配度评分
- 差异化选题角度推荐
- 飞书定时推送
- 历史爆文库

## 技术栈

- Python 3.10+
- FastAPI
- SQLite
- asyncio + httpx
- APScheduler
- OpenAI-compatible API (Kimi)

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 文件，填入你的 API 密钥
```

### 3. 初始化数据库

```bash
python scripts/init_db.py
```

### 4. 启动服务

```bash
python main.py
```

## 项目结构

```
hot-topic-radar/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI 主应用
│   ├── config.py            # 配置管理
│   ├── models.py            # 数据模型
│   ├── collectors/          # 数据采集器
│   │   ├── __init__.py
│   │   ├── base.py          # 采集器基类
│   │   ├── weibo.py         # 微博热榜
│   │   ├── zhihu.py         # 知乎热榜
│   │   └── baidu.py         # 百度热榜
│   ├── analyzers/           # AI 分析模块
│   │   ├── __init__.py
│   │   └── ai_analyzer.py   # AI 分级、分类、角度推荐
│   └── pushers/             # 推送模块
│       ├── __init__.py
│       └── feishu.py        # 飞书推送
├── scripts/
│   └── init_db.py           # 数据库初始化
├── data/                    # 数据存储
│   └── hot_topics.db
├── logs/                    # 日志
├── .env.example             # 环境变量示例
├── requirements.txt         # 依赖
└── README.md                # 本文件
```

## API 文档

启动服务后访问：`http://localhost:8000/docs`

## 开发计划

### Phase 1（MVP）
- [x] 基础项目结构
- [x] 三源采集（微博/知乎/百度）
- [x] AI 分级 + 领域分类
- [x] 飞书推送
- [ ] 领域看板

### Phase 2
- [ ] 扩展至6个领域
- [ ] 爆文库
- [ ] 选题日历

### Phase 3
- [ ] Web 看板
- [ ] 竞品监控
- [ ] 自动排期

## License

MIT