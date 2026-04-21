"""
数据采集器基类
"""

import asyncio
from abc import ABC, abstractmethod
from typing import List, Dict, Any
from dataclasses import dataclass
from datetime import datetime
import httpx
from loguru import logger


@dataclass
class HotTopicItem:
    """热点话题数据项"""
    title: str
    summary: str = ""
    url: str = ""
    source: str = ""  # weibo/zhihu/baidu
    rank: int = 0
    hot_value: int = 0  # 热度值
    created_at: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()


class BaseCollector(ABC):
    """采集器基类"""
    
    def __init__(self, name: str, url: str, update_interval: int = 10):
        self.name = name
        self.url = url
        self.update_interval = update_interval  # 分钟
        self.last_update = None
        self.items: List[HotTopicItem] = []
        
    @abstractmethod
    async def fetch(self) -> List[HotTopicItem]:
        """获取热点数据，子类必须实现"""
        pass
    
    async def collect(self) -> List[HotTopicItem]:
        """执行采集"""
        try:
            logger.info(f"[{self.name}] 开始采集...")
            self.items = await self.fetch()
            self.last_update = datetime.now()
            logger.info(f"[{self.name}] 采集完成，获取 {len(self.items)} 条热点")
            return self.items
        except Exception as e:
            logger.error(f"[{self.name}] 采集失败: {e}")
            return []
    
    def should_update(self) -> bool:
        """检查是否需要更新"""
        if self.last_update is None:
            return True
        elapsed = (datetime.now() - self.last_update).total_seconds() / 60
        return elapsed >= self.update_interval


class CollectorManager:
    """采集器管理器"""
    
    def __init__(self):
        self.collectors: Dict[str, BaseCollector] = {}
        
    def register(self, collector: BaseCollector):
        """注册采集器"""
        self.collectors[collector.name] = collector
        logger.info(f"注册采集器: {collector.name}")
        
    async def collect_all(self) -> Dict[str, List[HotTopicItem]]:
        """执行所有采集器"""
        results = {}
        tasks = []
        
        for name, collector in self.collectors.items():
            if collector.should_update():
                tasks.append(self._collect_one(name, collector))
            else:
                results[name] = collector.items
                
        if tasks:
            completed = await asyncio.gather(*tasks, return_exceptions=True)
            for name, result in completed:
                if isinstance(result, Exception):
                    logger.error(f"[{name}] 采集异常: {result}")
                    results[name] = []
                else:
                    results[name] = result
                    
        return results
    
    async def _collect_one(self, name: str, collector: BaseCollector):
        """执行单个采集器"""
        result = await collector.collect()
        return (name, result)
    
    def get_collector(self, name: str) -> BaseCollector:
        """获取指定采集器"""
        return self.collectors.get(name)
