"""
App 模块
"""

from app.main import app
from app.config import settings, DOMAINS, GRADE_CONFIG
from app.models import get_db, init_db, HotTopic, Article, PushLog

__all__ = [
    "app",
    "settings",
    "DOMAINS",
    "GRADE_CONFIG",
    "get_db",
    "init_db",
    "HotTopic",
    "Article",
    "PushLog",
]