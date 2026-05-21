"""
API数据库依赖 - 提供数据库会话依赖
"""
from typing import Generator

from sqlalchemy.orm import Session

from src.database import get_database


def get_db() -> Generator[Session, None, None]:
    """
    获取数据库会话的依赖

    Yields:
        Session: 数据库会话
    """
    db_instance = get_database()
    session = db_instance.get_session()
    try:
        yield session
    finally:
        session.close()