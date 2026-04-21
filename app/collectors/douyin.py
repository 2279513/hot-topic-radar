"""
抖音热榜采集器
"""

import httpx
import json
import re
from typing import List
from app.collectors.base import BaseCollector, HotTopicItem
from loguru import logger


class DouyinCollector(BaseCollector):
    """抖音热榜采集器"""
    
    def __init__(self):
        super().__init__(
            name="douyin",
            url="https://www.douyin.com/aweme/v1/web/hot/search/list/",
            update_interval=15
        )
    
    async def fetch(self) -> List[HotTopicItem]:
        """抓取抖音热榜"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": "https://www.douyin.com/",
        }
        
        async with httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=30.0) as client:
            try:
                # 抖音热榜API需要一些参数
                params = {
                    "device_platform": "webapp",
                    "aid": "6383",
                    "channel": "channel_pc_web",
                    "pc_client_type": "1",
                    "version_code": "170400",
                    "version_name": "17.4.0",
                    "cookie_enabled": "true",
                    "screen_width": "1920",
                    "screen_height": "1080",
                    "browser_language": "zh-CN",
                    "browser_platform": "Win32",
                    "browser_name": "Chrome",
                    "browser_version": "120.0.0.0",
                    "browser_online": "true",
                    "engine_name": "Blink",
                    "engine_version": "120.0.0.0",
                    "os_name": "Windows",
                    "os_version": "10",
                    "cpu_core_num": "8",
                    "device_memory": "8",
                    "platform": "PC",
                    "downlink": "10",
                    "effective_type": "4g",
                    "round_trip_time": "50",
                    "webid": "",
                    "msToken": "",
                }
                
                response = await client.get(self.url, params=params)
                response.raise_for_status()
                
                data = response.json()
                items = []
                
                if 'data' in data and 'word_list' in data['data']:
                    word_list = data['data']['word_list']
                    
                    for idx, item_data in enumerate(word_list[:50], 1):
                        try:
                            title = item_data.get('word', '')
                            hot_value = item_data.get('hot_value', 0)
                            
                            # 构建URL
                            url = f"https://www.douyin.com/search/{title}"
                            
                            item = HotTopicItem(
                                title=title,
                                url=url,
                                source="douyin",
                                rank=idx,
                                hot_value=hot_value
                            )
                            items.append(item)
                        except Exception as e:
                            logger.warning(f"解析抖音热榜条目失败: {e}")
                            continue
                
                logger.info(f"抖音热榜采集完成: {len(items)} 条")
                return items
                
            except Exception as e:
                logger.error(f"抖音热榜请求失败: {e}")
                return []
