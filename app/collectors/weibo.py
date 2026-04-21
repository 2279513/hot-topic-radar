"""
微博热榜采集器
"""

import httpx
from bs4 import BeautifulSoup
from typing import List
from app.collectors.base import BaseCollector, HotTopicItem
from loguru import logger


class WeiboCollector(BaseCollector):
    """微博热榜采集器"""
    
    def __init__(self):
        super().__init__(
            name="weibo",
            url="https://s.weibo.com/top/summary",
            update_interval=10
        )
    
    async def fetch(self) -> List[HotTopicItem]:
        """抓取微博热榜"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        }
        
        async with httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=30.0) as client:
            try:
                response = await client.get(self.url)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.text, 'html.parser')
                items = []
                
                # 微博热榜表格
                tbody = soup.find('tbody')
                if tbody:
                    rows = tbody.find_all('tr')[1:]  # 跳过表头
                    
                    for idx, row in enumerate(rows[:50], 1):  # 取前50条
                        try:
                            # 提取标题
                            title_td = row.find('td', class_='td-02')
                            if title_td:
                                a_tag = title_td.find('a')
                                if a_tag:
                                    title = a_tag.text.strip()
                                    href = a_tag.get('href', '')
                                    url = f"https://s.weibo.com{href}" if href.startswith('/') else href
                                    
                                    # 提取热度值
                                    span = title_td.find('span')
                                    hot_value = 0
                                    if span:
                                        try:
                                            hot_text = span.text.strip()
                                            if '万' in hot_text:
                                                hot_value = int(float(hot_text.replace('万', '')) * 10000)
                                            else:
                                                hot_value = int(hot_text)
                                        except:
                                            pass
                                    
                                    item = HotTopicItem(
                                        title=title,
                                        url=url,
                                        source="weibo",
                                        rank=idx,
                                        hot_value=hot_value
                                    )
                                    items.append(item)
                        except Exception as e:
                            logger.warning(f"解析微博热榜条目失败: {e}")
                            continue
                
                logger.info(f"微博热榜采集完成: {len(items)} 条")
                return items
                
            except Exception as e:
                logger.error(f"微博热榜请求失败: {e}")
                return []
