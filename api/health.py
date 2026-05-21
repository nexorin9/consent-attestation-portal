"""
健康检查路由 - 详细的健康检查端点
"""
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter
from pydantic import BaseModel

from src.database import get_database


router = APIRouter(prefix="/health", tags=["健康检查"])


class HealthDetailResponse(BaseModel):
    """详细健康检查响应"""
    status: str
    timestamp: datetime
    database: str
    templates: str
    version: str


@router.get("/", response_model=HealthDetailResponse)
async def health_check():
    """
    详细健康检查端点

    检查数据库、模板文件等依赖状态
    """
    # 检查数据库
    db_status = "ok"
    try:
        db = get_database()
        db.get_patient("__health_check__")
    except Exception as e:
        db_status = f"error: {str(e)}"

    # 检查模板文件
    templates_status = "ok"
    template_dir = Path(__file__).parent.parent / "data"
    required_templates = [
        "Surgery_consent_template.txt",
        "Anesthesia_consent_template.txt",
        "Blood_transfusion_consent_template.txt",
    ]
    missing = []
    for t in required_templates:
        if not (template_dir / t).exists():
            missing.append(t)
    if missing:
        templates_status = f"missing: {', '.join(missing)}"

    overall = "ok" if db_status == "ok" and templates_status == "ok" else "degraded"

    return HealthDetailResponse(
        status=overall,
        timestamp=datetime.utcnow(),
        database=db_status,
        templates=templates_status,
        version="1.0.0",
    )