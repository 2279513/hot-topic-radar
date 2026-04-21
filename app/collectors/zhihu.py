"""
知乎热榜采集器
"""

import httpx
import json
from typing import List
from app.collectors.base import BaseCollector, HotTopicItem
from loguru import logger


class ZhihuCollector(BaseCollector):
    """知乎热榜采集器"""
    
    def __init__(self):
        super().__init__(
            name="zhihu",
            url="https://www.zhihu.com/api/v3/feed/topstory/hot-lists/total",
            update_interval=15
        )
    
    async def fetch(self) -> List[HotTopicItem]:
        """抓取知乎热榜"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": "https://www.zhihu.com/hot",
        }
        
        async with httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=30.0) as client:
            try:
                response = await client.get(self.url)
                response.raise_for_status()
                
                data = response.json()
                items = []
                
                if 'data' in data:
                    for idx, item_data in enumerate(data['data'][:50], 1):
                        try:
                            target = item_data.get('target', {})
                            title = target.get('title', '')
                            url = target.get('url', '')
                            
                            # 提取热度值
                            detail_text = item_data.get('detail_text', '0')
                            hot_value = 0
                            try:
                                if '万' in detail_text:
                                    hot_value = int(float(detail_text.replace('万', '')) * 10000)
                                else:
                                    hot_value = int(detail_text)
                            except:
                                pass
                            
                            # 提取摘要
                            excerpt = target.get('excerpt', '')
                            
                            item = HotTopicItem(
                                title=title,
                                summary=excerpt[:200] if excerpt else "",
                                url=url,
                                source="zhihu",
                                rank=idx,
                                hot_value=hot_value
                            )
                            items.append(item)
                        except Exception as e:
                            logger.warning(f"解析知乎热榜条目失败: {e}")
                            continue
                
                logger.info(f"知乎热榜采集完成: {len(items)} 条")
                return items
                
            except Exception as e:
                logger.error(f"知乎热榜请求失败: {e}")
                return []
