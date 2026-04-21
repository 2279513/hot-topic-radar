"""
主应用入口
"""

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List

from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from loguru import logger

from app.config import settings
from app.models import get_db, init_db, HotTopic
from app.collectors.base import CollectorManager
from app.collectors.weibo import WeiboCollector
from app.collectors.zhihu import ZhihuCollector
from app.collectors.baidu import BaiduCollector
from app.collectors.douyin import DouyinCollector
from app.collectors.bilibili import BilibiliCollector
from app.collectors.kr36 import Kr36Collector
from app.collectors.huxiu import HuxiuCollector
from app.collectors.github import GitHubCollector
from app.collectors.maimai import MaimaiCollector
from app.analyzers.ai_analyzer import AIAnalyzer
from app.pushers.feishu import FeishuPusher

# 初始化组件
collector_manager = CollectorManager()
ai_analyzer = AIAnalyzer()
feishu_pusher = FeishuPusher()
scheduler = AsyncIOScheduler()

# 注册采集器
collector_manager.register(WeiboCollector())
collector_manager.register(ZhihuCollector())
collector_manager.register(BaiduCollector())
collector_manager.register(DouyinCollector())
collector_manager.register(BilibiliCollector())
collector_manager.register(Kr36Collector())
collector_manager.register(HuxiuCollector())
collector_manager.register(GitHubCollector())
collector_manager.register(MaimaiCollector())


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化
    logger.info("正在初始化数据库...")
    init_db()
    
    logger.info("正在启动定时任务...")
    scheduler.start()
    
    # 添加定时任务
    # 每30分钟采集一次
    scheduler.add_job(
        crawl_task,
        IntervalTrigger(minutes=settings.crawl_interval),
        id="crawl",
        name="热点采集",
        replace_existing=True
    )
    
    # 每天9:00推送
    hour, minute = settings.push_time.split(":")
    scheduler.add_job(
        daily_push_task,
        CronTrigger(hour=int(hour), minute=int(minute)),
        id="daily_push",
        name="每日推送",
        replace_existing=True
    )
    
    logger.info("定时任务已启动")
    
    yield
    
    # 关闭时清理
    logger.info("正在关闭定时任务...")
    scheduler.shutdown()


app = FastAPI(
    title="爆文热点选题雷达系统",
    description="从热点到选题的转化引擎",
    version="1.0.0",
    lifespan=lifespan
)


async def crawl_task():
    """采集任务"""
    logger.info("开始执行定时采集任务...")
    
    try:
        # 采集数据
        results = await collector_manager.collect_all()
        
        # 合并所有热点
        all_topics = []
        for source, items in results.items():
            all_topics.extend(items)
        
        logger.info(f"共采集 {len(all_topics)} 条热点")
        
        # AI 分析
        analyzed_topics = []
        for item in all_topics[:30]:  # 分析前30条，覆盖更多数据源
            try:
                analysis = await ai_analyzer.analyze(
                    title=item.title,
                    summary=item.summary,
                    source=item.source
                )
                
                analyzed_topics.append({
                    "title": item.title,
                    "summary": item.summary,
                    "url": item.url,
                    "source": item.source,
                    "rank": item.rank,
                    "hot_value": item.hot_value,
                    "grade": analysis.grade,
                    "grade_reason": analysis.grade_reason,
                    "domain": analysis.domain,
                    "domain_score": analysis.domain_score,
                    "domain_reason": analysis.domain_reason,
                    "coverage_score": analysis.coverage_score,
                    "pain_point_score": analysis.pain_point_score,
                    "information_score": analysis.information_score,
                    "spread_score": analysis.spread_score,
                    "timeliness_score": analysis.timeliness_score,
                    "total_score": analysis.total_score,
                    "angles": analysis.angles,
                    "recommended_titles": analysis.recommended_titles
                })
                
            except Exception as e:
                logger.error(f"分析热点失败 [{item.title}]: {e}")
                continue
        
        # 保存到数据库
        db = next(get_db())
        try:
            for topic in analyzed_topics:
                # 检查是否已存在（去重）
                existing = db.query(HotTopic).filter(
                    HotTopic.title == topic["title"],
                    HotTopic.source == topic["source"]
                ).first()
                
                if existing:
                    # 更新现有记录
                    existing.grade = topic["grade"]
                    existing.domain = topic["domain"]
                    existing.domain_score = topic["domain_score"]
                    existing.total_score = topic["total_score"]
                    existing.updated_at = datetime.utcnow()
                else:
                    # 创建新记录
                    db_topic = HotTopic(
                        title=topic["title"],
                        summary=topic["summary"],
                        url=topic["url"],
                        source=topic["source"],
                        source_rank=topic["rank"],
                        grade=topic["grade"],
                        grade_reason=topic["grade_reason"],
                        domain=topic["domain"],
                        domain_score=topic["domain_score"],
                        domain_reason=topic["domain_reason"],
                        coverage_score=topic["coverage_score"],
                        pain_point_score=topic["pain_point_score"],
                        information_score=topic["information_score"],
                        spread_score=topic["spread_score"],
                        timeliness_score=topic["timeliness_score"],
                        total_score=topic["total_score"],
                        angles=topic["angles"],
                        recommended_titles=topic["recommended_titles"]
                    )
                    db.add(db_topic)
            
            db.commit()
            logger.info(f"保存 {len(analyzed_topics)} 条热点到数据库")
            
        except Exception as e:
            logger.error(f"保存数据库失败: {e}")
            db.rollback()
        finally:
            db.close()
        
        # 检查是否需要紧急推送（S级热点）
        s_grade_topics = [t for t in analyzed_topics if t["grade"] == "S"]
        if s_grade_topics:
            logger.info(f"发现 {len(s_grade_topics)} 条 S 级热点，触发紧急推送")
            await feishu_pusher.push_topics(s_grade_topics, push_type="urgent")
        
    except Exception as e:
        logger.error(f"采集任务执行失败: {e}")


