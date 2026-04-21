"""
采集器模块
"""

from app.collectors.base import CollectorManager, BaseCollector, HotTopicItem
from app.collectors.weibo import WeiboCollector
from app.collectors.zhihu import ZhihuCollector
from app.collectors.baidu import BaiduCollector
from app.collectors.douyin import DouyinCollector
from app.collectors.bilibili import BilibiliCollector
from app.collectors.kr36 import Kr36Collector
from app.collectors.huxiu import HuxiuCollector
from app.collectors.github import GitHubCollector
from app.collectors.maimai import MaimaiCollector

__all__ = [
    "CollectorManager",
    "BaseCollector",
    "HotTopicItem",
    "WeiboCollector",
    "ZhihuCollector",
    "BaiduCollector",
    "DouyinCollector",
    "BilibiliCollector",
    "Kr36Collector",
    "HuxiuCollector",
    "GitHubCollector",
    "MaimaiCollector",
]