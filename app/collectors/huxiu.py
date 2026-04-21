"""
虎嗅采集器
"""

import httpx
import json
from typing import List
from app.collectors.base import BaseCollector, HotTopicItem
from loguru import logger


class HuxiuCollector(BaseCollector):
    """虎嗅采集器"""
    
    def __init__(self):
        super().__init__(
            name="huxiu",
            url="https://api.huxiu.com/api/article/list",
            update_interval=30
        )
    
    async def fetch(self) -> List[HotTopicItem]:
        """抓取虎嗅热门文章"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": "https://www.huxiu.com/",
        }
        
        async with httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=30.0) as client:
            try:
                # 虎嗅文章列表API
                params = {
                    "page": "1",
                    "limit": "50",
                    "type": "hot",  # 热门文章
                }
                
                response = await client.get(self.url, params=params)
                response.raise_for_status()
                
                data = response.json()
                items = []
                
                if 'data' in data and 'list' in data['data']:
                    articles = data['data']['list']
                    
                    for idx, article in enumerate(articles[:50], 1):
                        try:
                            title = article.get('title', '')
                            url = article.get('url', '') or f"https://www.huxiu.com/article/{article.get('aid', '')}"
                            
                            # 摘要
                            summary = article.get('summary', '')
                            
                            # 热度值
                            hot_value = article.get('count', {}).get('view', 0)
                            
                            item = HotTopicItem(
                                title=title,
                                summary=summary[:200] if summary else "",
                                url=url,
                                source="huxiu",
                                rank=idx,
                                hot_value=hot_value
                            )
                            items.append(item)
                        except Exception as e:
                            logger.warning(f"解析虎嗅条目失败: {e}")
                            continue
                
                logger.info(f"虎嗅采集完成: {len(items)} 条")
                return items
                
            except Exception as e:
                logger.error(f"虎嗅请求失败: {e}")
                return []
