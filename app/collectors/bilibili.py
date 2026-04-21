"""
B站热榜采集器
"""

import httpx
import json
from typing import List
from app.collectors.base import BaseCollector, HotTopicItem
from loguru import logger


class BilibiliCollector(BaseCollector):
    """B站热榜采集器"""
    
    def __init__(self):
        super().__init__(
            name="bilibili",
            url="https://api.bilibili.com/x/web-interface/ranking/v2",
            update_interval=20
        )
    
    async def fetch(self) -> List[HotTopicItem]:
        """抓取B站热榜"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": "https://www.bilibili.com",
        }
        
        async with httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=30.0) as client:
            try:
                # B站热榜API
                params = {
                    "rid": "0",  # 全站
                    "type": "all",
                }
                
                response = await client.get(self.url, params=params)
                response.raise_for_status()
                
                data = response.json()
                items = []
                
                if data.get('data') and 'list' in data['data']:
                    video_list = data['data']['list']
                    
                    for idx, item_data in enumerate(video_list[:50], 1):
                        try:
                            title = item_data.get('title', '')
                            bvid = item_data.get('bvid', '')
                            url = f"https://www.bilibili.com/video/{bvid}" if bvid else ""
                            
                            # 热度值（播放量）
                            hot_value = item_data.get('stat', {}).get('view', 0)
                            
                            # 摘要
                            desc = item_data.get('desc', '')
                            
                            item = HotTopicItem(
                                title=title,
                                summary=desc[:200] if desc else "",
                                url=url,
                                source="bilibili",
                                rank=idx,
                                hot_value=hot_value
                            )
                            items.append(item)
                        except Exception as e:
                            logger.warning(f"解析B站热榜条目失败: {e}")
                            continue
                
                logger.info(f"B站热榜采集完成: {len(items)} 条")
                return items
                
            except Exception as e:
                logger.error(f"B站热榜请求失败: {e}")
                return []
    
    async def fetch_hot_search(self) -> List[HotTopicItem]:
        """抓取B站热搜榜（另一种数据源）"""
        url = "https://s.search.bilibili.com/main/hotword"
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json",
        }
        
        async with httpx.AsyncClient(headers=headers, timeout=30.0) as client:
            try:
                response = await client.get(url)
                response.raise_for_status()
                
                data = response.json()
                items = []
                
                if 'list' in data:
                    for idx, item_data in enumerate(data['list'][:50], 1):
                        try:
                            title = item_data.get('keyword', '')
                            hot_value = item_data.get('show_count', 0)
                            
                            item = HotTopicItem(
                                title=title,
                                url=f"https://search.bilibili.com/all?keyword={title}",
                                source="bilibili",
                                rank=idx,
                                hot_value=hot_value
                            )
                            items.append(item)
                        except Exception as e:
                            continue
                
                return items
            except Exception as e:
                logger.error(f"B站热搜请求失败: {e}")
                return []
