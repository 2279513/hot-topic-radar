"""
36氪采集器
"""

import httpx
import json
from typing import List
from bs4 import BeautifulSoup
from app.collectors.base import BaseCollector, HotTopicItem
from loguru import logger


class Kr36Collector(BaseCollector):
    """36氪采集器"""
    
    def __init__(self):
        super().__init__(
            name="36kr",
            url="https://36kr.com/api/search-column/mainsite",
            update_interval=30
        )
    
    async def fetch(self) -> List[HotTopicItem]:
        """抓取36氪热门文章"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": "https://36kr.com/",
        }
        
        async with httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=30.0) as client:
            try:
                # 36氪热门文章API
                params = {
                    "per_page": "50",
                    "page": "1",
                }
                
                response = await client.get(self.url, params=params)
                response.raise_for_status()
                
                data = response.json()
                items = []
                
                if 'data' in data and 'items' in data['data']:
                    articles = data['data']['items']
                    
                    for idx, article in enumerate(articles[:50], 1):
                        try:
                            title = article.get('title', '')
                            url = f"https://36kr.com/p/{article.get('id', '')}"
                            
                            # 摘要
                            summary = article.get('summary', '') or article.get('excerpt', '')
                            
                            # 热度值（阅读量）
                            hot_value = article.get('counters', {}).get('view', 0)
                            
                            item = HotTopicItem(
                                title=title,
                                summary=summary[:200] if summary else "",
                                url=url,
                                source="36kr",
                                rank=idx,
                                hot_value=hot_value
                            )
                            items.append(item)
                        except Exception as e:
                            logger.warning(f"解析36氪条目失败: {e}")
                            continue
                
                logger.info(f"36氪采集完成: {len(items)} 条")
                return items
                
            except Exception as e:
                logger.error(f"36氪请求失败: {e}")
                return []
