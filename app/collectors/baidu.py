"""
百度热榜采集器
"""

import httpx
import json
from typing import List
from app.collectors.base import BaseCollector, HotTopicItem
from loguru import logger


class BaiduCollector(BaseCollector):
    """百度热榜采集器"""
    
    def __init__(self):
        super().__init__(
            name="baidu",
            url="https://top.baidu.com/board",
            update_interval=20
        )
    
    async def fetch(self) -> List[HotTopicItem]:
        """抓取百度热榜"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
        }
        
        async with httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=30.0) as client:
            try:
                response = await client.get(self.url)
                response.raise_for_status()
                
                # 百度热榜数据通常在页面中的 script 标签里
                import re
                pattern = r'cardRenderData\s*=\s*({.*?});'
                match = re.search(pattern, response.text, re.DOTALL)
                
                items = []
                
                if match:
                    try:
                        data = json.loads(match.group(1))
                        
                        if 'content' in data and 'board' in data['content']:
                            boards = data['content']['board']
                            
                            for idx, item_data in enumerate(boards[:50], 1):
                                try:
                                    title = item_data.get('query', '')
                                    url = item_data.get('url', '')
                                    
                                    # 提取热度值
                                    hot_value = 0
                                    try:
                                        hot_value = int(item_data.get('hotScore', '0'))
                                    except:
                                        pass
                                    
                                    # 提取摘要
                                    desc = item_data.get('desc', '')
                                    
                                    item = HotTopicItem(
                                        title=title,
                                        summary=desc[:200] if desc else "",
                                        url=url,
                                        source="baidu",
                                        rank=idx,
                                        hot_value=hot_value
                                    )
                                    items.append(item)
                                except Exception as e:
                                    logger.warning(f"解析百度热榜条目失败: {e}")
                                    continue
                    except json.JSONDecodeError as e:
                        logger.error(f"解析百度热榜 JSON 失败: {e}")
                
                # 如果上面的方法失败，尝试备用方案
                if not items:
                    items = await self._fetch_backup(client)
                
                logger.info(f"百度热榜采集完成: {len(items)} 条")
                return items
                
            except Exception as e:
                logger.error(f"百度热榜请求失败: {e}")
                return []
    
    async def _fetch_backup(self, client: httpx.AsyncClient) -> List[HotTopicItem]:
        """备用采集方案"""
        try:
            # 尝试使用 API 端点
            api_url = "https://top.baidu.com/api/board"
            params = {
                "platform": "wise",
                "tab": "realtime",
                "tag": "全部"
            }
            
            response = await client.get(api_url, params=params)
            response.raise_for_status()
            
            data = response.json()
            items = []
            
            if 'data' in data and 'cards' in data['data']:
                cards = data['data']['cards']
                for card in cards:
                    if 'content' in card:
                        for idx, item_data in enumerate(card['content'][:50], 1):
                            try:
                                title = item_data.get('query', '')
                                url = item_data.get('url', '')
                                hot_value = int(item_data.get('hotScore', '0'))
                                
                                item = HotTopicItem(
                                    title=title,
                                    url=url,
                                    source="baidu",
                                    rank=idx,
                                    hot_value=hot_value
                                )
                                items.append(item)
                            except Exception as e:
                                continue
            
            return items
        except Exception as e:
            logger.error(f"百度热榜备用采集失败: {e}")
            return []
