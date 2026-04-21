"""
爆文热点选题雷达系统
配置管理模块
"""

import os
from typing import Dict, List
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """应用配置"""
    
    # API 配置
    kimi_api_key: str = Field(default="", alias="KIMI_API_KEY")
    kimi_base_url: str = Field(default="https://api.kimi.com/coding", alias="KIMI_BASE_URL")
    
    # 飞书配置
    feishu_webhook_url: str = Field(default="", alias="FEISHU_WEBHOOK_URL")
    
    # 数据库配置
    database_url: str = Field(default="sqlite:///data/hot_topics.db", alias="DATABASE_URL")
    
    # 定时任务配置
    crawl_interval: int = Field(default=30, alias="CRAWL_INTERVAL")  # 分钟
    push_time: str = Field(default="09:00", alias="PUSH_TIME")  # HH:MM
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# 全局配置实例
settings = Settings()

# 垂直领域配置
DOMAINS = {
    "tech": {
        "name": "科技",
        "keywords": ["AI", "人工智能", "芯片", "互联网", "产品", "手机", "电动车", 
                     "新能源", "算法", "大数据", "云计算", "5G", "物联网", "区块链",
                     "元宇宙", "自动驾驶", "机器人", "无人机", "开源", "编程", "开发者",
                     "GitHub", "微软", "谷歌", "苹果", "华为", "小米", "特斯拉"],
        "sources": ["36kr", "huxiu", "github"]
    },
    "career": {
        "name": "职场",
        "keywords": ["裁员", "跳槽", "薪资", "面试", "简历", "加班", "996",
                     "远程办公", "升职", "领导", "同事", "HR",
                     "35岁", "中年危机", "职业规划", "副业", "创业",
                     "脉脉", "BOSS直聘", "招聘", "求职", "离职"],
        "sources": ["maimai", "zhihu", "脉脉"]
    },
    "emotion": {
        "name": "情感",
        "keywords": ["婚姻", "恋爱", "分手", "离婚", "单身", "相亲", "出轨",
                     "家庭", "父母", "孩子", "教育", "心理", "焦虑", "抑郁",
                     "原生家庭", "社交", "人际关系", "情绪", "情感"],
        "sources": ["weibo", "zhihu", "douyin"]
    },
    "finance": {
        "name": "财经",
        "keywords": ["股市", "基金", "房地产", "宏观经济", "投资", "理财",
                     "比特币", "加密货币", "A股", "港股", "美股", "IPO",
                     "央行", "美联储", "通胀", "利率", "汇率"],
        "sources": ["36kr", "huxiu"]
    },
    "life": {
        "name": "生活方式",
        "keywords": ["家居", "旅行", "美食", "穿搭", "健身", "养生",
                     "宠物", "摄影", "手工", "园艺", "收纳", "装修",
                     "小红书", "抖音", "B站", "vlog"],
        "sources": ["douyin", "bilibili", "小红书"]
    }
}

# 热点分级配置
GRADE_CONFIG = {
    "S": {
        "name": "S级 - 突发爆点",
        "description": "全网级突发事件，多平台同时上榜",
        "response_time": "2-4小时内",
        "strategy": "速度优先，抢首发角度"
    },
    "A": {
        "name": "A级 - 趋势热点", 
        "description": "某平台持续发酵，有讨论深度",
        "response_time": "12-24小时",
        "strategy": "找差异化切入，做深度拆解"
    },
    "B": {
        "name": "B级 - 常规热点",
        "description": "可预测的周期性话题",
        "response_time": "提前1-3天布局",
        "strategy": "提前储备素材，差异化角度"
    },
    "longtail": {
        "name": "长尾选题",
        "description": "非热点但搜索/阅读需求稳定",
        "response_time": "随时",
        "strategy": "持续输出，建立搜索流量基本盘"
    }
}

# 采集器配置
COLLECTOR_CONFIG = {
    "weibo": {
        "name": "微博热榜",
        "url": "https://s.weibo.com/top/summary",
        "update_interval": 10,  # 分钟
        "enabled": True
    },
    "zhihu": {
        "name": "知乎热榜",
        "url": "https://www.zhihu.com/hot",
        "update_interval": 15,
        "enabled": True
    },
    "baidu": {
        "name": "百度热榜",
        "url": "https://top.baidu.com/board",
        "update_interval": 20,
        "enabled": True
    },
    "douyin": {
        "name": "抖音热榜",
        "url": "https://www.douyin.com/aweme/v1/web/hot/search/list/",
        "update_interval": 15,
        "enabled": True
    },
    "bilibili": {
        "name": "B站热榜",
        "url": "https://api.bilibili.com/x/web-interface/ranking/v2",
        "update_interval": 20,
        "enabled": True
    },
    "36kr": {
        "name": "36氪",
        "url": "https://36kr.com/api/search-column/mainsite",
        "update_interval": 30,
        "enabled": True
    },
    "huxiu": {
        "name": "虎嗅",
        "url": "https://api.huxiu.com/api/article/list",
        "update_interval": 30,
        "enabled": True
    },
    "github": {
        "name": "GitHub Trending",
        "url": "https://github.com/trending",
        "update_interval": 60,
        "enabled": True
    },
    "maimai": {
        "name": "脉脉热榜",
        "url": "https://maimai.cn/api/article/hot_list",
        "update_interval": 30,
        "enabled": True
    }
}

# 推送配置
PUSH_CONFIG = {
    "max_topics_per_push": 10,  # 每次推送最大条数
    "dedup_hours": 24,  # 去重时间窗口（小时）
    "min_domain_score": 30,  # 最低领域匹配分数
    "include_angles": True,  # 是否包含选题角度
    "include_titles": True,  # 是否包含推荐标题
}

# 评分权重
SCORE_WEIGHTS = {
    "coverage": 0.25,      # 覆盖人群
    "pain_point": 0.25,    # 痛点强度
    "information": 0.20,   # 信息增量
    "spread": 0.15,        # 传播场景
    "timeliness": 0.15     # 时效窗口
}

# 按领域调整的权重
DOMAIN_SCORE_WEIGHTS = {
    "tech": {
        "coverage": 0.20,
        "pain_point": 0.15,
        "information": 0.35,  # 科技领域信息增量权重更高
        "spread": 0.15,
        "timeliness": 0.15
    },
    "career": {
        "coverage": 0.25,
        "pain_point": 0.30,   # 职场领域痛点权重更高
        "information": 0.15,
        "spread": 0.15,
        "timeliness": 0.15
    },
    "emotion": {
        "coverage": 0.25,
        "pain_point": 0.35,   # 情感领域共鸣权重更高
        "information": 0.10,
        "spread": 0.20,
        "timeliness": 0.10
    },
    "finance": {
        "coverage": 0.20,
        "pain_point": 0.20,
        "information": 0.30,  # 财经领域信息增量权重较高
        "spread": 0.15,
        "timeliness": 0.15
    },
    "life": {
        "coverage": 0.30,     # 生活方式覆盖人群权重更高
        "pain_point": 0.20,
        "information": 0.15,
        "spread": 0.25,       # 传播场景权重更高
        "timeliness": 0.10
    }
}
