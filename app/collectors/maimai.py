"""
脉脉热榜采集器
"""

import httpx
import json
from typing import List
from app.collectors.base import BaseCollector, HotTopicItem
from loguru import logger


class MaimaiCollector(BaseCollector):
    """脉脉热榜采集器"""
    
    def __init__(self):
        super().__init__(
            name="maimai",
            url="https://maimai.cn/api/article/hot_list",
            update_interval=30
        )
    
    async def fetch(self) -> List[HotTopicItem]:
        """抓取脉脉热榜"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": "https://maimai.cn/",
        }
        
        async with httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=30.0) as client:
            try:
                params = {
                    "page": "1",
                    "limit": "50",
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
                            url = f"https://maimai.cn/article/{article.get('id', '')}"
                            
                            # 摘要
                            summary = article.get('summary', '') or article.get('content', '')[:200]
                            
                            # 热度值
                            hot_value = article.get('hot', 0) or article.get('read_count', 0)
                            
                            item = HotTopicItem(
                                title=title,
                                summary=summary[:200] if summary else "",
                                url=url,
                                source="maimai",
                                rank=idx,
                                hot_value=hot_value
                            )
                            items.append(item)
                        except Exception as e:
                            logger.warning(f"解析脉脉条目失败: {e}")
                            continue
                
                logger.info(f"脉脉热榜采集完成: {len(items)} 条")
                return items
                
            except Exception as e:
                logger.error(f"脉脉热榜请求失败: {e}")
                return []
