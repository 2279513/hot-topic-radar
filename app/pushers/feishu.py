"""
飞书推送模块
"""

import httpx
import json
from typing import List, Dict
from datetime import datetime
from loguru import logger

from app.config import settings, DOMAINS, GRADE_CONFIG


class FeishuPusher:
    """飞书推送器"""
    
    def __init__(self):
        self.webhook_url = settings.feishu_webhook_url
        
    async def push_topics(self, topics: List[Dict], push_type: str = "daily") -> bool:
        """推送热点话题到飞书"""
        if not topics:
            logger.info("没有话题需要推送")
            return True
        
        try:
            # 按领域分组
            domain_groups = {}
            for topic in topics:
                domain = topic.get('domain', 'other')
                if domain not in domain_groups:
                    domain_groups[domain] = []
                domain_groups[domain].append(topic)
            
            # 构建消息内容
            message = self._build_message(domain_groups, push_type)
            
            # 发送消息
            success = await self._send_message(message)
            
            if success:
                logger.info(f"飞书推送成功: {len(topics)} 条话题")
            else:
                logger.error("飞书推送失败")
                
            return success
            
        except Exception as e:
            logger.error(f"飞书推送异常: {e}")
            return False
    
    def _build_message(self, domain_groups: Dict[str, List[Dict]], push_type: str) -> Dict:
        """构建飞书消息"""
        
        # 获取当前时间
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        
        # 构建标题
        if push_type == "urgent":
            title = f"🚨 热点预警 - {now}"
        else:
            title = f"📡 每日热点雷达 - {now}"
        
        # 构建内容
        elements = []
        
        # 标题
        elements.append({
            "tag": "div",
            "text": {
                "tag": "lark_md",
                "content": f"**{title}**"
            }
        })
        
        elements.append({"tag": "hr"})
        
        # 统计信息
        total_count = sum(len(topics) for topics in domain_groups.values())
        elements.append({
            "tag": "div",
            "text": {
                "tag": "lark_md",
                "content": f"共发现 **{total_count}** 条热点，按领域分类如下："
            }
        })
        
        elements.append({"tag": "hr"})
        
        # 按领域展示
        for domain_key, topics in domain_groups.items():
            domain_name = DOMAINS.get(domain_key, {}).get('name', domain_key)
            
            # 领域标题
            elements.append({
                "tag": "div",
                "text": {
                    "tag": "lark_md",
                    "content": f"### 📌 {domain_name}领域（{len(topics)}条）"
                }
            })
            
            # 每条热点
            for idx, topic in enumerate(topics[:10], 1):  # 每个领域最多显示10条
                grade = topic.get('grade', 'B')
                grade_emoji = {"S": "🔥", "A": "⚡", "B": "📌", "longtail": "📝"}.get(grade, "📌")
                
                title_text = topic.get('title', '无标题')
                domain_score = topic.get('domain_score', 0)
                total_score = topic.get('total_score', 0)
                
                # 热点基本信息
                content = f"{grade_emoji} **{title_text}**\n"
                content += f"   分级：{grade} | 领域匹配：{domain_score}分 | 综合评分：{total_score}分\n"
                
                # 推荐角度
                angles = topic.get('angles', [])
                if angles:
                    content += f"   💡 推荐角度：{angles[0].get('content', '')}\n"
                
                # 推荐标题
                recommended_titles = topic.get('recommended_titles', [])
                if recommended_titles:
                    content += f"   📝 推荐标题：{recommended_titles[0]}\n"
                
                elements.append({
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": content
                    }
                })
                
                elements.append({"tag": "hr"})
        
        # 底部提示
        elements.append({
            "tag": "div",
            "text": {
                "tag": "lark_md",
                "content": "---\n💡 提示：点击标题可查看详情，推荐角度仅供参考，请结合实际情况调整。"
            }
        })
        
        # 构建完整消息
        message = {
            "msg_type": "interactive",
            "card": {
                "config": {
                    "wide_screen_mode": True
                },
                "header": {
                    "title": {
                        "tag": "plain_text",
                        "content": title
                    },
                    "template": "blue" if push_type == "daily" else "red"
                },
                "elements": elements
            }
        }
        
        return message
    
    async def _send_message(self, message: Dict) -> bool:
        """发送消息到飞书"""
        
        if not self.webhook_url:
            logger.warning("飞书 Webhook URL 未配置")
            return False
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(
                    self.webhook_url,
                    json=message,
                    headers={"Content-Type": "application/json"}
                )
                response.raise_for_status()
                
                result = response.json()
                if result.get('code') == 0:
                    return True
                else:
                    logger.error(f"飞书 API 返回错误: {result}")
                    return False
                    
            except Exception as e:
                logger.error(f"发送飞书消息失败: {e}")
                return False
    
    async def send_text(self, text: str) -> bool:
        """发送纯文本消息"""
        message = {
            "msg_type": "text",
            "content": {
                "text": text
            }
        }
        return await self._send_message(message)
