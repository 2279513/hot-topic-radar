"""
数据模型定义
"""

from datetime import datetime
from typing import Optional, List
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, JSON, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from app.config import settings

Base = declarative_base()


class HotTopic(Base):
    """热点话题模型"""
    __tablename__ = "hot_topics"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False, index=True)
    summary = Column(Text, nullable=True)
    url = Column(String(1000), nullable=True)
    source = Column(String(50), nullable=False, index=True)  # weibo/zhihu/baidu
    source_rank = Column(Integer, nullable=True)  # 在原平台的排名
    
    # 分级信息
    grade = Column(String(10), nullable=True, index=True)  # S/A/B/longtail
    grade_reason = Column(Text, nullable=True)
    
    # 领域匹配
    domain = Column(String(50), nullable=True, index=True)  # tech/career/emotion
    domain_score = Column(Float, nullable=True)  # 领域匹配分数 0-100
    domain_reason = Column(Text, nullable=True)
    
    # 五维评分
    coverage_score = Column(Float, nullable=True)  # 覆盖人群
    pain_point_score = Column(Float, nullable=True)  # 痛点强度
    information_score = Column(Float, nullable=True)  # 信息增量
    spread_score = Column(Float, nullable=True)  # 传播场景
    timeliness_score = Column(Float, nullable=True)  # 时效窗口
    total_score = Column(Float, nullable=True)  # 总分
    
    # 选题角度
    angles = Column(JSON, nullable=True)  # [{"type": "观点", "content": "..."}, ...]
    recommended_titles = Column(JSON, nullable=True)  # ["标题1", "标题2"]
    
    # 状态
    is_pushed = Column(Integer, default=0)  # 0=未推送, 1=已推送
    is_used = Column(Integer, default=0)  # 0=未采用, 1=已采用
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    hot_time = Column(DateTime, nullable=True)  # 热点发生时间


class Article(Base):
    """爆文库文章模型"""
    __tablename__ = "articles"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=True)
    url = Column(String(1000), nullable=True)
    platform = Column(String(50), nullable=True)  # 公众号/知乎/小红书/抖音
    author = Column(String(100), nullable=True)
    
    # 传播数据
    read_count = Column(Integer, nullable=True)
    like_count = Column(Integer, nullable=True)
    share_count = Column(Integer, nullable=True)
    
    # 分类
    domain = Column(String(50), nullable=True, index=True)
    topic_id = Column(Integer, nullable=True, index=True)  # 关联的热点ID
    
    # 分析
    title_pattern = Column(String(200), nullable=True)  # 标题模式
    content_structure = Column(Text, nullable=True)  # 内容结构分析
    
    # 时间戳
    published_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class PushLog(Base):
    """推送日志模型"""
    __tablename__ = "push_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    push_type = Column(String(50), nullable=False)  # daily/urgent
    topic_count = Column(Integer, nullable=False)
    status = Column(String(20), nullable=False)  # success/failed
    error_message = Column(Text, nullable=True)
    response_data = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# 数据库引擎和会话
engine = create_engine(settings.database_url, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """初始化数据库"""
    Base.metadata.create_all(bind=engine)
