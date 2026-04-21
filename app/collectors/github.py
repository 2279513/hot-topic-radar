"""
GitHub Trending 采集器
"""

import httpx
from bs4 import BeautifulSoup
from typing import List
from app.collectors.base import BaseCollector, HotTopicItem
from loguru import logger


class GitHubCollector(BaseCollector):
    """GitHub Trending 采集器"""
    
    def __init__(self):
        super().__init__(
            name="github",
            url="https://github.com/trending",
            update_interval=60  # GitHub trending 更新较慢
        )
    
    async def fetch(self) -> List[HotTopicItem]:
        """抓取 GitHub Trending"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
        }
        
        async with httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=30.0) as client:
            try:
                response = await client.get(self.url)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.text, 'html.parser')
                items = []
                
                # GitHub trending 仓库列表
                articles = soup.find_all('article', class_='Box-row')
                
                for idx, article in enumerate(articles[:30], 1):
                    try:
                        # 提取仓库名
                        h2 = article.find('h2', class_='h3')
                        if h2:
                            a_tag = h2.find('a')
                            if a_tag:
                                repo_name = a_tag.text.strip().replace('\n', '').replace(' ', '')
                                href = a_tag.get('href', '')
                                url = f"https://github.com{href}" if href.startswith('/') else href
                                
                                # 提取描述
                                p = article.find('p', class_='col-9')
                                desc = p.text.strip() if p else ""
                                
                                # 提取星标数
                                stars_span = article.find('a', class_='Link--muted')
                                hot_value = 0
                                if stars_span:
                                    try:
                                        stars_text = stars_span.text.strip().replace(',', '')
                                        hot_value = int(stars_text)
                                    except:
                                        pass
                                
                                # 提取语言
                                lang_span = article.find('span', itemprop='programmingLanguage')
                                language = lang_span.text.strip() if lang_span else ""
                                
                                title = f"[GitHub] {repo_name}"
                                if language:
                                    title += f" ({language})"
                                
                                item = HotTopicItem(
                                    title=title,
                                    summary=desc[:200] if desc else "",
                                    url=url,
                                    source="github",
                                    rank=idx,
                                    hot_value=hot_value
                                )
                                items.append(item)
                    except Exception as e:
                        logger.warning(f"解析 GitHub Trending 条目失败: {e}")
                        continue
                
                logger.info(f"GitHub Trending 采集完成: {len(items)} 条")
                return items
                
            except Exception as e:
                logger.error(f"GitHub Trending 请求失败: {e}")
                return []
