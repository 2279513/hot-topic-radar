"""
AI 分析模块
使用 Kimi API 进行热点分级、领域分类和选题角度推荐
"""

import json
import httpx
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from loguru import logger

from app.config import settings, DOMAINS, GRADE_CONFIG, SCORE_WEIGHTS, DOMAIN_SCORE_WEIGHTS


@dataclass
class AnalysisResult:
    """分析结果"""
    grade: str  # S/A/B/longtail
    grade_reason: str
    domain: str  # tech/career/emotion/finance/life/finance/life
    domain_score: float
    domain_reason: str
    coverage_score: float
    pain_point_score: float
    information_score: float
    spread_score: float
    timeliness_score: float
    total_score: float
    angles: List[Dict[str, str]]
    recommended_titles: List[str]


class AIAnalyzer:
    """AI 分析器"""
    
    def __init__(self):
        self.api_key = settings.kimi_api_key
        self.base_url = settings.kimi_base_url
        self.model = "kimi-for-coding"
        
    async def analyze(self, title: str, summary: str = "", source: str = "") -> AnalysisResult:
        """分析热点话题"""
        try:
            # 构建提示词
            prompt = self._build_prompt(title, summary, source)
            
            # 调用 Kimi API
            result = await self._call_api(prompt)
            
            # 解析结果
            analysis = self._parse_result(result)
            
            return analysis
            
        except Exception as e:
            logger.error(f"AI 分析失败 [{title}]: {e}")
            # 返回默认结果
            return self._default_result()
    
    def _build_prompt(self, title: str, summary: str, source: str) -> str:
        """构建分析提示词"""
        
        domains_text = "\n".join([
            f"- {key}: {value['name']}（关键词：{', '.join(value['keywords'][:8])}）"
            for key, value in DOMAINS.items()
        ])
        
        grade_text = "\n".join([
            f"- {key}: {value['name']} - {value['description']}"
            for key, value in GRADE_CONFIG.items()
        ])
        
        prompt = f"""你是一个专业的新媒体选题分析师。请对以下热点话题进行分析，输出 JSON 格式的结果。

## 热点信息
- 标题：{title}
- 摘要：{summary}
- 来源：{source}

## 分析要求

### 1. 热点分级
根据以下标准判断热点级别：
{grade_text}

### 2. 领域匹配
判断该热点属于哪个垂直领域，以及匹配度分数（0-100）：
{domains_text}

一个热点可能同时属于多个领域，请选择最匹配的一个。

### 3. 五维评分（每项0-100分）
- coverage_score: 覆盖人群（受众面大小）
- pain_point_score: 痛点/共鸣强度（情绪钩子深度）
- information_score: 信息增量（干货程度）
- spread_score: 传播场景（转发动机）
- timeliness_score: 时效窗口（热点阶段）

### 4. 选题角度推荐
为每个领域提供2-3个差异化切入角度，每个角度包含：
- type: 角度类型（如"观点+情绪"、"热点+领域"、"反观点+正情绪"）
- content: 具体角度描述
- target_domain: 目标领域

### 5. 推荐标题
为每个领域生成2个吸引人的标题。

## 输出格式
请严格按以下 JSON 格式输出，不要包含其他内容：

```json
{{
    "grade": "S/A/B/longtail",
    "grade_reason": "分级理由",
    "domain": "tech/career/emotion/finance/life",
    "domain_score": 85,
    "domain_reason": "领域匹配理由",
    "coverage_score": 80,
    "pain_point_score": 75,
    "information_score": 70,
    "spread_score": 65,
    "timeliness_score": 60,
    "total_score": 70,
    "angles": [
        {{
            "type": "角度类型",
            "content": "角度描述",
            "target_domain": "tech"
        }}
    ],
    "recommended_titles": [
        "标题1",
        "标题2"
    ]
}}
```
"""
        return prompt
    
    async def _call_api(self, prompt: str) -> str:
        """调用 Kimi API"""
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "你是一个专业的新媒体选题分析师，擅长热点分级、领域分类和选题角度推荐。请严格按要求的 JSON 格式输出。"},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 2000
        }
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.base_url}/v1/chat/completions",
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            
            data = response.json()
            return data['choices'][0]['message']['content']
    
    def _parse_result(self, result: str) -> AnalysisResult:
        """解析 API 返回结果"""
        try:
            # 提取 JSON
            import re
            json_match = re.search(r'```json\n(.*?)\n```', result, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
            else:
                json_str = result
            
            data = json.loads(json_str)
            
            # 计算总分（使用领域权重）
            domain = data.get('domain', 'tech')
            weights = DOMAIN_SCORE_WEIGHTS.get(domain, SCORE_WEIGHTS)
            
            total_score = (
                data.get('coverage_score', 0) * weights['coverage'] +
                data.get('pain_point_score', 0) * weights['pain_point'] +
                data.get('information_score', 0) * weights['information'] +
                data.get('spread_score', 0) * weights['spread'] +
                data.get('timeliness_score', 0) * weights['timeliness']
            )
            
            return AnalysisResult(
                grade=data.get('grade', 'B'),
                grade_reason=data.get('grade_reason', ''),
                domain=domain,
                domain_score=data.get('domain_score', 0),
                domain_reason=data.get('domain_reason', ''),
                coverage_score=data.get('coverage_score', 0),
                pain_point_score=data.get('pain_point_score', 0),
                information_score=data.get('information_score', 0),
                spread_score=data.get('spread_score', 0),
                timeliness_score=data.get('timeliness_score', 0),
                total_score=round(total_score, 2),
                angles=data.get('angles', []),
                recommended_titles=data.get('recommended_titles', [])
            )
            
        except Exception as e:
            logger.error(f"解析 AI 分析结果失败: {e}")
            return self._default_result()
    
    def _default_result(self) -> AnalysisResult:
        """默认分析结果"""
        return AnalysisResult(
            grade="B",
            grade_reason="分析失败，使用默认分级",
            domain="tech",
            domain_score=50,
            domain_reason="分析失败",
            coverage_score=50,
            pain_point_score=50,
            information_score=50,
            spread_score=50,
            timeliness_score=50,
            total_score=50,
            angles=[],
            recommended_titles=[]
        )