async def daily_push_task():
    """每日推送任务"""
    logger.info("开始执行每日推送任务...")
    
    try:
        db = next(get_db())
        
        # 获取今日未推送的热点
        from datetime import timedelta
        
        yesterday = datetime.utcnow() - timedelta(hours=24)
        topics = db.query(HotTopic).filter(
            HotTopic.created_at >= yesterday,
            HotTopic.is_pushed == 0
        ).order_by(HotTopic.total_score.desc()).limit(20).all()
        
        if topics:
            # 转换为字典列表
            topic_dicts = []
            for topic in topics:
                topic_dicts.append({
                    "title": topic.title,
                    "summary": topic.summary,
                    "url": topic.url,
                    "source": topic.source,
                    "grade": topic.grade,
                    "domain": topic.domain,
                    "domain_score": topic.domain_score,
                    "total_score": topic.total_score,
                    "angles": topic.angles,
                    "recommended_titles": topic.recommended_titles
                })
                
                # 标记为已推送
                topic.is_pushed = 1
            
            db.commit()
            
            # 推送到飞书
            await feishu_pusher.push_topics(topic_dicts, push_type="daily")
            
        else:
            logger.info("今日没有新热点需要推送")
            
        db.close()
        
    except Exception as e:
        logger.error(f"每日推送任务失败: {e}")


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "爆文热点选题雷达系统",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/api/topics")
async def get_topics(
    domain: str = None,
    grade: str = None,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """获取热点列表"""
    query = db.query(HotTopic)
    
    if domain:
        query = query.filter(HotTopic.domain == domain)
    if grade:
        query = query.filter(HotTopic.grade == grade)
    
    topics = query.order_by(HotTopic.total_score.desc()).limit(limit).all()
    
    return {
        "total": len(topics),
        "topics": [
            {
                "id": t.id,
                "title": t.title,
                "summary": t.summary,
                "url": t.url,
                "source": t.source,
                "grade": t.grade,
                "domain": t.domain,
                "domain_score": t.domain_score,
                "total_score": t.total_score,
                "angles": t.angles,
                "recommended_titles": t.recommended_titles,
                "created_at": t.created_at.isoformat() if t.created_at else None
            }
            for t in topics
        ]
    }


@app.post("/api/crawl")
async def trigger_crawl(background_tasks: BackgroundTasks):
    """手动触发采集"""
    background_tasks.add_task(crawl_task)
    return {"message": "采集任务已触发"}


@app.post("/api/push")
async def trigger_push(background_tasks: BackgroundTasks):
    """手动触发推送"""
    background_tasks.add_task(daily_push_task)
    return {"message": "推送任务已触发"}


@app.get("/api/stats")
async def get_stats(db: Session = Depends(get_db)):
    """获取统计信息"""
    from sqlalchemy import func
    
    total_topics = db.query(HotTopic).count()
    
    domain_stats = db.query(
        HotTopic.domain,
        func.count(HotTopic.id).label("count")
    ).group_by(HotTopic.domain).all()
    
    grade_stats = db.query(
        HotTopic.grade,
        func.count(HotTopic.id).label("count")
    ).group_by(HotTopic.grade).all()
    
    return {
        "total_topics": total_topics,
        "domain_stats": {d.domain: d.count for d in domain_stats},
        "grade_stats": {g.grade: g.count for g in grade_stats}
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)