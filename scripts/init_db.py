"""
数据库初始化脚本
"""

from app.models import init_db
from loguru import logger

if __name__ == "__main__":
    logger.info("正在初始化数据库...")
    init_db()
    logger.info("数据库初始化完成！")
